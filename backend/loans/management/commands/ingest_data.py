from django.core.management.base import BaseCommand
from loans.tasks import ingest_excel_files

class Command(BaseCommand):
    help = 'Ingest customer_data.xlsx and loan_data.xlsx from /data via Celery task'

    def handle(self, *args, **kwargs):
        ingest_excel_files.delay()
        self.stdout.write(self.style.SUCCESS('Triggered ingestion task'))
