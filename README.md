# Credit Approval System (Django + DRF)

This repository contains a Dockerized Django 4.x REST API for a **Credit Approval System** assignment.
Features:
- Django + Django REST Framework
- PostgreSQL as DB (docker-compose)
- Celery + Redis for background ingestion of Excel data (`customer_data.xlsx`, `loan_data.xlsx`)
- Endpoints: `/register`, `/check-eligibility`, `/create-loan`, `/view-loan/<loan_id>`, `/view-loans/<customer_id>`
- Excel ingestion expects files mounted at `/data/customer_data.xlsx` and `/data/loan_data.xlsx` in the compose setup.

## Quick start (local with Docker)

1. Place `customer_data.xlsx` and `loan_data.xlsx` into the `./data` directory (create it).
2. Build and run:
```bash
docker compose up --build
```

3. The API will be available at `http://localhost:8000/api/`

## Notes
- Celery worker ingests the Excel files on startup (background task). Logs will show ingestion steps.
- Adjust env vars in `docker-compose.yml` if needed.
