# Guía de contribución

Cómo trabajamos en GymDeal.

## Flujo de ramas

| Rama | Uso |
| --- | --- |
| `main` | Código estable, listo para demo o entrega |
| `develop` | Integración del trabajo en curso |
| `feature/descripcion-corta` | Una rama por funcionalidad (ej. `feature/registro-gimnasio`) |

1. Crea tu rama desde `develop`.
2. Trabaja y haz commits pequeños.
3. Abre un Pull Request hacia `develop`.
4. Tras la revisión, se integra. Lo estable se lleva de `develop` a `main`.

Los cambios entran siempre por Pull Request, no por push directo a `main` ni a `develop`.

## Convención de commits

Formato: `tipo(alcance): descripción en imperativo`.

```
feat(auth): validar correo duplicado al registrar gimnasio
fix(pagos): evitar cobro duplicado con clave de idempotencia
docs(readme): documentar setup local
```

Tipos: `feat`, `fix`, `docs`, `refactor`, `test`, `chore`.

## Pull Requests

- Título claro con lo que cambia: `Registro y búsqueda rápida de socios`.
- Usa la plantilla de `.github/pull_request_template.md`.
- Describe el comportamiento esperado y cómo probarlo.
- Se integra solo después de la revisión.

## Reglas que no se negocian

- Toda consulta y escritura de datos de negocio filtra por `gym_id`.
- Los permisos se validan en el backend (`403`), no solo se ocultan en la interfaz.
- Credenciales y secretos solo en variables de entorno; nunca en el repositorio.
- Pagos, cuentas y turnos no se borran: se anulan o desactivan.
