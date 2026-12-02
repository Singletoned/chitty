.PHONY: install check test format build release mutate

# Keep every checkout self-contained: direnv may export a shared environment,
# but `make` always creates and uses this worktree's disposable `.venv`.
export UV_PROJECT_ENVIRONMENT := $(CURDIR)/.venv
export VIRTUAL_ENV := $(UV_PROJECT_ENVIRONMENT)
export PATH := $(VIRTUAL_ENV)/bin:$(PATH)

install: ## install Python and node dev dependencies
	uv sync --all-extras
	npm ci

# The formatter tests need the pinned prettier; install it on first use so a
# fresh worktree's `make check` works without a separate `make install`.
node_modules/.bin/prettier: package-lock.json
	npm ci
	touch $@

check: node_modules/.bin/prettier ## lint, type-check and run the tests
	@if test -L "$(CURDIR)/.venv"; then echo '.venv is a symlink; run `rm .venv`, then `make install`' >&2; exit 1; fi
	! git grep -nE '^(<<<<<<< |>>>>>>> |=======$$)'
	uv sync --all-extras --quiet
	uv run ruff format --check .
	uv run ruff check --no-fix .
	uv run pyright
	tree=$$(sh scripts/tree_hash.sh) && TEST_TIER=check uv run pytest -q -n auto tests --junitxml="$$(git rev-parse --path-format=absolute --git-common-dir)/chitty/test-runs/$$(date -u +%Y%m%dT%H%M%SZ)-check-$$(git rev-parse --short HEAD)-$$tree.xml"

test: node_modules/.bin/prettier ## run every test, drawing new random property-test examples
	tree=$$(sh scripts/tree_hash.sh) && COVERAGE_ROOT=$(CURDIR) TEST_TIER=thorough uv run coverage run -m pytest -q -n auto tests --junitxml="$$(git rev-parse --path-format=absolute --git-common-dir)/chitty/test-runs/$$(date -u +%Y%m%dT%H%M%SZ)-thorough-$$(git rev-parse --short HEAD)-$$tree.xml"
	uv run coverage combine -q
	uv run coverage report
	uv run coverage html -q -d tmp/coverage

mutate: ## mutation-test main in a temporary worktree; write a report to tmp/mutate/
	uv run python scripts/mutate.py

format: ## format and auto-fix Python code
	uv run ruff check --exit-zero .
	uv run ruff format .

build: ## build the sdist and wheel into dist/
	rm -rf dist
	uv build

release: ## release from a temporary worktree, wait for PyPI, install it as the global chitty
	sh scripts/release.sh
