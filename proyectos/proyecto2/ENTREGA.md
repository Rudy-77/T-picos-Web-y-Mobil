# Entrega · Proyecto 2 (Vivero: asistente del comprador)

Paulo Cesar Perez Martinez, 22121268. Continúa el [Proyecto 1](../proyecto1/ENTREGA.md) (mismo tema, vivero de plantas). Instalación y ejecución en [README.md](README.md); patrones en [ANALISIS_PATRONES.md](ANALISIS_PATRONES.md).

## 1. Nota: enfoque del asistente y por qué no inventa la decisión del recomendador

El asistente es un **clasificador de intenciones** que entrené yo: lee el texto del comprador y devuelve una de 8 intenciones. No genera texto libre. La respuesta sale de plantillas fijas que se rellenan con **datos reales del sistema**: el pedido por folio, el catálogo, la descripción y los límites de cada tipo de envío. El flujo es **pregunta → modelo del asistente → datos del sistema**.

**Por qué no inventa el envío.** Elegir un envío necesita las 14 características de la planta y del destino; un mensaje de texto no las trae, y quien decide es el recomendador del Proyecto 1 (el modelo elegido, árbol por defecto, + reglas del negocio: `envios/recomendador.py`, `envios/reglas.py`). Por eso:
- Con la intención `recomendar_envio`, el asistente **no nombra ningún envío**: explica que lo decide el recomendador y devuelve una `accion` que abre el formulario del Proyecto 1 (`POST /api/recomendar/`). La prueba `test_recomendar_envio_no_elige_un_envio` (`backend/envios/tests/test_asistente.py`) comprueba que la respuesta no trae `envio` ni nombra ninguno de los cuatro.
- Con `explicar_recomendacion`, el asistente **no recalcula**: lee el `resultado` que el Proyecto 1 ya guardó en el pedido (con qué modelo se calculó, qué prefería, qué regla lo descartó, el plan). El código del asistente no importa `recomendador.py` ni `servicios.recomendar`.
- Si la confianza del clasificador es menor a **0.40**, responde `no_se` y ofrece lo que sí puede hacer, en lugar de adivinar.

## 2. Dataset y métricas reales

- `ml/datos/asistente_intenciones.csv`: **1 155 frases** (1 016 escritas a mano en la primera entrega y 139 añadidas al probar la app; ninguna generada por plantillas), con variedad: formales e informales, con y sin acentos, con faltas, con y sin folio (89 llevan un folio que el servidor reconoce, en distintos formatos) y con frases cortas de una palabra. Los folios se cambian por un token antes de vectorizar (`envios/asistente/texto.py`, misma función en entrenamiento y servidor).
- Clases: buscar_producto 271, no_se 190 (16 %), info_envios 146, rastreo_folio 132, explicar_recomendacion 127, recomendar_envio 123, saludo 87, despedida_gracias 79.
- **Cómo creció el corpus.** La primera versión tenía 500 frases. Al probar la app, «¿qué plantas hay en el vivero?» no se contestaba bien, por dos causas: el clasificador la reconocía con poca confianza (0.49) y «¿qué hay en el vivero?» caía en otra intención (0.35), y además la búsqueda trataba «vivero» como si fuera un producto. Amplié el corpus a 1 016 frases (más preguntas generales de catálogo, por categoría, por precio y existencia; más rastreo y explicación con distintos folios; y mucho más `no_se`: temas ajenos, cosas del vivero que el sistema no tiene como pagos, horarios o cancelaciones, preguntas de cuidado de plantas, intentos de abuso y ruido) y arreglé la búsqueda del asistente (ver `buscar_productos` en `envios/asistente/asistente.py`).
- **Segunda ampliación: preguntas normales del negocio.** «¿qué productos ofreces?» se clasificaba bien, pero la búsqueda trataba «ofreces» como nombre de producto y no encontraba nada; «¿qué tipos de plantas tienen?» solo listaba nombres, y las preguntas de precio no decían el precio. Corregí las respuestas (`responder_catalogo` en `envios/asistente/asistente.py`: tipos de plantas, precio y existencias, lo más barato o caro, «menos de N pesos», cómo hacer un pedido y costo o tiempo de envío) y añadí 139 frases: oferta general, tipos, precio, existencias, presupuesto, entregas, cómo pedir y preguntas sin datos en el sistema (horarios, pagos, cuidados), que van a `no_se`. En 24 preguntas de negocio apartadas antes de ampliar, el clasificador pasó de 9 a 23 aciertos; como se escribieron junto con el corpus nuevo, esa cifra es optimista.
- Modelo (`ml/entrenar_asistente.py`): `FeatureUnion` de `TfidfVectorizer` de palabras (1-2 gramas) y de caracteres (2-4) + `LogisticRegression(C=10)`. No cambié el modelo ni sus parámetros en esta ampliación; `C=10` y los n-gramas de caracteres se habían elegido antes con validación cruzada (con el corpus de 500 frases).
- **Partición 75/25** (`stratify`, `random_state=42`; 866 de entrenamiento, 289 de prueba): **exactitud 0.886** (con 1 016 frases era 0.906 y con 500, 0.848; cada partición es distinta, así que no son comparables una a una).

