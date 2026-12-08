"""Pruebas de los tres modelos (árbol, bosque y red) y de cómo se eligen por la API."""

import io
import json
import random
import unittest
from pathlib import Path
from unittest import mock

from django.core.management import call_command
from django.test import TestCase

from envios import recomendador
from envios.models import Pedido
from envios.recomendador import MODELOS, RecomendadorIA, obtener_recomendador
from envios.reglas import ENVIOS, es_posible
from envios.servicios import OPCIONES

RUTA_CASO = Path(__file__).resolve().parents[3] / "ml" / "ejemplos" / "caso_correccion.json"
CASO = json.loads(RUTA_CASO.read_text(encoding="utf-8"))

PEDIDO_BASE = {
    "distancia_km": 25.0, "peso_kg": 2.0, "altura_cm": 40.0, "diametro_maceta_cm": 15.0,
    "cantidad_plantas": 2, "valor_declarado_mxn": 400.0, "temperatura_destino_c": 20.0,
    "dias_en_transito": 1, "fragil": 0, "raiz_desnuda": 0,
    "tipo_planta": "exterior", "epoca": "primavera", "prioridad": "normal", "zona_destino": "urbana",
}


def paquete_aleatorio(rng):
    return {
        "distancia_km": round(rng.uniform(0.5, 900), 1),
        "peso_kg": round(rng.uniform(0.1, 40), 2),
        "altura_cm": round(rng.uniform(5, 200), 1),
        "diametro_maceta_cm": round(rng.uniform(0, 40), 1),
        "cantidad_plantas": rng.randint(1, 30),
        "valor_declarado_mxn": round(rng.uniform(20, 3000), 2),
        "temperatura_destino_c": round(rng.uniform(-10, 45), 1),
        "dias_en_transito": rng.randint(1, 8),
        "fragil": rng.randint(0, 1),
        "raiz_desnuda": rng.randint(0, 1),
        **{campo: rng.choice(opciones) for campo, opciones in OPCIONES.items()},
    }


class PruebasTresModelos(unittest.TestCase):
    def test_cada_modelo_devuelve_una_sugerencia_valida(self):
        for clave, info in MODELOS.items():
            with self.subTest(modelo=clave):
                r = obtener_recomendador(clave)
                self.assertIsInstance(r, RecomendadorIA)
                s = r.sugerir(PEDIDO_BASE)
                self.assertIn(s.envio, ENVIOS)
                self.assertEqual(len(s.ranking), len(ENVIOS))
                self.assertAlmostEqual(sum(o["probabilidad"] for o in s.ranking), 1.0, places=2)
                self.assertTrue(0 <= s.confianza <= 1)
                self.assertEqual((s.modelo, s.modelo_nombre), (clave, info["nombre"]))
                self.assertTrue(s.motivo.startswith(info["etiqueta_motivo"]))

    def test_propiedad_el_envio_final_nunca_viola_las_reglas(self):
        rng = random.Random(22121268)
        paquetes = [paquete_aleatorio(rng) for _ in range(200)]
        for clave in MODELOS:
            r = obtener_recomendador(clave)
            for p in paquetes:
                s = r.sugerir(p)
                if s.sin_opcion_valida:
                    self.assertTrue(all(not es_posible(e, p) for e in ENVIOS), (clave, p))
                else:
                    self.assertTrue(es_posible(s.envio, p), (clave, p))

    def test_cada_modelo_se_carga_una_sola_vez(self):
        for clave in MODELOS:
            self.assertIs(obtener_recomendador(clave), obtener_recomendador(clave))
        self.assertIs(obtener_recomendador(), obtener_recomendador("arbol"))

    def test_el_motivo_del_arbol_no_cambio(self):
        s = obtener_recomendador().sugerir(CASO["entrada"])
        self.assertEqual(s.motivo, CASO["resultado_esperado"]["motivo"])

    def test_modelo_desconocido_en_la_fabrica(self):
        with self.assertRaises(ValueError):
            obtener_recomendador("svm")


