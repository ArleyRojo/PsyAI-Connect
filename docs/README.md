# Documentación Técnica de PsyAI Connect

> **Índice de la carpeta `docs/`** — Aquí vive toda la documentación técnica detallada del proyecto.
> El archivo `README.md` en la **raíz del repositorio** sigue siendo la puerta de entrada general (visión general, instalación rápida, stack tecnológico). La referencia completa de la API y las demás guías están en esta carpeta.

---

## Tabla de contenidos

| Documento | Descripción |
|-----------|-------------|
| [`api.md`](api.md) | Rutas REST agrupadas por módulo, con métodos, acceso y formatos de datos descritos a partir de las URL y vistas actuales. |
| [`security.md`](security.md) | Controles de sesión, permisos, contraseñas, CSRF, archivos, cabeceras y protecciones configuradas en el código. |
| [`data-models.md`](data-models.md) | **Modelo de datos del proyecto**: modelos principales por app (`Register`, `PerfilPaciente`, `PerfilProfesional`, `Citas`, `Facturas`, `Documentos`, `ConversacionesChatbot`, etc.), campos clave, relaciones (FK, M2M) y diagrama entidad-relación en Mermaid. |
| [`roles-and-permissions.md`](roles-and-permissions.md) | Roles de la aplicación, permisos reutilizables y acceso a funciones y endpoints por rol. |
| [`frontend.md`](frontend.md) | **Organización del frontend**: estructura de `static/js/` (`core/shared/`, `modules/<rol>/`, `base/`), carga de scripts en templates (`templates/base/partials/scripts.html`), sistema de notificaciones `PsyAIAlerts`, tema claro/oscuro (`theme.js`, variables CSS en `theme.css`), convenciones de nombres. |
| [`chatbot-ai.md`](chatbot-ai.md) | **Chatbot con Google Gemini**: flujo `enviarMensaje` → `/api/chatbot/enviar` → `services.py`, rotación de API keys, detección de riesgo emocional (alto/medio/bajo) en `services.py`, plantilla de alerta `alerta_riesgo.html`. Aclara que es triaje/apoyo, no sustituto de atención profesional. |
| [`deployment.md`](deployment.md) | **Despliegue con Docker**: `Dockerfile` multi-stage, `docker-compose.yml` (dev) vs `docker-compose.prod.yml` (prod), `entrypoint.sh`, variables de entorno (`.env`, `config/settings/base.py` y `prod.py`), diferencias clave `dev.py` vs `prod.py`. |
| [`testing.md`](testing.md) | Configuración de pytest, base de datos de pruebas y ubicación de las pruebas automatizadas. |
| [`integrations.md`](integrations.md) | **Integraciones externas**: Gemini IA, Twilio WhatsApp, Google OAuth (allauth), correo SMTP, pagos manuales con evidencia y boletín informativo. |

---

## Convenciones de esta documentación

- **Todo en español**, tono directo y técnico.
- Rutas de archivo reales (`apps/authentication/models.py`, `static/js/core/shared/alerts.js`, etc.).
- Nombres reales de modelos, campos, endpoints y funciones.
- Diagramas Mermaid donde aporten claridad.
- Al final de cada documento: sección **"Ver también"** con enlaces cruzados.

---

## Cómo contribuir a la documentación

1. Edita el archivo `.md` correspondiente en `docs/`.
2. Usa nombres reales de archivos, clases y funciones tal como aparecen en el código.
3. Actualiza la tabla de contenidos de este `docs/README.md` si añades un nuevo documento.
4. Mantén la sección **"Ver también"** actualizada con enlaces cruzados relevantes.

---

El README de la raíz ofrece una presentación e instrucciones rápidas; los documentos de esta carpeta describen áreas técnicas específicas.
