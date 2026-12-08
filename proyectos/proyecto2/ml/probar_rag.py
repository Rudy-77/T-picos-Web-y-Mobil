"""Prueba el asistente completo (clasificador sin cambios + corpus) con ml/datos/rag_preguntas.csv.

En «esperado»: la sección del corpus, vacío si no debe contestar con el corpus, o «catalogo».
Lee el catálogo de la base en modo de solo lectura. Con -v muestra cada pregunta y su respuesta.
"""

import csv
import sqlite3
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "backend"))
from envios.acentos import sin_acentos  # noqa: E402
from envios.asistente.asistente import responder  # noqa: E402


def leer_catalogo():
    base = sqlite3.connect(f"{(RAIZ / 'backend' / 'db.sqlite3').as_uri()}?mode=ro", uri=True)
    base.row_factory = sqlite3.Row
    return [dict(fila) for fila in base.execute("SELECT * FROM envios_producto ORDER BY categoria, nombre")]


def listar(catalogo, texto, categoria=""):
    return [{**p, "precio_mxn": float(p["precio_mxn"])} for p in catalogo
            if sin_acentos(texto) in sin_acentos(p["nombre"]) and categoria in ("", p["categoria"])]


def resultado(caso, datos):
    fuente = datos.get("fuentes", [{}])[0]
    if caso["esperado"] == "catalogo":
        return "catalogo" if datos["intencion"] == "buscar_producto" else "desviada"
    if not caso["esperado"]:
        return "inventa fuente" if fuente else "sin fuente"
    if not fuente:
        return "sin informacion" if datos["intencion"] == "no_se" else "otra parte"
    return "bien" if f"{fuente['documento']}#{fuente['seccion']}" in caso["esperado"].split("|") else "equivocada"


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    catalogo = leer_catalogo()
    with open(RAIZ / "ml" / "datos" / "rag_preguntas.csv", encoding="utf-8") as archivo:
        casos = list(csv.DictReader(archivo))
    for conjunto in ("ajuste", "prueba", "nuevas"):
        cuenta = {}
        for caso in (c for c in casos if c["conjunto"] == conjunto):
            datos = responder(caso["pregunta"], {}, lambda folio: None, lambda t, c="": listar(catalogo, t, c))
            clase = resultado(caso, datos)
            grupo = "catálogo" if caso["esperado"] == "catalogo" else (
                "con respuesta" if caso["esperado"] else "sin respuesta")
            cuenta.setdefault(grupo, {}).setdefault(clase, 0)
            cuenta[grupo][clase] += 1
            if "-v" in sys.argv and (conjunto == "nuevas" or clase in ("sin informacion", "equivocada", "otra parte")):
                fuente = datos.get("fuentes", [{}])[0].get("seccion", "")
                print(f"[{conjunto}] {clase.upper()} ({datos['intencion']}) {caso['pregunta']} {fuente}")
                if clase == "otra parte":
                    print(f"      -> {datos['respuesta']}")
        print(conjunto, cuenta)


if __name__ == "__main__":
    main()
