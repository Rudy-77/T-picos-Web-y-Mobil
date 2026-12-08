"""Recuperación sobre el corpus del vivero: un trozo por sección «##», comparado con TF-IDF.

No genera texto ni usa Django: solo devuelve los trozos que más se parecen a la pregunta.
El índice se arma en memoria con la primera pregunta; son pocos documentos y tarda milisegundos.
"""

import re
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from ..acentos import sin_acentos

CARPETA_CORPUS = Path(__file__).resolve().parent / "corpus"

# Parecido mínimo (0 a 1) para contestar. Lo elegí con las preguntas «ajuste» de
# ml/datos/rag_preguntas.csv: la que no tiene respuesta y más se parece llega a 0.27.
PARECIDO_MINIMO = 0.28
# Un segundo trozo solo se usa si se parece casi tanto como el primero.
CERCA_DEL_MEJOR = 0.85
MAX_TROZOS = 2

# Palabras que aparecen en casi cualquier pregunta y no dicen de qué trata.
PALABRAS_VACIAS = frozenset("""
    a al algo como con cual cuando cuanto de del el en es esta estan hay la las le les lo los me mi mis para por
    puedo pueden que se si su sus tu un una y o hago tengo tiene tienen son ser
""".split())

# El vivero no tiene política de daños escrita: estas preguntas nunca se contestan con el corpus,
# para que un trozo parecido no suene a promesa de cambio o reembolso.
PATRON_DANOS = re.compile(
    r"\b(rot[oa]s?\b|rompi|danad|danos?\b|maltratad|marchit|reembols|devol|devuel|garantia|repon|"
    r"me (la|lo) cambian|llego (seca|seco|muerta|muerto))"
)


@dataclass(frozen=True)
class Trozo:
    documento: str
    tema: str
    seccion: str
    texto: str
    actualizado: str
    parecido: float = 0.0


def leer_documento(ruta):
    """Devuelve (encabezado, tema, [(sección, texto)]) de un documento del corpus."""
    encabezado, tema, secciones = {}, "", []
    for linea in ruta.read_text(encoding="utf-8").splitlines():
        if linea.startswith("## "):
            secciones.append((linea[3:].strip(), []))
        elif secciones:
            secciones[-1][1].append(linea.strip())
        elif linea.startswith("# "):
            tema = linea[2:].strip()
        elif ":" in linea:
            clave, valor = linea.split(":", 1)
            encabezado[clave.strip().lower()] = valor.strip()
    return encabezado, tema, [(titulo, " ".join(filter(None, lineas))) for titulo, lineas in secciones]


def leer_corpus(carpeta=CARPETA_CORPUS):
    """Solo entran los documentos marcados para el comprador; sin marca, no entran."""
    trozos = []
    for ruta in sorted(Path(carpeta).glob("*.md")):
        encabezado, tema, secciones = leer_documento(ruta)
        if encabezado.get("audiencia") != "comprador":
            continue
        trozos += [Trozo(ruta.name, tema, seccion, texto, encabezado.get("actualizado", ""))
                   for seccion, texto in secciones]
    return trozos


def limpiar(texto):
    palabras = re.findall(r"[a-z0-9]+", sin_acentos(texto))
    return " ".join(p for p in palabras if p not in PALABRAS_VACIAS)


class Buscador:
    def __init__(self, trozos):
        self.trozos = trozos
        # Grupos de 3 a 5 letras: así «riego», «regar» y «riegan» se parecen sin lematizar.
        self._vectorizador = TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5), sublinear_tf=True)
        # Cada trozo lleva el nombre de su documento y de su sección para entenderse solo.
        self._matriz = self._vectorizador.fit_transform(
            limpiar(f"{t.tema} {t.seccion} {t.texto}") for t in trozos
        )

    def puntuar(self, pregunta):
        """Todos los trozos con su parecido, del mayor al menor."""
        vector = self._vectorizador.transform([limpiar(pregunta)])
        parecidos = cosine_similarity(vector, self._matriz)[0]
        orden = parecidos.argsort()[::-1]
        return [(self.trozos[i], float(parecidos[i])) for i in orden]

    def buscar(self, pregunta, minimo=PARECIDO_MINIMO):
        """Hasta MAX_TROZOS trozos suficientemente parecidos; lista vacía si no sé."""
        if PATRON_DANOS.search(sin_acentos(pregunta)):
            return []
        puntuados = self.puntuar(pregunta)[:MAX_TROZOS]
        if not puntuados:
            return []
        corte = max(minimo, puntuados[0][1] * CERCA_DEL_MEJOR)
        return [Trozo(**{**t.__dict__, "parecido": round(p, 3)}) for t, p in puntuados if p >= corte]


@lru_cache(maxsize=1)
def obtener_buscador():
    return Buscador(leer_corpus())