| Intención | Precisión | Recall | F1 | Soporte |
|---|---|---|---|---|
| buscar_producto | 0.84 | 0.99 | 0.91 | 68 |
| despedida_gracias | 0.94 | 0.85 | 0.89 | 20 |
| explicar_recomendacion | 1.00 | 0.94 | 0.97 | 32 |
| info_envios | 0.86 | 0.89 | 0.88 | 36 |
| no_se | 0.83 | 0.74 | 0.79 | 47 |
| rastreo_folio | 0.94 | 0.94 | 0.94 | 33 |
| recomendar_envio | 0.90 | 0.87 | 0.89 | 31 |
| saludo | 0.89 | 0.77 | 0.83 | 22 |

- **89 frases nuevas** (`ml/datos/asistente_prueba.csv`, ninguna repetida en el dataset; antes eran 42): exactitud **0.966** con el modelo final (0.944 con el modelo entrenado solo con el 75 %). Errores del modelo final: «¿qué planta me sirve para un lugar sin sol?» → recomendar_envio (0.46); «¿qué servicios me ofreces?» → buscar_producto (0.68); «quiero cambiar mi pedido de fecha» → rastreo_folio (0.70).
- **Lectura honesta.** Las 89 frases las escribí yo, así que pueden compartir mi estilo con el dataset, y son pocas (un acierto mueve 1.1 puntos); la cifra más prudente es la de la partición, cerca de 0.89. Lo más débil es `no_se` (recall 0.74) y `saludo` (recall 0.77): al haber muchas más preguntas de catálogo y de envíos, parte de lo ajeno cae ahora en esas intenciones.
- **Generalización de la pregunta que falló.** «¿qué plantas hay en el vivero?» ya está en el entrenamiento, así que no prueba nada por sí sola. Con redacciones que no están en el corpus («¿qué clase de plantas venden en el vivero?», «¿hay muchas plantas en el vivero?», «¿qué plantitas manejan?», «¿me dices qué plantas tienes?», «¿con qué productos cuenta el vivero?», «¿qué hay para comprar?», «¿venden cosas para jardín?») el clasificador dio `buscar_producto` en las siete, con confianza de 0.94 a 0.99.

## 3. Umbral de confianza: 0.40

Bajo el umbral, la pregunta se contesta como `no_se`. Medido con validación cruzada sobre el entrenamiento y sobre las 89 frases nuevas:

| Umbral | Responde (validación cruzada) | Acierto de lo que responde | Responde (89 frases) | Acierto de lo que responde | Exactitud final (89 frases) |
|---|---|---|---|---|---|
| 0.30 | 98.8 % | 86.4 % | 100 % | 96.6 % | 96.6 % |
| **0.40** | 93.4 % | 89.2 % | 97.8 % | 96.6 % | 96.6 % |
| 0.50 | 85.0 % | 91.7 % | 93.3 % | 97.6 % | 94.4 % |
| 0.60 | 76.3 % | 93.9 % | 85.4 % | 97.4 % | 88.8 % |

Mantuve **0.40**: con el corpus nuevo sigue siendo un punto medio razonable (responde 93 % de las preguntas con 89 % de acierto en validación cruzada) y desde 0.50 la exactitud final ya baja porque se rechazan preguntas válidas. Está en `UMBRAL_CONFIANZA` de `backend/envios/asistente/asistente.py`.

## 4. Pruebas reales del endpoint

Resultados reales de `curl` con el servidor corriendo (`python manage.py runserver`); el pedido se registró antes con el caso de corrección del Proyecto 1 (`ml/ejemplos/caso_correccion.json`, folio `VIV-20261123-0001`). Se muestra `intencion`, `confianza` y `respuesta`.

