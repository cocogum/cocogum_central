from django.apps import AppConfig


class CoreConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'core'
    verbose_name = 'Core Central'

    def ready(self):
        # Import para registrar señales de auditoría
        try:
            from . import audit  # noqa: F401
        except Exception:
            # Evitar que un fallo en auditoría bloquee arranque; log opcional
            pass
