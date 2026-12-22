"""Sugerencia de soluciones: al abrir una avería, las averías pasadas que más se le parecen."""

import re

from app.datos.averias import resueltas_de_maquina_o_tipo
from app.datos.conexion import normalizar
from app.logica.maquinas import obtener_maquina

# Palabras demasiado comunes para decir si dos averías se parecen.
PALABRAS_VACIAS = {"para", "como", "esta", "este", "cuando", "desde", "pero", "porque", "sobre", "hasta", "entre"}

# Cuánto cuenta cada parecido al ordenar las sugerencias.
PUNTOS_POR_PALABRA = 3
PUNTOS_MISMA_MAQUINA = 2
PUNTOS_MISMO_FALLO = 1


def palabras_clave(texto):
    """Palabras de 4 letras o más, sin tildes ni mayúsculas y sin las muy comunes."""
    palabras = re.findall(r"[a-z0-9]+", normalizar(texto))
    return {palabra for palabra in palabras if len(palabra) >= 4 and palabra not in PALABRAS_VACIAS}


def puntuar(averia, palabras, id_maquina, tipo_fallo):
    """Devuelve los puntos de parecido y las palabras que tiene en común con la avería nueva."""
    texto = " ".join(averia[campo] or "" for campo in ("titulo", "sintoma", "causa_raiz", "solucion"))
    en_comun = sorted(palabras & palabras_clave(texto))
    puntos = PUNTOS_POR_PALABRA * len(en_comun)
    if averia["maquina_id"] == id_maquina:
        puntos += PUNTOS_MISMA_MAQUINA
    if tipo_fallo and averia["tipo_fallo"] == tipo_fallo:
        puntos += PUNTOS_MISMO_FALLO
    return puntos, en_comun


def sugerir_soluciones(conexion, id_maquina, texto="", tipo_fallo=None, limite=5):
    """Averías resueltas de la misma máquina o del mismo tipo de máquina, las más parecidas primero.

    El parecido se mide por las palabras que comparten con lo que se está escribiendo, por ser de la
    misma máquina y por tener el mismo tipo de fallo. A igualdad de puntos, va antes la más reciente.
    """
    maquina = obtener_maquina(conexion, id_maquina)
    palabras = palabras_clave(texto)
    sugerencias = []
    for averia in resueltas_de_maquina_o_tipo(conexion, id_maquina, maquina["tipo"]):
        puntos, en_comun = puntuar(averia, palabras, id_maquina, tipo_fallo)
        averia["misma_maquina"] = averia["maquina_id"] == id_maquina
        averia["palabras_en_comun"] = en_comun
        averia["puntos"] = puntos
        sugerencias.append(averia)
    # sorted mantiene el orden por fecha de la consulta cuando dos averías tienen los mismos puntos.
    sugerencias = sorted(sugerencias, key=lambda averia: averia["puntos"], reverse=True)
    return sugerencias[:limite]