| Mensaje | Intención (confianza) | Respuesta |
|---|---|---|
| hola, buenas tardes | saludo (0.998) | ¡Hola! Soy el asistente del vivero. Puedo rastrear tu pedido con su folio, explicarte por qué te salió un envío, buscar productos del catálogo y contarte cómo son los tipos de envío. |
| ¿cómo va mi pedido viv-20261123-0001? | rastreo_folio (0.999) | Encontré el pedido VIV-20261123-0001, registrado el 2026-11-23. Va en envío térmico: caja de unicel con gel térmico, 3 día(s) estimados, costo estimado 442.00 MXN. El sistema guarda el pedido, pero no tiene seguimiento de paquetería. |
| ¿por qué me salió ese envío en el pedido VIV-20261123-0001? | explicar_recomendacion (0.995) | Tu pedido VIV-20261123-0001 salió en envío térmico. El modelo prefería humedad, pero las reglas del vivero lo descartaron porque la planta mide 150.0 cm y el empaque admite hasta 120 cm. Por eso se pasó al siguiente envío posible; el modelo le daba una confianza de 1%. Lo calculó el modelo Árbol de decisión. Riego: Regar 24 h antes de empacar; al llegar, rociar las hojas y regar si el sustrato está seco. |
| ¿tienen helechos? | buscar_producto (0.952) | Encontré 1 producto(s) del catálogo. Helecho de Boston: $230.00 MXN, 18 en existencia. (`productos`: Helecho de Boston) |
| ¿que plantas hay en el vivero? | buscar_producto (0.993) | Tenemos 14 plantas en el catálogo: Aguacate Hass injertado, Aloe vera, Calathea orbifolia, Charola de lechuga romana, Charola de plántulas de jitomate, Echeveria elegans, Ficus lyrata (1.5 m), Haworthia cebra, Helecho de Boston, Lavanda, Limonero enano, Monstera deliciosa, Pothos dorado, Rosal miniatura a raíz desnuda. Te muestro 5 aquí; el resto está en el catálogo. |
| ¿qué hay en el vivero? | buscar_producto (0.939) | Tenemos 20 productos en el catálogo: 14 plantas, 2 macetas, 2 sustratos, 2 fertilizantes. Pregúntame por una categoría o por un nombre. Te muestro 5 aquí; el resto está en el catálogo. |
| ¿qué envío me recomiendas para mandar un cactus? | recomendar_envio (0.995) | El tipo de envío lo decide el recomendador del vivero con los datos de tu planta y del destino; yo no lo elijo. Abre el formulario de nuevo envío para calcularlo. (`accion`: abrir_formulario_envio) |
| ¿qué diferencia hay entre protegido y humedad? | info_envios (0.959) | Protegido: caja reforzada con relleno y tutor para el tallo, para plantas frágiles o altas. Límites: temperatura mínima de destino: 0 °C; temperatura máxima de destino: 38 °C. Humedad: bolsa con sustrato húmedo o musgo dentro de caja ventilada, para raíz desnuda, helechos y tropicales. Límites: temperatura mínima de destino: 3 °C; plantas de hasta 120 cm. |
| ¿cuál es la capital de Francia? | no_se (0.948) | No estoy seguro de haberte entendido o no tengo esa información. Puedo rastrear tu pedido con su folio, explicarte por qué te salió un envío, buscar productos del catálogo y contarte cómo son los tipos de envío. |
| estado del pedido VIV-20200101-0001 | rastreo_folio (0.992) | No encontré un pedido con el folio VIV-20200101-0001. Revisa que esté completo. |

Errores: mensaje vacío → 400 `{"error": "falta el mensaje", "campos": ["mensaje"]}`; `GET /api/asistente/` → 405 `{"error": "método no permitido; usa POST"}`.

Pruebas automáticas: `python manage.py test` → 106 pruebas (40 del Proyecto 1 + 48 del asistente + 17 de la recuperación + 1 de la lista de pedidos); `flutter test` → 26 (15 + 9 del chat + 2 de la lista); `flutter analyze` sin problemas.

## 5. Capturas del chat

Tomadas en Chrome con la app web contra el backend de esta carpeta (en `capturas/`). Antes registré un pedido (el ficus del caso de corrección, folio `VIV-20261208-0001`) y escribí los mensajes en el chat; las respuestas son las reales del servidor.

