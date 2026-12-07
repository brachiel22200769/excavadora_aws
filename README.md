# 🚜 Plataforma IoT Excavadora — Backend (FastAPI + WebSockets + IA Multimodal)

Backend en **Python (FastAPI + Uvicorn)** desplegado en **AWS EC2** con persistencia en **Amazon RDS (MySQL)** y comunicación en tiempo real mediante **WebSockets (WSS)** aislados por vehículo. Incluye autenticación JWT con control de roles, motor de secuencias DEMO, bitácora de auditoría y endpoints de **IA Multimodal (Gemini y Groq)** para control por voz y asistente manos libres (**"Dora"**).

---

## Arquitectura y Stack Tecnológico

* **Framework:** FastAPI + Uvicorn (ASGI)
* **Tiempo Real:** WebSockets (`/ws/vehiculos/{id_vehiculo}`) con autenticación por token y canal dedicado para hardware ESP8266
* **Base de Datos:** Amazon RDS (MySQL) — historial de movimientos, catálogo de modelos, inventario de unidades, comandos activos, demos y auditoría
* **Seguridad:** JWT (Bearer Token), contraseñas hasheadas, control de roles (`ADMIN`, `USUARIO`, `INVITADO`), revocación de sesión en tiempo real (`SESION_REVOCADA`)
* **IA Multimodal:**
  * **Google Gemini (`google-genai`):** interpretación directa de audio y texto a JSON estructurado (validado con Pydantic)
  * **Groq:** transcripción con Whisper + clasificación JSON mediante LLM

---

## Catálogo de Comandos (Códigos 1–13)

| Código | Acción | Tipo |
| :---: | :--- | :--- |
| `1` | Girando Izquierda | Orugas |
| `2` | Avanzando | Orugas |
| `3` | Retrocediendo | Orugas |
| `4` | Girando Derecha | Orugas |
| `5` | Sonido / Claxon | Auxiliar (toggle) |
| `6` | Encendido / Apagado (ON/OFF) | Auxiliar (toggle) |
| `7` | Luces | Auxiliar (toggle) |
| `8` | Modo Demo / Auxiliar | Auxiliar (toggle) |
| `9` | Rotando Cabina / Brazo Izquierda | Cabina / Brazo |
| `10` | Subir Brazo / Garra Arriba | Cabina / Brazo |
| `11` | Bajar Brazo / Garra Abajo | Cabina / Brazo |
| `12` | Rotando Cabina / Brazo Derecha | Cabina / Brazo |
| `13` | Detener Todo (STOP prioritario) | Seguridad |

---

## Endpoints Principales

### Salud y Catálogo Público
* `GET /health` — Verifica estado independiente de la API y conectividad con Amazon RDS.
* `GET /api/catalogo/publico` — Lista los modelos comerciales disponibles.

### Autenticación y Sesiones
* `POST /api/auth/login` — Inicio de sesión con usuario/contraseña (retorna JWT).
* `POST /api/auth/register` — Registro de cuentas de cliente (`USUARIO`).
* `POST /api/auth/guest` — Sesión temporal de **Modo Invitado (5 min)** sobre unidad en estado `EXHIBICION`.
* `GET /api/auth/me` — Valida el token activo y devuelve los datos del usuario.
* `POST /api/auth/logout` — Cierra y revoca la sesión.

### Control IoT, Demos e Historial
* `GET /api/vehiculos/mios` — Unidades asignadas al usuario (o unidad de exhibición en modo invitado).
* `GET /api/vehiculos/{id}/comandos` — Catálogo de comandos habilitados para la unidad.
* `GET /api/vehiculos/{id}/estado` — Último estado registrado y conectividad del ESP8266.
* `GET /api/vehiculos/{id}/historial` — Últimos movimientos persistidos en Amazon RDS.
* `POST /api/vehiculos/{id}/movimiento` — Registra el movimiento en RDS y lo difunde vía WebSocket a la unidad y clientes conectados.
* `GET / POST / PUT / DELETE /api/vehiculos/{id}/demos` — Gestión, ejecución y cancelación de secuencias DEMO.

### IA Multimodal por Voz y Texto ("Dora")
* `POST /api/voice/interpret` — Recibe audio grabado (máx. 8 s / 2 MB) y proveedor (`gemini` o `groq`); devuelve transcripción, código real (`1–13`), duración y JSON validado con Pydantic sin almacenar el audio.
* `POST /api/voice/interpret-text` — Interpreta frases en texto generadas por el **Asistente Inteligente Manos Libres ("Dora")** y retorna la propuesta estructurada validada.

### Administración (`ADMIN`)
* Gestión CRUD de modelos comerciales, inventario de unidades físicas, asignación de propietarios, cambio de estado comercial (`DISPONIBLE`, `EXHIBICION`, `VENDIDO`, `MANTENIMIENTO`), edición de comandos/demos y consulta de bitácora de auditoría.

### WebSockets
* `WSS /ws/vehiculos/{id_vehiculo}?token=<JWT>` — Difusión en tiempo real de `MOVIMIENTO_MANUAL`, `DEMO_PASO`, `DEMO_PAUSA`, `DEMO_FIN`, estado `esp_conectado` y `SESION_REVOCADA`.

---

## Configuración e Instalación Local / EC2

> **Seguridad:** Nunca subas el archivo `.env`, contraseñas de RDS ni claves de API al repositorio. Asegúrate de mantener `.env` listado en `.gitignore`.

1. **Crear entorno virtual e instalar dependencias:**
   ```bash
   python -m venv venv
   source venv/bin/activate   # En Windows: venv\Scripts\activate
   pip install -r requirements.txt
   ```

2. **Configurar variables de entorno (`.env`):**
   ```env
   DB_HOST=<endpoint-rds-mysql>
   DB_PORT=3306
   DB_USER=<usuario-rds>
   DB_PASSWORD=<password-rds>
   DB_NAME=<nombre-bd>

   JWT_SECRET=<clave-secreta-jwt>
   JWT_ALGORITHM=HS256

   GEMINI_API_KEY=<tu-api-key-gemini>
   GROQ_API_KEY=<tu-api-key-groq>
   ```

3. **Ejecutar el servidor:**
   ```bash
   uvicorn main:app --host 0.0.0.0 --port 8000
   ```

---

## Autor

**Erick Brachiel Silva Barriga**  
Ingeniería en Sistemas Computacionales — Instituto Tecnológico de Pachuca (2026)
