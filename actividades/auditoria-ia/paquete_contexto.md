# Contexto del proyecto (sin secretos)
Vivero: recomendador de envío de plantas. Monolito Django + SQLite; app Flutter que solo consume JSON.
Tres modelos .joblib en el servidor (árbol, bosque, red) y reglas de negocio que los corrigen.
Asistente: clasificador de intenciones que consulta catálogo y pedidos por folio (VIV-AAAAMMDD-0001).


## backend/vivero_api/settings.py
"""Configuración de Django. Los valores por defecto son solo para desarrollo."""

import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

SECRET_KEY = os.environ.get("DJANGO_SECRET_KEY", "solo-para-desarrollo-vivero")
DEBUG = os.environ.get("DJANGO_DEBUG", "1") == "1"
ALLOWED_HOSTS = os.environ.get("DJANGO_ALLOWED_HOSTS", "localhost,127.0.0.1,10.0.2.2").split(",")

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "envios",
]

MIDDLEWARE = [
    # Lo pongo primero para que también las respuestas de error lleven CORS.
    "vivero_api.cors.CorsSimpleMiddleware",
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

# Aquí agrego orígenes CORS extra separados por comas; localhost ya está permitido.
CORS_ORIGENES_EXTRA = [o for o in os.environ.get("CORS_ORIGENES_EXTRA", "").split(",") if o]

ROOT_URLCONF = "vivero_api.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]

WSGI_APPLICATION = "vivero_api.wsgi.application"

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        # DJANGO_DB_PATH permite probar con una copia sin tocar la base versionada.
        "NAME": os.environ.get("DJANGO_DB_PATH", BASE_DIR / "db.sqlite3"),
    }
}

# Preguntas que el asistente no supo contestar; no se versiona porque lleva lo que escribe la gente.
RUTA_SIN_RESPUESTA = os.environ.get("DJANGO_NO_SE_PATH", BASE_DIR / "preguntas_sin_respuesta.csv")

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

LANGUAGE_CODE = "es-mx"
# Uso la fecha local del vivero en los folios, no la de UTC.
TIME_ZONE = "America/Mexico_City"
USE_I18N = True
USE_TZ = True

STATIC_URL = "static/"

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"


## backend/vivero_api/cors.py
"""CORS mínimo para que Flutter web (otro origen) pueda llamar a /api/ sin dependencias nuevas."""

import re

from django.conf import settings
from django.http import HttpResponse

ORIGEN_LOCAL = re.compile(r"^https?://(localhost|127\.0\.0\.1)(:\d+)?$")
PREFIJO_API = "/api/"


def origen_permitido(origen):
    return bool(ORIGEN_LOCAL.match(origen)) or origen in settings.CORS_ORIGENES_EXTRA


class CorsSimpleMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        origen = request.headers.get("Origin", "")
        aplica = request.path.startswith(PREFIJO_API) and origen_permitido(origen)

        # El navegador manda un OPTIONS (preflight) antes de un POST con JSON; lo respondo aquí.
        if aplica and request.method == "OPTIONS":
            respuesta = HttpResponse(status=204)
        else:
            respuesta = self.get_response(request)

        if aplica:
            respuesta["Access-Control-Allow-Origin"] = origen
            respuesta["Access-Control-Allow-Methods"] = "GET, POST, OPTIONS"
            respuesta["Access-Control-Allow-Headers"] = "Content-Type"
            respuesta["Vary"] = "Origin"
        return respuesta


## backend/envios/urls.py
from django.urls import path, re_path

from . import views

urlpatterns = [
    path("productos/", views.productos, name="productos"),
    path("productos/<int:producto_id>/", views.producto_detalle, name="producto_detalle"),
    path("modelos/", views.modelos, name="modelos"),
    path("recomendar/", views.recomendar, name="recomendar"),
    path("pedidos/", views.pedidos, name="pedidos"),
    path("pedidos/<str:folio>/", views.pedido_por_folio, name="pedido_por_folio"),
    path("asistente/", views.asistente_chat, name="asistente"),
    # La dejo al final para que cualquier otra ruta de /api/ responda 404 en JSON.
    re_path(r"^(?P<ruta>.*)$", views.ruta_no_encontrada),
]


## backend/envios/views.py
"""Vistas de la API: solo traducen HTTP a diccionarios; la lógica está en servicios.py."""

import json
from functools import wraps

from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt

from . import servicios
from .asistente import asistente
from .models import CATEGORIAS
from .registro import registrar_sin_respuesta
from .repositorios import ProductoRepositorio


MAX_MENSAJE = 500


def responder(datos, status=200):
    return JsonResponse(datos, status=status, json_dumps_params={"ensure_ascii": False})


