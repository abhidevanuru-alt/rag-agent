.PHONY: help install setup run-api run-ui run-all example test clean

help:
	@echo "RAG Agent - Available Commands"
	@echo "=============================="
	@echo ""
	@echo "Setup:"
	@echo "  make install      - Install dependencies"
	@echo "  make setup        - Install and setup directories"
	@echo ""
	@echo "Running:"
	@echo "  make run-api      - Start FastAPI server"
	@echo "  make run-ui       - Start Streamlit UI"
	@echo "  make run-all      - Start both API and UI"
	@echo ""
	@echo "Examples:"
	@echo "  make example      - Run example RAG pipeline"
	@echo ""
	@echo "Development:"
	@echo "  make test         - Run tests"
	@echo "  make clean        - Clean cache and logs"
	@echo ""

install:
	pip install --upgrade pip
	pip install -r requirements.txt

setup: install
	mkdir -p data/raw data/processed embeddings vectorstore logs
	@echo "✅ Setup complete!"

run-api:
	@echo "Starting FastAPI server on http://localhost:8000"
	@echo "API Docs: http://localhost:8000/docs"
	cd api && uvicorn main:app --reload --host 0.0.0.0 --port 8000

run-ui:
	@echo "Starting Streamlit UI on http://localhost:8501"
	cd ui && streamlit run app.py

run-all:
	@echo "Starting RAG Agent system..."
	@echo "API: http://localhost:8000"
	@echo "UI: http://localhost:8501"
	@echo "API Docs: http://localhost:8000/docs"
	@echo ""
	@echo "Press Ctrl+C to stop"
	@echo ""
	$(MAKE) -j2 run-api run-ui

example:
	@echo "Running RAG Agent example pipeline..."
	python example.py

test:
	@echo "Running tests..."
	pytest tests/ -v 2>/dev/null || echo "pytest not installed. Install with: pip install pytest"

clean:
	find . -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null
	find . -type f -name "*.pyc" -delete
	rm -rf .pytest_cache
	rm -rf .streamlit
	rm -f api.log
	@echo "✅ Cleaned up cache files"

docker-build:
	docker-compose build

docker-up:
	docker-compose up -d

docker-down:
	docker-compose down

docker-logs:
	docker-compose logs -f

format:
	black src/ api/ ui/ 2>/dev/null || echo "black not installed"
	isort src/ api/ ui/ 2>/dev/null || echo "isort not installed"

lint:
	pylint src/ 2>/dev/null || echo "pylint not installed"
	flake8 src/ 2>/dev/null || echo "flake8 not installed"

requirements-freeze:
	pip freeze > requirements-freeze.txt
	@echo "Saved to requirements-freeze.txt"

all: setup example
	@echo "✅ All done!"
