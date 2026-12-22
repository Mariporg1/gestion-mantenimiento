"""Carga datos de ejemplo para probar la aplicación sin introducirlo todo a mano.

Uso:
    python -m app.datos_ejemplo              carga los datos si la base de datos está vacía
    python -m app.datos_ejemplo --reiniciar  borra la base de datos y la vuelve a crear con los datos

Todo pasa por la misma lógica que usa la API, así que los datos cumplen las mismas reglas.
Las fechas se calculan hacia atrás desde hoy, para que el ejemplo nunca quede en el futuro.
"""

import os
import sys
from datetime import datetime, time, timedelta

from app import esquemas
from app.datos.conexion import abrir_conexion, actualizar, crear_tablas
from app.logica import averias, imputaciones, maquinas, personas

MAQUINAS = [
    {"codigo": "PRE-004", "nombre": "Prensa hidráulica 250 t", "tipo": "Prensa",
     "fabricante": "Fagor Arrasate", "modelo": "PH-250", "numero_serie": "FA-19-0482",
     "ubicacion": "Nave 1, línea 2", "fecha_puesta_en_marcha": "2019-05-10", "criticidad": "Alta"},
    {"codigo": "PRE-007", "nombre": "Prensa excéntrica 160 t", "tipo": "Prensa",
     "fabricante": "Fagor Arrasate", "modelo": "PE-160", "ubicacion": "Nave 1, línea 3",
     "fecha_puesta_en_marcha": "2015-02-02", "criticidad": "Media"},
    {"codigo": "CNC-012", "nombre": "Centro de mecanizado vertical", "tipo": "CNC",
     "fabricante": "DMG Mori", "modelo": "CMX 1100 V", "numero_serie": "DM-21-7731",
     "ubicacion": "Nave 2", "fecha_puesta_en_marcha": "2021-09-15", "criticidad": "Alta"},
    {"codigo": "CNC-015", "nombre": "Torno CNC", "tipo": "CNC", "fabricante": "Haas",
     "modelo": "ST-20", "ubicacion": "Nave 2", "fecha_puesta_en_marcha": "2018-03-01",
     "criticidad": "Media"},
    {"codigo": "INY-003", "nombre": "Inyectora de plástico 200 t", "tipo": "Inyectora",
     "fabricante": "Engel", "modelo": "victory 200", "ubicacion": "Nave 3",
     "fecha_puesta_en_marcha": "2020-11-20", "criticidad": "Alta"},
    {"codigo": "COM-001", "nombre": "Compresor de tornillo 37 kW", "tipo": "Compresor",
     "fabricante": "Atlas Copco", "modelo": "GA 37", "ubicacion": "Sala de compresores",
     "fecha_puesta_en_marcha": "2017-06-12", "criticidad": "Baja"},
]

# La clave es un apodo para referirse a cada persona más abajo.
PERSONAS = {
    "teo": {"nombre": "Teo", "apellidos": "Gil Martín", "rol": "Técnico",
            "especialidad": "Hidráulica", "email": "teo.gil@planta.example", "coste_hora": 32},
    "iker": {"nombre": "Iker", "apellidos": "Sanz Ruiz", "rol": "Técnico",
             "especialidad": "Eléctrica", "email": "iker.sanz@planta.example", "coste_hora": 30},
    "lucia": {"nombre": "Lucía", "apellidos": "Ortega Peña", "rol": "Técnico",
              "especialidad": "Electrónica", "email": "lucia.ortega@planta.example", "coste_hora": 34},
    "javier": {"nombre": "Javier", "apellidos": "Calvo Díez", "rol": "Técnico",
               "especialidad": "Mecánica", "email": "javier.calvo@planta.example", "coste_hora": 29},
    "pablo": {"nombre": "Pablo", "apellidos": "Rey Soto", "rol": "Técnico",
              "especialidad": "Neumática", "coste_hora": 28},
    "olga": {"nombre": "Olga", "apellidos": "Pérez Díez", "rol": "Operario"},
    "sergio": {"nombre": "Sergio", "apellidos": "Martín Gómez", "rol": "Operario"},
    "rosa": {"nombre": "Rosa", "apellidos": "Ibáñez López", "rol": "Responsable",
             "email": "rosa.ibanez@planta.example", "telefono": "947 000 000", "coste_hora": 45},
}