def solo_metodo(metodo):
    """Como require_GET/require_POST, pero el error 405 también sale en JSON."""
    def decorador(vista):
        @wraps(vista)
        def envoltura(request, *args, **kwargs):
            if request.method != metodo:
                respuesta = responder({"error": f"método no permitido; usa {metodo}"}, status=405)
                respuesta["Allow"] = metodo
                return respuesta
            return vista(request, *args, **kwargs)
        return envoltura
    return decorador


def leer_json(request):
    try:
        return json.loads(request.body)
    except (json.JSONDecodeError, UnicodeDecodeError):
        raise servicios.ErrorDeEntrada("el cuerpo debe ser JSON válido")


# Las vistas GET también van con csrf_exempt: no cambian nada y así un POST
# equivocado recibe el 405 en JSON de solo_metodo, no el 403 en HTML de CSRF.
@csrf_exempt
@solo_metodo("GET")
def productos(request):
    texto = request.GET.get("q", "").strip()
    categoria = request.GET.get("categoria", "").strip()
    if categoria and categoria not in dict(CATEGORIAS):
        return responder({"error": f"categoria debe ser una de: {', '.join(dict(CATEGORIAS))}"}, status=400)
    encontrados = [servicios.producto_a_dict(p) for p in ProductoRepositorio.listar(texto, categoria)]
    return responder({"total": len(encontrados), "productos": encontrados})


@csrf_exempt
@solo_metodo("GET")
def producto_detalle(request, producto_id):
    producto = ProductoRepositorio.obtener(producto_id)
    if producto is None:
        return responder({"error": "producto no encontrado"}, status=404)
    return responder(servicios.producto_a_dict(producto))


@csrf_exempt
@solo_metodo("GET")
def modelos(request):
    return responder(servicios.listar_modelos())


@csrf_exempt
@solo_metodo("POST")
def recomendar(request):
    try:
        entradas, resultado = servicios.recomendar(leer_json(request))
    except servicios.ErrorDeEntrada as error:
        return responder(error.a_dict(), status=400)
    except servicios.ModeloNoDisponible as error:
        return responder(error.a_dict(), status=503)
    return responder({"entradas": entradas, "resultado": resultado})


@csrf_exempt
@solo_metodo("POST")
def pedidos(request):
    try:
        pedido = servicios.registrar_pedido(leer_json(request))
    except servicios.ErrorDeEntrada as error:
        return responder(error.a_dict(), status=400)
    except servicios.ModeloNoDisponible as error:
        return responder(error.a_dict(), status=503)
    return responder(pedido, status=201)


@csrf_exempt
@solo_metodo("GET")
def pedido_por_folio(request, folio):
    pedido = servicios.buscar_pedido(folio.strip().upper())
    if pedido is None:
        return responder({"error": f"no existe un pedido con folio {folio}"}, status=404)
    return responder(pedido)


def leer_mensaje(datos):
    if not isinstance(datos, dict):
        raise servicios.ErrorDeEntrada("el cuerpo debe ser un objeto JSON")
    mensaje = datos.get("mensaje", datos.get("texto"))
    if not isinstance(mensaje, str) or not mensaje.strip():
        raise servicios.ErrorDeEntrada("falta el mensaje", ["mensaje"])
    if len(mensaje) > MAX_MENSAJE:
        raise servicios.ErrorDeEntrada(f"el mensaje no puede pasar de {MAX_MENSAJE} caracteres", ["mensaje"])
    contexto = datos.get("contexto")
    return mensaje.strip(), contexto if isinstance(contexto, dict) else {}


def listar_para_asistente(texto, categoria=""):
    return [servicios.producto_a_dict(p) for p in ProductoRepositorio.listar(texto, categoria)]


@csrf_exempt
@solo_metodo("POST")
def asistente_chat(request):
    try:
        mensaje, contexto = leer_mensaje(leer_json(request))
    except servicios.ErrorDeEntrada as error:
        return responder(error.a_dict(), status=400)
    datos = asistente.responder(
        mensaje, contexto,
        buscar_pedido=servicios.buscar_pedido,
        listar_productos=listar_para_asistente,
    )
    if datos["intencion"] == "no_se":
        registrar_sin_respuesta(mensaje, datos["confianza"])
    return responder(datos)


@csrf_exempt
def ruta_no_encontrada(request, ruta=""):
    return responder({"error": f"no existe la ruta {request.path}"}, status=404)


## backend/envios/repositorios.py
"""Patrón Repository: el único lugar que consulta y guarda en la base de datos."""

from django.db import IntegrityError, transaction
from django.utils import timezone

from .acentos import sin_acentos
from .models import Pedido, Producto

