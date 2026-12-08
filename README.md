# GymDeal

SaaS multi-gimnasio para llevar socios, membresías, cobros y control de acceso en recepción, sin libretas de papel ni hardware costoso.

> **Estado:** en desarrollo. Todo corre en local; aún no hay despliegue en la nube.

## ¿Qué es GymDeal?

Un gimnasio o centro deportivo se registra solo, obtiene su propio espacio aislado (tenant) y puede:

- Crear planes de membresía mensual (30 días, precios en DOP).
- Registrar socios con documento de identidad y código corto de check-in.
- Cobrar en efectivo o transferencia, con vigencia calculada automáticamente y comprobante por correo.
- Validar la entrada en menos de 1 segundo con un semáforo (Verde, Amarillo, Rojo).
- Cuadrar la caja por turno y auditar ingresos.
- Ver un dashboard con indicadores clave y la cartera morosa.

## Alcance

| Incluye | No incluye |
| --- | --- |
| Registro self-service y verificación de correo | Despliegue en la nube |
| Roles Dueño y Recepción (máx. 2 recepcionistas activos) | Pasarelas de pago |
| Planes de 30 días en DOP | Hardware de acceso (torniquetes, lectores) |
| Pagos en efectivo y transferencia | Planes con duración distinta de 30 días |
| Turnos y cierre de caja | Otras monedas |
| Check-in con semáforo, dashboard y reportes | |

## Roles y permisos

| Acción | Dueño | Recepción |
| --- | :---: | :---: |
| Registrar y buscar socios | ✅ | ✅ |
| Registrar pagos y validar check-in | ✅ | ✅ |
| Abrir y cerrar su propio turno | — | ✅ |
| Crear/editar planes y precios | ✅ | Solo lectura |
| Gestionar cuentas de recepción | ✅ | ❌ |
| Anular pagos y ajustar vencimientos | ✅ | ❌ |
| Dashboard y reporte de ingresos | ✅ | ❌ |
| Ver diferencia (sobrante/faltante) del cierre | ✅ | ❌ |

Las acciones prohibidas se ocultan en la interfaz y además el backend responde `403` si se invocan directamente.

## Módulos

- **Cuentas y roles:** registro del gimnasio, verificación de correo, cuentas de recepción y control de permisos.
- **Planes y socios:** planes mensuales y directorio de socios con búsqueda rápida.
- **Cobros y caja:** pagos, vigencia automática, comprobantes, anulaciones, turnos y reporte de ingresos.
- **Check-in:** validación de acceso con semáforo.
- **Dashboard:** indicadores clave y seguimiento de morosidad.

## Semáforo de acceso

| Estado | Condición | Resultado |
| --- | --- | --- |
| 🟢 Verde | Más de 3 días de vigencia | Acceso permitido, se registra la asistencia |
| 🟡 Amarillo | Vence en 1 a 3 días, o vence hoy | Acceso permitido con aviso de renovación |
| 🔴 Rojo | Membresía vencida o socio sin pagos | Acceso bloqueado, botón directo para cobrar |

## Reglas de negocio clave

- **Multi-tenant:** toda consulta y escritura se filtra por `gym_id` de la sesión. Un gimnasio nunca ve datos de otro (`403/404`).
- **Correo:** único en todo el SaaS, normalizado (sin espacios ni mayúsculas). El enlace de verificación vence a las 24 h.
- **Contraseña:** mínimo 8 caracteres, una mayúscula y un número.
- **Documento de socio:** único por gimnasio, comparado sin espacios ni guiones.
- **Planes:** duración fija de 30 días, precio en DOP mayor a cero, nombre único por gimnasio. Cambiar un plan nunca altera pagos ya emitidos.
- **Vigencia:** un pago nuevo o con membresía vencida cuenta desde la fecha de pago; una renovación anticipada suma desde el vencimiento actual. La vigencia cierra a las 23:59:59 en hora local del negocio.
- **Pagos:** el monto del plan es de solo lectura para recepción y se guarda como copia histórica. Se previene el cobro duplicado con clave de idempotencia. Si falla el correo del comprobante, el pago no se revierte.
- **Anulaciones:** solo el Dueño, con motivo de al menos 10 caracteres, sin borrado físico y en orden inverso (el pago más reciente primero). No se puede anular un pago en efectivo de un turno ya cerrado.
- **Turnos:** un recepcionista solo puede tener un turno abierto y lo necesita para cobrar. Efectivo calculado = fondo inicial + cobros en efectivo válidos (las transferencias no cuentan).
- **Cuentas:** se desactivan, nunca se eliminan; el historial se conserva.

## Stack

| Capa | Tecnología |
| --- | --- |
| Backend | API en Python, estructura por capas, configuración por variables de entorno y migraciones |
| Frontend | React como PWA (enrutamiento y cliente HTTP hacia la API) |
| Base de datos | PostgreSQL (local) |
| Autenticación | Token, con filtro base por `gym_id` |
| Correo | SMTP de pruebas local (Mailtrap o MailHog) para verificación de cuenta y comprobantes |