class PruebasApiModelos(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("cargar_datos_prueba", stdout=io.StringIO())

    def post(self, url, datos):
        return self.client.post(url, data=json.dumps(datos), content_type="application/json")

    def test_lista_de_modelos(self):
        respuesta = self.client.get("/api/modelos/")
        self.assertEqual(respuesta.status_code, 200)
        datos = respuesta.json()
        self.assertEqual(datos["predeterminado"], "arbol")
        self.assertEqual([m["id"] for m in datos["modelos"]], ["arbol", "bosque", "red"])
        for m in datos["modelos"]:
            self.assertEqual(set(m), {"id", "nombre", "descripcion", "listo"})
            self.assertTrue(m["listo"], m["id"])
        self.assertEqual(self.client.post("/api/modelos/").status_code, 405)

    def test_sin_modelo_se_usa_el_arbol_y_la_respuesta_no_cambia(self):
        sin_modelo = self.post("/api/recomendar/", CASO["entrada"]).json()["resultado"]
        con_arbol = self.post("/api/recomendar/", {**CASO["entrada"], "modelo": "arbol"}).json()["resultado"]
        for llave, valor in CASO["resultado_esperado"].items():
            self.assertEqual(sin_modelo[llave], valor, llave)
        self.assertEqual(sin_modelo["modelo"], "arbol")
        self.assertEqual(sin_modelo, con_arbol)

    def test_recomendar_con_cada_modelo(self):
        for clave, info in MODELOS.items():
            with self.subTest(modelo=clave):
                respuesta = self.post("/api/recomendar/", {**PEDIDO_BASE, "modelo": clave})
                self.assertEqual(respuesta.status_code, 200)
                datos = respuesta.json()
                self.assertEqual(datos["resultado"]["modelo"], clave)
                self.assertEqual(datos["resultado"]["modelo_nombre"], info["nombre"])
                self.assertNotIn("modelo", datos["entradas"])

    def test_modelo_desconocido_responde_400_con_la_lista(self):
        for url in ["/api/recomendar/", "/api/pedidos/"]:
            respuesta = self.post(url, {**PEDIDO_BASE, "modelo": "svm"})
            self.assertEqual(respuesta.status_code, 400, url)
            datos = respuesta.json()
            self.assertEqual(datos["campos"], ["modelo"])
            self.assertEqual(datos["modelos"], ["arbol", "bosque", "red"])
        self.assertEqual(Pedido.objects.count(), 0)

    def test_archivo_faltante_da_error_claro_y_lo_demas_sigue(self):
        recomendador._cargar.cache_clear()
        self.addCleanup(recomendador._cargar.cache_clear)
        with mock.patch.dict(MODELOS["red"], {"archivo": "no_existe.joblib"}):
            respuesta = self.post("/api/recomendar/", {**PEDIDO_BASE, "modelo": "red"})
            self.assertEqual(respuesta.status_code, 503)
            self.assertEqual(respuesta.json()["modelo"], "red")
            self.assertIn("no_existe.joblib", respuesta.json()["error"])
            self.assertEqual(self.post("/api/pedidos/", {**PEDIDO_BASE, "modelo": "red"}).status_code, 503)
            self.assertEqual(Pedido.objects.count(), 0)

            listos = {m["id"]: m["listo"] for m in self.client.get("/api/modelos/").json()["modelos"]}
            self.assertEqual(listos, {"arbol": True, "bosque": True, "red": False})
            self.assertEqual(self.client.get("/api/productos/").status_code, 200)
            self.assertEqual(self.post("/api/recomendar/", PEDIDO_BASE).status_code, 200)
            self.assertEqual(self.post("/api/recomendar/", {**PEDIDO_BASE, "modelo": "bosque"}).status_code, 200)

    def test_el_pedido_guarda_y_devuelve_el_modelo(self):
        trampa = {**PEDIDO_BASE, "modelo": "bosque", "resultado": {"modelo": "red", "envio": "estandar"}}
        respuesta = self.post("/api/pedidos/", trampa)
        self.assertEqual(respuesta.status_code, 201)
        pedido = respuesta.json()
        self.assertEqual(pedido["resultado"]["modelo"], "bosque")
        self.assertEqual(pedido["resultado"]["modelo_nombre"], "Random Forest")
        self.assertNotIn("modelo", pedido["entradas"])
        self.assertEqual(Pedido.objects.get().resultado["modelo"], "bosque")

        consulta = self.client.get(f"/api/pedidos/{pedido['folio']}/").json()
        self.assertEqual(consulta["resultado"]["modelo"], "bosque")
        self.assertEqual(consulta["resultado"], pedido["resultado"])