| Captura | Archivo | Mensaje |
|---|---|---|
| Saludo | `capturas/chat_01_saludo.jpg` | hola, buenas tardes |
| Consulta con folio | `capturas/chat_02_consulta_con_folio.jpg` | ¿cómo va mi pedido VIV-20261208-0001? (resumen del pedido) |
| Pregunta del dominio | `capturas/chat_03_pregunta_del_dominio.jpg` | ¿por qué me salió ese envío? (sin repetir el folio: usa el último que recordó el chat) |
| Fuera de dominio | `capturas/chat_04_fuera_de_dominio.jpg` | ¿cuál es la capital de Francia? |
| Extra: productos | `capturas/chat_05_productos.jpg` | ¿tienen helechos? (tarjeta que abre el detalle) |
| Extra: catálogo general | `capturas/chat_08_catalogo_general.jpg` | ¿qué plantas hay en el vivero? (lista las 14 plantas por nombre y muestra 5 tarjetas) |
| Extra: remite al recomendador | `capturas/chat_06_recomendar_envio_remite.jpg` | ¿qué envío me recomiendas para mandar un cactus? (botón al formulario, sin elegir envío) |
| Extra: error de red | `capturas/chat_07_error_de_red.jpg` | con el servidor detenido: mensaje y botón «Reintentar» |
| Explicación con el modelo usado | `capturas/chat_09_explica_con_modelo.jpg` | ¿por qué me salió ese envío? (pedido calculado con Random Forest) |

Selector de modelo en el formulario de envío (ficus, distancia 320, 3 días, otoño):

| Captura | Archivo |
|---|---|
| Árbol preseleccionado | `capturas/envio_01_selector_arbol.jpg` |
| Random Forest elegido | `capturas/envio_02_selector_bosque.jpg` |
| Recomendación del Random Forest: Protegido 37.7 %, Humedad 58.8 % bloqueada | `capturas/envio_03_recomendacion_bosque.jpg` |

Para repetirlas: levanta el backend (`python manage.py runserver`), abre la app (`flutter run -d chrome`), registra un pedido (catálogo → *Ficus lyrata (1.5 m)* → «Calcular envío» → distancia 320, días en tránsito 3 → «Recomendar envío» → «Registrar pedido») y entra al chat con el ícono de burbuja de la barra del catálogo.

Observación de uso en web: después de enviar con Enter, el campo de texto pierde el foco y hay que hacer clic de nuevo para escribir el siguiente mensaje (el botón de enviar no tiene ese problema). No lo pude corregir de forma verificable.

## 6. Entregables

| Entregable | Dónde |
|---|---|
| Código actualizado, backend | `backend/envios/asistente/`, `views.py`, `urls.py`, `tipos_envio.py` |
| Código actualizado, Flutter | `app_flutter/lib/pantallas/chat.dart`, `lib/modelos/`, `lib/servicios/api_vivero.dart` |
| Dataset y script de entrenamiento | `ml/datos/asistente_intenciones.csv`, `ml/entrenar_asistente.py` |
| Artefacto del modelo | `backend/envios/modelo/modelo_asistente.joblib`; se regenera con `python ml/entrenar_asistente.py` |
| Capturas | `capturas/chat_01` a `chat_09` y `envio_01` a `envio_03` (sección 5) |
| Nota breve | sección 1 de este archivo |
| Análisis de patrones | [ANALISIS_PATRONES.md](ANALISIS_PATRONES.md) |

## 7. Los tres modelos del recomendador (traído del Proyecto 1)

El recomendador ofrece árbol de decisión (predeterminado), Random Forest y red neuronal (MLP), elegibles desde la app. Son los mismos `.joblib` del Proyecto 1 (idénticos byte a byte) y las reglas del negocio corrigen igual a los tres. Salida completa en [ml/resultados_comparacion.txt](ml/resultados_comparacion.txt) (`python ml/comparar_modelos.py`); la lectura detallada y las mediciones de arquitectura están en la [entrega del Proyecto 1](../proyecto1/ENTREGA.md).

| Modelo | Exactitud (prueba) | Exactitud (validación cruzada) | Recall `termico` (validación cruzada) |
|---|---|---|---|
| Árbol | 0.918 | 0.906 ± 0.006 | 0.726 ± 0.060 |
| Random Forest | 0.929 | 0.920 ± 0.007 | 0.699 ± 0.020 |
| Red MLP | 0.908 | 0.904 ± 0.009 | 0.711 ± 0.034 |

