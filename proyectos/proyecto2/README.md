# Proyecto 2 · Vivero: recomendador de envío y asistente del comprador

Tópicos Selectos de Aplicaciones Web y Móviles, TECNM, 9.º semestre.
Paulo Cesar Perez Martinez, matrícula 22121268. Dominio: **vivero / plantas**.

> **Auditoría con IA local:** 2026-12-08, `qwen3.5:4b` y `gemma3:4b` (Ollama). Confirmados: clave de respaldo y `DEBUG` activo por defecto, y tráfico `http` permitido en Android. Informe en [`actividades/auditoria-ia`](../../actividades/auditoria-ia/22121268_perez.md).

El sistema recomienda **cómo enviar un pedido de plantas** y sugiere **cómo regarlas** antes y después del viaje:

| Envío | Para qué sirve |
|---|---|
| `estandar` | caja normal, sin cuidados especiales |
| `protegido` | caja reforzada con relleno, para plantas frágiles o altas |
| `humedad` | empaque que retiene humedad (raíz desnuda, helechos, tropicales) |
| `termico` | caja aislada con gel, para destinos muy fríos o muy calientes |

El **Proyecto 2** (esta carpeta) continúa el Proyecto 1 y agrega un **asistente** que entiende preguntas del comprador (ver la sección 5); el recomendador es el mismo del Proyecto 1, con sus tres modelos.

Un modelo de scikit-learn (`.joblib`) propone el envío y unas **reglas del negocio** lo corrigen si propone algo que el vivero no puede ofrecer. Desde la app se elige entre tres modelos: **árbol de decisión** (el predeterminado), **Random Forest** y **red neuronal (MLP)**. Las reglas corrigen igual a los tres. Todo corre en un monolito **Django + SQLite**; la app **Flutter** solo consume JSON.

Más documentación:
- [ENTREGA.md](ENTREGA.md): nota del enfoque del asistente, métricas, comparación de los tres modelos, pruebas reales del endpoint y capturas.
- [ANALISIS_PATRONES.md](ANALISIS_PATRONES.md): patrones de diseño en el backend y en la app.

## Estructura

```
proyecto2/
  requirements.txt          dependencias de Python (versiones del curso)
  ml/
    generar_dataset.py      dataset SINTÉTICO y reproducible (semilla 22121268)
    entrenar_modelo.py      entrena el árbol, el bosque o la red (--modelo) y guarda el .joblib en el backend
    comparar_modelos.py     compara los tres modelos y escribe resultados_comparacion.txt
    resultados_comparacion.txt  salida de la última comparación
    entrenar_asistente.py   entrena el clasificador de intenciones del asistente
    probar_asistente.py     prueba el modelo del asistente con frases nuevas
    probar_buscador.py      mide el umbral de la recuperación sobre el corpus
    probar_rag.py           prueba el asistente completo (clasificador + corpus)
    datos/rag_preguntas.csv preguntas con y sin respuesta para esas dos pruebas
    datos/asistente_intenciones.csv  1 155 frases (texto, intencion, nota)
    datos/asistente_prueba.csv       89 frases nuevas solo para medir
    datos/envios_vivero.csv 9 000 filas generadas
    ejemplos/caso_correccion.json  caso reproducible de corrección por reglas
  backend/                  proyecto Django (paquete vivero_api, app envios)
    manage.py, db.sqlite3
    vivero_api/             settings, urls (entrada de rutas), cors.py (CORS mínimo)
    envios/
      reglas.py             LIMITES y es_posible: lo que el modelo no puede saltarse
      tipos_envio.py        una estrategia por envío con planear() (empaque, costo, riego)
      recomendador.py       registro de los tres modelos (MODELOS) y adaptador a una Sugerencia
      servicios.py          valida, recomienda y registra pedidos (facade)
      repositorios.py       consultas y folio (VIV-AAAAMMDD-0001)
      models.py, views.py, urls.py, admin.py
      modelo/               modelo_vivero.joblib (árbol), modelo_bosque.joblib, modelo_red.joblib
      modelo/modelo_asistente.joblib  clasificador de intenciones
      asistente/            texto.py (folios), clasificador.py (Adapter), asistente.py (respuestas),
                            buscador.py (TF-IDF), documentos.py (cuándo usar el corpus), corpus/
      management/commands/cargar_datos_prueba.py
      tests/                pruebas de reglas, recomendador, los tres modelos, endpoints y asistente
  app_flutter/              app Flutter (paquete vivero_app)
```

