#!/usr/bin/env python3
import json
import sys
from pathlib import Path

from jsonschema import Draft7Validator  # Schema ist Draft-07


def scrub_patterns(schema_fragment):
    """
    Entfernt/entschärft pattern-Constraints mit \p{...},
    die Python re nicht versteht, damit jsonschema nicht crasht.
    """
    if isinstance(schema_fragment, dict):
        # pattern-Feld prüfen
        pat = schema_fragment.get("pattern")
        if isinstance(pat, str) and r"\p{" in pat:
            # Problematisches Pattern entschärfen (alles erlauben)
            schema_fragment["pattern"] = ".*"

        # rekursiv über alle Values
        for v in schema_fragment.values():
            scrub_patterns(v)

    elif isinstance(schema_fragment, list):
        for item in schema_fragment:
            scrub_patterns(item)


def inline_catalog_definition(schema: dict):
    """
    Ersetzt im Schema das $ref auf '#assembly_oscal-catalog_catalog'
    durch die tatsächliche Definition, um Anchor-Probleme zu vermeiden.
    """
    defs = schema.get("definitions", {})
    cat_def = defs.get("oscal-catalog-oscal-catalog:catalog")
    if not cat_def:
        return

    props = schema.setdefault("properties", {})
    catalog_prop = props.get("catalog")

    if isinstance(catalog_prop, dict) and catalog_prop.get("$ref") == "#assembly_oscal-catalog_catalog":
        # $ref durch die Definition ersetzen (Shallow-Copy, damit wir $id etc. nicht verlieren)
        props["catalog"] = dict(cat_def)


def main():
    repo_root = Path(__file__).resolve().parent.parent

    # Standard-Pfade
    schema_path = repo_root / "schemes" / "oscal_catalog_schema.json"
    data_path = repo_root / "oscal" / "catalog.json"

    # Optional: Schema/Datei per Argument überschreiben
    if len(sys.argv) > 1:
        schema_path = Path(sys.argv[1])
    if len(sys.argv) > 2:
        data_path = Path(sys.argv[2])

    if not schema_path.is_file():
        print(f"Schema-Datei nicht gefunden: {schema_path}")
        sys.exit(1)
    if not data_path.is_file():
        print(f"Katalog-JSON nicht gefunden: {data_path}")
        sys.exit(1)

    print(f"Verwende Schema: {schema_path}")
    print(f"Validiere Datei: {data_path}")

    with schema_path.open(encoding="utf-8") as f:
        schema = json.load(f)
    with data_path.open(encoding="utf-8") as f:
        data = json.load(f)

    # Problematische pattern-Regex im Schema entschärfen
    scrub_patterns(schema)

    # $ref auf '#assembly_oscal-catalog_catalog' inline ersetzen
    inline_catalog_definition(schema)

    # Validator für Draft-07 verwenden
    validator = Draft7Validator(schema)

    errors = sorted(validator.iter_errors(data), key=lambda e: e.path)

    if not errors:
        print("✅ JSON ist gemäß oscal_catalog_schema.json (mit vereinfachten pattern-Checks) gültig.")
        sys.exit(0)

    print(f"❌ {len(errors)} Validierungsfehler gefunden:\n")
    for err in errors:
        path = "/".join(map(str, err.path)) or "(root)"
        print(f"- Pfad: {path}")
        print(f"  Fehler: {err.message}")
        print()
    sys.exit(1)


if __name__ == "__main__":
    main()