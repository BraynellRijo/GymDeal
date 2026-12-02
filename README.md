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

## Estructura del repositorio

```
gymdeal/
├── backend/    # API en Python
├── frontend/   # PWA en React
└── .github/    # Plantilla de Pull Request
```

`backend/` y `frontend/` se agregan cuando se inicializa el código base; hoy el repositorio contiene solo la documentación.

## Levantar el proyecto en local

**Requisitos:** Python, Node.js, PostgreSQL y un servidor SMTP de pruebas (MailHog o Mailtrap).

1. Clona el repositorio y entra a la carpeta.
2. Copia `.env.example` a `.env` y completa tus valores. Las credenciales van solo en variables de entorno, nunca en el repositorio.
3. Crea la base de datos local en PostgreSQL y ejecuta las migraciones del backend.
4. Levanta la API y luego la PWA.
5. Apunta el SMTP de pruebas para ver los correos capturados sin enviarlos a personas reales.

Los comandos exactos de cada paso se agregan aquí cuando exista el código base.

## Contribuir

Ramas, commits y Pull Requests están descritos en [CONTRIBUTING.md](CONTRIBUTING.md).