## Requisitos

- Python 3.14 (probado con 3.14.8).
- Flutter 3.47 / Dart 3.13 y Google Chrome. La app se probó en Chrome (Flutter web).

## 1. Entorno de Python

Desde `proyectos/proyecto2/`:

```bash
python3 -m venv .venv
```

```bash
source .venv/bin/activate
```

```bash
pip install -r requirements.txt
```

En Windows, el segundo paso es `.venv\Scripts\activate`.

> El modelo se entrena y se sirve con **scikit-learn 1.9.1**. Si se cambia la versión, hay que regenerar el `.joblib` (paso 2).

## 2. Dataset y modelo (opcional: ya vienen en el repositorio)

El dataset es **sintético**: no existe uno público para esta decisión. `generar_dataset.py` crea pedidos coherentes (la temperatura depende de la época; los días en tránsito, de la distancia, la zona y la prioridad) y los etiqueta con un criterio agronómico que **no es idéntico a las reglas** y tiene ~5 % de ruido, para que el árbol no copie las reglas y estas puedan corregirlo.

```bash
python ml/generar_dataset.py
```

```bash
python ml/entrenar_modelo.py
```

El primero escribe `ml/datos/envios_vivero.csv` y el segundo imprime la exactitud, el reporte por clase y la matriz de confusión, y guarda `backend/envios/modelo/modelo_vivero.joblib`. Las rutas son relativas a cada script, así que se pueden ejecutar desde cualquier carpeta. Con la misma semilla se obtiene el mismo CSV y el mismo modelo.

`entrenar_modelo.py` entrena el árbol si no se indica otro modelo. Para los otros dos:

```bash
python ml/entrenar_modelo.py --modelo bosque
```

```bash
python ml/entrenar_modelo.py --modelo red
```

Los tres usan la misma partición 80/20 estratificada (`random_state=42`). La red escala las columnas numéricas con `StandardScaler`. El bosque se guarda comprimido (4.49 MB).

**Comparar los tres modelos** (tarda unos 12 s):

```bash
python ml/comparar_modelos.py
```

Imprime y guarda `ml/resultados_comparacion.txt`: exactitud, F1 macro, recall de `termico`, validación cruzada de 5 pliegues, tiempos, tamaño y cuántas veces cada modelo propone un envío que las reglas prohíben. Los tiempos cambian de una máquina a otra; las demás cifras no. La lectura de los resultados está en [ENTREGA.md](ENTREGA.md).

## 3. Backend Django

Desde `proyectos/proyecto2/backend/` (con el entorno activado):

```bash
python manage.py migrate
```

```bash
python manage.py cargar_datos_prueba
```

```bash
python manage.py runserver 127.0.0.1:8000
```

`db.sqlite3` ya viene con las tablas y los 20 productos de prueba; `cargar_datos_prueba` se puede ejecutar varias veces sin duplicar. Para empezar de cero, borra `db.sqlite3` y repite los dos primeros comandos.

Pruebas automáticas (106: las 40 del Proyecto 1, 48 del asistente, 17 del corpus y la recuperación y 1 de la lista de pedidos):

```bash
python manage.py test
```

Para probar sin tocar `db.sqlite3` (que está en el repositorio), el servidor puede usar una copia: `DJANGO_DB_PATH=/tmp/copia.sqlite3 python manage.py runserver 127.0.0.1:8000`.

### Endpoints

