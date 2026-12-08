"""Mide el umbral del buscador con preguntas con y sin respuesta (ml/datos/rag_preguntas.csv).

«ajuste» sirvió para elegir el umbral; «prueba» no se usó para elegirlo. Con -v muestra cada pregunta.
"""

import csv
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "backend"))
from envios.asistente.buscador import PARECIDO_MINIMO, obtener_buscador  # noqa: E402

UMBRALES = (0.20, 0.25, PARECIDO_MINIMO, 0.30, 0.35)


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    buscador = obtener_buscador()
    with open(RAIZ / "ml" / "datos" / "rag_preguntas.csv", encoding="utf-8") as archivo:
        casos = list(csv.DictReader(archivo))

    print(f"{len(buscador.trozos)} trozos en el índice")
    for conjunto in ("ajuste", "prueba"):
        propios = [c for c in casos if c["conjunto"] == conjunto]
        con = [c for c in propios if c["esperado"]]
        sin = [c for c in propios if not c["esperado"]]
        print(f"\n{conjunto}: {len(con)} con respuesta, {len(sin)} sin respuesta")
        print("umbral | bien | trozo equivocado | callado de más | sin respuesta rechazadas")
        for umbral in UMBRALES:
            bien = mal = callado = 0
            for caso in con:
                trozos = buscador.buscar(caso["pregunta"], umbral)
                if not trozos:
                    callado += 1
                elif f"{trozos[0].documento}#{trozos[0].seccion}" in caso["esperado"].split("|"):
                    bien += 1
                else:
                    mal += 1
            rechazadas = sum(not buscador.buscar(c["pregunta"], umbral) for c in sin)
            marca = "*" if umbral == PARECIDO_MINIMO else " "
            print(f" {umbral:.2f}{marca} | {bien:4} | {mal:16} | {callado:14} | {rechazadas}/{len(sin)}")

    if "-v" in sys.argv:
        print()
        for caso in casos:
            trozo, parecido = buscador.puntuar(caso["pregunta"])[0]
            contesta = bool(buscador.buscar(caso["pregunta"]))
            print(f"{caso['conjunto']:6} {parecido:.2f} {'contesta' if contesta else 'no sé   '} "
                  f"{caso['pregunta'][:55]:55} {trozo.documento}#{trozo.seccion}")


if __name__ == "__main__":
    main()
