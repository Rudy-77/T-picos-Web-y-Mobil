"""Arma el paquete de contexto del Proyecto 2 y lo pregunta a modelos locales de Ollama.

Uso (desde la raíz del repo):
  python3 actividades/auditoria-ia/auditar_con_ollama.py MODELO_A MODELO_B
Sin modelos solo genera el paquete de contexto.
"""
import json
import sys
import urllib.request
from pathlib import Path

AQUI = Path(__file__).resolve().parent
PROYECTO = AQUI.parents[1] / "proyectos" / "proyecto2"

ARCHIVOS = [
    "backend/vivero_api/settings.py",
    "backend/vivero_api/cors.py",
    "backend/envios/urls.py",
    "backend/envios/views.py",
    "backend/envios/repositorios.py",
    "app_flutter/lib/config.dart",
    "app_flutter/lib/servicios/api_vivero.dart",
    "app_flutter/android/app/src/main/AndroidManifest.xml",
]

CONTEXTO = """# Contexto del proyecto (sin secretos)
Vivero: recomendador de envío de plantas. Monolito Django + SQLite; app Flutter que solo consume JSON.
Tres modelos .joblib en el servidor (árbol, bosque, red) y reglas de negocio que los corrigen.
Asistente: clasificador de intenciones que consulta catálogo y pedidos por folio (VIV-AAAAMMDD-0001).
"""

PROMPT = """Actúa como revisor de un proyecto universitario (Django + Flutter, un recomendador con modelos .joblib y un asistente).
Abajo viene el contexto y archivos del código. Solo puedes usar lo que está en este texto.
Tareas:
1) Da hallazgos numerados. Cada uno con: severidad (alta/media/baja), archivo, evidencia tomada del texto, riesgo si fuera cierto y cómo verificarlo un humano en 5 minutos.
2) Separa "hecho con evidencia" de "hipótesis sin evidencia".
3) Señala contradicciones con los requisitos: el modelo vive en el servidor, el mismo front para web y móvil, sin secretos en el repo.
4) No reescribas el proyecto. No inventes archivos, rutas ni servicios.
5) Termina con las 5 comprobaciones manuales más útiles antes de la demo.
Responde en español y de forma breve.
"""


def armar_paquete():
    partes = [CONTEXTO]
    for ruta in ARCHIVOS:
        partes.append(f"## {ruta}\n{(PROYECTO / ruta).read_text(encoding='utf-8')}")
    return "\n\n".join(partes)


def preguntar(modelo, texto):
    # num_ctx amplio: con el valor por defecto Ollama recorta el paquete sin avisar.
    cuerpo = {"model": modelo, "prompt": texto, "stream": False, "options": {"num_ctx": 32768}}
    peticion = urllib.request.Request(
        "http://127.0.0.1:11434/api/generate",
        data=json.dumps(cuerpo).encode(),
        headers={"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(peticion, timeout=1800) as respuesta:
        return json.load(respuesta)


def main():
    paquete = armar_paquete()
    (AQUI / "paquete_contexto.md").write_text(paquete, encoding="utf-8")
    print(f"paquete_contexto.md: {len(paquete)} caracteres")
    for modelo in sys.argv[1:]:
        print(f"Preguntando a {modelo} (puede tardar)...")
        datos = preguntar(modelo, f"{PROMPT}\n\n{paquete}")
        nombre = f"respuesta_{modelo.replace(':', '_').replace('/', '_')}.md"
        encabezado = f"# {modelo}\n\nTokens de entrada: {datos.get('prompt_eval_count')}\n\n"
        (AQUI / nombre).write_text(encabezado + datos["response"], encoding="utf-8")
        print(f"Guardado {nombre}")


if __name__ == "__main__":
    main()
