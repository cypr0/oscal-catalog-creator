#!/usr/bin/env python3
import re
import sys
import uuid
import json
from pathlib import Path

import yaml
from xml.etree import ElementTree as ET

# XML-Namespaces
OSCAL_NS = "http://csrc.nist.gov/ns/oscal/1.0"
RMF_NS = "http://csrc.nist.gov/ns/rmf"

ET.register_namespace("", OSCAL_NS)      # Default-Namespace
ET.register_namespace("rmf", RMF_NS)     # RMF-Namespace (für JSON, in XML nur als @ns-Wert)


def parse_frontmatter(text: str):
    """YAML-Frontmatter am Anfang der Datei parsen."""
    if not text.startswith("---\n"):
        return {}, text
    parts = text.split("\n---\n", 1)
    if len(parts) != 2:
        return {}, text
    fm_raw = parts[0][4:]  # nach '---\n'
    body = parts[1]
    meta = yaml.safe_load(fm_raw) or {}
    return meta, body


def iter_headings(lines):
    """Alle Markdown-Überschriften (1–6) liefern: (index, level, text)."""
    for i, line in enumerate(lines):
        m = re.match(r"^(#{1,6})\s+(.*)$", line)
        if m:
            level = len(m.group(1))
            text = m.group(2).strip()
            yield i, level, text


def collect_block(lines, start_idx, end_idx):
    """Zeilen [start_idx, end_idx) als ein Textblock."""
    block = "\n".join(lines[start_idx:end_idx]).strip()
    return block


