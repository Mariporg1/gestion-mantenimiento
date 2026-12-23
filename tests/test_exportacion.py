from datetime import datetime
from io import BytesIO

from openpyxl import load_workbook


def exportar(cliente, id_maquina):
    respuesta = cliente.get(f"/api/maquinas/{id_maquina}/excel")
    assert respuesta.status_code == 200
    return respuesta, load_workbook(BytesIO(respuesta.content))


def test_el_excel_tiene_el_resumen_y_las_averias(cliente, abrir, maquina):
    abrir(titulo="No sube")
    abrir(titulo="Pierde aceite", fecha_deteccion="2026-01-12T09:30:00")
    respuesta, libro = exportar(cliente, maquina)
    assert "historial_PRE-001.xlsx" in respuesta.headers["content-disposition"]
    assert libro["Máquina"]["B1"].value == "PRE-001"
    assert libro["Máquina"]["B6"].value == 2
    titulos, primera, segunda = libro["Averías"].iter_rows(values_only=True)
    primera = dict(zip(titulos, primera))
    assert primera["Título"] == "Pierde aceite"
    # Las fechas van como fechas de verdad, para poder ordenarlas y filtrarlas.
    assert primera["Detectada"] == datetime(2026, 1, 12, 9, 30)
    assert primera["Resuelta"] is None
    assert dict(zip(titulos, segunda))["Título"] == "No sube"


def test_un_texto_que_parece_formula_se_queda_en_texto(cliente, abrir, maquina):
    abrir(titulo="=1+1")
    celda = exportar(cliente, maquina)[1]["Averías"]["G2"]
    assert (celda.value, celda.data_type) == ("=1+1", "s")


def test_maquina_sin_averias_o_que_no_existe(cliente, maquina):
    libro = exportar(cliente, maquina)[1]
    assert libro["Averías"].max_row == 1
    assert cliente.get("/api/maquinas/999/excel").status_code == 404