INTENTOS_FOLIO = 5


class ProductoRepositorio:
    @staticmethod
    def listar(texto="", categoria=""):
        productos = Producto.objects.all()
        if texto:
            # SQLite no ignora acentos, así que comparo en Python; el catálogo es pequeño.
            buscado = sin_acentos(texto)
            productos = productos.filter(pk__in=[
                p.pk for p in productos
                if any(buscado in sin_acentos(campo)
                       for campo in (p.nombre, p.descripcion, p.tipo_planta, p.categoria))
            ])
        if categoria:
            productos = productos.filter(categoria=categoria)
        return productos

    @staticmethod
    def obtener(producto_id):
        return Producto.objects.filter(pk=producto_id).first()


class PedidoRepositorio:
    @staticmethod
    def por_folio(folio):
        return Pedido.objects.select_related("producto").filter(folio=folio).first()

    @staticmethod
    def siguiente_folio(fecha=None):
        """Folio consecutivo del día: VIV-AAAAMMDD-0001, VIV-AAAAMMDD-0002, ..."""
        fecha = fecha or timezone.localdate()
        prefijo = f"VIV-{fecha:%Y%m%d}-"
        ultimo = (Pedido.objects.filter(folio__startswith=prefijo)
                  .order_by("-folio").values_list("folio", flat=True).first())
        numero = int(ultimo.rsplit("-", 1)[1]) + 1 if ultimo else 1
        return f"{prefijo}{numero:04d}"

    @classmethod
    def crear(cls, producto, cantidad, entradas, resultado):
        # Dos pedidos simultáneos pueden calcular el mismo folio; si choca, lo recalculo y reintento.
        for _ in range(INTENTOS_FOLIO):
            try:
                with transaction.atomic():
                    return Pedido.objects.create(
                        folio=cls.siguiente_folio(), producto=producto, cantidad=cantidad,
                        entradas=entradas, resultado=resultado, envio=resultado["envio"],
                    )
            except IntegrityError:
                continue
        raise RuntimeError("no se pudo asignar un folio único")


## app_flutter/lib/config.dart
// Cambio la URL base al correr con --dart-define=API_BASE_URL=http://<host>:8000
const apiBaseUrl = String.fromEnvironment('API_BASE_URL', defaultValue: 'http://127.0.0.1:8000');


## app_flutter/lib/servicios/api_vivero.dart
import 'dart:async';
import 'dart:convert';

import 'package:flutter/foundation.dart';
import 'package:http/http.dart' as http;

import '../config.dart';
import '../modelos/caracteristicas.dart';
import '../modelos/modelo_ia.dart';
import '../modelos/pedido.dart';
import '../modelos/producto.dart';
import '../modelos/recomendacion.dart';
import '../modelos/respuesta_asistente.dart';

class ErrorApi implements Exception {
  final String mensaje;

  const ErrorApi(this.mensaje);

  @override
  String toString() => mensaje;
}

// Este es el único lugar que habla HTTP; inyecto el http.Client para probar sin servidor.
class ApiVivero {
  final String baseUrl;
  final http.Client _cliente;

  // Guardo el folio del último pedido confirmado para mandarlo al chat como contexto.
  final ultimoFolio = ValueNotifier<String?>(null);

  // Quito la diagonal final: "http://host:8000/" daría rutas "//api/...".
  ApiVivero({String baseUrl = apiBaseUrl, http.Client? cliente})
    : baseUrl = baseUrl.replaceFirst(RegExp(r'/+$'), ''),
      _cliente = cliente ?? http.Client();

  static const _espera = Duration(seconds: 10);

  Future<List<Producto>> listarProductos({String busqueda = '', String? categoria}) async {
    final parametros = {
      if (busqueda.trim().isNotEmpty) 'q': busqueda.trim(),
      'categoria': ?categoria,
    };
    final url = Uri.parse('$baseUrl/api/productos/')
        .replace(queryParameters: parametros.isEmpty ? null : parametros);
    final datos = await _pedir(() => _cliente.get(url));
    return (datos['productos'] as List)
        .map((p) => Producto.fromJson(p as Map<String, dynamic>))
        .toList();
  }

  Future<Producto> obtenerProducto(int id) async {
    final datos = await _pedir(() => _cliente.get(Uri.parse('$baseUrl/api/productos/$id/')));
    return Producto.fromJson(datos);
  }

  Future<List<ModeloIA>> listarModelos() async {
    final datos = await _pedir(() => _cliente.get(Uri.parse('$baseUrl/api/modelos/')));
    return (datos['modelos'] as List)
        .map((m) => ModeloIA.fromJson(m as Map<String, dynamic>))
        .toList();
  }

