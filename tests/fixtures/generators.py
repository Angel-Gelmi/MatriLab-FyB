"""Libros de ejemplo sin datos personales ni rutas locales."""

from openpyxl import Workbook


def libro_horarios(ruta):
    """Crea un horario simple con un bloque combinado y otro virtual."""
    libro = Workbook()
    hoja = libro.active
    hoja.title = "Laboratorio 1"
    hoja["A1"] = "Laboratorio 1 Aula A 2026-I"
    hoja["B3"] = "Lunes"
    hoja["D3"] = "Martes"
    hoja["A4"] = "07:00 - 08:00"
    hoja["A5"] = "08:00 - 09:00"
    hoja["B4"] = "FB-201"
    hoja["C4"] = "Química\nDocente ficticio\nG1"
    hoja.merge_cells("B4:B5")
    hoja.merge_cells("C4:C5")
    hoja["A7"] = "CLASES VIRTUALES"
    hoja["B8"] = "Lunes"
    hoja["A9"] = "10:00 - 11:00"
    hoja["B9"] = "FB-202"
    hoja["C9"] = "Biología VIRTUAL\nG2"
    libro.save(ruta)
    libro.close()
    return ruta


def libro_estudiantes(ruta):
    libro = Workbook()
    hoja = libro.active
    hoja.title = "Estudiantes"
    hoja.append(["apellidos", "nombres", "codigo_universitario", "celular"])
    hoja.append(["Ejemplo", "Ana", "00001234", "900000000"])
    libro.save(ruta)
    libro.close()
    return ruta
