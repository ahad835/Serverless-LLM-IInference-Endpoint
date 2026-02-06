.PHONY: install test lint security deploy destroy clean help

help: ## Show this help message
	@echo 'Usage: make [target]'
	@echo ''
	@echo 'Available targets:'
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | awk 'BEGIN {FS = ":.*?## "}; {printf "  %-15s %s\n", $$1, $$2}'

install: ## Install all dependencies
	pip install -r requirements.txt
	npm install -g aws-cdk

test: ## Run unit tests
	pytest tests/ -v --cov=lambda --cov-report=term --cov-report=html

test-fast: ## Run tests without coverage
	pytest tests/ -v

lint: ## Run linting checks
	flake8 lambda/ --max-line-length=120
	flake8 infrastructure/ --max-line-length=120

security: ## Run security scan
	bandit -r lambda/ -ll

check: lint security test ## Run all quality checks

cdk-bootstrap: ## Bootstrap CDK (first time only)
	cd infrastructure && cdk bootstrap

deploy: ## Deploy to AWS
	cd infrastructure && cdk deploy

deploy-mock: ## Deploy in mock mode (no Bedrock)
	cd infrastructure && cdk deploy --context mock_mode=true

diff: ## Show deployment diff
	cd infrastructure && cdk diff

destroy: ## Destroy AWS resources
	cd infrastructure && cdk destroy

synth: ## Synthesize CloudFormation template
	cd infrastructure && cdk synth

clean: ## Clean build artifacts
	find . -type d -name __pycache__ -exec rm -rf {} +
	find . -type f -name "*.pyc" -delete
	find . -type d -name "*.egg-info" -exec rm -rf {} +
	rm -rf .pytest_cache htmlcov .coverage
	rm -rf infrastructure/cdk.out

local-test: ## Test Lambda locally (requires SAM)
	sam local invoke -t infrastructure/cdk.out/ServerlessLlmStack.template.json

format: ## Format code with black
	black lambda/ infrastructure/ tests/

watch: ## Watch for changes and deploy
	cd infrastructure && cdk watch
