from django.apps import AppConfig


class NotificationsConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'notifications'
    verbose_name = 'Notifications'

    def ready(self):
        """
        Import signals when the app is ready so they are registered
        with Django's event dispatcher.
        """
        import notifications.signals  # noqa