def parse_md(path: str):
    """Markdown-Datei in interne Datenstrukturen parsen."""
    text = Path(path).read_text(encoding="utf-8")
    meta, body = parse_frontmatter(text)
    lines = body.splitlines()

    roles = {}           # role_id -> {id, title, desc}
    parties = {}         # party_id -> {id, name, type, uuid}
    resp = {}            # role_id -> [party_id, ...]
    resources = {}       # res_id -> {id, title, desc, rlink, media_type}
    groups = {}          # group_id -> {id, title, class, overview}
    group_hierarchy = {} # group_id -> parent_group_id or None
    controls = {}        # control_id -> {...}
    party_id_to_uuid = {}

    current_section = None

    headings = list(iter_headings(lines))

    def find_next_heading_after(i, max_level=6):
        """Nächsten Heading-Index nach Zeile i finden, begrenzt auf Level <= max_level."""
        for idx, level, _ in headings:
            if idx > i and level <= max_level:
                return idx
        return len(lines)

    i = 0
    while i < len(lines):
        line = lines[i]

        # Abschnittserkennung (Level-2-Überschriften)
        m2 = re.match(r"^(##)\s+(.*)$", line)
        if m2:
            h2_text = m2.group(2).strip().lower()
            if h2_text.startswith("rollen"):
                current_section = "roles"
            elif h2_text.startswith("parteien"):
                current_section = "parties"
            elif h2_text.startswith("verantwortlichkeiten"):
                current_section = "resp"
            elif h2_text.startswith("back-matter"):
                current_section = "backmatter"
            elif "gruppen" in h2_text and "kontrollen" in h2_text:
                current_section = "groups_controls"
            i += 1
            continue

        # Rollen
        if current_section == "roles" and line.startswith("### "):
            role_id = line[4:].strip()
            start = i + 1
            end = find_next_heading_after(i)
            block = collect_block(lines, start, end)
            role_title = None
            role_desc = None
            for bl in block.splitlines():
                if bl.startswith("Title:"):
                    role_title = bl.split(":", 1)[1].strip()
                elif bl.startswith("Description:"):
                    role_desc = bl.split(":", 1)[1].strip()
            roles[role_id] = {"id": role_id, "title": role_title, "desc": role_desc}
            i = end
            continue

        # Parteien
        if current_section == "parties" and line.startswith("### "):
            party_id = line[4:].strip()
            start = i + 1
            end = find_next_heading_after(i)
            block = collect_block(lines, start, end)
            pdata = {"id": party_id, "type": None, "name": None, "uuid": None}
            for bl in block.splitlines():
                if bl.startswith("UUID:"):
                    val = bl.split(":", 1)[1].strip()
                    pdata["uuid"] = val or None
                elif bl.startswith("Name:"):
                    pdata["name"] = bl.split(":", 1)[1].strip()
                elif bl.startswith("Type:"):
                    pdata["type"] = bl.split(":", 1)[1].strip()
            # UUID immer generieren, falls nicht vorhanden
            if not pdata["uuid"]:
                pdata["uuid"] = str(uuid.uuid4())
            parties[party_id] = pdata
            party_id_to_uuid[party_id] = pdata["uuid"]
            i = end
            continue

        # Verantwortlichkeiten
        if current_section == "resp" and line.startswith("### "):
            role_id = line[4:].strip()
            start = i + 1
            end = find_next_heading_after(i)
            block = collect_block(lines, start, end)
            party_ids = []
            for bl in block.splitlines():
                if bl.startswith("Parties:"):
                    val = bl.split(":", 1)[1].strip()
                    party_ids = [p.strip() for p in val.split(";") if p.strip()]
            resp[role_id] = party_ids
            i = end
            continue

        # Back-matter
        if current_section == "backmatter" and line.startswith("### "):
            res_id = line[4:].strip()
            start = i + 1
            end = find_next_heading_after(i)
            block = collect_block(lines, start, end)
            r = {
                "id": res_id,
                "title": None,
                "desc": None,
                "rlink": None,
                "media_type": None,
            }
            for bl in block.splitlines():
                if bl.startswith("Title:"):
                    r["title"] = bl.split(":", 1)[1].strip()
                elif bl.startswith("Description:"):
                    r["desc"] = bl.split(":", 1)[1].strip()
                elif bl.startswith("Rlink:"):
                    r["rlink"] = bl.split(":", 1)[1].strip()
                elif bl.startswith("Media-Type:"):
                    r["media_type"] = bl.split(":", 1)[1].strip()
            resources[res_id] = r
            i = end
            continue

        # Gruppen & Kontrollen
        if current_section == "groups_controls":
            # Top-Level-Gruppe: ### [ID] Title
            m_group = re.match(r"^(###)\s+\[(.+?)\]\s+(.*)$", line)
            # Subgruppe: #### [ID] Title
            m_subgroup = re.match(r"^(####)\s+\[(.+?)\]\s+(.*)$", line)
            # Kontrolle: ##### CONTROL-ID
            m_control = re.match(r"^(#####)\s+(.+)$", line)

            if m_group:
                gid = m_group.group(2).strip()
                gtitle = m_group.group(3).strip()
                start = i + 1
                end = find_next_heading_after(i)
                block = collect_block(lines, start, end)
                gclass = None
                overview_lines = []
                in_overview = False
                for bl in block.splitlines():
                    if bl.startswith("Class:"):
                        gclass = bl.split(":", 1)[1].strip()
                    elif bl.startswith("Overview:"):
                        in_overview = True
                    elif in_overview:
                        overview_lines.append(bl)
                overview = "\n".join(overview_lines).strip() if overview_lines else None
                groups[gid] = {
                    "id": gid,
                    "title": gtitle,
                    "class": gclass,
                    "overview": overview,
                }
                group_hierarchy[gid] = None  # Top-Level
                i = end
                continue

            if m_subgroup:
                sgid = m_subgroup.group(2).strip()
                sgtitle = m_subgroup.group(3).strip()
                # Parent = letzte Top-Level-Gruppe (### [ID]) oberhalb
                parent_id = None
                for j in range(i - 1, -1, -1):
                    lj = lines[j]
                    mg = re.match(r"^(###)\s+\[(.+?)\]\s+(.*)$", lj)
                    if mg:
                        parent_id = mg.group(2).strip()
                        break
                start = i + 1
                end = find_next_heading_after(i)
                block = collect_block(lines, start, end)
                gclass = None
                overview_lines = []
                in_overview = False
                for bl in block.splitlines():
                    if bl.startswith("Class:"):
                        gclass = bl.split(":", 1)[1].strip()
                    elif bl.startswith("Overview:"):
                        in_overview = True
                    elif in_overview:
                        overview_lines.append(bl)
                overview = "\n".join(overview_lines).strip() if overview_lines else None
                groups[sgid] = {
                    "id": sgid,
                    "title": sgtitle,
                    "class": gclass,
                    "overview": overview,
                }
                group_hierarchy[sgid] = parent_id
                i = end
                continue

            if m_control:
                cid = m_control.group(2).strip()
                # Parent-Gruppe = letzte Gruppe oder Subgruppe vor dieser Kontrolle
                parent_gid = None
                for j in range(i - 1, -1, -1):
                    lj = lines[j]
                    mg_sub = re.match(r"^(####)\s+\[(.+?)\]\s+(.*)$", lj)
                    if mg_sub:
                        parent_gid = mg_sub.group(2).strip()
                        break
                    mg_top = re.match(r"^(###)\s+\[(.+?)\]\s+(.*)$", lj)
                    if mg_top:
                        parent_gid = mg_top.group(2).strip()
                        break

                start = i + 1
                # max_level=5, damit ###### Statement/Guidance noch zum Block gehören
                end = find_next_heading_after(i, max_level=5)
                block_lines = lines[start:end]

                cdata = {
                    "id": cid,
                    "group_id": parent_gid,
                    "title": None,
                    "class": None,
                    "status": None,
                    "assessment_method": None,
                    "related": [],
                    "reference": [],
                    "statement": None,
                    "guidance": None,
                }

                # Einfache Eigenschaften (bis zum ersten '######')
                k = 0
                while k < len(block_lines):
                    bl = block_lines[k]
                    if bl.startswith("###### "):  # Parts beginnen
                        break
                    if bl.startswith("Title:"):
                        cdata["title"] = bl.split(":", 1)[1].strip()
                    elif bl.startswith("Class:"):
                        cdata["class"] = bl.split(":", 1)[1].strip()
                    elif bl.startswith("Status:"):
                        cdata["status"] = bl.split(":", 1)[1].strip()
                    elif bl.startswith("Assessment-Method:"):
                        cdata["assessment_method"] = bl.split(":", 1)[1].strip()
                    elif bl.startswith("Related:"):
                        val = bl.split(":", 1)[1].strip()
                        cdata["related"] = [v.strip() for v in val.split(";") if v.strip()]
                    elif bl.startswith("Reference:"):
                        val = bl.split(":", 1)[1].strip()
                        cdata["reference"] = [v.strip() for v in val.split(";") if v.strip()]
                    k += 1

                # Parts: Statement / Guidance (###### ...)
                while k < len(block_lines):
                    bl = block_lines[k]
                    mpart = re.match(r"^(######)\s+(.*)$", bl)
                    if mpart:
                        part_name = mpart.group(2).strip().lower()
                        start_p = k + 1
                        end_p = len(block_lines)
                        for kk in range(start_p, len(block_lines)):
                            if block_lines[kk].startswith("###### "):
                                end_p = kk
                                break
                        text = "\n".join(block_lines[start_p:end_p]).strip()
                        if part_name.startswith("statement"):
                            cdata["statement"] = text
                        elif part_name.startswith("guidance"):
                            cdata["guidance"] = text
                        k = end_p
                    else:
                        k += 1

                controls[cid] = cdata
                i = end
                continue

        i += 1

    return (
        meta,
        roles,
        parties,
        resp,
        resources,
        groups,
        group_hierarchy,
        controls,
        party_id_to_uuid,
    )


