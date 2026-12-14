install:
	uv sync --extra dev
run:
	uv run python -m aibi.main
test:
	uv run pytest
