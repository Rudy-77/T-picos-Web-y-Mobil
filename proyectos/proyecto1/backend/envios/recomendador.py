"""Patrón Adapter: convierte las probabilidades de scikit-learn en una Sugerencia.

Los tres modelos (árbol, bosque y red) son Pipelines de scikit-learn con
predict_proba, así que una sola clase los adapta a RecomendadorIA.
"""

from abc import ABC, abstractmethod
from dataclasses import asdict, dataclass, field
from functools import lru_cache
from pathlib import Path

import joblib
import pandas as pd

from .reglas import ENVIO_RESPALDO, ENVIOS, motivo_descarte

CARPETA_MODELOS = Path(__file__).resolve().parent / "modelo"

MODELO_PREDETERMINADO = "arbol"

# Registro de modelos; los .joblib se generan con ml/entrenar_modelo.py --modelo <clave>.
MODELOS = {
    "arbol": {
        "archivo": "modelo_vivero.joblib",
        "nombre": "Árbol de decisión",
        "descripcion": "Un solo árbol de reglas sí/no; el más fácil de explicar.",
        "etiqueta_motivo": "árbol de decisión",
    },
    "bosque": {
        "archivo": "modelo_bosque.joblib",
        "nombre": "Random Forest",
        "descripcion": "200 árboles que votan; más estable, pero más pesado.",
        "etiqueta_motivo": "random forest",
    },
    "red": {
        "archivo": "modelo_red.joblib",
        "nombre": "Red neuronal (MLP)",
        "descripcion": "Red de dos capas ocultas; aprende combinaciones de las entradas.",
        "etiqueta_motivo": "red neuronal (MLP)",
    },
}

# Deben coincidir con las columnas de ml/entrenar_modelo.py.
CAMPOS_NUMERICOS = [
    "distancia_km", "peso_kg", "altura_cm", "diametro_maceta_cm", "cantidad_plantas",
    "valor_declarado_mxn", "temperatura_destino_c", "dias_en_transito",
    "fragil", "raiz_desnuda",
]
CAMPOS_TEXTO = ["tipo_planta", "epoca", "prioridad", "zona_destino"]
CAMPOS = CAMPOS_NUMERICOS + CAMPOS_TEXTO


class ModeloNoDisponible(Exception):
    def __init__(self, clave):
        archivo = MODELOS[clave]["archivo"]
        super().__init__(f"el modelo {clave} no está disponible en el servidor (falta {archivo})")
        self.clave = clave

    def a_dict(self):
        return {"error": str(self), "modelo": self.clave}


@dataclass(frozen=True)
class Sugerencia:
    envio: str
    confianza: float
    preferido_por_modelo: str
    corregido_por_reglas: bool
    motivo: str
    ranking: list = field(default_factory=list)
    descartados: list = field(default_factory=list)
    sin_opcion_valida: bool = False
    modelo: str = MODELO_PREDETERMINADO
    modelo_nombre: str = ""

    def a_dict(self):
        return asdict(self)


class RecomendadorIA(ABC):
    @abstractmethod
    def sugerir(self, paquete: dict) -> Sugerencia:
        pass


class RecomendadorSklearn(RecomendadorIA):
    def __init__(self, clave=MODELO_PREDETERMINADO):
        ruta = CARPETA_MODELOS / MODELOS[clave]["archivo"]
        if not ruta.exists():
            raise ModeloNoDisponible(clave)
        self.clave = clave
        self.nombre = MODELOS[clave]["nombre"]
        self._etiqueta = MODELOS[clave]["etiqueta_motivo"]
        self._modelo = joblib.load(ruta)

    def sugerir(self, paquete):
        datos = pd.DataFrame([paquete], columns=CAMPOS)
        probabilidades = self._modelo.predict_proba(datos)[0]
        ordenado = sorted(zip(self._modelo.classes_, probabilidades), key=lambda par: -par[1])
        preferido = str(ordenado[0][0])

        # Se evalúan los cuatro envíos (no solo hasta hallar uno válido) para
        # poder mostrar en la app por qué se descartó cada uno.
        motivos = {envio: motivo_descarte(envio, paquete) for envio in ENVIOS}
        ranking = [
            {"envio": str(envio), "probabilidad": round(float(p), 3), "posible": motivos[envio] is None}
            for envio, p in ordenado
        ]
        descartados = [{"envio": e, "motivo": m} for e, m in motivos.items() if m is not None]
        modelo_usado = {"modelo": self.clave, "modelo_nombre": self.nombre}

        for opcion in ranking:
            if opcion["posible"]:
                envio = opcion["envio"]
                motivo = f"{self._etiqueta}, confianza {opcion['probabilidad']:.0%}"
                if envio != preferido:
                    motivo += f"; se descartó {preferido} porque {motivos[preferido]}"
                return Sugerencia(
                    envio=envio,
                    confianza=opcion["probabilidad"],
                    preferido_por_modelo=preferido,
                    corregido_por_reglas=envio != preferido,
                    motivo=motivo,
                    ranking=ranking,
                    descartados=descartados,
                    **modelo_usado,
                )

        # Ningún envío cumple las reglas: confianza 0 porque no es decisión del modelo.
        return Sugerencia(
            envio=ENVIO_RESPALDO,
            confianza=0.0,
            preferido_por_modelo=preferido,
            corregido_por_reglas=True,
            motivo=(f"ningún envío cumple las reglas; se usa {ENVIO_RESPALDO} como respaldo "
                    "y conviene revisar el pedido con el encargado del vivero"),
            ranking=ranking,
            descartados=descartados,
            sin_opcion_valida=True,
            **modelo_usado,
        )


def modelos_disponibles():
    return [
        {
            "id": clave,
            "nombre": info["nombre"],
            "descripcion": info["descripcion"],
            "listo": (CARPETA_MODELOS / info["archivo"]).exists(),
        }
        for clave, info in MODELOS.items()
    ]


# Cada .joblib se carga la primera vez que se pide y una sola vez por proceso.
# Si falta el archivo, la excepción no se guarda en caché: se reintenta en la siguiente petición.
@lru_cache(maxsize=len(MODELOS))
def _cargar(clave):
    return RecomendadorSklearn(clave)


def obtener_recomendador(clave=MODELO_PREDETERMINADO) -> RecomendadorIA:
    if clave not in MODELOS:
        raise ValueError(f"modelo desconocido: {clave}")
    return _cargar(clave)
