BACKEND := backend
VENV ?= $(BACKEND)/.venv
PYTHON := $(abspath $(VENV)/bin/python)
PIP := $(PYTHON) -m pip

CPU_WHEEL_INDEX := https://abetlen.github.io/llama-cpp-python/whl/cpu

.PHONY: install install-dev download-model run format check

$(PYTHON):
	python3.12 -m venv "$(VENV)"

install: $(PYTHON)
	$(PIP) install \
		--extra-index-url "$(CPU_WHEEL_INDEX)" \
		-e "$(BACKEND)"

install-dev: $(PYTHON)
	$(PIP) install \
		--extra-index-url "$(CPU_WHEEL_INDEX)" \
		-e "$(BACKEND)[dev]"

download-model: $(PYTHON)
	$(PYTHON) "$(BACKEND)/scripts/download_model.py"

run: $(PYTHON)
	$(PYTHON) -m local_ai_assistant

format: $(PYTHON)
	cd "$(BACKEND)" && "$(PYTHON)" -m ruff format .

check: $(PYTHON)
	cd "$(BACKEND)" && \
		"$(PYTHON)" -m ruff format --check . && \
		"$(PYTHON)" -m ruff check . && \
		"$(PYTHON)" -m mypy src