# Cada avería indica hasta dónde llega en su ciclo de vida.
# "dias" es cuántos días hace que se detectó; "horas" son (técnico, días tras la detección, horas, trabajo).
# "relacionada" es la posición en esta lista de una avería anterior de la misma máquina.
AVERIAS = [
    {"maquina": "PRE-004", "reporta": "olga", "dias": 41, "hora": "07:40",
     "titulo": "La prensa no sube", "sintoma": "El cilindro principal no sube y pierde aceite por la junta inferior.",
     "tipo_fallo": "Hidráulico", "prioridad": "Urgente", "parada": True, "tecnico": "teo",
     "horas": [("teo", 0, 2.5, "Desmontar el cilindro y localizar la fuga"), ("teo", 1, 1.5, "Cambiar el retén y probar")],
     "resolucion": {"causa_raiz": "Retén del cilindro principal gastado por falta de engrase.",
                    "solucion": "Sustituir el retén y rellenar el aceite hidráulico hasta el nivel.",
                    "tipo_solucion": "Sustitución",
                    "recomendacion_preventiva": "Engrasar el cilindro cada 200 horas de trabajo.",
                    "repuestos": [{"referencia": "RET-40", "cantidad": 1, "precio_unitario": 18.5},
                                  {"referencia": "ACE-HLP46", "cantidad": 20, "precio_unitario": 4.2}]},
     "horas_hasta_resolver": 30, "hasta": "Cerrada"},
    {"maquina": "CNC-012", "reporta": "sergio", "dias": 33, "hora": "10:15",
     "titulo": "Alarma E-207 al arrancar el ciclo", "sintoma": "La pantalla muestra E-207 y el husillo no gira.",
     "tipo_fallo": "Electrónico", "prioridad": "Alta", "parada": True, "tecnico": "lucia",
     "horas": [("lucia", 0, 1.75, "Diagnóstico con el manual de alarmas y ajuste del encoder")],
     "resolucion": {"causa_raiz": "Encoder del husillo suelto por la vibración.",
                    "solucion": "Fijar el encoder con fijador de roscas y recalibrar el husillo.",
                    "tipo_solucion": "Ajuste",
                    "recomendacion_preventiva": "Revisar el apriete de los encoders en el preventivo trimestral."},
     "horas_hasta_resolver": 3, "hasta": "Cerrada"},
    {"maquina": "INY-003", "reporta": "olga", "dias": 27, "hora": "12:30",
     "titulo": "Rebabas en las piezas", "sintoma": "Las piezas salen con rebaba en el lado del molde móvil.",
     "tipo_fallo": "Mecánico", "prioridad": "Media", "parada": False, "tecnico": "javier",
     "horas": [("javier", 0, 3, "Revisar el cierre del molde"), ("javier", 1, 2, "Ajustar guías y cambiar casquillos")],
     "resolucion": {"causa_raiz": "Desgaste en las guías del molde móvil: el cierre no queda alineado.",
                    "solucion": "Ajustar las guías y sustituir dos casquillos.",
                    "tipo_solucion": "Reparación definitiva",
                    "repuestos": [{"referencia": "CAS-22", "cantidad": 2, "precio_unitario": 12.0}]},
     "horas_hasta_resolver": 28, "hasta": "Cerrada"},
    {"maquina": "COM-001", "reporta": "sergio", "dias": 20, "hora": "06:50",
     "titulo": "Ruido metálico al arrancar", "sintoma": "Golpeteo metálico durante los primeros segundos de cada arranque.",
     "tipo_fallo": "Mecánico", "prioridad": "Baja", "parada": False, "tecnico": "javier",
     "horas": [("javier", 2, 2, "Desmontar el motor y cambiar el rodamiento")],
     "resolucion": {"causa_raiz": "Rodamiento delantero del motor con holgura.",
                    "solucion": "Sustituir el rodamiento delantero del motor.",
                    "tipo_solucion": "Sustitución",
                    "repuestos": [{"referencia": "ROD-6309", "cantidad": 1, "precio_unitario": 26.9}]},
     "horas_hasta_resolver": 55, "hasta": "Cerrada"},
    {"maquina": "PRE-004", "reporta": "olga", "dias": 12, "hora": "15:20",
     "titulo": "Fuga de aceite en la central hidráulica", "sintoma": "Charco de aceite bajo la central y la presión baja.",
     "tipo_fallo": "Hidráulico", "prioridad": "Alta", "parada": True, "tecnico": "teo", "relacionada": 0,
     "horas": [("teo", 0, 1.5, "Localizar la fuga y cambiar el latiguillo")],
     "resolucion": {"causa_raiz": "Latiguillo de presión agrietado por la vibración.",
                    "solucion": "Sustituir el latiguillo y fijarlo con abrazaderas antivibración.",
                    "tipo_solucion": "Sustitución",
                    "recomendacion_preventiva": "Revisar latiguillos y abrazaderas en cada preventivo mensual.",
                    "repuestos": [{"referencia": "LAT-12", "cantidad": 1, "precio_unitario": 34.0}]},
     "horas_hasta_resolver": 4, "hasta": "Cerrada"},
    {"maquina": "CNC-015", "reporta": "sergio", "dias": 8, "hora": "08:05",
     "titulo": "El torno no arranca", "sintoma": "No enciende el cuadro y salta el diferencial al rearmar.",
     "tipo_fallo": "Eléctrico", "prioridad": "Urgente", "parada": True, "tecnico": "iker",
     "horas": [("iker", 0, 1.25, "Revisar el cuadro y cambiar el contactor")],
     "resolucion": {"causa_raiz": "Contactor K3 del cuadro principal quemado.",
                    "solucion": "Sustituir el contactor K3 y revisar el apriete de las bornas.",
                    "tipo_solucion": "Sustitución",
                    "repuestos": [{"referencia": "CON-K3", "cantidad": 1, "precio_unitario": 58.0}]},
     "horas_hasta_resolver": 2, "hasta": "Cerrada"},
    {"maquina": "PRE-007", "reporta": "olga", "dias": 3, "hora": "09:00",
     "titulo": "El embrague patina", "sintoma": "El carro no completa la carrera y se nota olor a quemado.",
     "tipo_fallo": "Mecánico", "prioridad": "Alta", "parada": True, "tecnico": "javier",
     "horas": [("javier", 0, 2, "Desmontar el embrague"), ("javier", 1, 1, "Cambiar los ferodos y ajustar")],
     "resolucion": {"causa_raiz": "Ferodos del embrague gastados.",
                    "solucion": "Cambiar los ferodos y ajustar el recorrido del embrague.",
                    "tipo_solucion": "Sustitución",
                    "repuestos": [{"referencia": "FER-160", "cantidad": 2, "precio_unitario": 45.0}]},
     "horas_hasta_resolver": 30, "hasta": "Resuelta"},
    {"maquina": "INY-003", "reporta": "sergio", "dias": 2, "hora": "11:45",
     "titulo": "Temperatura del cilindro inestable", "sintoma": "La zona 3 oscila más de 15 grados y salen piezas con rechupes.",
     "tipo_fallo": "Electrónico", "prioridad": "Alta", "parada": True, "tecnico": "iker",
     "horas": [("iker", 0, 2, "Medir resistencias y termopares"), ("iker", 1, 1, "Revisar el regulador de la zona 3")],
     "hasta": "En curso"},
    {"maquina": "COM-001", "reporta": "sergio", "dias": 1, "hora": "07:30",
     "titulo": "Presión baja en la red de aire", "sintoma": "La red no pasa de 5,5 bar en las horas de más consumo.",
     "tipo_fallo": "Neumático", "prioridad": "Media", "parada": False, "tecnico": "javier",
     "hasta": "Asignada"},
    {"maquina": "CNC-012", "reporta": "rosa", "dias": 1, "hora": "13:10",
     "titulo": "Fallo en el cambiador de herramientas", "sintoma": "El cambiador se queda a medio giro de vez en cuando.",
     "tipo_fallo": "Mecánico", "prioridad": "Media", "parada": False, "tecnico": "lucia",
     "horas": [("lucia", 0, 0.75, "Comprobar sensores del carrusel")],
     "hasta": "En curso"},
    {"maquina": "PRE-004", "reporta": "olga", "dias": 0, "hora": None,
     "titulo": "Golpe al bajar el carro", "sintoma": "Se oye un golpe seco al final de la bajada del carro.",
     "tipo_fallo": "Mecánico", "prioridad": "Urgente", "parada": True, "hasta": "Abierta"},
    {"maquina": "CNC-015", "reporta": "sergio", "dias": 0, "hora": None,
     "titulo": "La pantalla parpadea", "sintoma": "La pantalla del control parpadea al mover el eje Z.",
     "tipo_fallo": "Electrónico", "prioridad": "Baja", "parada": False, "hasta": "Abierta"},
]


