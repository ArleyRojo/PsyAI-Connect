# Arquitectura — PsyAI Connect

Plataforma web de bienestar emocional que combina un chatbot con IA y la conexión entre pacientes y profesionales de la salud mental. Este documento describe la arquitectura **según el código actual**. Para el detalle de cada área ver también `api.md`, `data-models.md`, `roles-and-permissions.md`, `security.md`, `deployment.md` y `testing.md`.

## 1. Stack

| Capa | Tecnología |
|---|---|
| Backend | Django 5.2, Django REST Framework, django-allauth (login con Google) |
| Base de datos | PostgreSQL 16 (también en pruebas) |
| Frontend | Plantillas Django, Bootstrap 5, JavaScript modular (`static/js/base/`, `static/js/components/`, `static/js/core/` y `static/js/modules/`), CSS por rol |
| IA | Google Gemini (respuestas del chatbot y prediagnóstico), con modelo de respaldo configurable |
| Mensajería | SMTP (correos), WhatsApp vía Twilio (con proveedor `Dummy` para desarrollo) |
| Servidor | Waitress en producción (`--threads=32` en `install/Dockerfile`), Docker multi-stage |
| Pruebas | pytest + pytest-django (`config.settings.test`) |

## 2. Vista general

```mermaid
flowchart LR
    U[Navegador<br/>paciente / profesional / admin] -->|HTTPS| W[Waitress]
    W --> D[Django<br/>middleware → views → services → repositories]
    D --> DB[(PostgreSQL 16)]
    D --> G[Gemini API]
    D --> M[SMTP]
    D --> T[Twilio WhatsApp]
    U -->|Google OAuth| A[allauth]
    A --> D
    D -.->|sondeo periódico| U
```

El cobro de las citas es **manual** (link de cobro configurado por variables de entorno); no hay pasarela de pago integrada.

## 3. Capas

El código suele organizar las operaciones como **URL → vista → servicio → repositorio/modelo → base de datos**. Esta separación es una convención del proyecto, no una regla técnica que impida el acceso directo al ORM:

| Capa | Responsabilidad | Ubicación |
|---|---|---|
| Views | HTTP: permisos por rol, parseo de la petición, respuesta JSON o plantilla | `apps/<app>/views.py` |
| Services | Reglas de negocio, validaciones, transacciones, notificaciones | `apps/<app>/services.py` |
| Repositories | Consultas y escrituras agrupadas cuando el módulo las usa | `apps/<app>/repositories.py` |
| Models | Estructura de los datos y relaciones que Django persiste | `apps/<app>/models.py` |

### Estado real de las capas

La separación no es estricta en todas las aplicaciones. Existen vistas con consultas ORM directas y vistas que llaman repositorios sin pasar por un servicio. Por eso, `repositories.py` no es el único lugar del proyecto que puede leer o modificar la base de datos. Las cifras dependen de la versión del código y no se enumeran aquí.

En general, las vistas gestionan HTTP, los servicios coordinan reglas de negocio y los repositorios reúnen operaciones de persistencia. Los modelos también se consultan directamente desde algunas vistas o servicios.

## 4. Módulos

| App | Responsabilidad | Modelos principales |
|---|---|---|
| `authentication` | Registro, login, recuperación, verificación de correo, seguridad de contraseñas, intentos fallidos | `Login`, `RecoveryTokens`, `EmailVerificationToken`, `IntentosFallidos`, `TOTPDevice`, `ConsentimientoUsuario` |
| `patients` | Perfil, anamnesis, evolución, familiares, solicitud de derechos | `PerfilPaciente`, `Anamnesis`, `EvolucionPaciente`, `Familiar`, `SolicitudDerechos` |
| `professionals` | Perfil profesional, pacientes asignados, diagnósticos, reportes | `PerfilProfesional`, `PacientesProfesional`, `Diagnostico`, `Reportes`, `ProfessionalPaymentInfo` |
| `scheduling` | Citas, disponibilidad, notificaciones y recordatorios | `Citas`, `Disponibilidad`, `Notificaciones` |
| `chatbot` | Conversaciones con IA, prediagnóstico, nivel de riesgo, configuración | `ConversacionesChatbot`, `MensajesChat`, `PrediagnosticoChatbot`, `ChatbotConfig`, `EncuestaChatbot` |
| `billing` | Facturas y sus ítems, correo de factura | `Facturas`, `ItemsFactura` |
| `documents` | Documentos clínicos y autorizaciones | `DocumentosClinicos`, `DocumentosPaciente`, `AutorizacionesDocumento` |
| `admin_panel` | Panel de administración, estadísticas y logs en tiempo real | `AuditoriaAccesos`, `Logs` |
| `core` | Permisos, middleware, WhatsApp, webhooks, utilidades compartidas | `NewsletterSubscriber` |

