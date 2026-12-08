# Entrega · Proyecto 1 (Vivero)

Paulo Cesar Perez Martinez, 22121268. Instalación y ejecución en [README.md](README.md); patrones en [ANALISIS_PATRONES.md](ANALISIS_PATRONES.md).

## 1. Qué recomienda mi sistema frente al ejemplo de clase

El ejemplo de clase decidía **qué vehículo de reparto** usar para un paquete de mensajería a partir de su peso, volumen, distancia, clima, hora y tráfico, y sus reglas eran límites de carga y distancia de cada vehículo. Mi sistema resuelve otra pregunta: **cómo empacar y enviar plantas vivas para que lleguen sanas**. Por eso las entradas son agronómicas (tipo de planta, altura, maceta, raíz desnuda, temperatura del destino según la época, días en tránsito) y la salida es uno de cuatro empaques: `estandar`, `protegido`, `humedad` o `termico`. Las reglas tampoco son de capacidad, sino de supervivencia y costo: una planta a raíz desnuda no aguanta una caja normal, el empaque de humedad no admite plantas de más de 120 cm y pudre las suculentas, el térmico no se justifica para pedidos de menos de 150 MXN ni dura más de 5 días. Además, cada recomendación trae un **plan** con costo estimado y un **riego sugerido** (antes de empacar y al recibir), que cubre la segunda lectura de mi tema: "tipo de envío hortícola o riego sugerido". Lo que se conserva del curso es la receta técnica: `Pipeline` + `ColumnTransformer` + `DecisionTreeClassifier` guardado en `.joblib`, un adaptador que convierte probabilidades en una sugerencia, reglas que el modelo no puede saltarse y un respaldo cuando ninguna opción es válida.

## 2. Datos y métricas reales

- Dataset **sintético** (`ml/generar_dataset.py`, semilla 22121268): 9 000 filas. Clases: protegido 3 097 (34.4 %), estandar 2 536 (28.2 %), humedad 2 501 (27.8 %), termico 866 (9.6 %).
- El etiquetador se parece a las reglas pero **a propósito no es igual**: manda a `termico` aunque el valor sea menor a 150 MXN, manda a `humedad` sin mirar la altura y acepta `estandar` hasta 4 días para suculentas y plantas de exterior (la regla corta en 3). Además, 5 % de las etiquetas son ruido.
- En el dataset, **934 de 9 000 etiquetas (10.4 %)** serían prohibidas por las reglas (humedad 513, estandar 377, protegido 25, termico 19), y el modelo entrenado propone un envío prohibido en **931 filas (10.3 %)**. Esas son las situaciones en que las reglas corrigen.
- Árbol (`max_depth=8`, `min_samples_leaf=5`), 80/20 estratificado: **exactitud 91.8 %** en 1 800 filas de prueba.

| Clase | Precisión | Recall | F1 | Soporte |
|---|---|---|---|---|
| estandar | 0.902 | 0.949 | 0.925 | 507 |
| humedad | 0.960 | 0.902 | 0.930 | 500 |
| protegido | 0.919 | 0.953 | 0.936 | 620 |
| termico | 0.838 | 0.746 | 0.789 | 173 |

Matriz de confusión (filas = real, columnas = predicho):

```
           estandar  humedad  protegido  termico
estandar        481        6         13        7
humedad          17      451         19       13
protegido        16        8        591        5
termico          19        5         20      129
```

`termico` es la clase más débil: es la menos frecuente y se confunde con `estandar` y `protegido`.

## 3. Caso reproducible: las reglas corrigen al modelo

Entrada guardada en [ml/ejemplos/caso_correccion.json](ml/ejemplos/caso_correccion.json): un **ficus (interior tropical) de 150 cm** que viaja 320 km, 3 días, a 22 °C, en primavera, a la periferia, con valor de 950 MXN.

Petición:

