.PHONY: help dev prod build-dev build-prod logs-dev logs-prod stop-dev stop-prod migrate-dev migrate-prod clean

# Default target
help:
	@echo "Available commands:"
	@echo "  dev         - Start development environment"
	@echo "  prod        - Start production environment"
	@echo "  build-dev   - Build development environment"
	@echo "  build-prod  - Build production environment"
	@echo "  logs-dev    - View development logs"
	@echo "  logs-prod   - View production logs"
	@echo "  stop-dev    - Stop development environment"
	@echo "  stop-prod   - Stop production environment"
	@echo "  migrate-dev - Run database migrations in development"
	@echo "  migrate-prod- Run database migrations in production"
	@echo "  clean       - Remove all containers and volumes"

# Development commands
dev:
	docker-compose -f docker-compose.dev.yml up

build-dev:
	docker-compose -f docker-compose.dev.yml up --build

logs-dev:
	docker-compose -f docker-compose.dev.yml logs -f

stop-dev:
	docker-compose -f docker-compose.dev.yml down

migrate-dev:
	docker-compose -f docker-compose.dev.yml exec api alembic upgrade head

# Production commands
prod:
	docker-compose -f docker-compose.prod.yml up

build-prod:
	docker-compose -f docker-compose.prod.yml up --build

logs-prod:
	docker-compose -f docker-compose.prod.yml logs -f

stop-prod:
	docker-compose -f docker-compose.prod.yml down

migrate-prod:
	docker-compose -f docker-compose.prod.yml exec api alembic upgrade head

# Cleanup
clean:
	docker-compose -f docker-compose.dev.yml down -v
	docker-compose -f docker-compose.prod.yml down -v
	docker system prune -f