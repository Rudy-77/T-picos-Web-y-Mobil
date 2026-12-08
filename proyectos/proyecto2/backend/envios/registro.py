"""Guarda las preguntas que el asistente no supo contestar, para revisarlas y ampliar el corpus."""

import csv
import logging
from pathlib import Path

from django.conf import settings
from django.utils import timezone


def registrar_sin_respuesta(mensaje, confianza):
    ruta = Path(settings.RUTA_SIN_RESPUESTA)
    # Una hoja de cálculo ejecutaría como fórmula lo que empiece así.
    if mensaje.startswith(("=", "+", "-", "@")):
        mensaje = "'" + mensaje
    try:
        nuevo = not ruta.exists()
        with ruta.open("a", newline="", encoding="utf-8") as archivo:
            escritor = csv.writer(archivo)
            if nuevo:
                escritor.writerow(["fecha", "mensaje", "confianza"])
            escritor.writerow([timezone.localtime().isoformat(timespec="seconds"), mensaje, f"{confianza:.2f}"])
    except OSError:
        # El registro es secundario: el comprador recibe su respuesta aunque falle.
        logging.getLogger(__name__).warning("no se pudo guardar la pregunta sin respuesta", exc_info=True)