| Método y ruta | Qué hace |
|---|---|
| `GET /api/productos/?q=&categoria=` | listado del catálogo con búsqueda (`q`) y filtro por categoría |
| `GET /api/productos/<id>/` | detalle de un producto |
| `GET /api/modelos/` | modelos disponibles (`id`, `nombre`, `descripcion`, `listo`) y el predeterminado |
| `POST /api/recomendar/` | recibe las 14 características y un `modelo` opcional; devuelve la recomendación sin registrar nada |
| `POST /api/pedidos/` | recalcula en el servidor con el `modelo` elegido, registra el pedido y devuelve el folio (HTTP 201) |
| `GET /api/pedidos/` | lista los 50 pedidos más recientes en resumen (folio, fecha, producto, cantidad y envío) |
| `GET /api/pedidos/<folio>/` | consulta un pedido por folio |
| `POST /api/asistente/` | el asistente del comprador (sección 5) |

Cuerpo de `POST /api/recomendar/` (y de `/api/pedidos/`, que además acepta `producto_id` y `cantidad` opcionales):

```json
{
  "distancia_km": 320, "peso_kg": 8.5, "altura_cm": 150, "diametro_maceta_cm": 30,
  "cantidad_plantas": 1, "valor_declarado_mxn": 950, "temperatura_destino_c": 22,
  "dias_en_transito": 3, "fragil": 0, "raiz_desnuda": 0,
  "tipo_planta": "interior_tropical", "epoca": "primavera",
  "prioridad": "normal", "zona_destino": "periferia"
}
```

Valores aceptados: `tipo_planta` ∈ {suculenta, interior_tropical, exterior, frutal, hortaliza, helecho}; `epoca` ∈ {primavera, verano, otono, invierno}; `prioridad` ∈ {normal, express}; `zona_destino` ∈ {urbana, periferia, rural}. `fragil` y `raiz_desnuda` aceptan 0/1 o `true`/`false`. También se validan rangos razonables (por ejemplo, `peso_kg` entre 0.01 y 1 000, `distancia_km` entre 0.1 y 5 000, `dias_en_transito` entero de 1 a 30, temperatura de −30 a 55 °C; `diametro_maceta_cm` puede ser 0 si la planta va sin maceta). Si falta un campo o un valor no es válido, la respuesta es 400 con `error` y `campos`. Las rutas inexistentes (404) y los métodos no permitidos (405) también responden en JSON.

**Campo opcional `modelo`:** `arbol` (por defecto), `bosque` o `red`. Sin él se usa el árbol y todas las llaves de la respuesta son las de antes, más `modelo` y `modelo_nombre`. Con un valor desconocido la respuesta es 400 con la lista `modelos`. Si falta el `.joblib` del modelo elegido, la respuesta es 503 en JSON y el resto de la API sigue funcionando. El pedido guarda con qué modelo se calculó (dentro de `resultado`) y `GET /api/pedidos/<folio>/` lo devuelve. El servidor siempre recalcula: no usa ningún resultado que mande el cliente.

La respuesta trae `envio`, `confianza`, `preferido_por_modelo`, `corregido_por_reglas`, `sin_opcion_valida`, `motivo`, `ranking` (con `posible` por envío), `descartados` (con el motivo de cada regla), `plan` (`empaque`, `dias`, `costo_estimado_mxn`, `indicacion`, `riego_sugerido`), `modelo` y `modelo_nombre`.

Prueba rápida con `curl` (el caso de corrección):

```bash
curl -s -X POST http://127.0.0.1:8000/api/recomendar/ -H 'Content-Type: application/json' -d '{"distancia_km":320,"peso_kg":8.5,"altura_cm":150,"diametro_maceta_cm":30,"cantidad_plantas":1,"valor_declarado_mxn":950,"temperatura_destino_c":22,"dias_en_transito":3,"fragil":0,"raiz_desnuda":0,"tipo_planta":"interior_tropical","epoca":"primavera","prioridad":"normal","zona_destino":"periferia"}'
```

El mismo caso con el Random Forest, y la lista de modelos:

```bash
curl -s -X POST http://127.0.0.1:8000/api/recomendar/ -H 'Content-Type: application/json' -d '{"distancia_km":320,"peso_kg":8.5,"altura_cm":150,"diametro_maceta_cm":30,"cantidad_plantas":1,"valor_declarado_mxn":950,"temperatura_destino_c":22,"dias_en_transito":3,"fragil":0,"raiz_desnuda":0,"tipo_planta":"interior_tropical","epoca":"primavera","prioridad":"normal","zona_destino":"periferia","modelo":"bosque"}'
```

