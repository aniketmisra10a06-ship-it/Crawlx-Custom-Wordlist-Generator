.PHONY: install lint test demo docs-images clean

install:
	pip install -e ".[dev]"

lint:
	ruff check .
	ruff format --check .

test:
	python -m pytest -q

demo:
	crawlx demo --out demo-output/

docs-images:
	python scripts/render_docs.py

clean:
	rm -rf .pytest_cache .ruff_cache build dist *.egg-info demo-output crawlx-output report
