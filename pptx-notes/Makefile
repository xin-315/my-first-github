.PHONY: up down migrate test integration ingest
DOCKER ?= docker
COMPOSE = $(DOCKER) compose
up:
	$(COMPOSE) up -d --build
down:
	$(COMPOSE) down
migrate:
	$(COMPOSE) exec -T api python -m api.db
test:
	$(COMPOSE) exec -T api python -m pytest -q -c pytest.ini tests
integration:
	@set -eu; project="pptx-notes-test-$$$$"; \
	test_storage=$$(mktemp -d); export NOTES_STORAGE_DIR="$$test_storage"; \
	trap '$(COMPOSE) -p "$$project" down -v; rmdir "$$test_storage"' EXIT; \
	$(COMPOSE) -p "$$project" up -d --wait postgres redis; \
	$(COMPOSE) -p "$$project" run --rm --no-deps -e NOTES_INTEGRATION=1 api python -m pytest -q -s -c pytest.ini tests
ingest:
	@test -n "$(FILE)" || (echo 'Usage: make ingest FILE=/path/to/slides.pptx'; exit 2)
	curl --fail-with-body -sS -F "file=@$(FILE)" "http://127.0.0.1:${NOTES_PORT:-8010}/api/documents"
