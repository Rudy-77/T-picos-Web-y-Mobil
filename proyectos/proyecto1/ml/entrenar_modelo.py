"""Entrena uno de los tres modelos del vivero y lo guarda como .joblib.

Adaptado de dataset-medios/entrenar_arbol.py del curso.
Uso: python ml/entrenar_modelo.py [--modelo arbol|bosque|red]   (por defecto arbol)
  arbol  -> backend/envios/modelo/modelo_vivero.joblib
  bosque -> backend/envios/modelo/modelo_bosque.joblib
  red    -> backend/envios/modelo/modelo_red.joblib
"""

import argparse
from pathlib import Path

import joblib
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import classification_report, confusion_matrix
from sklearn.model_selection import train_test_split
from sklearn.neural_network import MLPClassifier
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.tree import DecisionTreeClassifier, export_text

CARPETA = Path(__file__).resolve().parent
ARCHIVO_DATOS = CARPETA / "datos" / "envios_vivero.csv"
CARPETA_MODELOS = CARPETA.parent / "backend" / "envios" / "modelo"
ARCHIVOS = {
    "arbol": "modelo_vivero.joblib",
    "bosque": "modelo_bosque.joblib",
    "red": "modelo_red.joblib",
}
COMPRESION = {"bosque": 3}

NUMERICAS = [
    "distancia_km", "peso_kg", "altura_cm", "diametro_maceta_cm", "cantidad_plantas",
    "valor_declarado_mxn", "temperatura_destino_c", "dias_en_transito",
    "fragil", "raiz_desnuda",
]
CATEGORICAS = ["tipo_planta", "epoca", "prioridad", "zona_destino"]
OBJETIVO = "envio_recomendado"


def crear_clasificador(clave):
    if clave == "arbol":
        # Profundidad limitada y hojas de al menos 5 casos para no memorizar el ruido.
        return DecisionTreeClassifier(max_depth=8, min_samples_leaf=5, random_state=42)
    if clave == "bosque":
        # Mismo mínimo de 5 casos por hoja que el árbol; sin n_jobs para no abrir hilos en cada predicción.
        return RandomForestClassifier(n_estimators=200, min_samples_leaf=5, random_state=42)
    # early_stopping valida con el 10 % del entrenamiento, sin mirar la prueba.
    return MLPClassifier(hidden_layer_sizes=(64, 32), early_stopping=True, max_iter=800, random_state=42)


def crear_modelo(clave):
    # La red neuronal necesita las numéricas en la misma escala; los árboles no.
    preparacion = ColumnTransformer([
        ("numericas", StandardScaler() if clave == "red" else "passthrough", NUMERICAS),
        ("categoricas", OneHotEncoder(handle_unknown="ignore"), CATEGORICAS),
    ])
    return Pipeline([
        ("preparacion", preparacion),
        (clave, crear_clasificador(clave)),
    ])


def leer_datos():
    datos = pd.read_csv(ARCHIVO_DATOS)
    return datos, datos[NUMERICAS + CATEGORICAS], datos[OBJETIVO]


def particion(x, y):
    # stratify conserva la proporción de clases (termico es la menos frecuente).
    return train_test_split(x, y, test_size=0.2, stratify=y, random_state=42)


def main():
    parser = argparse.ArgumentParser(description="Entrena un modelo del vivero.")
    parser.add_argument("--modelo", choices=list(ARCHIVOS), default="arbol")
    clave = parser.parse_args().modelo
    archivo_modelo = CARPETA_MODELOS / ARCHIVOS[clave]

    datos, x, y = leer_datos()
    x_entreno, x_prueba, y_entreno, y_prueba = particion(x, y)

    modelo = crear_modelo(clave)
    modelo.fit(x_entreno, y_entreno)

    prediccion = modelo.predict(x_prueba)
    print(f"Filas: {len(datos)} (entrenamiento {len(x_entreno)}, prueba {len(x_prueba)})")
    print(f"Exactitud: {(prediccion == y_prueba).mean():.1%}")
    print(classification_report(y_prueba, prediccion, digits=3))

    etiquetas = sorted(y.unique())
    print("Matriz de confusión (filas = etiqueta real, columnas = predicción):")
    print(pd.DataFrame(
        confusion_matrix(y_prueba, prediccion, labels=etiquetas),
        index=etiquetas, columns=etiquetas,
    ))

    if clave == "arbol":
        nombres = [n.split("__", 1)[1] for n in modelo.named_steps["preparacion"].get_feature_names_out()]
        print(export_text(modelo.named_steps["arbol"], feature_names=nombres, max_depth=3))
    elif clave == "red":
        print(f"Iteraciones del MLP: {modelo.named_steps['red'].n_iter_}")

    archivo_modelo.parent.mkdir(parents=True, exist_ok=True)
    # Comprimido, el bosque pasa de ~17 MB a ~4.5 MB; el árbol se guarda igual que antes.
    joblib.dump(modelo, archivo_modelo, compress=COMPRESION.get(clave, 0))
    print(f"Modelo guardado en {archivo_modelo}")
    print(f"Tamaño: {archivo_modelo.stat().st_size / 1e6:.2f} MB")


if __name__ == "__main__":
    main()