def add_text_part(parent, name, text):
    if not text:
        return
    part_el = ET.SubElement(parent, f"{{{OSCAL_NS}}}part", {"name": name})
    p = ET.SubElement(part_el, f"{{{OSCAL_NS}}}p")
    p.text = text


def build_catalog(
    meta,
    roles,
    parties,
    resp,
    resources,
    groups,
    group_hierarchy,
    controls,
    party_id_to_uuid,
    catalog_uuid,
):
    """XML-Katalog (ElementTree) auf Basis der geparsten Daten bauen."""
    catalog = ET.Element(f"{{{OSCAL_NS}}}catalog", {"uuid": catalog_uuid})

    # ---- metadata ----
    metadata_el = ET.SubElement(catalog, f"{{{OSCAL_NS}}}metadata")

    def add_simple(tag, value):
        if value is not None:
            el = ET.SubElement(metadata_el, f"{{{OSCAL_NS}}}{tag}")
            el.text = str(value)

    # Reihenfolge laut XSD: title?, published?, last-modified?, version?, oscal-version?
    add_simple("title", meta.get("title"))
    add_simple("published", meta.get("published"))
    add_simple("last-modified", meta.get("last_modified"))
    add_simple("version", meta.get("version"))
    add_simple("oscal-version", meta.get("oscal_version"))

    # Rollen
    for r in roles.values():
        role_el = ET.SubElement(metadata_el, f"{{{OSCAL_NS}}}role", {"id": r["id"]})
        if r["title"]:
            t = ET.SubElement(role_el, f"{{{OSCAL_NS}}}title")
            t.text = r["title"]
            if r["desc"]:
                # In <role> heißt das Element 'description' (markup-multi, braucht <p> o. Ä.)
                d = ET.SubElement(role_el, f"{{{OSCAL_NS}}}description")
                p = ET.SubElement(d, f"{{{OSCAL_NS}}}p")
                p.text = r["desc"]

    # Parteien
    for p in parties.values():
        attrs = {"uuid": p["uuid"]}
        if p["type"]:
            attrs["type"] = p["type"]
        party_el = ET.SubElement(metadata_el, f"{{{OSCAL_NS}}}party", attrs)
        if p["name"]:
            n = ET.SubElement(party_el, f"{{{OSCAL_NS}}}name")
            n.text = p["name"]

    # Verantwortlichkeiten (auf Katalogebene)
    for role_id, party_ids in resp.items():
        rp_el = ET.SubElement(
            metadata_el, f"{{{OSCAL_NS}}}responsible-party", {"role-id": role_id}
        )
        for pid in party_ids:
            puuid = party_id_to_uuid.get(pid)
            if puuid:
                pu = ET.SubElement(rp_el, f"{{{OSCAL_NS}}}party-uuid")
                pu.text = puuid

    # ---- Gruppen ----
    group_elements = {}

    def build_group(gid):
        g = groups[gid]
        attrs = {"id": gid}
        if g["class"]:
            attrs["class"] = g["class"]
        gel = ET.Element(f"{{{OSCAL_NS}}}group", attrs)
        title_el = ET.SubElement(gel, f"{{{OSCAL_NS}}}title")
        title_el.text = g["title"] or gid
        add_text_part(gel, "overview", g["overview"])
        return gel

    for gid in groups.keys():
        group_elements[gid] = build_group(gid)

    # Verschachtelung herstellen
    for gid, parent in group_hierarchy.items():
        if parent is None:
            continue
        parent_el = group_elements.get(parent)
        if parent_el is not None:
            parent_el.append(group_elements[gid])

    # Top-Level-Gruppen anhängen
    for gid, parent in group_hierarchy.items():
        if parent is None:
            catalog.append(group_elements[gid])

    # ---- Kontrollen ----
    for c in controls.values():
        attrs = {"id": c["id"]}
        if c["class"]:
            attrs["class"] = c["class"]
        cel = ET.Element(f"{{{OSCAL_NS}}}control", attrs)

        # 1. Titel
        t = ET.SubElement(cel, f"{{{OSCAL_NS}}}title")
        t.text = c["title"] or c["id"]

        # 2. Status als prop
        status = c["status"]
        if status:
            ET.SubElement(
                cel, f"{{{OSCAL_NS}}}prop", {"name": "status", "value": status}
            )

        # 3. Links (müssen vor parts kommen laut XSD: title, params, props, links, parts, controls)
        for rid in c["related"]:
            ET.SubElement(
                cel, f"{{{OSCAL_NS}}}link", {"rel": "related", "href": f"#{rid}"}
            )
        for url in c["reference"]:
            ET.SubElement(
                cel, f"{{{OSCAL_NS}}}link", {"rel": "reference", "href": url}
            )

        # 4. Statement (Pflicht wenn nicht withdrawn)
        if status and status.lower() == "withdrawn":
            # Statement optional
            pass
        else:
            if not c["statement"]:
                raise ValueError(
                    f"Control {c['id']} hat kein Statement und ist nicht withdrawn."
                )
        add_text_part(cel, "statement", c["statement"])
        add_text_part(cel, "guidance", c["guidance"])

        # 5. Assessment-Method als OSCAL-Prop mit ns-Attribut
        if c["assessment_method"]:
            part = ET.SubElement(
                cel, f"{{{OSCAL_NS}}}part", {"name": "assessment-method"}
            )
            ET.SubElement(
                part,
                f"{{{OSCAL_NS}}}prop",
                {
                    "name": "method",
                    "value": c["assessment_method"],
                    "ns": RMF_NS,
                },
            )

        # Kontrolle in passende Gruppe hängen oder direkt in Catalog
        gid = c["group_id"]
        if gid and gid in group_elements:
            group_elements[gid].append(cel)
        else:
            catalog.append(cel)

    # ---- Back-matter ----
    if resources:
        bm_el = ET.SubElement(catalog, f"{{{OSCAL_NS}}}back-matter")
        for r in resources.values():
            res_el = ET.SubElement(
                bm_el, f"{{{OSCAL_NS}}}resource", {"uuid": str(uuid.uuid4())}
            )
            if r["title"]:
                t = ET.SubElement(res_el, f"{{{OSCAL_NS}}}title")
                t.text = r["title"]
            if r["desc"]:
                # In <resource> heißt das Element 'description' (markup-multi, braucht <p> o. Ä.)
                d = ET.SubElement(res_el, f"{{{OSCAL_NS}}}description")
                p = ET.SubElement(d, f"{{{OSCAL_NS}}}p")
                p.text = r["desc"]
            if r["rlink"]:
                attrs = {"href": r["rlink"]}
                if r["media_type"]:
                    attrs["media-type"] = r["media_type"]
                ET.SubElement(res_el, f"{{{OSCAL_NS}}}rlink", attrs)

    return catalog


