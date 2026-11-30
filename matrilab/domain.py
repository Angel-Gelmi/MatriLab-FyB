"""Entidades usadas por la web; sin dependencias de Flask ni de SQLite."""
from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import timedelta, timezone

DIAS = ('Lunes', 'Martes', 'Miércoles', 'Jueves', 'Viernes', 'Sábado', 'Domingo')


class CampoNombre:
    """Campo editable del borrador; asignar nunca omite su validación.

    Precondición: texto no vacío de hasta 150 caracteres tras strip.
    Poscondición: el valor queda normalizado; ante error se conserva el anterior.
    __valor usa name mangling, no constituye una frontera de seguridad.
    """
    def __init__(self, valor):
        self.valor = valor

    @property
    def valor(self):
        return self.__valor

    @valor.setter
    def valor(self, nuevo):
        if not isinstance(nuevo, str) or not nuevo.strip() or len(nuevo.strip()) > 150:
            raise ValueError('Completa apellidos y nombres, con un máximo de 150 caracteres por campo.')
        self.__valor = nuevo.strip()


@dataclass(frozen=True)
class Usuario(ABC):
    id: int
    nombre: str

    @property
    @abstractmethod
    def rol(self):
        """Rol autorizado por el tipo concreto de cuenta."""

    def permite(self, rol):
        return rol is None or self.rol == rol

    @classmethod
    def desde_registro(cls, row):
        tipos = {'student': Estudiante, 'admin': Administrador}
        return tipos[row['role']](row['id'], row['name'])


class Estudiante(Usuario):
    @property
    def rol(self):
        return 'student'


class Administrador(Usuario):
    @property
    def rol(self):
        return 'admin'


@dataclass(frozen=True)
class Horario:
    dia: int
    inicio: str
    fin: str

    @classmethod
    def desde_registro(cls, row):
        return cls(row['day'], row['start'], row['end'])

    def se_cruza_con(self, otro):
        return self.dia == otro.dia and self.inicio < otro.fin and otro.inicio < self.fin

    def __str__(self):
        return f'{DIAS[self.dia - 1]} {self.inicio}–{self.fin}'


class Agenda:
    """Compone franjas propias e inmutables a partir de datos de horarios.

    Contrato: conserva orden y duplicados, sin fusionar bloques automáticamente.
    Sumar agendas devuelve una nueva; no modifica ninguno de los operandos.
    """
    def __init__(self, horarios=()):
        self.__horarios = tuple(Horario(h.dia, h.inicio, h.fin) for h in horarios)

    @classmethod
    def desde_registros(cls, registros):
        return cls(Horario.desde_registro(r) for r in registros)

    def __iter__(self):
        return iter(self.__horarios)

    def __len__(self):
        return len(self.__horarios)

    def __add__(self, otra):
        if not isinstance(otra, Agenda):
            return NotImplemented
        return type(self)(self.__horarios + otra.__horarios)

    def __eq__(self, otra):
        if not isinstance(otra, Agenda):
            return NotImplemented
        return self.__horarios == otra.__horarios

    def __repr__(self):
        return f'Agenda({self.__horarios!r})'

    def __str__(self):
        return ' / '.join(map(str, self.__horarios))

    def se_cruza_con(self, otra):
        return any(a.se_cruza_con(b) for a in self for b in otra)


@dataclass(frozen=True)
class Carrito:
    """Una selección posterior reutiliza el carrito, sin reiniciar su plazo."""
    estudiante_id: int
    periodo: str
    vencimiento: str

    @classmethod
    def nuevo(cls, estudiante_id, periodo, instante, cierre):
        limite = (instante + timedelta(hours=3)).astimezone(timezone.utc).isoformat()
        return cls(estudiante_id, periodo, min(limite, cierre))


@dataclass(frozen=True)
class Seleccion(ABC):
    id: int
    estudiante_id: int
    opcion_id: int

    @abstractmethod
    def permite_retiro(self, matricula_abierta, rectificacion_abierta):
        """La reserva y la matrícula confirmada tienen ventanas distintas."""

    @classmethod
    def desde_registro(cls, row):
        tipo = {'reserved': Reserva, 'confirmed': Matricula}.get(row['status'])
        return tipo(row['id'], row['user_id'], row['option_id']) if tipo else None


class Reserva(Seleccion):
    def permite_retiro(self, matricula_abierta, rectificacion_abierta):
        return matricula_abierta


class Matricula(Seleccion):
    def permite_retiro(self, matricula_abierta, rectificacion_abierta):
        return rectificacion_abierta


@dataclass(frozen=True)
class ResultadoMatricula:
    """El servicio comunica el resultado; Flask decide cómo presentarlo."""
    mensaje: str = ''
    categoria: str = 'success'
    confirmacion: str | None = None
