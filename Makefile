#!make

.HELP: reqs  ## Upgrade requirements including pre-commit
reqs:
	pre-commit autoupdate
	bash ./scripts/compile_requirements.sh
	scripts/include_pyproject_requirements.py requirements.in
	uv pip install -r requirements.dev.txt

.HELP: version  ## Show the current version
version:
	@python -c "from hrcomparison.__about__ import __version__; print(__version__)"

.HELP: ver-release  ## Release the current commit as the next major version (DRY_RUN=1 only previews)
ver-release:
	python scripts/release.py release $(if $(DRY_RUN),--dry-run)

.HELP: ver-feature  ## Release the current commit as the next minor version (DRY_RUN=1 only previews)
ver-feature:
	python scripts/release.py feature $(if $(DRY_RUN),--dry-run)

.HELP: ver-bug  ## Release the current commit as the next patch version (DRY_RUN=1 only previews)
ver-bug:
	python scripts/release.py bug $(if $(DRY_RUN),--dry-run)

.HELP: help  ## Display this message
help:
	@grep -E \
		'^.HELP: .*?## .*$$' $(MAKEFILE_LIST) | \
		sort | \
		awk 'BEGIN {FS = ".HELP: |## "}; {printf "\033[36m%-19s\033[0m %s\n", $$2, $$3}'
