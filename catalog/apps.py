from django.apps import AppConfig

class CatalogConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "catalog"
    verbose_name = "内容与询盘"

    def ready(self):
        from .signals import connect_media_cleanup
        connect_media_cleanup()