  Future<Recomendacion> recomendar(
    Caracteristicas caracteristicas, {
    String modelo = modeloPredeterminado,
  }) async {
    final datos = await _enviar('/api/recomendar/', {
      ...caracteristicas.toJson(),
      'modelo': modelo,
    });
    return Recomendacion.fromJson(datos['resultado'] as Map<String, dynamic>);
  }

  // No mando el resultado: el servidor lo vuelve a calcular con el modelo elegido.
  Future<Pedido> registrarPedido(
    Caracteristicas caracteristicas, {
    int? productoId,
    String modelo = modeloPredeterminado,
  }) async {
    final cuerpo = {
      ...caracteristicas.toJson(),
      'modelo': modelo,
      'producto_id': ?productoId, // se omite si es null
    };
    final pedido = Pedido.fromJson(await _enviar('/api/pedidos/', cuerpo));
    ultimoFolio.value = pedido.folio;
    return pedido;
  }

  Future<Pedido> buscarPedido(String folio) async {
    final limpio = Uri.encodeComponent(folio.trim().toUpperCase());
    return Pedido.fromJson(
      await _pedir(() => _cliente.get(Uri.parse('$baseUrl/api/pedidos/$limpio/'))),
    );
  }

  Future<RespuestaAsistente> preguntar(String mensaje, {String? ultimoFolio}) async {
    final cuerpo = {
      'mensaje': mensaje,
      if (ultimoFolio != null) 'contexto': {'ultimo_folio': ultimoFolio},
    };
    return RespuestaAsistente.fromJson(await _enviar('/api/asistente/', cuerpo));
  }

  Future<Map<String, dynamic>> _enviar(String ruta, Map<String, dynamic> cuerpo) => _pedir(
    () => _cliente.post(
      Uri.parse('$baseUrl$ruta'),
      headers: {'Content-Type': 'application/json'},
      body: jsonEncode(cuerpo),
    ),
  );

  // Convierto cualquier falla (red, tiempo, HTTP 4xx/5xx, JSON inválido) en ErrorApi.
  Future<Map<String, dynamic>> _pedir(Future<http.Response> Function() peticion) async {
    final http.Response respuesta;
    try {
      respuesta = await peticion().timeout(_espera);
    } on TimeoutException {
      throw const ErrorApi('El servidor tardó demasiado en responder.');
    } catch (_) {
      throw ErrorApi('No se pudo conectar con $baseUrl. ¿Está corriendo el servidor Django?');
    }

    Map<String, dynamic> datos;
    try {
      datos = jsonDecode(utf8.decode(respuesta.bodyBytes)) as Map<String, dynamic>;
    } catch (_) {
      throw ErrorApi('El servidor respondió ${respuesta.statusCode} sin JSON.');
    }

    if (respuesta.statusCode >= 400) {
      final campos = (datos['campos'] as List?)?.join(', ');
      final mensaje = datos['error'] as String? ?? 'Error ${respuesta.statusCode}';
      throw ErrorApi(campos == null ? mensaje : '$mensaje: $campos');
    }
    return datos;
  }
}


## app_flutter/android/app/src/main/AndroidManifest.xml
<manifest xmlns:android="http://schemas.android.com/apk/res/android">
    <!-- La app consume la API de Django por red. -->
    <uses-permission android:name="android.permission.INTERNET"/>
    <!-- En desarrollo el servidor es http:// (10.0.2.2 en el emulador), sin TLS. -->
    <application
        android:label="Vivero"
        android:name="${applicationName}"
        android:icon="@mipmap/ic_launcher"
        android:usesCleartextTraffic="true">
        <activity
            android:name=".MainActivity"
            android:exported="true"
            android:launchMode="singleTop"
            android:taskAffinity=""
            android:theme="@style/LaunchTheme"
            android:configChanges="orientation|keyboardHidden|keyboard|screenSize|smallestScreenSize|locale|layoutDirection|fontScale|screenLayout|density|uiMode"
            android:hardwareAccelerated="true"
            android:windowSoftInputMode="adjustResize">
            <meta-data
              android:name="io.flutter.embedding.android.NormalTheme"
              android:resource="@style/NormalTheme"
              />
            <intent-filter>
                <action android:name="android.intent.action.MAIN"/>
                <category android:name="android.intent.category.LAUNCHER"/>
            </intent-filter>
        </activity>
        <meta-data
            android:name="flutterEmbedding"
            android:value="2" />
    </application>
    <queries>
        <intent>
            <action android:name="android.intent.action.PROCESS_TEXT"/>
            <data android:mimeType="text/plain"/>
        </intent>
    </queries>
</manifest>