def build_catalog_json(
    meta,
    roles,
    parties,
    resp,
    resources,
    groups,
    group_hierarchy,
    controls,
    party_id_to_uuid,
    catalog_uuid,
):
    """Baue eine Python-Datenstruktur im offiziellen OSCAL-JSON-Format."""

    # ---- metadata ----
    metadata = {}

    def add_simple(key, value):
        if value is not None:
            metadata[key] = str(value)

    add_simple("title", meta.get("title"))
    add_simple("version", meta.get("version"))
    add_simple("oscal-version", meta.get("oscal_version"))
    add_simple("published", meta.get("published"))
    add_simple("last-modified", meta.get("last_modified"))

    # roles
    if roles:
        metadata["roles"] = []
        for r in roles.values():
            entry = {"id": r["id"]}
            if r.get("title"):
                entry["title"] = r["title"]
            if r.get("desc"):
                # JSON-Feld heißt 'description', nicht 'desc'
                entry["description"] = r["desc"]
            metadata["roles"].append(entry)

    # parties
    if parties:
        metadata["parties"] = []
        for p in parties.values():
            entry = {"uuid": p["uuid"]}
            if p.get("type"):
                entry["type"] = p["type"]
            if p.get("name"):
                entry["name"] = p["name"]
            metadata["parties"].append(entry)

    # responsible-parties (nur auf Katalogebene)
    if resp:
        metadata["responsible-parties"] = []
        for role_id, party_ids in resp.items():
            rp = {"role-id": role_id, "party-uuids": []}
            for pid in party_ids:
                puuid = party_id_to_uuid.get(pid)
                if puuid:
                    rp["party-uuids"].append(puuid)
            metadata["responsible-parties"].append(rp)

    # ---- groups (verschachtelt wie im XML) ----
    group_objects = {}

    for gid, g in groups.items():
        obj = {
            "id": gid,
            "title": g["title"] or gid,
        }
        if g.get("class"):
            obj["class"] = g["class"]
        if g.get("overview"):
            obj["parts"] = [
                {
                    "name": "overview",
                    "prose": g["overview"],
                }
            ]
        group_objects[gid] = obj

    # Kinder in Eltern einhängen
    for gid, parent in group_hierarchy.items():
        if parent is None:
            continue
        parent_obj = group_objects.get(parent)
        if parent_obj is None:
            continue
        parent_obj.setdefault("groups", []).append(group_objects[gid])

    # Top-Level-Gruppenliste
    top_groups = [
        group_objects[gid]
        for gid, parent in group_hierarchy.items()
        if parent is None
    ]

    # ---- controls ----
    controls_root = []  # falls es Controls ohne Gruppe gibt
    for c in controls.values():
        obj = {"id": c["id"], "title": c["title"] or c["id"]}
        if c.get("class"):
            obj["class"] = c["class"]

        props = []
        if c.get("status"):
            props.append({"name": "status", "value": c["status"]})
        if props:
            obj["props"] = props

        parts = []
        if c.get("statement"):
            parts.append({"name": "statement", "prose": c["statement"]})
        if c.get("guidance"):
            parts.append({"name": "guidance", "prose": c["guidance"]})

        # assessment-method mit rmf:prop -> in JSON: prop mit ns
        if c.get("assessment_method"):
            part = {
                "name": "assessment-method",
                "props": [
                    {
                        "name": "method",
                        "value": c["assessment_method"],
                        "ns": RMF_NS,
                    }
                ],
            }
            parts.append(part)

        if parts:
            obj["parts"] = parts

        # links
        links = []
        for rid in c.get("related", []):
            links.append({"rel": "related", "href": f"#{rid}"})
        for url in c.get("reference", []):
            links.append({"rel": "reference", "href": url})
        if links:
            obj["links"] = links

        gid = c.get("group_id")
        if gid and gid in group_objects:
            group_objects[gid].setdefault("controls", []).append(obj)
        else:
            controls_root.append(obj)

    # ---- back-matter ----
    back_matter = None
    if resources:
        back_matter = {"resources": []}
        for r in resources.values():
            res = {"uuid": str(uuid.uuid4())}
            if r.get("title"):
                res["title"] = r["title"]
            if r.get("desc"):
                # JSON-Feld heißt 'description', nicht 'desc'
                res["description"] = r["desc"]
            if r.get("rlink"):
                rlink = {"href": r["rlink"]}
                if r.get("media_type"):
                    rlink["media-type"] = r["media_type"]
                res["rlinks"] = [rlink]
            back_matter["resources"].append(res)

    # ---- gesamter catalog ----
    catalog_obj = {
        "uuid": catalog_uuid,
        "metadata": metadata,
    }
    if top_groups:
        catalog_obj["groups"] = top_groups
    if controls_root:
        catalog_obj["controls"] = controls_root
    if back_matter:
        catalog_obj["back-matter"] = back_matter

    # Offizielles Root-Objekt: {"catalog": {...}}
    return {"catalog": catalog_obj}


