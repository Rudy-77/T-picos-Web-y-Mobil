"""Comparar texto sin importar mayúsculas ni acentos."""

import unicodedata


def sin_acentos(texto):
    descompuesto = unicodedata.normalize("NFD", texto.lower())
    return "".join(c for c in descompuesto if unicodedata.category(c) != "Mn")
