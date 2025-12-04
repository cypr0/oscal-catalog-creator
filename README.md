# OSCAL Catalog Creator

This repository contains a minimal toolchain for turning a structured Markdown source file into an OSCAL catalog (XML + JSON) and validating the generated JSON against the official schema. It is intentionally lightweight so you can fork it, add your own security requirements, and keep OSCAL artifacts in sync with human-readable documentation.

## Repository layout

| Path | Purpose |
| --- | --- |
| `md/catalog.md` | Sample Markdown catalog (German text) that demonstrates the expected section structure. Duplicate or adapt it for your own catalogs. |
| `scripts/md2oscal_catalog.py` | Main converter from Markdown to OSCAL XML/JSON. |
| `scripts/validate_catalog_json.py` | Helper that validates a generated JSON catalog using `jsonschema`. |
| `oscal/` | Output directory for generated `*.xml` and `*.json` files. |
| `schemes/` | Contains `oscal_catalog_schema.json` (and XSD) used for validation. |
| `requirements.txt` | Python dependencies (`PyYAML`, `jsonschema`). |

## Getting started

1. **Install dependencies**
   ```fish
   python -m venv .venv
   source .venv/bin/activate
   pip install -r requirements.txt
   ```
2. **Inspect the sample catalog** in `md/catalog.md`. It demonstrates all supported constructs (frontmatter metadata, roles, parties, responsibilities, groups, controls, back-matter resources).
3. **Convert Markdown to OSCAL**
   ```fish
   python scripts/md2oscal_catalog.py           # uses md/catalog.md → oscal/catalog.{xml,json}
   python scripts/md2oscal_catalog.py my-cat    # uses md/my-cat.md → oscal/my-cat.{xml,json}
   ```
4. **Validate the JSON output**
   ```fish
   python scripts/validate_catalog_json.py                     # validates oscal/catalog.json
   python scripts/validate_catalog_json.py schema.json file.json  # optional custom paths
   ```

## How `md2oscal_catalog.py` works

- **Frontmatter parsing**: Reads YAML metadata at the beginning of the Markdown file. Supported keys: `title`, `version`, `oscal_version`, `published`, `last_modified`, `catalog_uuid`. Missing values are simply omitted in the OSCAL output; `catalog_uuid` is auto-generated when absent.
- **Section-driven parsing**: The script expects German H2 headings in the sample order (`## Rollen`, `## Parteien`, `## Verantwortlichkeiten`, `## Back-matter`, `## Gruppen und Kontrollen`). Subsections under each H2 must follow the documented patterns (e.g., `### ROLE-ID` with `Title:` and `Description:` lines). Deviating headings or free-form text are ignored.
- **Group & control hierarchy**: H3/H4 headings define groups (`### [ID] Title`, `#### [ID] Title`), H5 headings define controls (`##### CONTROL-ID`). Controls inherit the closest preceding group/sub-group. Each control supports properties such as `Title`, `Class`, `Status`, `Assessment-Method`, `Reference`, `Related`, and optional parts `###### Statement` / `###### Guidance`.
- **Validation rules**: A control that is not marked `Status: withdrawn` must provide a `Statement`; missing data raises an exception before files are written.
- **Output**: The script writes `oscal/<name>.xml` using `xml.etree.ElementTree` and `oscal/<name>.json` via `json.dump`. Both outputs reuse the same catalog UUID to keep XML/JSON aligned.

## Known limitations

- **Fixed heading vocabulary**: Parsing relies on German section names from the sample file. Renaming headings or reordering sections requires adapting the script.
- **Minimal Markdown support**: Only simple `Title:`, `Description:`, etc., key-value lines are parsed. Inline Markdown formatting, tables, or nested lists are not interpreted and will be exported as plain text.
- **Single-depth parts**: Controls only handle `statement`, `guidance`, and an `assessment-method` wrapper. Parameter definitions, deeper part nesting, or OSCAL `param` objects are not covered.
- **Two-layer group hierarchy**: The parser supports one top-level group (`###`) with an optional single nested subgroup (`####`). Additional nesting levels require code changes in `md2oscal_catalog.py`.
- **No automatic schema updates**: The bundled `oscal_catalog_schema.json` may lag behind newer OSCAL releases. Update it manually if you need stricter validation.
- **UUID handling**: Party UUIDs are auto-generated when omitted, but the script does not persist them back into Markdown. Regenerating the same catalog may therefore produce different UUIDs unless you record them in the source file.

## Sample: `md/catalog.md`

The provided sample catalog (`Beispiel-Informationssicherheitskatalog`) showcases:

- Metadata frontmatter for publishing information.
- Roles, parties, and cross-referenced responsibilities.
- Multiple control families (`ORG`, `TECH`) with nested categories.
- Practical controls covering management, operational, and technical safeguards.
- A withdrawn control (`TECH-NET-1`) to demonstrate handling of legacy requirements.
- Back-matter resources that are exported as OSCAL resources with `rlink` references.

Use this file as a blueprint for authoring your own catalog: copy it, translate headings as needed (while keeping identifiers stable), and replace the prose with your organization’s content.

## Validation helper

`scripts/validate_catalog_json.py` loads the JSON schema, relaxes unsupported Unicode `pattern` expressions so that Pythons `re` module does not fail, inlines the catalog definition, and runs Draft-07 validation. It prints a ✅/❌ summary and enumerates any schema violations. Run it whenever you change the converter or hand-edit JSON output.

## GitHub workflow

The repository ships with `.github/workflows/oscal-catalog.yml`, a CI workflow that automatically:

1. Installs dependencies and converts `md/catalog.md` into OSCAL XML/JSON.
2. Validates the XML via `xmllint` against `schemes/oscal_catalog_schema.xsd` and the JSON via `scripts/validate_catalog_json.py`.
3. Fails the job when generated files in `oscal/` are out of sync with what is committed, reminding contributors to regenerate outputs locally.

This automation ensures every pull request keeps Markdown, converter, and generated OSCAL artifacts consistent.

## Contributing & license

- Read `CONTRIBUTING.md` for the full development workflow, coding guidelines, and validation expectations.
- Extend `md2oscal_catalog.py` if you need additional OSCAL features (params, control objectives, profiles, etc.). Keep the Markdown structure strict to avoid parsing regressions.
- When updating dependencies, adjust `requirements.txt` and document the change here. The GitHub workflow ensures OSCAL outputs remain committed.
- The project is distributed under the MIT License (see `LICENSE`).

Enjoy creating OSCAL catalogs from clean Markdown sources!
