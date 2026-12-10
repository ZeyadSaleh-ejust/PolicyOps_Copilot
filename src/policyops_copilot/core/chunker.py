"""Split Markdown policy documents into chunks at "##" headings.

One "##" section = one chunk. Sections are short, self-contained rules, so a section is
both a good retrieval unit and a natural citation ("Access Control Standard, 4. Contractor Access").
"###" subsections stay inside their parent section. No Strands or LLM imports here.
"""

from pathlib import Path
from typing import TypedDict


class Chunk(TypedDict):
    chunk_id: str  # stable, readable id, e.g. "access_control#4"
    doc: str  # document title from the "# " line, e.g. "Access Control Standard"
    source: str  # file name, e.g. "access_control.md"
    section: str  # "##" heading text, e.g. "4. Contractor Access"
    text: str  # section body (heading excluded)


def chunk_markdown(markdown: str, source: str) -> list[Chunk]:
    """Split one Markdown document into one chunk per "##" section."""
    stem = Path(source).stem
    doc = stem
    sections: list[tuple[str, list[str]]] = []  # (heading, body lines)
    preamble: list[str] = []  # text before the first "##" heading

    for line in markdown.splitlines():
        if line.startswith("# "):
            doc = line[2:].strip()
        elif line.startswith("## "):
            sections.append((line[3:].strip(), []))
        elif sections:
            sections[-1][1].append(line)
        else:
            preamble.append(line)

    # Keep any intro text instead of silently dropping it.
    if "\n".join(preamble).strip():
        sections.insert(0, ("Overview", preamble))

    chunks: list[Chunk] = []
    for heading, body in sections:
        text = "\n".join(body).strip()
        if not text:
            continue
        chunks.append(
            Chunk(
                chunk_id=f"{stem}#{len(chunks) + 1}",
                doc=doc,
                source=source,
                section=heading,
                text=text,
            )
        )
    return chunks


def load_chunks(policies_dir: Path) -> list[Chunk]:
    """Chunk every .md and .txt file in the folder, in a stable (sorted) order."""
    files = sorted(p for p in policies_dir.iterdir() if p.suffix.lower() in {".md", ".txt"})
    chunks: list[Chunk] = []
    for path in files:
        chunks.extend(chunk_markdown(path.read_text(encoding="utf-8"), path.name))
    return chunks
