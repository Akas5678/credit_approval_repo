from django.apps import AppConfig

class LoansConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'loans'

    def ready(self):
        # trigger background ingestion - safe to call, will try to dispatch Celery task
        try:
            from .ready_ingest import trigger_ingest
            trigger_ingest()
        except Exception as e:
            print('Error triggering ingest on startup:', e)