El bosque tiene una ventaja pequeña y consistente en exactitud, la red no se distingue del árbol y en `termico` no hay ganador. El árbol sigue como predeterminado porque se puede explicar regla por regla. El dataset es sintético, así que estas cifras miden qué tan bien se aprende su criterio.

## 8. Recuperación sobre documentos (RAG)

Corpus en `backend/envios/asistente/corpus/` (5 documentos para el comprador, 33 trozos, y 1 interno que no se indexa), TF-IDF de scikit-learn sobre grupos de 3 a 5 letras y sin LLM. El endpoint es el mismo, `POST /api/asistente/`, y agrega `fuentes`.

### Por qué no hay una intención nueva

Probé agregar la intención `consulta_documentos` y reentrenar. La exactitud **bajó de 0.886 a 0.846** en la partición 75/25 y **de 0.966 a 0.944** en las 89 frases nuevas (media de 30 particiones: 0.877 → 0.854), **sin mejorar las respuestas**: en una simulación con las mismas 48 preguntas, las dos opciones daban el mismo resultado. Dejé el clasificador sin cambios y la decisión de usar el corpus está en reglas (`documentos.py`). Esa lista de palabras **se escribió viendo las preguntas de prueba**, así que los resultados de esas preguntas son optimistas.

### Umbral de parecido: 0.28

Elegido con las preguntas «ajuste» de `ml/datos/rag_preguntas.csv` (`python ml/probar_buscador.py`). Es solo el buscador:

| Umbral | Ajuste: bien (de 14) | Ajuste: sin respuesta rechazadas (de 14) | Prueba: bien / equivocado / callado (de 10) | Prueba: rechazadas (de 10) |
|---|---|---|---|---|
| 0.20 | 14 | 8 | 9 / 1 / 0 | 8 |
| 0.25 | 12 | 9 | 9 / 1 / 0 | 9 |
| **0.28** | 9 | 14 | 6 / 1 / 3 | 9 |
| 0.30 | 7 | 14 | 5 / 1 / 4 | 10 |
| 0.35 | 4 | 14 | 3 / 0 / 7 | 10 |

### Asistente completo (`python ml/probar_rag.py -v`)

Las «nuevas» se escribieron después de fijar la lista de palabras y no se usaron para cambiarla.

| Preguntas con respuesta | Ajuste y prueba (24) | Nuevas (16) |
|---|---|---|
| Trozo correcto | 10 | 5 |
| Contestadas bien por otra parte del asistente | 5 | 2 |
| **Total correctas** | **15** | **7** |
| «No tengo esa información» (el corpus sí la tenía) | 4 | 5 |
| Trozo equivocado | 1 | 0 |
| Otra parte del asistente, respuesta que no contesta | 4 | 4 |

De las preguntas sin respuesta, ninguna de las 24 anteriores recibió un trozo. De las 9 nuevas, 8 tampoco; «¿cuánto crece un limonero enano?» recibió su ficha, que no lo dice. Cinco de esas 9 reciben la respuesta de catálogo (precio y existencias) en lugar de «no tengo esa información», porque el clasificador las toma por búsquedas. Las 4 búsquedas de catálogo con palabras de cuidados siguieron en el catálogo.

Después de ver las nuevas hice un solo cambio, que no toca la lista: una pregunta de cuidados sin trozo suficiente ya no responde con la lista de precios, sino que dice que no tiene la información.

### Dónde falla

- **Sin información teniendo el trozo:** todas quedan debajo de 0.28. Por ejemplo «hasta cuántos grados aguanta la caja de cartón», «cuándo le echo agua a mi aloe» o «¿mi monstera pide un ambiente húmedo?».
- **Trozo equivocado:** «qué hago apenas abra la bolsa húmeda» trae *Envío con humedad* y no *Al abrir una caja con humedad*, porque esa sección dice «empaque» y no «bolsa».
- **Otra parte que no contesta:** «qué lleva la caja de unicel cuando hace frío» y «pueden decirme en qué ciudad va la caja» reciben la descripción de los cuatro envíos; «perdí mi número de folio para qué era» pide el folio; «cómo se riega el pothos cuando llega» recibe los envíos.
- **Daños:** no hay política escrita; se contesta que no hay información y que no se puede prometer cambio ni reembolso.

