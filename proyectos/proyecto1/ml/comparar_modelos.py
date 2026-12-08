"""Compara árbol, bosque y red con los mismos datos, la misma partición y los mismos hiperparámetros.

Uso: python ml/comparar_modelos.py  ->  imprime y guarda ml/resultados_comparacion.txt
Los modelos se crean con crear_modelo() de entrenar_modelo.py, así que se compara lo que se entrena.
"""

import platform
import statistics
import sys
import time

import joblib
import numpy as np
import sklearn
from sklearn.metrics import f1_score, make_scorer, recall_score
from sklearn.model_selection import StratifiedKFold, cross_validate

from entrenar_modelo import ARCHIVOS, CARPETA, CARPETA_MODELOS, crear_modelo, leer_datos, particion

sys.path.insert(0, str(CARPETA.parent / "backend"))
from envios.reglas import es_posible  # noqa: E402  (reglas.py no depende de Django)

ARCHIVO_RESULTADOS = CARPETA / "resultados_comparacion.txt"
REPETICIONES_ENTRENO = 3
PREDICCIONES = 200
RECALL_TERMICO = make_scorer(recall_score, labels=["termico"], average="macro")

lineas = []


def salida(texto=""):
    print(texto)
    lineas.append(texto)


def mediana_ms(funcion, veces):
    tiempos = []
    for _ in range(veces):
        inicio = time.perf_counter()
        funcion()
        tiempos.append(time.perf_counter() - inicio)
    return statistics.median(tiempos) * 1000


def prohibidas(envios, x):
    """Cuántos envíos propuestos descartaría reglas.py."""
    return sum(not es_posible(envio, fila) for envio, fila in zip(envios, x.to_dict("records")))