```bash
curl -s http://127.0.0.1:8000/api/modelos/
```

**CORS:** Flutter web corre en otro origen. `vivero_api/cors.py` agrega los encabezados CORS solo en `/api/` y solo para `http://localhost:*` y `http://127.0.0.1:*`. Para permitir otro origen, define `CORS_ORIGENES_EXTRA` (separados por comas) antes de arrancar el servidor.

**Stock:** registrar un pedido **no descuenta stock**; en este proyecto el pedido solo deja constancia de la operación y de la recomendación.

## 4. App Flutter

Desde `proyectos/proyecto2/app_flutter/`, con el backend corriendo:

```bash
flutter pub get
```

```bash
flutter run -d chrome
```

La URL base se configura sin tocar código, con `--dart-define` (por defecto `http://127.0.0.1:8000`):

```bash
flutter run -d chrome --dart-define=API_BASE_URL=http://127.0.0.1:8000
```

La app se probó en Chrome (Flutter web).

Análisis y pruebas de la app (26 pruebas de widget con `MockClient`: 15 del Proyecto 1, 9 del chat y 2 de la lista de pedidos):

```bash
flutter analyze
```

```bash
flutter test
```

Pantallas: catálogo con búsqueda y botones para filtrar por categoría (plantas, macetas, sustratos, fertilizantes) → detalle → formulario (precargado con los datos de la planta, con el selector de modelo) → recomendación (confianza, aviso de corrección, ranking, descartados y plan con riego) → confirmación con folio. Desde el catálogo también se abre la consulta por folio y un formulario vacío ("Nuevo envío").

**Elegir el modelo.** Al final del formulario de envío, la sección «Modelo de IA» muestra tres botones (Árbol, Bosque, Red) con el árbol preseleccionado; debajo aparecen el nombre completo y la descripción del modelo elegido.

- La lista viene de `GET /api/modelos/`.
- Un modelo cuyo archivo falta en el servidor aparece deshabilitado.
- Si la lista no se puede cargar, la app lo avisa y sigue con el árbol.

La recomendación, la confirmación y la consulta por folio muestran qué modelo se usó. La pantalla de folio lista además los pedidos registrados; al tocar uno se consulta.

## 5. Asistente del comprador

Un **clasificador de intenciones** que entrené yo (TF-IDF de palabras y de caracteres + regresión logística) lee lo que escribe el comprador y decide qué quiere. Con esa intención, el servidor consulta datos reales (pedido por folio, catálogo) o remite al recomendador. **El asistente no elige envíos**: el envío lo sigue decidiendo `POST /api/recomendar/` (el modelo elegido + reglas). Detalle del enfoque en [ENTREGA.md](ENTREGA.md) y de los patrones en [ANALISIS_PATRONES.md](ANALISIS_PATRONES.md).

| Intención | Qué hace el asistente |
|---|---|
| `saludo`, `despedida_gracias` | responde y explica qué puede hacer |
| `rastreo_folio` | busca el pedido (`servicios.buscar_pedido`) y devuelve un resumen; sin folio, lo pide |
| `explicar_recomendacion` | explica con el `resultado` guardado en el pedido (qué prefería el modelo, qué regla lo descartó); no recalcula |
| `buscar_producto` | consulta el catálogo (`ProductoRepositorio.listar`) por nombre o por categoría («¿qué plantas hay?»): lista los nombres y muestra hasta 5 tarjetas |
| `recomendar_envio` | no elige nada: remite al formulario / `POST /api/recomendar/` mediante `accion` |
| `info_envios` | describe los tipos de envío con `tipos_envio.py` y los límites de `reglas.py` |
| `no_se` | fuera de dominio, poco claro o confianza menor a **0.40**; antes de rendirse busca en el corpus |
| `consulta_documentos` | no la predice el modelo: es la etiqueta de una respuesta sacada del corpus |

### Respuestas desde documentos (recuperación)

