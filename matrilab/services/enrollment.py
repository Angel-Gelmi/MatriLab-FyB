"""Reglas de matrícula con repositorio y reloj inyectados, sin contexto HTTP."""
from datetime import timezone

from matrilab.domain import Agenda, Carrito, Horario, Seleccion, ResultadoMatricula
from matrilab.errors import (
    ErrorMatricula, CupoAgotado, CruceHorario, CursoDuplicado, PeriodoCerrado,
    ReservaVencida,
)

class ServicioMatricula:
    def __init__(self, repositorio, estudiante_id, reloj):
        self._repositorio = repositorio
        self._estudiante_id = estudiante_id
        self._reloj = reloj

    def _ahora(self):
        return self._reloj().astimezone(timezone.utc).isoformat()

    def _configuracion(self):
        return self._repositorio.uno('SELECT * FROM settings WHERE id=1')

    def _abierto(self, inicio, fin):
        return bool(inicio and fin and inicio <= self._ahora() < fin)

    def _vencer(self):
        self._repositorio.vencer(self._ahora(), self._configuracion()['enroll_end'])

    def oferta(self):
        return self._repositorio.todos("SELECT o.*, o.capacity-(SELECT count(*) FROM selections s WHERE s.option_id=o.id AND s.status IN ('reserved','confirmed')) AS available FROM options o WHERE o.period=? AND o.published=1 ORDER BY course,day,start", (self._configuracion()['period'],))

    def seleccion(self):
        return self._repositorio.todos("SELECT s.id sid,s.status,o.* FROM selections s JOIN options o ON o.id=s.option_id WHERE s.user_id=? AND o.period=? AND s.status IN ('reserved','confirmed') ORDER BY o.day,o.start", (self._estudiante_id, self._configuracion()['period']))

    def bloques(self, opcion):
        principal = {key: opcion[key] for key in ('day','start','end','teacher','lab','room','mode','origin','raw')}
        principal['block_id'] = None
        otros = self._repositorio.todos('SELECT id AS block_id,day,start,end,teacher,lab,room,mode,origin,raw FROM option_blocks WHERE option_id=? ORDER BY day,start', (opcion['id'],))
        return [principal] + [dict(row) for row in otros]

    def validar_eleccion(self, opcion, excluir=None):
        if not opcion or opcion['period'] != self._configuracion()['period'] or not opcion['published']:
            raise ErrorMatricula('La opción no está disponible.')
        ocupadas = self._repositorio.uno("SELECT count(*) FROM selections WHERE option_id=? AND status IN ('reserved','confirmed') AND id!=?", (opcion['id'], excluir if excluir is not None else -1))[0]
        if ocupadas >= opcion['capacity']:
            raise CupoAgotado()
        candidata = self.agenda(opcion)
        for seleccion in self.seleccion():
            if seleccion['sid'] == excluir:
                continue
            if seleccion['code'].strip().casefold() == opcion['code'].strip().casefold():
                raise CursoDuplicado('Ya seleccionaste este curso.')
            if self.agenda(seleccion).se_cruza_con(candidata):
                raise CruceHorario(seleccion['course'])

    def agenda(self, opcion):
        bloques = self.bloques(opcion)
        return Agenda.desde_registros(bloques[:1]) + Agenda.desde_registros(bloques[1:])

    def agregar(self, opcion_id, confirmado=False):
        r = self._repositorio
        with r.transaccion():
            self._vencer()
            cfg = self._configuracion()
            rectificacion = self._abierto(cfg['change_start'], cfg['change_end'])
            matricula = self._abierto(cfg['enroll_start'], cfg['enroll_end'])
            if not matricula and not rectificacion:
                raise PeriodoCerrado('La matrícula y la rectificación están cerradas.')
            previa = r.uno("SELECT 1 FROM selections s JOIN options o ON o.id=s.option_id WHERE s.user_id=? AND o.period=? AND (s.status IN ('confirmed','changed') OR (s.status='removed' AND s.cart_id IS NULL)) LIMIT 1", (self._estudiante_id, cfg['period']))
            if not previa:
                previa = r.uno("SELECT 1 FROM carts WHERE user_id=? AND period=? AND status='confirmed' LIMIT 1", (self._estudiante_id, cfg['period']))
            if previa and not rectificacion:
                raise ErrorMatricula('Ya confirmaste la matrícula; espera al período de rectificación para agregar un curso.')
            opcion = r.uno('SELECT * FROM options WHERE id=?', (opcion_id,))
            self.validar_eleccion(opcion)
            if rectificacion and (previa or not matricula):
                if not confirmado:
                    return ResultadoMatricula(confirmacion=f"Agregar {opcion['course']} · grupo {opcion['group_name']} a tu matrícula.")
                r.ejecutar("INSERT INTO selections(user_id,option_id,status,created) VALUES(?,?,'confirmed',?)", (self._estudiante_id, opcion_id, self._ahora()))
            else:
                cart = r.uno("SELECT * FROM carts WHERE user_id=? AND period=? AND status='open'", (self._estudiante_id, cfg['period']))
                if not cart:
                    nuevo = Carrito.nuevo(self._estudiante_id, cfg['period'], self._reloj(), cfg['enroll_end'])
                    cart_id = r.ejecutar("INSERT INTO carts(user_id,period,expires,status) VALUES(?,?,?,'open')", (nuevo.estudiante_id, nuevo.periodo, nuevo.vencimiento)).lastrowid
                else:
                    cart_id = cart['id']
                r.ejecutar("INSERT INTO selections(user_id,option_id,cart_id,status,created) VALUES(?,?,?,'reserved',?)", (self._estudiante_id, opcion_id, cart_id, self._ahora()))
        return ResultadoMatricula('Opción agregada.')

    def quitar(self, seleccion_id, confirmado=False):
        r = self._repositorio
        with r.transaccion():
            self._vencer()
            cfg = self._configuracion()
            seleccion = r.uno('SELECT s.*,o.period,o.course,o.group_name FROM selections s JOIN options o ON o.id=s.option_id WHERE s.id=? AND s.user_id=?', (seleccion_id, self._estudiante_id))
            entidad = Seleccion.desde_registro(seleccion) if seleccion else None
            permitido = entidad and seleccion['period'] == cfg['period'] and entidad.permite_retiro(
                self._abierto(cfg['enroll_start'], cfg['enroll_end']),
                self._abierto(cfg['change_start'], cfg['change_end']))
            if not permitido:
                return ResultadoMatricula('No se puede quitar esta opción en este momento.', 'error')
            if seleccion['status'] == 'confirmed' and not confirmado:
                return ResultadoMatricula(confirmacion=f"Retirar {seleccion['course']} · grupo {seleccion['group_name']} de tu matrícula.")
            r.ejecutar("UPDATE selections SET status='removed' WHERE id=?", (seleccion_id,))
            if seleccion['cart_id'] and not r.uno("SELECT 1 FROM selections WHERE cart_id=? AND status='reserved'", (seleccion['cart_id'],)):
                r.ejecutar("UPDATE carts SET status='cancelled' WHERE id=?", (seleccion['cart_id'],))
        return ResultadoMatricula('Se liberó la vacante.')

    def confirmar(self):
        r = self._repositorio
        with r.transaccion():
            self._vencer()
            cfg = self._configuracion()
            cart = r.uno("SELECT * FROM carts WHERE user_id=? AND period=? AND status='open'", (self._estudiante_id, cfg['period']))
            if not cart or not self._abierto(cfg['enroll_start'], cfg['enroll_end']):
                # Es un resultado y no una excepción: conserva la expiración efectuada.
                return ResultadoMatricula('No hay reservas vigentes o la matrícula está cerrada.', 'error')
            selecciones = r.todos("SELECT id,option_id FROM selections WHERE cart_id=? AND user_id=? AND status='reserved'", (cart['id'], self._estudiante_id))
            if not selecciones:
                raise ReservaVencida('No hay reservas vigentes para confirmar.')
            for seleccion in selecciones:
                opcion = r.uno('SELECT * FROM options WHERE id=?', (seleccion['option_id'],))
                self.validar_eleccion(opcion, seleccion['id'])
            r.ejecutar("UPDATE selections SET status='confirmed' WHERE cart_id=? AND status='reserved'", (cart['id'],))
            r.ejecutar("UPDATE carts SET status='confirmed' WHERE id=?", (cart['id'],))
        return ResultadoMatricula('Matrícula confirmada.')

    def cambiar(self, seleccion_id, opcion_id, confirmado=False):
        r = self._repositorio
        with r.transaccion():
            self._vencer()
            cfg = self._configuracion()
            if not self._abierto(cfg['change_start'], cfg['change_end']):
                raise PeriodoCerrado('La rectificación está cerrada.')
            anterior = r.uno("SELECT s.*,o.code,o.period,o.group_name FROM selections s JOIN options o ON o.id=s.option_id WHERE s.id=? AND s.user_id=? AND s.status='confirmed'", (seleccion_id, self._estudiante_id))
            nueva = r.uno('SELECT * FROM options WHERE id=?', (opcion_id,))
            if not anterior or anterior['period'] != cfg['period'] or not nueva or anterior['code'].strip().casefold() != nueva['code'].strip().casefold() or anterior['option_id'] == opcion_id or anterior['group_name'].casefold() == nueva['group_name'].casefold():
                raise ErrorMatricula('Elige otro horario del mismo curso, en un grupo diferente.')
            self.validar_eleccion(nueva, seleccion_id)
            if not confirmado:
                return ResultadoMatricula(confirmacion=f"Cambiar {nueva['course']} al grupo {nueva['group_name']} ({Horario.desde_registro(nueva)}).")
            r.ejecutar("UPDATE selections SET status='changed' WHERE id=?", (seleccion_id,))
            r.ejecutar("INSERT INTO selections(user_id,option_id,status,created) VALUES(?,?,'confirmed',?)", (self._estudiante_id, opcion_id, self._ahora()))
        return ResultadoMatricula('Cambio confirmado.')
