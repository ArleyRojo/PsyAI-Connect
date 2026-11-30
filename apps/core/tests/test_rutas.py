"""
Ninguna ruta de la API puede quedar tapada por otra.

Django usa la primera ruta que coincide. Si dos apps registran la misma dirección,
la segunda nunca se usa y su código queda muerto sin que nadie lo note
(así pasaba con las rutas del chat repetidas en chatbot/urls.py).
"""
import re

from django.urls import Resolver404, get_resolver, resolve
from django.urls.resolvers import RoutePattern, URLResolver


def _rutas(patrones, prefijo=None):
    prefijo = prefijo or []
    for p in patrones:
        if isinstance(p, URLResolver):
            yield from _rutas(p.url_patterns, prefijo + [p.pattern])
        else:
            yield prefijo + [p.pattern], p


def _vista(callback):
    return getattr(callback, "cls", None) or getattr(callback, "view_class", None) or callback


def test_ninguna_ruta_de_la_api_queda_tapada():
    tapadas = []
    for partes, patron in _rutas(get_resolver().url_patterns):
        if patron.name == "api-root" or not all(isinstance(x, RoutePattern) for x in partes):
            continue  # raíz del router de DRF y rutas con expresión regular
        ejemplo = "/" + "".join(re.sub(r"<(?:\w+:)?\w+>", "7", str(x)) for x in partes)
        if not ejemplo.startswith("/api/"):
            continue
        try:
            atiende = resolve(ejemplo).func
        except Resolver404:
            continue
        if _vista(atiende) is not _vista(patron.callback):
            tapadas.append(f"{ejemplo} ({patron.name}) la atiende {_vista(atiende).__module__}")
    assert not tapadas, "Rutas repetidas que nunca se usan:\n" + "\n".join(tapadas)
