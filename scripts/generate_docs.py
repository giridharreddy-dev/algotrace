"""Generate docs/ALGORITHMS.md directly from algotrace.algorithms.CATALOG.

Keeps complexities, parameter/input contracts, prerequisites, syllabus tags,
educational disclaimers, and pseudocode synchronized across the catalog.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TARGET = ROOT / "docs" / "ALGORITHMS.md"


def _load_catalog():
    if str(ROOT) not in sys.path:
        sys.path.insert(0, str(ROOT))
    from algotrace.algorithms import CATALOG, CATEGORIES

    return CATALOG, CATEGORIES


def render_catalog_markdown() -> str:
    CATALOG, CATEGORIES = _load_catalog()
    total = len(CATALOG)
    lines: list[str] = [
        "# Algorithms",
        "",
        "All entries listed here execute locally in both pure Python (CLI / Flask-free stdlib HTTP server) and the browser Pyodide WebAssembly edition (`dist-browser/`).",
        "",
        f"Total catalog entries: **{total}** across **{sum(1 for cid, _ in CATEGORIES if any(s.category == cid for s in CATALOG.values()))}** active categories.",
        "",
        "CLI usage:",
        "",
        "```bash",
        "python -m algotrace list",
        "python -m algotrace run --algorithm binary --values 2,5,8,12,16,23 --target 12",
        "python -m algotrace serve --port 8000",
        "```",
        "",
    ]

    for category_id, category_label in CATEGORIES:
        entries = [(key, spec) for key, spec in CATALOG.items() if spec.category == category_id]
        if not entries:
            continue

        lines.extend(
            [
                f"## {category_label} · {len(entries)}",
                "",
                "| CLI/API identifier | Algorithm | Best | Average | Worst | Extra space | View |",
                "| --- | --- | --- | --- | --- | --- | --- |",
            ]
        )
        for key, spec in entries:
            lines.append(
                f"| `{key}` | {spec.title} | {spec.best} | {spec.average} | {spec.worst} | {spec.space} | `{spec.view}` |"
            )
        lines.append("")

        for key, spec in entries:
            lines.extend([f"### {spec.title}", "", spec.note, ""])
            if spec.educational_disclaimer:
                lines.append(f"> **{spec.educational_disclaimer}**")
                lines.append("")
            meta_parts: list[str] = [f"Identifier: `{key}`", f"Input mode: `{spec.input_mode}`", f"View: `{spec.view}`"]
            if spec.parameter:
                meta_parts.append(f"Parameter: **{spec.parameter}** (default `{spec.parameter_default}`)")
            if spec.prerequisites:
                meta_parts.append("Prerequisites: " + ", ".join(spec.prerequisites))
            if spec.tags:
                meta_parts.append("Tags: " + ", ".join(f"`{t}`" for t in spec.tags))
            lines.append(" · ".join(meta_parts))
            lines.append("")
            lines.append("```text")
            lines.extend(spec.pseudocode)
            lines.append("```")
            lines.append("")

    return "\n".join(lines).rstrip() + "\n"


def main() -> int:
    CATALOG, _ = _load_catalog()
    parser = argparse.ArgumentParser(description="Generate or verify docs/ALGORITHMS.md.")
    parser.add_argument("--check", action="store_true", help="Exit non-zero if docs/ALGORITHMS.md is out of date.")
    args = parser.parse_args()

    rendered = render_catalog_markdown()
    if args.check:
        current = TARGET.read_text(encoding="utf-8") if TARGET.exists() else ""
        if current != rendered:
            print("docs/ALGORITHMS.md is out of sync with CATALOG. Run python scripts/generate_docs.py.")
            return 1
        print(f"docs/ALGORITHMS.md is synchronized ({len(CATALOG)} algorithms).")
        return 0

    TARGET.write_text(rendered, encoding="utf-8")
    print(f"Wrote {TARGET} ({len(CATALOG)} algorithms).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
