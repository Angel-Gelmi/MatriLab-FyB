"""Errores de negocio compatibles con los mensajes actuales de la web."""


class ErrorMatricula(ValueError):
    """Operación rechazada sin modificar la matrícula del estudiante."""


class CupoAgotado(ErrorMatricula):
    def __init__(self):
        super().__init__('El grupo ya no tiene vacantes.')


class CruceHorario(ErrorMatricula):
    def __init__(self, curso):
        super().__init__('Este horario se cruza con ' + curso + '.')


class CursoDuplicado(ErrorMatricula):
    pass


class PeriodoCerrado(ErrorMatricula):
    pass


class ReservaVencida(ErrorMatricula):
    pass