```bash
curl -s -X POST http://127.0.0.1:8000/api/recomendar/ -H 'Content-Type: application/json' -d '{"distancia_km":320,"peso_kg":8.5,"altura_cm":150,"diametro_maceta_cm":30,"cantidad_plantas":1,"valor_declarado_mxn":950,"temperatura_destino_c":22,"dias_en_transito":3,"fragil":0,"raiz_desnuda":0,"tipo_planta":"interior_tropical","epoca":"primavera","prioridad":"normal","zona_destino":"periferia"}'
```

Respuesta real del servidor (resumida, campo `resultado`):

```json
{
  "envio": "termico",
  "confianza": 0.013,
  "preferido_por_modelo": "humedad",
  "corregido_por_reglas": true,
  "motivo": "árbol de decisión, confianza 1%; se descartó humedad porque la planta mide 150.0 cm y el empaque admite hasta 120 cm",
  "ranking": [
    {"envio": "humedad",   "probabilidad": 0.973, "posible": false},
    {"envio": "termico",   "probabilidad": 0.013, "posible": true},
    {"envio": "estandar",  "probabilidad": 0.007, "posible": true},
    {"envio": "protegido", "probabilidad": 0.007, "posible": true}
  ],
  "descartados": [{"envio": "humedad", "motivo": "la planta mide 150.0 cm y el empaque admite hasta 120 cm"}],
  "sin_opcion_valida": false
}
```

**Por qué pasa.** En los datos de entrenamiento, las plantas tropicales con 3 días o más de tránsito se etiquetaron como `humedad`, sin importar su altura (el etiquetador no la mira). El árbol aprendió ese patrón y está 97.3 % seguro. Pero la regla de negocio de `humedad` (`envios/reglas.py`, `LIMITES["humedad"]["altura_max_cm"] = 120`) dice que ese empaque no admite plantas de más de 120 cm. El recomendador (`envios/recomendador.py`) recorre el ranking de mayor a menor probabilidad, descarta `humedad` y elige la primera opción posible, `termico`, marcando `corregido_por_reglas: true` y explicando el motivo.

**Lectura honesta.** La alternativa elegida tiene solo 1.3 % de confianza: el árbol tiene hojas casi puras y las demás clases solo reciben lo que deja el ruido. Por eso `termico` gana a `protegido` por muy poco, aunque agronómicamente un ficus alto también cabría en caja protegida. El sistema no lo oculta: muestra la confianza baja y la corrección, que es justo la información que el usuario necesita para decidir.

**Con los otros modelos.** El mismo caso, con `"modelo": "bosque"` o `"red"`, también se corrige. Ambos prefieren `humedad` (61.3 % y 50.5 %) y, cuando las reglas la descartan, eligen `protegido` con 32.1 % y 41 %. Reparten la probabilidad entre las clases más que el árbol, así que la alternativa tiene una confianza menos baja. Que `protegido` sea mejor envío que `termico` para este ficus es una lectura agronómica, no algo que el dataset permita medir.

**Cómo reproducirlo:**
- Con `curl`, con el comando de arriba.
- En la app: catálogo → buscar "ficus" → *Ficus lyrata (1.5 m)* → "Calcular envío" → distancia 320, días en tránsito 3 → "Recomendar envío". (El producto del catálogo es frágil y la época se precarga según el mes; con esos cambios la respuesta probada también fue `termico` corregido, 1.3 %.)
- Con la prueba automática `test_caso_reproducible_de_correccion` (`backend/envios/tests/test_recomendador.py`) y `test_recomendar_reproduce_el_caso_de_correccion` (`backend/envios/tests/test_api.py`).

**Caso extremo: ninguna opción es válida.** Raíz desnuda, −3 °C, 6 días y 100 MXN: `estandar` (raíz desnuda y frío), `protegido` (frío), `humedad` (frío) y `termico` (más de 5 días y valor bajo) quedan descartados. La respuesta usa `termico` como respaldo con `sin_opcion_valida: true`, confianza 0 y el motivo "ningún envío cumple las reglas; se usa termico como respaldo y conviene revisar el pedido con el encargado del vivero" (prueba `test_sin_opcion_valida_usa_respaldo_termico`).

