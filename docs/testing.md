# Pruebas

Configuración y ejecución de la suite automatizada de PsyAI Connect.

## Configuración

`pytest.ini` define `DJANGO_SETTINGS_MODULE = config.settings.test`, descubre `tests.py` y `test_*.py`, registra el marcador `integration` y usa `--tb=short -q`.

`config/settings/test.py` hereda de `config.settings.dev` y sustituye la conexión por PostgreSQL (por defecto `psyai_connect_test`, localhost:5432). Desactiva las clases y tasas de throttling de DRF y pone `RATELIMIT_ENABLE = False`. No usa SQLite ni un hasher MD5.

## Organización observada

Las pruebas están junto a las aplicaciones en `apps/*/tests/` y también en `tests/` en la raíz del proyecto. Entre ellas hay pruebas de repositorios, servicios, vistas y flujos integrales:

```text
apps/
├── admin_panel/tests/ (test_catalogo_roles, test_mantenimiento, test_politicas,
│   test_repositories, test_resumen_dashboard, test_seguridad, test_services, test_views)
├── authentication/tests/ (test_repositories, test_services, test_views)
├── billing/tests/ (test_limpiar_facturas, test_new_flow, test_recordatorios_cobro)
├── chatbot/tests/ (test_repositories, test_services, test_views)
├── core/tests/ (test_arquitectura, test_classes, test_config_pago, test_notificacion_prueba,
│   test_notifier_preferences, test_permissions, test_serve_pages, test_whatsapp)
├── documents/tests/ (test_repositories, test_services, test_views)
├── patients/tests/ (test_anamnesis, test_cita_factura_notificaciones, test_mis_datos,
│   test_notificaciones, test_repositories, test_services, test_views)
├── professionals/tests/ (test_asignaciones, test_consejos, test_deleted_reports_endpoint,
│   test_repositories, test_services, test_views)
└── scheduling/tests/ (test_calificaciones, test_repositories, test_services, test_views)
tests/
```

El número de pruebas cambia con el código; ejecuta `pytest --collect-only -q` para ver cuántas detecta la versión actual.

## Ejecución local

```bash
# Usa PostgreSQL disponible y las variables DB_* adecuadas
$env:DJANGO_SETTINGS_MODULE = "config.settings.test"
pytest

# Solo pruebas no marcadas como integración
pytest -m "not integration"

# Un módulo
pytest apps/chatbot/tests/ -v
```

## Integración continua

El workflow `.github/workflows/ci.yml` se llama **PR checks**. Usa Python 3.13 y el servicio `postgres:16-alpine`; ejecuta `python manage.py check` y `pytest`. No tiene paso de Codecov ni divide la suite en un bloque separado de integración.

## Convenciones

Las pruebas de cada aplicación viven bajo su carpeta `tests/`; pytest-django prepara Django y usa la base configurada en `config/settings/test.py`. El marcador `integration` identifica las pruebas que el proyecto separa como integrales.

## Ver también

- [Despliegue](deployment.md)
- [Arquitectura](architecture.md)
- [Modelos de datos](data-models.md)