Comandos de gestión en `apps/*/management/commands/`: `copia_seguridad`, `enviar_recordatorios_cobro`, `limpiar_facturas`, `generar_hash`, `listar_menores`, `normalizar_roles`, `programador`, `probar_whatsapp`, `send_daily_tips`, `enviar_notificaciones_programadas` y `enviar_recordatorios`.

## 5. Cadena de middleware

Orden en `config/settings/base.py`:

1. `SecurityMiddleware`
2. `SessionMiddleware`
3. `CorsMiddleware`
4. `GZipMiddleware`
5. `CommonMiddleware`
6. `CsrfViewMiddleware`
7. `AuthenticationMiddleware`
8. `AccountStatusMiddleware` — comprueba el estado de cuentas con sesión.
9. `InactividadMiddleware` — expira sesiones según la configuración del rol.
10. `MantenimientoMiddleware` — aplica el modo mantenimiento a páginas y APIs.
11. `MessageMiddleware`.
12. `XFrameOptionsMiddleware`.
13. allauth `AccountMiddleware`.
14. `SecurityHeadersMiddleware` — cabeceras de seguridad y CSP.
15. `TelemetryMiddleware` — métricas de peticiones y latencia.
16. `AuditActivityMiddleware` — auditoría de acciones seleccionadas.

## 6. Autenticación y autorización

- **Sesiones en base de datos**, cookie `HttpOnly` y `SameSite=Lax`, duración de 7 días. En producción: cookies `Secure`, HSTS, redirección a HTTPS.
- **Login con correo/contraseña** y con **Google** (allauth).
- **Contraseñas:** las cuentas nuevas usan Argon2id; las cuentas antiguas con SHA-256 siguen pudiendo iniciar sesión.
- **Roles:** paciente, profesional y administrador, aplicados con clases de permisos DRF en `apps/core/permissions.py`: `IsPaciente`, `IsProfesional`, `IsAdmin`, `IsPacienteOrProfesional`, `IsAdminOrProfesional`, `IsOwnerOrStaff`.
- **Protección contra fuerza bruta** con `IntentosFallidos` y límite de intentos en registro y recuperación.

```mermaid
sequenceDiagram
    participant N as Navegador
    participant V as Vista (authentication)
    participant S as AuthService
    participant R as SecurityRepository
    participant DB as PostgreSQL 16
    N->>V: POST /api/login
    V->>S: login_user(datos)
    S->>R: check_brute_force()
    R->>DB: consulta intentos
    S->>DB: busca usuario y verifica hash
    alt credenciales válidas
        S-->>V: usuario
        V-->>N: sesión + cookie
    else inválidas
        S->>R: register_failed_attempt()
        S-->>V: error
        V-->>N: 401
    end
```

## 7. Flujos principales

### Cita y facturación

Crear una cita **no** genera factura. Cuando la profesional confirma la cita se crea, dentro de una transacción, una factura en estado `Pendiente` (`AppointmentService.update_status`, `apps/scheduling/services.py`). El cobro es manual: la profesional adjunta la evidencia del pago con `POST /api/facturas/<id>/confirmar-pago` y la factura pasa a `Pagado`.