## 4. Comparación de algoritmos

Los tres modelos usan los mismos datos, la misma partición 80/20 estratificada y los hiperparámetros de `ml/entrenar_modelo.py`:

- **Árbol:** `max_depth=8`, `min_samples_leaf=5`.
- **Random Forest:** 200 árboles, `min_samples_leaf=5`.
- **Red MLP:** capas (64, 32), `early_stopping`, numéricas escaladas.

Salida completa en [ml/resultados_comparacion.txt](ml/resultados_comparacion.txt); se reproduce con `python ml/comparar_modelos.py`.

| | Árbol | Random Forest | Red MLP |
|---|---|---|---|
| Exactitud (prueba, 1 800 filas) | 91.8 % | 92.9 % | 90.8 % |
| F1 macro (prueba) | 0.895 | 0.903 | 0.880 |
| Recall `termico` (prueba) | 0.746 | 0.694 | 0.688 |
| Exactitud, validación cruzada 5 pliegues | 0.906 ± 0.006 | 0.920 ± 0.007 | 0.904 ± 0.009 |
| F1 macro, validación cruzada | 0.882 ± 0.011 | 0.897 ± 0.007 | 0.879 ± 0.011 |
| Recall `termico`, validación cruzada | 0.726 ± 0.060 | 0.699 ± 0.020 | 0.711 ± 0.034 |
| Entrenamiento (7 200 filas) | 24 ms | 812 ms | 322 ms |
| Una predicción | 0.7 ms | 3.5 ms | 0.8 ms |
| Tamaño del `.joblib` | 0.02 MB | 4.49 MB | 0.11 MB |
| Propone un envío prohibido (9 000 filas) | 931 | 852 | 854 |

**Cómo leerlo.** Comparo cada modelo contra el árbol en los mismos 5 pliegues de la validación cruzada:

- **Exactitud del bosque:** +1.3 puntos (± 0.1), mejor en los 5 pliegues. Es una ventaja pequeña, pero consistente.
- **Exactitud de la red:** −0.3 ± 0.6 puntos, mejor en 2 de 5 pliegues. No se distingue del árbol.
- **Recall de `termico`:** en la partición de prueba el árbol parecía mejor, pero esa cifra sale de solo 173 filas. En la validación cruzada las diferencias (−0.028 ± 0.045 el bosque y −0.015 ± 0.064 la red) caen dentro de la variación entre pliegues. **No hay ganador demostrable** en la clase minoritaria.
- **Envíos prohibidos:** el bosque y la red los proponen alrededor de 8 % menos veces. Eso significa menos correcciones, no un resultado final distinto, porque las reglas corrigen igual a los tres.
- **Límite principal:** el dataset es sintético y sus etiquetas vienen de un etiquetador determinista con 5 % de ruido. Ganar 1.3 puntos significa aprender un poco mejor *ese* criterio, no recomendar mejor en un vivero real.

**Modelo predeterminado: árbol de decisión.** Lo mantengo como predeterminado; el bosque y la red quedan disponibles en el selector de la app. Lo que sostienen los números: el bosque tiene la única ventaja consistente (+1.3 puntos), a cambio de un archivo unas 200 veces más grande y predicciones unas 5 veces más lentas. El árbol se puede explicar regla por regla (`export_text`) y es el modelo del caso de corrección documentado arriba. La red no aporta una mejora medible.

## 5. Arquitectura: monolito o microservicios

**Lo que hay.** Un solo proceso Django con una base SQLite. El backend no llama a otros servicios por HTTP y no hay archivos de despliegue para varios servicios. La app Flutter habla con una sola URL base. Los tres modelos viven en el mismo proceso y cada uno se carga la primera vez que se pide.