El corpus está en `backend/envios/asistente/corpus/`: tipos de envío, cuidados y riego, fichas de plantas, cómo recibir el pedido y preguntas frecuentes (33 trozos, uno por sección `##`), más `empaque_interno.md`, que **no se indexa**. Cada documento declara `Audiencia` y `Actualizado`. Su contenido sale de `reglas.py`, `tipos_envio.py`, el catálogo y la app, y las pruebas comparan los límites, el riego y la fragilidad con el código.

`buscador.py` compara la pregunta con cada trozo con TF-IDF de grupos de 3 a 5 letras (scikit-learn, sin LLM). Si el parecido es menor a **0.28** dice que no tiene la información. El asistente no redacta: devuelve el texto del trozo.

Se consulta el corpus cuando el clasificador dice `no_se`, o cuando dice catálogo o envíos pero la pregunta habla de riego, luz o cuidados **y** nombra una planta o un tipo (`documentos.py`). Precio, existencias y folio siguen saliendo de la base. No hay política de daños: esas preguntas reciben un aviso fijo.

```bash
python ml/probar_buscador.py
```

```bash
python ml/probar_rag.py -v
```

### Entrenar el asistente (fuera de Django)

El dataset es `ml/datos/asistente_intenciones.csv` (1 155 frases, columnas `texto,intencion,nota`). Aparte hay `ml/datos/asistente_prueba.csv` con 89 frases nuevas que nunca se usan para entrenar. Desde `proyectos/proyecto2/`, con el entorno activado:

```bash
python ml/entrenar_asistente.py
```

Imprime la exactitud y el `classification_report` de la partición 75/25 (`stratify`, `random_state=42`), la tabla de umbrales (validación cruzada), la exactitud en las 89 frases nuevas y guarda `backend/envios/modelo/modelo_asistente.joblib`. El modelo final se reentrena con todas las frases del corpus. Para probar frases sueltas o las 89 frases nuevas:

```bash
python ml/probar_asistente.py "hola" "¿por qué me salió protegido?"
```

```bash
python ml/probar_asistente.py
```

> Igual que el modelo de envíos, el `.joblib` del asistente se entrena y se sirve con **scikit-learn 1.9.1**. Con otra versión hay que regenerarlo con el comando de arriba. El entrenamiento nunca corre dentro de una petición HTTP.

### Endpoint

`POST /api/asistente/` con `{"mensaje": "..."}` (también acepta `texto`). Máximo 500 caracteres; mensaje vacío o JSON inválido responde 400 con `error`. Opcional: `"contexto": {"ultimo_folio": "VIV-20261123-0001"}` para que «¿por qué me salió?» funcione sin repetir el folio (el servidor no guarda estado; la app manda el último folio).

Respuesta: `intencion`, `confianza`, `respuesta` y, según el caso, `folio`, `pedido` (resumen: folio, fecha, producto, envío, si hubo corrección y plan; no las entradas completas), `productos` o `accion` (`{"tipo": "abrir_formulario_envio", "endpoint": "/api/recomendar/"}`). Si la respuesta salió del corpus trae `fuentes`: `[{"documento", "seccion", "actualizado"}]`.

```bash
curl -s -X POST http://127.0.0.1:8000/api/asistente/ -H 'Content-Type: application/json' -d '{"mensaje":"hola, buenas tardes"}'
```

```bash
curl -s -X POST http://127.0.0.1:8000/api/asistente/ -H 'Content-Type: application/json' -d '{"mensaje":"¿tienen helechos?"}'
```

```bash
curl -s -X POST http://127.0.0.1:8000/api/asistente/ -H 'Content-Type: application/json' -d '{"mensaje":"¿por qué me salió ese envío?","contexto":{"ultimo_folio":"VIV-20261123-0001"}}'
```

Los folios se reconocen en varias formas (`VIV-20261123-0001`, `viv 20261123 0001`, `VIV202611230001`, `viv-20261123-1`) y se normalizan antes de consultar.

### Chat en la app

Ícono de burbuja en la barra del catálogo → `PantallaChat`: burbujas, indicador mientras responde, error de red con «Reintentar», tres sugerencias al inicio y otras según cada respuesta (el servidor las manda en `sugerencias`), las fuentes de lo que salió del corpus, tarjetas de producto que abren el detalle, resumen del pedido y botón que abre el formulario de envío. Al registrar un pedido, la app recuerda su folio y lo manda como contexto. Se usa la misma `API_BASE_URL`.