def main():
    datos, x, y = leer_datos()
    x_entreno, x_prueba, y_entreno, y_prueba = particion(x, y)
    pliegues = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)

    salida("Comparación de modelos · Proyecto 1 (Vivero)")
    salida(f"Python {platform.python_version()}, scikit-learn {sklearn.__version__}, {platform.platform()}")
    salida(f"Filas: {len(datos)} (entrenamiento {len(x_entreno)}, prueba {len(x_prueba)}; 80/20 estratificado, random_state=42)")
    salida("Validación cruzada: StratifiedKFold(5, shuffle=True, random_state=42) sobre las 9 000 filas")
    salida()
    salida("Distribución de clases:")
    for clase, total in y.value_counts().items():
        salida(f"  {clase:<10} {total:>5}  ({total / len(y):.1%})")
    salida(f"Etiquetas del dataset que reglas.py prohíbe: {prohibidas(y, x)} de {len(y)}")
    salida()

    resultados = {}
    for clave in ARCHIVOS:
        modelo = crear_modelo(clave)
        ms_entreno = mediana_ms(lambda: modelo.fit(x_entreno, y_entreno), REPETICIONES_ENTRENO)
        prediccion = modelo.predict(x_prueba)

        # Tiempo y tamaño se miden con el .joblib que sirve el backend.
        ruta = CARPETA_MODELOS / ARCHIVOS[clave]
        guardado = joblib.load(ruta)
        una_fila = x_prueba.iloc[[0]]
        guardado.predict_proba(una_fila)  # la primera llamada calienta cachés
        ms_prediccion = mediana_ms(lambda: guardado.predict_proba(una_fila), PREDICCIONES)

        cv = cross_validate(crear_modelo(clave), x, y, cv=pliegues, scoring={"accuracy": "accuracy", "f1_macro": "f1_macro", "termico": RECALL_TERMICO})
        resultados[clave] = {
            "exactitud": (prediccion == y_prueba).mean(),
            "f1_macro": f1_score(y_prueba, prediccion, average="macro"),
            "recall_termico": recall_score(y_prueba, prediccion, labels=["termico"], average=None)[0],
            "cv_exactitud": cv["test_accuracy"],
            "cv_f1": cv["test_f1_macro"],
            "cv_termico": cv["test_termico"],
            "ms_entreno": ms_entreno,
            "ms_prediccion": ms_prediccion,
            "mb": ruta.stat().st_size / 1e6,
            "prohibidas_total": prohibidas(guardado.predict(x), x),
            "prohibidas_prueba": prohibidas(prediccion, x_prueba),
            "igual_al_guardado": np.array_equal(guardado.predict_proba(x), modelo.predict_proba(x)),
        }

    salida("Conjunto de prueba (1 800 filas):")
    salida(f"  {'modelo':<8} {'exactitud':>9} {'F1 macro':>9} {'recall termico':>15}")
    for clave, r in resultados.items():
        salida(f"  {clave:<8} {r['exactitud']:>9.3f} {r['f1_macro']:>9.3f} {r['recall_termico']:>15.3f}")
    salida()

    salida("Validación cruzada de 5 pliegues (media ± desviación estándar):")
    salida(f"  {'modelo':<8} {'exactitud':>17} {'F1 macro':>17} {'recall termico':>17}")
    for clave, r in resultados.items():
        a, f, t = r["cv_exactitud"], r["cv_f1"], r["cv_termico"]
        salida(f"  {clave:<8} {a.mean():>9.3f} ± {a.std():.3f} {f.mean():>9.3f} ± {f.std():.3f} "
               f"{t.mean():>9.3f} ± {t.std():.3f}")
    for metrica, titulo in [("cv_exactitud", "Exactitud"), ("cv_termico", "Recall termico")]:
        salida(f"  {titulo} por pliegue:")
        for clave, r in resultados.items():
            salida(f"    {clave:<8} " + "  ".join(f"{v:.3f}" for v in r[metrica]))
        salida(f"  {titulo}: diferencia contra el árbol en los mismos pliegues (media ± desviación):")
        for clave in ["bosque", "red"]:
            diferencia = resultados[clave][metrica] - resultados["arbol"][metrica]
            mejores = int((diferencia > 0).sum())
            salida(f"    {clave:<8} {diferencia.mean():+.3f} ± {diferencia.std():.3f}  "
                   f"(mejor que el árbol en {mejores} de 5 pliegues)")
    salida("  (desviación estándar poblacional, numpy std con ddof=0)")
    salida()

    salida("Costo y reglas:")
    salida(f"  {'modelo':<8} {'entreno (ms)':>12} {'1 predicción (ms)':>18} {'.joblib (MB)':>13} "
           f"{'prohibidas 9000':>16} {'prohibidas prueba':>18}")
    for clave, r in resultados.items():
        salida(f"  {clave:<8} {r['ms_entreno']:>12.1f} {r['ms_prediccion']:>18.2f} {r['mb']:>13.2f} "
               f"{r['prohibidas_total']:>16} {r['prohibidas_prueba']:>18}")
    salida(f"  entreno: mediana de {REPETICIONES_ENTRENO} ajustes con 7 200 filas; "
           f"predicción: mediana de {PREDICCIONES} llamadas a predict_proba con una fila.")
    salida("  prohibidas: veces que el envío preferido por el modelo lo descartaría reglas.py "
           "(9000 = el .joblib sobre todo el dataset, incluido su entrenamiento).")
    salida("  Los tiempos dependen de la máquina y cambian entre ejecuciones; las demás cifras no.")
    salida()

    salida("¿El modelo recién entrenado es igual al .joblib del backend? "
           + ", ".join(f"{clave}: {'sí' if r['igual_al_guardado'] else 'NO'}" for clave, r in resultados.items()))
    salida()
    salida("Nota: el dataset es sintético y sus etiquetas salen de un etiquetador determinista con 5 % de ruido;")
    salida("una exactitud alta mide qué tan bien se aprende ese criterio, no la calidad en un vivero real.")

    ARCHIVO_RESULTADOS.write_text("\n".join(lineas) + "\n", encoding="utf-8")
    print(f"\nGuardado en {ARCHIVO_RESULTADOS}")


if __name__ == "__main__":
    main()
