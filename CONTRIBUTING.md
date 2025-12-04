# Contributing to OSCAL Catalog Creator

Thanks for considering a contribution! This project converts structured Markdown catalogs into OSCAL XML/JSON artifacts. To keep the workflow reliable, please follow the steps below when opening an issue or pull request.

## Prerequisites

- Python 3.11 (CI uses the same version).
- `pip install -r requirements.txt` inside a virtual environment (`python -m venv .venv && source .venv/bin/activate`).
- Optional: `xmllint` (from `libxml2-utils`) for local XML validation.

## Workflow overview

1. Fork the repository and create a feature branch.
2. Keep commits focused; reference related issues when possible.
3. Run the converter and validators locally:
   ```fish
   python scripts/md2oscal_catalog.py <catalog-name-or-default>
   xmllint --noout --schema schemes/oscal_catalog_schema.xsd oscal/<catalog>.xml
   python scripts/validate_catalog_json.py
   ```
4. Ensure generated files in `oscal/` are committed. The GitHub workflow fails if outputs drift from Markdown.
5. Open a pull request. The CI pipeline regenerates the catalog, validates XML/JSON, and checks for uncommitted artifacts.

## Coding guidelines

- Stick to the existing Python style (PEP 8, type-friendly naming). Use f-strings and helper functions to keep parsing logic readable.
- Prefer standard-library modules unless a dependency already exists in `requirements.txt`.
- Update or add docstrings when touching parser behavior.
- Add tests or sample Markdown snippets when introducing new structures.

## Documentation

- Update `README.md` for user-facing changes (new features, limitations, workflows).
- Document parser expectations inside `md/catalog.md` or add new sample files when needed.
- For schema updates, mention the source/version in commit messages.

## Issues & feature requests

- Use GitHub Issues to report bugs, request new Markdown constructs, or propose automation enhancements.
- Include steps to reproduce, relevant Markdown excerpts, and expected vs. actual OSCAL output.

Thanks for helping improve the OSCAL Catalog Creator! Your contributions keep Markdown and OSCAL artifacts aligned for everyone.