def esta_vacia(conexion):
    return conexion.execute("SELECT COUNT(*) FROM maquinas").fetchone()[0] == 0


def validar(esquema, datos):
    """Pasa los datos por el mismo esquema que la API, con sus validaciones."""
    return esquema(**datos).model_dump(mode="json")


def momento_deteccion(averia, ahora):
    """Las averías de hoy se detectaron hace dos horas; las demás, a la hora indicada."""
    if averia["hora"] is None:
        return (ahora - timedelta(hours=2)).replace(second=0, microsecond=0)
    dia = (ahora - timedelta(days=averia["dias"])).date()
    return datetime.combine(dia, time.fromisoformat(averia["hora"]))


def cargar_averia(conexion, averia, ids_maquinas, ids_personas, ids_averias, ahora):
    deteccion = momento_deteccion(averia, ahora)
    relacionada = averia.get("relacionada")
    apertura = {
        "maquina_id": ids_maquinas[averia["maquina"]],
        "reportada_por_id": ids_personas[averia["reporta"]],
        "fecha_deteccion": deteccion.isoformat(),
        "titulo": averia["titulo"],
        "sintoma": averia["sintoma"],
        "tipo_fallo": averia["tipo_fallo"],
        "prioridad": averia["prioridad"],
        "maquina_parada": averia["parada"],
        "averia_relacionada_id": ids_averias[relacionada] if relacionada is not None else None,
    }
    id_averia = averias.abrir_averia(conexion, validar(esquemas.AveriaEntrada, apertura))["id"]
    ids_averias.append(id_averia)
    if averia["hasta"] == "Abierta":
        return

    averias.asignar_averia(conexion, id_averia, ids_personas[averia["tecnico"]])
    if averia["hasta"] == "Asignada":
        return

    averias.iniciar_averia(conexion, id_averia)
    for apodo, dias_despues, horas, trabajo in averia.get("horas", []):
        imputacion = {
            "tecnico_id": ids_personas[apodo],
            "fecha": str(deteccion.date() + timedelta(days=dias_despues)),
            "horas": horas,
            "descripcion": trabajo,
        }
        imputaciones.imputar_horas(conexion, id_averia, validar(esquemas.ImputacionEntrada, imputacion))
    if averia["hasta"] == "En curso":
        return

    averias.resolver_averia(conexion, id_averia, validar(esquemas.ResolucionEntrada, averia["resolucion"]))
    # La lógica pone como fecha de resolución el momento actual; en el ejemplo se lleva a cuando ocurrió.
    resuelta = deteccion + timedelta(hours=averia["horas_hasta_resolver"])
    with conexion:
        actualizar(conexion, "averias", id_averia, {"fecha_resolucion": resuelta.isoformat()})
    if averia["hasta"] == "Resuelta":
        return

    averias.cerrar_averia(conexion, id_averia, ids_personas["rosa"])
    with conexion:
        cierre = resuelta + timedelta(hours=20)
        actualizar(conexion, "averias", id_averia, {"fecha_cierre": cierre.isoformat()})


