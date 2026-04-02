# ══════════════════════════════════════════════════════════════
# Indian Document Data Masking Tool — Makefile
# Common commands for development, testing, and deployment
# ══════════════════════════════════════════════════════════════

.PHONY: run test lint format docker-build docker-run clean install

# ── Development ──────────────────────────────────────────────

install: ## Install all dependencies
	pip install -r requirements.txt
	pip install -r requirements-dev.txt

run: ## Run the Streamlit app locally
	streamlit run src/ui/app.py --server.port 8501

# ── Testing & Quality ────────────────────────────────────────

test: ## Run unit tests
	pytest tests/ -v --tb=short

test-cov: ## Run tests with coverage report
	pytest tests/ -v --cov=src --cov-report=html --cov-report=term

lint: ## Run linter
	ruff check src/ tests/

format: ## Auto-format code
	ruff format src/ tests/

typecheck: ## Run type checker
	mypy src/ --ignore-missing-imports

audit: ## Security audit dependencies
	pip-audit --strict

quality: lint typecheck test ## Run all quality checks

# ── Docker ───────────────────────────────────────────────────

docker-build: ## Build Docker image
	docker build -t data-masker:latest .

docker-run: ## Run Docker container
	docker run -p 8501:8501 --name data-masker data-masker:latest

docker-up: ## Start with Docker Compose
	docker compose up --build

docker-down: ## Stop Docker Compose
	docker compose down

# ── Cleanup ──────────────────────────────────────────────────

clean: ## Remove build artifacts and caches
	find . -type d -name __pycache__ -exec rm -rf {} +
	find . -type f -name "*.pyc" -delete
	rm -rf .pytest_cache .mypy_cache htmlcov .coverage
	rm -rf build dist *.egg-info

# ── Help ─────────────────────────────────────────────────────

help: ## Show this help message
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | \
		awk 'BEGIN {FS = ":.*?## "}; {printf "\033[36m%-15s\033[0m %s\n", $$1, $$2}'

.DEFAULT_GOAL := help
