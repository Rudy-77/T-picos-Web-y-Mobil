# qwen3.5:4b

Tokens de entrada: 5119

### 1. Hallazgos (Criterios de Severidad y Verificación)

1.  **Secreto por defecto expuesto en código**
    *   **Severidad:** Alta
    *   **Archivo:** `backend/vivero_api/settings.py`
    *   **Evidencia:** Línea 9 (`SECRET_KEY = os.environ.get("DJANGO_SECRET_KEY", "solo-para-desarrollo-vivero")`). Si la variable de entorno no se configura, el repositorio contiene una clave explícita.
    *   **Riesgo si es cierto:** Compromiso inicial de credenciales en despliegue (ej. producción con env vacío).
    *   **Verificación humana:** Buscar en Git o copias de backup la cadena `solo-para-desarrollo-vivero` fuera del contexto de producción.

2.  **Exención CSRF para todas las rutas POST**
    *   **Severidad:** Alta
    *   **Archivo:** `backend/envios/views.py` (Vistas: `productos`, `recomendar`, `asistente_chat`)
    *   **Evidencia:** Uso de `@csrf_exempt` en decoradores `solo_metodo("POST")`. Todas las rutas POST de negocio están desprotegidas.
    *   **Riesgo si es cierto:** Inyección Cross-Site Scripting (XSS) y manipulación de pedidos desde cualquier cliente web/móvil sin autenticación.
    *   **Verificación humana:** Ejecutar `curl -X POST backend/recomendar/` sin token o cookie; revisar la respuesta HTTP.

3.  **Tráfico en claro permitidos por defecto en móvil**
    *   **Severidad:** Media
    *   **Archivo:** `app_flutter/android/app/src/main/AndroidManifest.xml`
    *   **Evidencia:** Línea 10 (`<uses-permission>... <application ... android:usesCleartextTraffic="true">`). La app permite conexiones sin TLS por defecto.
    *   **Riesgo si es cierto:** Datos sensibles (ej. folio) transmiten en texto plano a internet público.
    *   **Verificación humana:** Verificar `build.gradle` o configuración de seguridad del emulador; asegurar que el entorno de producción use HTTPS.

4.  **Carga de modelos .joblib no visible en snippets**
    *   **Severidad:** Baja (depende de infraestructura)
    *   **Archivo:** Código (Hypothetical file `servicios` importado)
    *   **Evidencia:** Contexto dice "Tres modelos .joblib en el servidor" y `views.py` importa `servicios`. No se muestra la lógica de carga de archivos `.joblib` ni sus rutas.
    *   **Riesgo si es cierto:** El backend no podría calcular recomendaciones correctamente (error 503) o usar los modelos correctos.
    *   **Verificación humana:** Ejecutar `python manage.py runserver` e inspeccionar logs de carga; verificar existencia de archivos `.joblib` en el directorio del servidor.

5.  **Ruta persistente para sin respuestas**
    *   **Severidad:** Media
    *   **Archivo:** `backend/vivero_api/settings.py`
    *   **Evidencia:** `RUTA_SIN_RESPUESTA = os.environ.get(...) / "preguntas_sin_respuesta.csv"`. Los datos de chat sin respuesta se guardan en CSV, no en DB.
    *   **Riesgo si es cierto:** Pérdida de auditoría de datos y posibles fugas de texto sensible a usuarios.
    *   **Verificación humana:** Inspeccionar sistema de archivos del servidor si `preguntas_sin_respuesta.csv` existe; verificar su control de versiones.

### 2. Separa "Hecho con Evidencia" vs "Hipótesis sin Evidencia"

| Categoría | Descripción |
| :--- | :--- |
| **Hecho con Evidencia** | 1. Uso de `@csrf_exempt` en todas las vistas POST (`views.py`).<br>2. Por defecto en Flutter la app usa `http://` (AndroidManifest).<br>3. El servidor predetermina `DEBUG=1` y SQLite como base de datos.<br>4. La API permite CORS sin configuración explícita para orígenes locales (<br>cors.py>). |
| **Hipótesis sin Evidencia** | 1. Los modelos `.joblib` (árbol, bosque, red) se cargan automáticamente en el servidor al iniciar.<br>2. La regla de negocio corre correctamente sobre los resultados de los modelos.<br>3. El asistente tiene acceso a datos reales y no devuelve respuestas aleatorias.<br>4. El sistema de folios (VIV-...) no colisiona con errores de integridad en carga concurrente.<br>5. La API web comparte exactamente la misma lógica que el móvil sin cambios de backend. |

### 3. Contradicciones con los requisitos

| Requisito | Contradicción detectada |
| :--- | :--- |
| **"Monolito Django + SQLite"** | **Contradicción:** El código muestra `DEBUG=1` por defecto. Para producción, un monolito debería ser inseguro con el `DEBUG=True` activado. |
| **"Sin secretos en el repo"** | **Contradicción:** `settings.py` tiene una cadena secreta por defecto hardcoded (`"solo-para-desarrollo-vivero"`). Si se usa sin entorno variables, la clave está en el código fuente. |
| **"Modelos .joblib en el servidor"** | **Verificación parcial:** El backend importa `servicios`, pero no se muestra la lógica de importación de `.joblib`. Existe un riesgo de implementación incorrecta (modelo no disponible). |

### 4. 5 Comprobaciones Manuales (Antes de Demo)

1.  **Revisión de seguridad (Git):** Buscar en el repositorio histórico si existe `SECRET_KEY` o credenciales con la cadena defectuada.
2.  **Uso de CORS:** Probar desde un navegador (`http://localhost:8000`) y asegurar que se reciba respuesta HTTP 405/403 correcta cuando no es origin.
3.  **Configuración móvil:** Verificar en `app_flutter` si el proyecto tiene configuraciones para forzar HTTPS (env variable) en builds de producción.
4.  **Rutas críticas:** Validar que `/api/pedidos/` acepte POST sin token (CSRF) pero valide lógica en backend con pruebas manuales (ej. folio inválido).
5.  **Base de datos:** Ejecutar `python manage.py migrate` y verificar si `preguntas_sin_respuesta.csv` existe y está versionado o no; borrar archivo CSV antes de mostrar demo final para evitar logs de chat.