def cargar_datos_ejemplo(conexion):
    """Carga máquinas, personas y averías. Devuelve cuántas ha cargado de cada una."""
    ahora = datetime.now()
    ids_maquinas = {}
    for maquina in MAQUINAS:
        creada = maquinas.crear_maquina(conexion, validar(esquemas.MaquinaEntrada, maquina))
        ids_maquinas[creada["codigo"]] = creada["id"]

    ids_personas = {}
    for apodo, persona in PERSONAS.items():
        ids_personas[apodo] = personas.crear_persona(conexion, validar(esquemas.PersonaEntrada, persona))["id"]

    ids_averias = []
    for averia in AVERIAS:
        cargar_averia(conexion, averia, ids_maquinas, ids_personas, ids_averias, ahora)

    # Un técnico que ya no está en la plantilla, para ver cómo se muestran las bajas.
    personas.dar_de_baja_persona(conexion, ids_personas["pablo"])
    return {"maquinas": len(MAQUINAS), "personas": len(PERSONAS), "averias": len(AVERIAS)}


def cargar_si_esta_vacia():
    """Carga el ejemplo solo si no hay datos. Lo usa el arranque con Docker."""
    crear_tablas()
    conexion = abrir_conexion()
    try:
        if esta_vacia(conexion):
            return cargar_datos_ejemplo(conexion)
        return None
    finally:
        conexion.close()


def main():
    ruta = os.getenv("RUTA_BD", "mantenimiento.db")
    if "--reiniciar" in sys.argv and os.path.exists(ruta):
        os.remove(ruta)
    cargados = cargar_si_esta_vacia()
    if cargados is None:
        print(f"{ruta} ya tiene datos: no se ha cargado nada. Usa --reiniciar para empezar de cero.")
    else:
        print(f"Cargados en {ruta}: {cargados['maquinas']} máquinas, "
              f"{cargados['personas']} personas y {cargados['averias']} averías.")


if __name__ == "__main__":
    main()
