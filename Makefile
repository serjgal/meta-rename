.PHONY: install test lint clean man

install:
	pip install -r requirements.txt

test:
	PYTHONPATH=. pytest -v tests/

lint:
	python3 -m mypy src/ || true
	python3 -m black --check src/ || true

man: docs/meta-rename.1.md
	pandoc -s -t man docs/meta-rename.1.md -o docs/meta-rename.1

clean:
	find . -type d -name "__pycache__" -exec rm -rf {} +
	find . -type d -name ".pytest_cache" -exec rm -rf {} +
	find . -type d -name ".mypy_cache" -exec rm -rf {} +
	rm -f docs/meta-rename.1
