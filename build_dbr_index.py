import json
import re
from pathlib import Path


def load_all_tags(*folders: Path) -> dict[str, str]:
    tags: dict[str, str] = {}
    for folder in folders:
        if not folder.exists():
            continue
        for txt in sorted(folder.rglob("*.txt")):
            for line in txt.read_text(encoding="utf-8", errors="ignore").splitlines():
                line = line.strip()
                if not line or line.startswith("#") or "=" not in line:
                    continue
                k, v = line.split("=", 1)
                tags[k.strip()] = v.strip()
    return tags


def clean_markup(text: str) -> str:
    text = re.sub(r"\^[a-zA-Z]", "", text)
    text = re.sub(r"\{\^[a-zA-Z]\}", "", text)
    return text.strip()


def parse_dbr_fields(dbr_file: Path) -> dict[str, str]:
    fields: dict[str, str] = {}
    for line in dbr_file.read_text(encoding="utf-8", errors="ignore").splitlines():
        parts = line.split(",")
        if len(parts) >= 2:
            key = parts[0].strip()
            val = parts[1].strip()
            if key and val:
                fields[key] = val
    return fields


def main():
    base_dir = Path(__file__).resolve().parent
    tags = load_all_tags(
        base_dir / "gd_text",
        base_dir / "gdx1_text",
        base_dir / "gdx2_text",
        base_dir / "gdx3_text",
    )

    db_folders = [
        base_dir / "gd_db",
        base_dir / "gdx1_db",
        base_dir / "gdx2_db",
        base_dir / "gdx3_db",
    ]

    tag_field_hints = ("tag", "name", "description", "text", "title")
    dbr_index: dict[str, dict] = {}
    scanned = 0

    for root in db_folders:
        if not root.exists():
            continue
        for dbr_path in root.rglob("*.dbr"):
            scanned += 1
            rel_parts = dbr_path.relative_to(root).parts
            if rel_parts and rel_parts[0].lower() == "database":
                rel_parts = rel_parts[1:]
            norm_path = "/".join(rel_parts).lower()

            fields = parse_dbr_fields(dbr_path)
            matched_tags: dict[str, str] = {}
            resolved_name = ""
            resolved_desc = ""

            for fname, fval in fields.items():
                low_f = fname.lower()
                if any(h in low_f for h in tag_field_hints) and fval in tags:
                    matched_tags[fname] = fval
                    cleaned = clean_markup(tags[fval])
                    if not resolved_name and ("name" in low_f or "title" in low_f):
                        resolved_name = cleaned
                    elif not resolved_desc and ("desc" in low_f or "text" in low_f):
                        resolved_desc = cleaned

            if not matched_tags:
                for fname, fval in fields.items():
                    if fval in tags:
                        matched_tags[fname] = fval
                        if not resolved_name:
                            resolved_name = clean_markup(tags[fval])

            if matched_tags or resolved_name:
                dbr_index[norm_path] = {
                    "name": resolved_name,
                    "desc": resolved_desc,
                    "tags": matched_tags,
                }

    out_path = base_dir / "dbr_tag_index.json"
    out_path.write_text(json.dumps(dbr_index, indent=2), encoding="utf-8")
    print(f"Scanned {scanned:,} .dbr files -> indexed {len(dbr_index):,} records.")


if __name__ == "__main__":
    main()
