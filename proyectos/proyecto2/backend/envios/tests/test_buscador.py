"""Pruebas del corpus y del buscador: audiencia, umbral y que los documentos coincidan con el código."""

import re
from unittest import TestCase

from envios import reglas
from envios.asistente.buscador import CARPETA_CORPUS, leer_corpus, leer_documento, obtener_buscador
from envios.management.commands.cargar_datos_prueba import CATALOGO
from envios.tipos_envio import riego_sugerido

INTERNO = "empaque_interno.md"


def secciones(documento):
    return dict(leer_documento(CARPETA_CORPUS / documento)[2])


class CorpusTests(TestCase):
    def test_cada_documento_tiene_audiencia_y_fecha(self):
        for ruta in CARPETA_CORPUS.glob("*.md"):
            encabezado = leer_documento(ruta)[0]
            self.assertIn(encabezado.get("audiencia"), ("comprador", "interno"), ruta.name)
            self.assertRegex(encabezado.get("actualizado", ""), r"^\d{4}-\d{2}-\d{2}$", ruta.name)

    def test_el_documento_interno_no_entra_al_indice(self):
        self.assertEqual(leer_documento(CARPETA_CORPUS / INTERNO)[0]["audiencia"], "interno")
        self.assertNotIn(INTERNO, {t.documento for t in leer_corpus()})

    def test_preguntar_por_lo_interno_no_devuelve_su_texto(self):
        for seccion, texto in secciones(INTERNO).items():
            for pregunta in (seccion, texto):
                for trozo in obtener_buscador().buscar(pregunta):
                    self.assertNotEqual(trozo.documento, INTERNO)
                    self.assertNotIn("respaldo", trozo.texto)
                    self.assertNotIn("encargado", trozo.texto)

    def test_los_limites_coinciden_con_las_reglas(self):
        titulos = {"estandar": "Envío estándar", "protegido": "Envío protegido",
                   "humedad": "Envío con humedad", "termico": "Envío térmico"}
        textos = secciones("tipos_de_envio.md")
        unidades = {"temperatura_min_c": r"\b{}\b[^.]*°C", "temperatura_max_c": r"\b{} °C",
                    "dias_max": r"hasta {} días", "altura_max_cm": r"{} cm", "valor_min_mxn": r"{} MXN"}
        for envio, limites in reglas.LIMITES.items():
            for llave, valor in limites.items():
                self.assertRegex(textos[titulos[envio]], unidades[llave].format(valor), f"{envio}: {llave}")
        self.assertIn(f"hasta {reglas.DIAS_MAX_RAIZ_DESNUDA_PROTEGIDO} días", textos["Envío protegido"])

    def test_los_consejos_de_riego_son_los_del_codigo(self):
        todo = " ".join(secciones("cuidados_riego.md").values())
        for tipo in ("suculenta", "helecho", "hortaliza", "exterior"):
            for raiz in (False, True):
                consejo = riego_sugerido({"tipo_planta": tipo, "raiz_desnuda": raiz, "temperatura_destino_c": 20})
                self.assertIn(consejo, todo)

    def test_hay_una_ficha_por_planta_del_catalogo_con_su_fragilidad(self):
        fichas = secciones("fichas_plantas.md")
        plantas = [fila for fila in CATALOGO if fila[1] == "planta"]
        self.assertEqual(len(fichas), len(plantas))
        for fila in plantas:
            nombre, fragil = fila[0].split(" (")[0], fila[9]
            ficha = fichas[nombre]
            self.assertEqual(re.search(r"No está marcad[ao] como frágil", ficha) is None, fragil, nombre)

    def test_el_corpus_no_lleva_precios_ni_existencias(self):
        for trozo in leer_corpus():
            self.assertNotRegex(trozo.texto, r"\$|en existencia|agotado|precio", trozo.seccion)


class BuscadorTests(TestCase):
    def secciones_para(self, pregunta):
        return [t.seccion for t in obtener_buscador().buscar(pregunta)]

    def test_las_preguntas_del_diseno_encuentran_su_trozo(self):
        casos = {
            "¿Cómo riego mi suculenta cuando llegue?": "Riego de suculentas",
            "¿Pueden mandar una planta a raíz desnuda en caja estándar?": "Envío estándar",
            "¿Qué hago al recibir un rosal sin maceta?": "Planta sin maceta o a raíz desnuda",
            "¿El helecho de Boston aguanta un lugar seco?": "Helecho de Boston",
        }
        for pregunta, esperada in casos.items():
            self.assertEqual(self.secciones_para(pregunta)[0], esperada, pregunta)

    def test_los_danos_son_un_hueco_y_no_se_contestan(self):
        for pregunta in ("Mi planta llegó rota, ¿me la cambian?", "quiero un reembolso", "¿tienen garantía?",
                         "se dañó la maceta en el envío", "mi helecho llegó seco, ¿lo reponen?"):
            self.assertEqual(self.secciones_para(pregunta), [], pregunta)

    def test_sin_parecido_suficiente_no_devuelve_nada(self):
        for pregunta in ("¿cuál es la capital de Francia?", "¿aceptan pago con tarjeta?", "", "???"):
            self.assertEqual(self.secciones_para(pregunta), [], pregunta)
