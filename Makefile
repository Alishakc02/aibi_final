install:
	uv sync --extra dev
run:
	uv run python -m aibi.main
test:
	uv run pytest

docker-up:
	docker compose up --build
docker-down:
	docker compose down
docker-user:
	docker compose exec backend uv run python -m aibi.create_user $(NAME) --role admin

docker-monitor:
	docker compose --profile monitoring up --build
