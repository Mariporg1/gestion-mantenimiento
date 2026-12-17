"""Errores de negocio. main.py los convierte en respuestas JSON con su código HTTP."""


class ErrorNegocio(Exception):
    codigo_http = 400


class NoEncontrado(ErrorNegocio):
    codigo_http = 404


class Conflicto(ErrorNegocio):
    """La petición es correcta, pero choca con el estado actual de los datos."""

    codigo_http = 409