## Correos transaccionales

La dependencia FastAPI `get_email_service` entrega la instancia SMTP de la aplicación. Cada método devuelve un `SendResult` con `ok` y, si falla, `error`.

| Método | Contenido en HTML y texto |
| --- | --- |
| `send_verification` | Enlace a `/verificar-correo` con token y plazo de verificación. |
| `send_payment_receipt` | Importe, plan, método, vigencia y referencia o banco cuando se proporciona `reference`. |

Desde la raíz, ejecuta `docker compose up -d mailhog`. El ejemplo de configuración usa `localhost:1025` y `SMTP_SECURITY=none`. La bandeja local está en [MailHog](http://localhost:8025). Desde `backend/`, `python -m scripts.preview_emails` genera los dos diseños en `email_previews/`.

## Estructura del repositorio

```text
backend/
  app/{api,core,models,repositories,tenancy,services/email}
  app/modules/{identity,members}
  migrations/versions/
  scripts/
  tests/
frontend/
  public/
  src/{app,modules,shared}/
.github/workflows/ci.yml
docker-compose.yml
```

## Levantar el proyecto en local

1. Instala Python 3.12, Node.js 20.19 o posterior y Docker con Compose.
2. Copia `.env.example` a `.env` en la raíz. Genera dos valores privados diferentes con `python -c "import secrets; print(secrets.token_urlsafe(48))"`. Usa el primero en `POSTGRES_PASSWORD` y en el marcador `REEMPLAZAR` de `DATABASE_URL`. Asigna el segundo a `SECRET_KEY`. Ejecuta `docker compose up -d --wait` para iniciar PostgreSQL y MailHog.
3. Desde `backend/`, crea y activa un entorno virtual con Python 3.12. Ejecuta `python -m pip install -r requirements-dev.txt`, `alembic upgrade head` y `uvicorn app.main:app --reload`. Comprueba [GET /health](http://localhost:8000/health).
4. Desde `frontend/`, ejecuta `npm ci` y `npm run dev`. Abre [la aplicación](http://localhost:5173). Vite reenvía `/api/` al backend definido por `API_URL`. Para servir el build, configura el mismo proxy y sirve `index.html` en las rutas del cliente.
5. Para verificar cambios, ejecuta `ruff check .` y `pytest` en el backend. En el frontend ejecuta `npm run lint`, `npm test` y `npm run build`. El build genera el manifest y el service worker.

Los tokens de acceso incluyen `user_id`, `gym_id`, `rol` y caducidad. La dependencia `get_current_user` valida la firma y entrega la identidad al backend. El repositorio obtiene el filtro de gimnasio de esa identidad. El módulo identity gestiona el registro, la verificación, el reenvío y el inicio de sesión. El módulo members usa una sesión vinculada al gimnasio para registrar y consultar socios. Las rutas de la API llevan el prefijo `/api`; `/health` también responde en la raíz.

Abre `/registro`, registra el gimnasio y sigue el enlace que aparece en MailHog. Inicia sesión en `/login` para acceder al directorio de socios.

Compose crea `gymdeal_test` al inicializar un volumen nuevo. Con un volumen existente, si la base de pruebas falta, ejecuta `docker compose exec postgres createdb -U gymdeal gymdeal_test`. Las pruebas de integración crean y eliminan su propio esquema dentro de esa base. Puedes indicar otra base de pruebas con `TEST_DATABASE_URL`.

Las entidades de ambos módulos comparten una base declarativa y una cadena de Alembic. El correo usa la instancia SMTP creada en el arranque. El cliente compartido añade el token y conserva la sesión ante un 403.

## Contribuir

Ramas, commits y Pull Requests están descritos en [CONTRIBUTING.md](CONTRIBUTING.md).

## Personal de recepción

El dueño administra las cuentas en `/personal`. Cada gimnasio admite dos recepcionistas activos. Una cuenta nueva exige cambiar la contraseña temporal antes de acceder al directorio de socios. El cambio cierra la sesión y permite entrar con la contraseña nueva.

Desactivar una cuenta revoca las sesiones existentes. Reactivarla permite un nuevo inicio de sesión. Las cuentas conservan su identificador y nombre para mantener las referencias históricas.

La migración `0004` agrega el indicador de cambio de contraseña y la versión de sesión. Ejecuta `alembic upgrade head` antes de iniciar la API tras actualizar el código.

Las pruebas PostgreSQL incluyen el recorrido registro, correo HTML, verificación, inicio de sesión del dueño, creación de recepción, cambio de contraseña temporal, alta de socio y búsqueda. También verifican concurrencia del límite de cuentas y consumo único del enlace.
