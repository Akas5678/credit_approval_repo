# This module will be imported on app ready from apps.py if desired.
from .tasks import ingest_excel_files
def trigger_ingest():
    try:
        ingest_excel_files.delay()
    except Exception as e:
        print('Could not trigger ingest task:', e)
