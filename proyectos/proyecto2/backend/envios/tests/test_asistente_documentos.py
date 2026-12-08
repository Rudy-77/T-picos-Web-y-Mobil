"""El asistente completo con el corpus: cuándo lo usa, qué fuentes manda y qué no debe tocar."""

import json
import tempfile
from pathlib import Path

from django.core.management import call_command
from django.test import TestCase, override_settings

from envios.asistente.documentos import SIN_POLITICA_DE_DANOS


@override_settings(RUTA_SIN_RESPUESTA=Path(tempfile.gettempdir()) / "vivero_pruebas_no_se.csv")
class AsistenteConCorpusTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("cargar_datos_prueba", verbosity=0, stdout=open(Path(tempfile.gettempdir()) / "carga.txt", "w"))

    def preguntar(self, mensaje):
        respuesta = self.client.post("/api/asistente/", json.dumps({"mensaje": mensaje}),
                                     content_type="application/json")
        self.assertEqual(respuesta.status_code, 200)
        return respuesta.json()

    def test_una_pregunta_de_cuidados_trae_su_fuente(self):
        datos = self.preguntar("¿Cómo riego mi suculenta cuando llegue?")
        self.assertEqual(datos["intencion"], "consulta_documentos")
        self.assertEqual(datos["fuentes"][0], {"documento": "cuidados_riego.md", "seccion": "Riego de suculentas",
                                               "actualizado": "2026-12-08"})
        self.assertIn("regar ligero", datos["respuesta"])

    def test_el_nombre_o_el_tipo_de_planta_desvian_del_catalogo_al_corpus(self):
        for mensaje in ("¿El helecho de Boston aguanta un lugar seco?", "¿la haworthia necesita mucha luz?"):
            self.assertEqual(self.preguntar(mensaje)["intencion"], "consulta_documentos", mensaje)

    def test_las_busquedas_de_catalogo_no_cambian(self):
        for mensaje in ("¿qué planta aguanta el sol?", "¿tienen helechos?", "¿cuánto cuesta el helecho?"):
            datos = self.preguntar(mensaje)
            self.assertEqual(datos["intencion"], "buscar_producto", mensaje)
            self.assertNotIn("fuentes", datos)
        # Precio y existencias salen de la base, no del corpus.
        self.assertIn("$230.00 MXN, 18 en existencia", self.preguntar("¿tienen helechos?")["respuesta"])

    def test_raiz_desnuda_en_caja_estandar_contesta_la_regla(self):
        datos = self.preguntar("¿Pueden mandar una planta a raíz desnuda en caja estándar?")
        self.assertIn("no puede viajar en caja estándar", datos["respuesta"])
        self.assertNotIn("envio", datos)

    def test_los_danos_no_prometen_nada_aunque_el_clasificador_diga_otra_cosa(self):
        for mensaje in ("Mi planta llegó rota, ¿me la cambian?", "quiero un reembolso de mi pedido",
                        "¿tienen garantía las macetas?"):
            datos = self.preguntar(mensaje)
            self.assertEqual(datos["respuesta"], SIN_POLITICA_DE_DANOS, mensaje)
            self.assertNotIn("fuentes", datos)
            self.assertNotIn("productos", datos)

    def test_sin_trozo_suficiente_dice_que_no_tiene_la_informacion(self):
        for mensaje in ("¿cuál es la capital de Francia?", "cuándo le echo agua a mi aloe después de que llegue"):
            datos = self.preguntar(mensaje)
            self.assertEqual(datos["intencion"], "no_se", mensaje)
            self.assertIn("no tengo esa información", datos["respuesta"])
            self.assertNotIn("fuentes", datos)

    def test_el_documento_interno_no_aparece_en_las_respuestas(self):
        for mensaje in ("pedidos sin ningún envío válido", "indicaciones de armado del empaque interno",
                        "¿qué hace el encargado si las reglas descartan los cuatro envíos?"):
            datos = self.preguntar(mensaje)
            self.assertNotIn("respaldo", datos["respuesta"])
            self.assertNotIn("empaque_interno.md", [f["documento"] for f in datos.get("fuentes", [])])
