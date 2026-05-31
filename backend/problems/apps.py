from django.apps import AppConfig


class ProblemsConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'problems'
    verbose_name = 'Problems & Solutions'

    def ready(self):
        """
        Import signals when the app is ready so they are registered
        with Django's event dispatcher.

        This is required — without this line, the signal handlers
        in problems/signals.py would never fire.
        """
        import problems.signals  # noqa
