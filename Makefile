.PHONY: help build up down restart logs clean test migrate shell db-shell

help: ## Show this help message
	@echo 'Usage: make [target]'
	@echo ''
	@echo 'Available targets:'
	@awk 'BEGIN {FS = ":.*?## "} /^[a-zA-Z_-]+:.*?## / {printf "  %-15s %s\n", $$1, $$2}' $(MAKEFILE_LIST)

build: ## Build all containers
	docker-compose build

up: ## Start all services
	docker-compose up -d
	@echo "Services started!"
	@echo "Frontend: http://localhost:8501"
	@echo "API: http://localhost:8000"
	@echo "API Docs: http://localhost:8000/docs"

down: ## Stop all services
	docker-compose down

restart: ## Restart all services
	docker-compose restart

logs: ## View logs from all services
	docker-compose logs -f

logs-backend: ## View backend logs
	docker-compose logs -f backend

logs-worker: ## View celery worker logs
	docker-compose logs -f celery_worker

clean: ## Stop and remove all containers, networks, and volumes
	docker-compose down -v
	@echo "All containers, networks, and volumes removed"

test: ## Run tests
	docker-compose exec backend pytest

migrate: ## Run database migrations
	docker-compose exec backend alembic upgrade head

migrate-create: ## Create new migration (usage: make migrate-create MESSAGE="your message")
	docker-compose exec backend alembic revision --autogenerate -m "$(MESSAGE)"

shell: ## Access backend shell
	docker-compose exec backend bash

db-shell: ## Access database shell
	docker-compose exec postgres psql -U knowledge_user -d knowledge_db

setup: ## Initial setup (build, start, migrate)
	@echo "Setting up project..."
	@if [ ! -f .env ]; then \
		echo "Creating .env file from .env.example..."; \
		cp .env.example .env; \
		echo "⚠️  Please edit .env and add your API keys!"; \
	fi
	docker-compose build
	docker-compose up -d
	@echo "Waiting for services to start..."
	@sleep 10
	docker-compose exec backend alembic upgrade head
	@echo "✅ Setup complete!"
	@echo "Frontend: http://localhost:8501"
	@echo "API: http://localhost:8000/docs"

dev: ## Start services and follow logs
	docker-compose up --build

status: ## Show status of all services
	docker-compose ps

rebuild: ## Rebuild and restart all services
	docker-compose down
	docker-compose build --no-cache
	docker-compose up -d