.PHONY: help init up down logs ps clean test lint format migrate alembic shell

# Default target
help:
	@echo "AI Revision Platform - Development Commands"
	@echo ""
	@echo "  make init            Initialize the development environment"
	@echo "  make up              Start all services in detached mode"
	@echo "  make down            Stop and remove all containers"
	@echo "  make logs            View logs from all services"
	@echo "  make ps              List all running containers"
	@echo "  make clean           Remove all containers, networks, and volumes"
	@echo "  make test            Run tests"
	@echo "  make lint            Run code linters"
	@echo "  make format          Format code using Black and isort"
	@echo "  make migrate         Run database migrations"
	@echo "  make shell           Open a shell in the backend container"

# Initialize the development environment
init:
	@echo "Copying .env.example to .env..."
	@if [ ! -f .env ]; then \
		cp .env.example .env; \
		echo "Please update the .env file with your configuration"; \
	else \
		echo ".env file already exists, skipping..."; \
	fi
	@echo "Initialization complete!"

# Start all services
up:
	docker-compose up -d --build

# Stop and remove all containers
down:
	docker-compose down

# View logs from all services
logs:
	docker-compose logs -f

# List all running containers
ps:
	docker-compose ps

# Remove all containers, networks, and volumes
clean: down
	docker-compose down -v --remove-orphans
	rm -rf data/ || true

# Run tests
test:
	docker-compose exec backend pytest tests/ -v --cov=app --cov-report=term-missing

# Run code linters
lint:
	docker-compose exec backend black --check app tests
	docker-compose exec backend isort --check-only app tests
	docker-compose exec backend flake8 app tests
	docker-compose exec backend mypy app

# Format code
format:
	docker-compose exec backend black app tests
	docker-compose exec backend isort app tests

# Run database migrations
migrate:
	docker-compose exec backend alembic upgrade head

# Open a shell in the backend container
shell:
	docker-compose exec backend bash

# Show help by default
default: help