**Mediciones.** Proceso nuevo por modelo, cliente de pruebas de Django, 200 peticiones `POST /api/recomendar/` después de la primera:

| Modelo | Carga del `.joblib` | Memoria pico del proceso | Mediana / p95 por recomendación |
|---|---|---|---|
| Árbol | 482 ms | 203 MB | 1.09 / 1.44 ms |
| Random Forest | 492 ms | 243 MB | 3.54 / 3.79 ms |
| Red MLP | 411 ms | 199 MB | 1.11 / 1.28 ms |

- La carga incluye importar scikit-learn por primera vez. La memoria es la del proceso completo, que ya ocupa 113 MB con Django y pandas antes de cargar un modelo.
- Si falta el archivo de un modelo (probado sin `modelo_red.joblib`): el catálogo y los otros dos modelos siguen respondiendo 200, y ese modelo responde 503 en JSON sin registrar ningún pedido.

**Por qué monolito.** Una recomendación tarda milisegundos dentro del proceso y el modelo más grande pesa 4.49 MB. Separar el recomendador en otro servicio agregaría una llamada de red, otro proceso y otro despliegue, y hoy no hay un problema de tamaño ni de tiempo que lo justifique (esto es una inferencia; no lo medí). Además, el proyecto lo desarrolla una sola persona y se entrega en un solo repositorio: un solo proceso es más fácil de correr, probar y revisar.

**Límites.**

- Si el proceso cae, cae todo: catálogo, pedidos y modelos.
- El catálogo y los modelos escalan juntos.
- Cada proceso adicional (por ejemplo, varios *workers*) carga sus propios modelos.
- No medí carga concurrente ni la latencia real por HTTP.
- Convendría separar el recomendador si los modelos llegaran a pesar cientos de MB, si hiciera falta reentrenar y desplegar el modelo sin tocar el resto del sistema, o si otros sistemas además de esta app tuvieran que consumir las recomendaciones.

## 6. Guion de capturas

Con el backend en `127.0.0.1:8000` y la app en Chrome (`flutter run -d chrome`):

1. **Catálogo:** `capturas/01_catalogo.jpg` y `capturas/01b_catalogo_final.jpg`.
2. **Búsqueda** de "ficus": `capturas/02_busqueda.jpg`.
3. **Detalle** del *Ficus lyrata*: `capturas/03_detalle.jpg`.
4. **Entradas** (150 cm, maceta 32 cm, frágil, distancia 320, 3 días, otoño): `capturas/04a_entradas_planta.jpg` y `capturas/04b_entradas_trayecto.jpg`.
5. **Selector de modelo** con el árbol preseleccionado y su descripción: `capturas/12_selector_arbol.jpg`.
6. **Recomendación con el árbol:** Térmico 1.3 %, "Modelo: Árbol de decisión", aviso de corrección y ranking con Humedad 97.3 % bloqueada: `capturas/05_recomendacion_y_reglas.jpg`.
7. **Descartados y plan:** `capturas/06_descartados_y_plan.jpg`.
8. **Mismo caso con Random Forest:** selector en Bosque (`capturas/13_selector_bosque.jpg`) y recomendación Protegido 37.7 % con "Modelo: Random Forest" y Humedad 58.8 % bloqueada (`capturas/14_recomendacion_bosque.jpg`). Es 37.7 % y no el 32.1 % del caso `curl` porque las entradas de la app (frágil, 9 kg, 1450 MXN, 20 °C, zona urbana) no son idénticas.
9. **Registro y folio**, con el modelo: `capturas/07_folio.jpg`.
10. **Consulta por folio** mostrando el modelo: `capturas/08_consulta_folio.jpg`.
11. **Error de red** (opcional): `capturas/09_error_de_red.jpg`.
12. **Respaldo del servidor** (opcional): `capturas/11a_curl_recomendar.txt` y `capturas/11b_pruebas_django.txt`.
