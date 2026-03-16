SHELL  := /bin/bash
VENV   := venv
PYTHON := $(VENV)/bin/python3
PIP    := $(VENV)/bin/pip
SCRIPT := $(abspath ai.py)

# Detect user's shell config file
SHELL_RC := $(or $(wildcard $(HOME)/.zshrc), $(HOME)/.bashrc)

.PHONY: help setup venv deps models alias clean nuke index ask search

help: ## Show this help
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | \
		awk 'BEGIN {FS = ":.*?## "}; {printf "  \033[36m%-12s\033[0m %s\n", $$1, $$2}'

# ── Setup ────────────────────────────────────────────────────────────────────

setup: venv deps models alias ## Full setup: venv + deps + models + alias
	@echo ""
	@echo "✅ Setup complete. Reload your shell:"
	@echo "   source $(SHELL_RC)"
	@echo ""
	@echo "Then cd into any project and run:"
	@echo "   ai index"
	@echo "   ai ask \"your question\""

venv: ## Create Python virtual environment
	@test -d $(VENV) || python3 -m venv $(VENV)
	@echo "✅ venv ready"

deps: venv ## Install Python dependencies
	$(PIP) install --upgrade pip -q
	$(PIP) install -r requirements.txt -q
	@echo "✅ Dependencies installed"

models: ## Pull required Ollama models
	@command -v ollama >/dev/null || { echo "❌ Ollama not installed. Get it at https://ollama.com"; exit 1; }
	ollama pull nomic-embed-text
	ollama pull qwen2.5-coder:7b
	@echo "✅ Models pulled"

alias: ## Add 'ai' alias to your shell config
	@if grep -q 'alias ai=' "$(SHELL_RC)" 2>/dev/null; then \
		echo "⚠  alias 'ai' already exists in $(SHELL_RC) — skipping"; \
	else \
		echo 'alias ai="$(abspath $(VENV))/bin/python3 $(SCRIPT)"' >> "$(SHELL_RC)"; \
		echo "✅ Alias added to $(SHELL_RC)"; \
	fi

# ── Usage shortcuts ──────────────────────────────────────────────────────────

index: ## Index the current directory
	$(PYTHON) $(SCRIPT) index

ask: ## Ask a question (usage: make ask Q="your question")
	@test -n "$(Q)" || { echo "Usage: make ask Q=\"your question\""; exit 1; }
	$(PYTHON) $(SCRIPT) ask "$(Q)"

search: ## Search for code (usage: make search Q="your query")
	@test -n "$(Q)" || { echo "Usage: make search Q=\"your query\""; exit 1; }
	$(PYTHON) $(SCRIPT) search "$(Q)"

# ── Cleanup ──────────────────────────────────────────────────────────────────

clean: ## Remove vector DB and embedding cache (keeps venv)
	rm -rf chroma_db .embed_cache.json
	@echo "✅ Index cleaned — run 'ai index' to rebuild"

nuke: clean ## Remove everything (venv + index + cache)
	rm -rf $(VENV)
	@echo "✅ Full cleanup done — run 'make setup' to start over"
