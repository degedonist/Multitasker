.PHONY: install run lint format test test-unit test-integration migrate migrate-run clean

install:
	pip install -r requirements.txt

run:
	docker compose up --build -d

lint:
	ruff check app/

format:
	ruff format app/

test:
	pytest -v app/tests/test_unit/ -m "not integration"
	docker compose -f docker-compose.yml -f docker-compose.test.yml up --build --abort-on-container-exit --exit-code-from test

test-unit:
	pytest -v app/tests/test_unit/

test-integration:
	docker compose -f docker-compose.yml -f docker-compose.test.yml up --build --abort-on-container-exit --exit-code-from test

migrate:
	alembic revision --autogenerate -m "$(message)"

migrate-run:
	alembic upgrade head

clean:
	docker compose down -v