```mermaid
sequenceDiagram
    participant P as Paciente
    participant S as AppointmentService
    participant PR as Profesional
    participant B as InvoiceRepository
    P->>S: crear cita
    S-->>P: cita pendiente (sin factura)
    S-->>PR: notificación
    PR->>S: confirmar cita
    S->>B: crear factura Pendiente (si no existe)
    S-->>P: notificación de cita confirmada
    PR->>B: subir evidencia (confirmar-pago)
    B-->>P: factura Pagado + correo
```

### Chatbot y detección de riesgo

El chatbot envía el mensaje a Gemini con un prompt que pide un nivel de riesgo del chat (Alto, Medio, Bajo, Sin riesgo) y prediagnóstico (`bajo`, `moderado`, `alto`, `critico`). Ante ideación suicida o autolesión, la respuesta incluye la línea de crisis configurada (`DEFAULT_CRISIS_PHONE` en `chatbot/services.py`) y se puede enviar un correo de alerta (`emails/alerta_riesgo.html`). El resultado se guarda en `PrediagnosticoChatbot`.

```mermaid
flowchart LR
    M[Mensaje del paciente] --> S[ChatbotService]
    S -->|prompt + historial| G[Gemini]
    G --> S
    S --> R{nivel_riesgo}
    R -->|alto / crítico| C[Respuesta de crisis + alerta por correo]
    R -->|bajo / moderado| N[Respuesta normal]
    S --> DB[(MensajesChat / PrediagnosticoChatbot)]
```

## 8. Tiempo real

El panel de administración y parte del paciente usan **Server-Sent Events** (`StreamingHttpResponse`): `/api/admin/stats/stream` y `/api/admin/logs/stream` (con heartbeat y cierre al desconectar) y el flujo del chatbot.

## 9. Despliegue

```mermaid
flowchart LR
    subgraph Docker
        APP[psyai_app_prod<br/>Waitress + Django] --> DB[(PostgreSQL 16<br/>sin puerto expuesto)]
        SCH[psyai_scheduler_prod<br/>manage.py programador] --> DB
    end
    APP --- V[(volumen uploads_data)]
    APP --- B[(volumen backups_data)]
    PX[Proxy HTTPS<br/>X-Forwarded-Proto] --> APP
```

- Imagen multi-stage con destinos `dev` y `prod` (`install/Dockerfile`); `entrypoint.sh` espera a PostgreSQL (pg_isready), aplica migraciones y arranca.
- Producción: `config.settings.prod`, `DEBUG=0`, PostgreSQL con healthcheck, reinicio automático.
- Salud: `/health/` y `/healthz/`.
- Detalles en `deployment.md`.

## 10. Detalles de implementación

| Tema | Detalle |
|---|---|
| Caché | `LocMemCache`: cada proceso tiene la suya; no se comparte entre workers ni contenedores |
| Concurrencia | Waitress con 32 hilos |
| Cuentas SHA-256 antiguas | Siguen aceptadas; no se migran automáticamente |
| CSP | Permite `'unsafe-inline'` y hay manejadores `onclick` en plantillas |
| 2FA | El módulo de autenticación implementa configuración, confirmación y verificación TOTP; usa `pyotp` y `qrcode` |
| Superusuario de prueba | `admin@psyai.com` se crea solo con `config.settings.dev` |
| Persistencia | Hay acceso ORM en repositorios y también en algunas vistas/servicios; la capa repository no es exclusiva |

### Servicios de ejecución y niveles de riesgo

En Compose, `scheduler` ejecuta `python manage.py programador` para tareas periódicas de recordatorios y respaldos. Waitress sirve Django con 32 hilos. El entorno de pruebas usa PostgreSQL y el superusuario de demostración pertenece solo a settings de desarrollo.

Los niveles que devuelve el chat son **Alto / Medio / Bajo / Sin riesgo**. El prediagnóstico usa los valores `bajo | moderado | alto | critico`; son escalas distintas.
