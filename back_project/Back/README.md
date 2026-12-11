# UAV Python Backend API

Backend en Python para el frontend `front_drone/uav-frontend`. Está construido como API remota con FastAPI, Socket.IO, SQLite y servicios separados para autenticación, telemetría, control UAV, misiones, video y muestras de calidad del agua.

## Qué se tomó como referencia

Del backend Node se mantuvo la idea principal: servidor API, rutas bajo `/api`, JSON, CORS restringido al frontend y puerto `5000`. No se copiaron las tablas `Empleados/Ticket` porque el frontend UAV subido consume endpoints de telemetría, control, login, video y Socket.IO.

## Compatibilidad con el frontend subido

El frontend ya llama estos endpoints, y este backend los implementa:

| Frontend | Backend Python |
|---|---|
| `POST /api/auth/login` | Login y token Bearer |
| `POST /api/uav/arm` | Armar UAV |
| `POST /api/uav/disarm` | Desarmar UAV |
| `POST /api/uav/mode` | Cambiar modo |
| `POST /api/uav/mission_start` | Iniciar misión |
| `GET /api/video/status` | Estado de cámara |
| `GET /video_feed?access_token=...` | Stream MJPEG protegido |
| Socket.IO `/telemetry` | Evento `telemetry.update` |

También se añadieron rutas útiles para operación remota:

| Método | Endpoint | Auth | Descripción |
|---|---|---|---|
| `GET` | `/api/system/status` | No | Estado general del sistema |
| `GET` | `/api/uav/status` | No | Estado actual del UAV |
| `GET` | `/api/telemetry/latest?limit=20` | No | Últimas muestras guardadas |
| `GET` | `/api/telemetry/current` | No | Última muestra emitida en vivo |
| `POST` | `/api/telemetry/ingest` | Sí | Recibir telemetría externa o sensores |
| `GET` | `/api/telemetry/water-samples` | No | Muestras de calidad del agua |
| `GET` | `/api/missions` | No | Lista de misiones |
| `POST` | `/api/missions/start` | Sí | Crear misión |
| `POST` | `/api/missions/stop` | Sí | Finalizar misión |
| `GET` | `/api/events` | Sí | Auditoría de comandos |
| `GET` | `/docs` | No | Documentación OpenAPI interactiva |

## Seguridad aplicada

1. **CORS restringido** a los orígenes de `FRONTEND_ORIGINS`.
2. **Origin Guard** bloquea solicitudes HTTP de navegador cuyo `Origin` o `Referer` no pertenezca al frontend configurado.
3. **Token Bearer** obligatorio para endpoints críticos: control UAV, creación/cierre de misiones, ingestión de telemetría y auditoría.
4. **Contraseñas hasheadas** con PBKDF2-HMAC-SHA256 y sal aleatoria.
5. **Tokens firmados** con HMAC y expiración configurable.

> Importante: CORS no es una barrera absoluta contra clientes no navegador como curl/Postman. Por eso los comandos críticos también exigen token. Si se despliega públicamente, coloca el backend detrás de HTTPS y un reverse proxy/firewall.

## Instalación

```bash
cd uav_python_backend
python -m venv .venv
source .venv/bin/activate      # Linux/macOS
# .venv\Scripts\activate       # Windows PowerShell
pip install -r requirements.txt
cp .env.example .env
```

Edita `.env` antes de desplegar:

```env
FRONTEND_ORIGINS=https://tu-frontend.com
SECRET_KEY=una-clave-larga-y-privada
ACCESS_TOKEN=token-operativo-largo
DEFAULT_ADMIN_USERNAME=admin
DEFAULT_ADMIN_PASSWORD=pon-una-contrasena-real
DATABASE_PATH=./data/uav_datastack.db
```

## Ejecutar en desarrollo

```bash
python run.py
```

O directamente:

```bash
uvicorn app.main:app --host 0.0.0.0 --port 5000 --reload
```

Con el `vite.config.js` actual del frontend, no necesitas cambiar rutas en React porque el proxy manda `/api`, `/video_feed` y `/socket.io` a `http://localhost:5000`.

## Primer login

Si dejas en `.env`:

```env
DEFAULT_ADMIN_USERNAME=admin
DEFAULT_ADMIN_PASSWORD=admin123
```

al iniciar el backend se crea ese usuario si no existe. Después podrás iniciar sesión desde el modal del frontend.

También puedes crear usuarios con:

```bash
curl -X POST http://localhost:5000/api/auth/register \
  -H "Content-Type: application/json" \
  -d '{"username":"operador","password":"123456","role":"operator"}'
```

## Ejemplos de uso

Login:

```bash
curl -X POST http://localhost:5000/api/auth/login \
  -H "Content-Type: application/json" \
  -d '{"username":"admin","password":"admin123"}'
```

Cambiar modo:

```bash
curl -X POST http://localhost:5000/api/uav/mode \
  -H "Authorization: Bearer TU_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"mode":"AUTO"}'
```

Ingerir telemetría externa, incluyendo calidad del agua:

```bash
curl -X POST http://localhost:5000/api/telemetry/ingest \
  -H "Authorization: Bearer TU_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "lat": 19.8221,
    "lon": -99.2473,
    "alt": 12.4,
    "mode": "AUTO",
    "voltage": 11.9,
    "current": 2.1,
    "source": "uav-sensor",
    "water_sample": {
      "ph": 7.1,
      "temperature_c": 22.4,
      "turbidity_ntu": 14.2,
      "dissolved_oxygen_mg_l": 6.3,
      "tds_ppm": 310
    }
  }'
```

## Estructura

```text
uav_python_backend/
├─ app/
│  ├─ api/                 # Routers REST
│  ├─ core/                # Configuración, seguridad y CORS/origin guard
│  ├─ repositories/        # Acceso SQLite
│  ├─ services/            # Telemetría, control UAV y video
│  ├─ db.py                # Inicialización SQLite
│  ├─ main.py              # FastAPI + Socket.IO ASGI
│  └─ schemas.py           # Modelos Pydantic
├─ tests/
├─ .env.example
├─ requirements.txt
└─ run.py
```

## Despliegue recomendado

Para producción usa un dominio real en `FRONTEND_ORIGINS`, HTTPS, un secreto fuerte en `SECRET_KEY` y ejecuta con Uvicorn/Gunicorn detrás de Nginx o Caddy. El objeto ASGI correcto es:

```bash
uvicorn app.main:app --host 0.0.0.0 --port 5000
```
