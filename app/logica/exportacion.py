"""Exporta a Excel el historial de averías de una máquina."""

from datetime import datetime
from io import BytesIO

from openpyxl import Workbook
from openpyxl.cell.cell import ILLEGAL_CHARACTERS_RE
from openpyxl.styles import Alignment, Font

# Cada columna de la hoja de averías: título, dato que muestra y ancho.
COLUMNAS = [
    ("Número", "numero", 15),
    ("Estado", "estado", 11),
    ("Prioridad", "prioridad", 10),
    ("Tipo de fallo", "tipo_fallo", 14),
    ("Detectada", "fecha_deteccion", 17),
    ("Resuelta", "fecha_resolucion", 17),
    ("Título", "titulo", 32),
    ("Síntoma", "sintoma", 45),
    ("Causa raíz", "causa_raiz", 45),
    ("Solución", "solucion", 45),
    ("Recomendación preventiva", "recomendacion_preventiva", 40),
    ("Técnico", "tecnico", 22),
    ("Horas", "horas_totales", 9),
    ("Parada (h)", "tiempo_parada_horas", 11),
    ("Coste (€)", "coste_total", 11),
]


def historial_en_excel(historial):
    """Recibe la ficha de la máquina con sus averías y devuelve el contenido del archivo .xlsx."""
    libro = Workbook()
    rellenar_resumen(libro.active, historial)
    rellenar_averias(libro.create_sheet("Averías"), historial["averias"])
    # Se guarda en memoria: no hace falta crear un archivo en el servidor.
    memoria = BytesIO()
    libro.save(memoria)
    return memoria.getvalue()


def rellenar_resumen(hoja, historial):
    hoja.title = "Máquina"
    filas = [
        ("Código", historial["codigo"]),
        ("Nombre", historial["nombre"]),
        ("Tipo", historial["tipo"]),
        ("Ubicación", historial["ubicacion"]),
        ("Estado", historial["estado"]),
        ("Averías", len(historial["averias"])),
        ("Horas de reparación", historial["horas_totales"]),
        ("Tiempo parada (h)", historial["tiempo_parada_total"]),
        ("Coste total (€)", historial["coste_total"]),
        ("Exportado el", datetime.now().isoformat(timespec="minutes")),
    ]
    for numero, (titulo, valor) in enumerate(filas, start=1):
        escribir(hoja, numero, 1, titulo).font = Font(bold=True)
        escribir(hoja, numero, 2, valor).alignment = Alignment(horizontal="left")
    hoja.column_dimensions["A"].width = 22
    hoja.column_dimensions["B"].width = 40


def rellenar_averias(hoja, averias):
    for columna, (titulo, campo, ancho) in enumerate(COLUMNAS, start=1):
        cabecera = escribir(hoja, 1, columna, titulo)
        cabecera.font = Font(bold=True)
        hoja.column_dimensions[cabecera.column_letter].width = ancho
        for fila, averia in enumerate(averias, start=2):
            valor = averia[campo]
            if campo.startswith("fecha_") and valor:
                valor = datetime.fromisoformat(valor)
            celda = escribir(hoja, fila, columna, valor)
            celda.alignment = Alignment(wrap_text=True, vertical="top")
            if isinstance(valor, datetime):
                celda.number_format = "dd/mm/yyyy hh:mm"
    # La cabecera queda fija al bajar, y se puede filtrar por cualquier columna.
    hoja.freeze_panes = "A2"
    hoja.auto_filter.ref = hoja.dimensions


def escribir(hoja, fila, columna, valor):
    celda = hoja.cell(fila, columna)
    if isinstance(valor, str):
        # Excel no admite caracteres de control.
        celda.value = ILLEGAL_CHARACTERS_RE.sub("", valor)
        # Un texto que empieza por "=" se guarda como texto, para que Excel no lo ejecute como fórmula.
        celda.data_type = "s"
    else:
        celda.value = valor
    return celda
