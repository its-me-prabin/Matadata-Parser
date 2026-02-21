.PHONY: help build up down logs shell-backend shell-db migrate superuser worker-logs flower clean reset

help:
	@echo ""
	@echo "  PDF Extractor — Dev Commands"
	@echo "────────────────────────────────────────"
	@echo "  make build       Build all Docker images"
	@echo "  make up          Start all services"
	@echo "  make down        Stop all services"
	@echo "  make logs        Follow all service logs"
	@echo "  make migrate     Run Django migrations"
	@echo "  make superuser   Create Django admin user"
	@echo "  make shell       Django shell"
	@echo "  make worker-logs Follow Celery worker logs"
	@echo "  make flower      Open Celery monitoring"
	@echo "  make clean       Remove containers + volumes"
	@echo "  make reset       Full reset (DELETES ALL DATA)"
	@echo ""

build:
	docker-compose build

up:
	docker-compose up -d
	@echo ""
	@echo "  ✓ Services started"
	@echo "  Frontend : http://localhost"
	@echo "  API      : http://localhost/api/"
	@echo "  Admin    : http://localhost/api/admin/"
	@echo "  Flower   : http://localhost:5555"
	@echo ""

down:
	docker-compose down

logs:
	docker-compose logs -f

migrate:
	docker-compose exec backend python manage.py migrate

superuser:
	docker-compose exec backend python manage.py createsuperuser

shell:
	docker-compose exec backend python manage.py shell

shell-db:
	docker-compose exec db psql -U pdfuser -d pdfextract

worker-logs:
	docker-compose logs -f worker

flower:
	open http://localhost:5555 || xdg-open http://localhost:5555

clean:
	docker-compose down --remove-orphans

reset:
	@echo "WARNING: This will delete ALL data. Press Ctrl-C to cancel, Enter to continue."
	@read confirm
	docker-compose down -v --remove-orphans
	docker-compose build --no-cache
	docker-compose up -d
