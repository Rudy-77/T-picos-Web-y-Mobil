"""Cuándo se contesta con el corpus y cómo se arma esa respuesta. El asistente no genera texto."""

import logging
import re

from ..acentos import sin_acentos
from .buscador import PATRON_DANOS, obtener_buscador

# Palabras de riego, luz, cuidados y recepción.
PATRON_CUIDADOS = re.compile(
    r"\b(rieg|regar|rego\b|agua\b|luz\b|sol\b|sombra|oscur|cuid|fragil|delicad|resist|aguant|humed|"
    r"raiz desnuda|sin maceta|llegue|reciba|recibir)"
)
# Planta concreta: un nombre del catálogo o un tipo. «Planta» a secas no cuenta.
PATRON_PLANTA = re.compile(
    r"\b(echeveria|haworthia|aloe|sabila|monstera|ficus|pothos|calathea|helecho|lavanda|rosal|limonero|"
    r"aguacate|jitomate|lechuga|suculenta|tropical|exterior|frutal|hortaliza|raiz desnuda)"
)
# Quien pregunta por comprar quiere el catálogo (precio y existencias salen de la base).
PATRON_COMPRA = re.compile(
    r"\b(tienen|tienes|venden|vendes|cuesta|cuestan|precio|vale|quedan|stock|comprar|busco|quiero (un|una)\b)"
)

SIN_POLITICA_DE_DANOS = (
    "No tengo información sobre daños, cambios ni devoluciones, así que no puedo prometerte "
    "un cambio ni un reembolso."
)


def pregunta_por_danos(mensaje):
    return PATRON_DANOS.search(sin_acentos(mensaje)) is not None


def conviene_el_corpus(intencion, mensaje):
    """El clasificador no cambió: aquí decido cuándo su respuesta se queda corta."""
    if intencion == "no_se":
        return True
    texto = sin_acentos(mensaje)
    sobre_cuidados = PATRON_CUIDADOS.search(texto) and PATRON_PLANTA.search(texto)
    if intencion == "buscar_producto":
        return bool(sobre_cuidados) and not PATRON_COMPRA.search(texto)
    return intencion == "info_envios" and bool(sobre_cuidados)


def responder_documentos(mensaje, buscador=None):
    """Respuesta con sus fuentes, o None si ningún trozo se parece lo suficiente."""
    try:
        trozos = (buscador or obtener_buscador()).buscar(mensaje)
    except (OSError, ValueError):
        # Sin corpus el resto del asistente debe seguir contestando.
        logging.getLogger(__name__).warning("no se pudo consultar el corpus", exc_info=True)
        return None
    if not trozos:
        return None
    return {
        "respuesta": "\n\n".join(t.texto for t in trozos),
        "fuentes": [{"documento": t.documento, "seccion": t.seccion, "actualizado": t.actualizado}
                    for t in trozos],
    }