def main():
    # Aufruf:
    #   python scripts/md2oscal_catalog.py           # nutzt ../md/catalog.md, schreibt ../oscal/catalog.{xml,json}
    #   python scripts/md2oscal_catalog.py mycat     # nutzt ../md/mycat.md, schreibt ../oscal/mycat.{xml,json}

    base_name = sys.argv[1] if len(sys.argv) > 1 else "catalog"

    repo_root = Path(__file__).resolve().parent.parent
    md_path = repo_root / "md" / f"{base_name}.md"
    xml_path = repo_root / "oscal" / f"{base_name}.xml"
    json_path = repo_root / "oscal" / f"{base_name}.json"

    xml_path.parent.mkdir(parents=True, exist_ok=True)

    (
        meta,
        roles,
        parties,
        resp,
        resources,
        groups,
        group_hierarchy,
        controls,
        party_id_to_uuid,
    ) = parse_md(str(md_path))

    # UUID ggf. generieren, damit wir sie in XML und JSON wiederverwenden
    catalog_uuid = meta.get("catalog_uuid") or str(uuid.uuid4())

    # XML-Katalog bauen
    catalog_el = build_catalog(
        meta,
        roles,
        parties,
        resp,
        resources,
        groups,
        group_hierarchy,
        controls,
        party_id_to_uuid,
        catalog_uuid,
    )

    # XML schreiben
    tree = ET.ElementTree(catalog_el)
    tree.write(xml_path, encoding="utf-8", xml_declaration=True)
    print(f"{xml_path} erzeugt.")

    # JSON-Katalog bauen
    catalog_json = build_catalog_json(
        meta,
        roles,
        parties,
        resp,
        resources,
        groups,
        group_hierarchy,
        controls,
        party_id_to_uuid,
        catalog_uuid,
    )

    # JSON schreiben
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(catalog_json, f, ensure_ascii=False, indent=2)
    print(f"{json_path} erzeugt.")


if __name__ == "__main__":
    main()