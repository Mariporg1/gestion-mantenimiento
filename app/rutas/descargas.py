"""Respuesta común a las rutas que devuelven un archivo en lugar de JSON."""

from urllib.parse import quote

from fastapi import Response


def responder_archivo(contenido, tipo, nombre, forma="attachment"):
    """forma: "attachment" lo descarga; "inline" lo abre en el navegador."""
    cabeceras = {
        # quote() codifica tildes, espacios y comillas, que no pueden ir tal cual en una cabecera.
        "Content-Disposition": f"{forma}; filename*=UTF-8''{quote(nombre, safe='')}",
        # El navegador respeta el tipo indicado y no intenta adivinarlo.
        "X-Content-Type-Options": "nosniff",
    }
    return Response(contenido, media_type=tipo, headers=cabeceras)