## GitHub Actions

[`.github/workflows/vivero.yml`](../../.github/workflows/vivero.yml) (en la raíz del repositorio) corre al subir a `main` o abrir un pull request con cambios de esta carpeta o del workflow, y a mano desde **Actions → Vivero → Run workflow**.

| Tarea | Qué hace |
|---|---|
| `backend` | Python 3.14 (con caché de pip), `pip install -r requirements.txt`, `makemigrations --check --dry-run`, `python manage.py test`; levanta el servidor con una base temporal y prueba con `curl` catálogo, recomendación, pedido con folio, consulta del folio y asistente |
| `app` | Java 17 y Flutter 3.47.9: `pub get`, `analyze`, `test`, `build web` y `build apk` |

La web y el apk se descargan de la ejecución, en **Artifacts** (`vivero-web` y `vivero-apk`). El apk apunta a `http://10.0.2.2:8000`, la computadora vista desde el emulador, y está firmado con la llave de depuración: sirve para probar, no para Play Store. No se ha probado instalado en un emulador o celular.

## Limitaciones conocidas

- La recuperación compara letras, no significado: con otras palabras puede decir que no tiene algo que sí está en el corpus. En 16 preguntas nuevas contestó bien 7 (ver ENTREGA.md).
- La lista de palabras que desvía al corpus es fija y se escribió viendo las primeras preguntas de prueba.
- El catálogo no indica la luz de 11 de las 14 plantas y el vivero no tiene política de daños escrita: son huecos que no se rellenaron.
- El dataset es sintético: el modelo aprende el criterio con el que se generó, no datos reales de un vivero.
- El árbol tiene hojas casi puras; cuando las reglas descartan la clase preferida, la alternativa suele tener confianza baja (1 a 3 %). Se muestra tal cual, sin maquillarla.
- El Random Forest pesa 4.49 MB y tarda unas 5 veces más por predicción que el árbol (3.5 ms contra 0.7 ms en el equipo donde se midió). Con estos tamaños sigue siendo poco.
- Los pedidos registrados antes del selector no guardaban el modelo, y la app los muestra como árbol porque era el único. La base entregada no tiene pedidos.
- La app no tiene usuarios: la pantalla de folio y `GET /api/pedidos/` muestran los pedidos de **todos** a cualquiera. Sirve para la demostración, no para producción.
- El folio se ordena como texto: funciona hasta 9 999 pedidos por día.
- Si se pierde la respuesta de un `POST /api/pedidos/` y el usuario pulsa "Reintentar", podría registrarse un pedido duplicado (no hay llave de idempotencia).
- Las fuentes (Bricolage Grotesque para títulos y Atkinson Hyperlegible para el texto, paquete `google_fonts` 8) se descargan de Google Fonts la primera vez que se abre la app; sin internet, la app usa la fuente del sistema y funciona igual. Las pruebas usan el tema con la fuente del sistema (`temaVivero(fuentesWeb: false)`) para no depender de la red.
- El asistente se entrenó con 1 155 frases; lo que no se parezca a ellas puede clasificarse mal o caer en `no_se`. Las 89 frases de prueba también las escribí yo, por lo que su exactitud es optimista.
- La búsqueda de productos ignora mayúsculas y acentos comparando en Python, porque SQLite no lo hace; sirve para un catálogo pequeño. No tolera faltas de ortografía.
- Las preguntas que caen en `no_se` se guardan en `backend/preguntas_sin_respuesta.csv` (fecha, texto y confianza) para ampliar el corpus. Ese archivo no se versiona porque contiene lo que escriba la gente; la ruta se cambia con `DJANGO_NO_SE_PATH`.
- El sistema guarda pedidos pero no tiene seguimiento de paquetería: «rastreo» devuelve lo registrado, no la ubicación de un paquete.
- Los folios son consecutivos (adivinables) y `GET /api/pedidos/<folio>/` devuelve el pedido completo, incluidas las entradas. El asistente muestra solo un resumen, pero eso no es control de acceso. Es una limitación heredada del Proyecto 1 que no se corrigió.
