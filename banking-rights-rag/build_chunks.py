"""Step 1: turn the law (XML files) into small, labelled pieces ("chunks").

Usage: python build_chunks.py path/to/laws-lois-xml
"""
import json
import sys
from pathlib import Path

from lxml import etree

DOCS = [
    # file, short name, web address of a section, keep this section?
    ("eng/acts/B-1.01.xml", "Bank Act",
     "https://laws-lois.justice.gc.ca/eng/acts/B-1.01/section-{}.html",
     lambda label: label.startswith("627.")),  # the consumer protection part
    ("eng/regulations/SOR-2021-181.xml", "Financial Consumer Protection Framework Regulations",
     "https://laws-lois.justice.gc.ca/eng/regulations/SOR-2021-181/section-{}.html",
     lambda label: float(label) <= 98),  # later sections only amend other rules
]
MAX_CHARS = 1500
# Tags whose text starts a new line, so "(a)", "(b)" stay readable.
BLOCKS = {"Subsection", "Paragraph", "Subparagraph", "Clause", "Subclause", "Definition",
          "ContinuedSectionSubsection", "ContinuedParagraph"}


def text_of(node):
    """All the text inside a node, with a new line for each numbered part."""
    parts = []

    def walk(n):
        if not isinstance(n.tag, str) or n.tag in {"HistoricalNote", "Repealed"}:
            return
        if n.tag in BLOCKS:
            parts.append("\n")
        parts.append(n.text or "")
        for child in n:
            walk(child)
            parts.append(" ")
            parts.append(child.tail or "")

    for child in node:
        if child.tag not in {"Label", "MarginalNote"}:  # number and title are stored separately
            walk(child)
            parts.append("\n")
    lines = (" ".join(line.split()) for line in "".join(parts).split("\n"))
    return "\n".join(line for line in lines if line)


def split(text):
    """Cut long text at line ends, so no piece is much over MAX_CHARS."""
    pieces, current = [], ""
    for line in text.split("\n"):
        if current and len(current) + len(line) > MAX_CHARS:
            pieces.append(current)
            current = ""
        current += line + "\n"
    return pieces + [current]


def build(repo):
    chunks = []
    for file, doc, url, keep in DOCS:
        root = etree.parse(str(Path(repo) / file)).getroot()
        as_of = root.get("{http://justice.gc.ca/lims}current-date")
        headings = {}
        for node in root.find("Body"):
            if node.tag == "Heading":
                level = int(node.get("level", 1))
                headings = {k: v for k, v in headings.items() if k < level}
                headings[level] = " ".join(" ".join(node.itertext()).split())
                continue
            label = node.findtext("Label")
            body = text_of(node)
            if not keep(label) or len(body) < 60:  # short ones are repealed sections
                continue
            title = node.findtext("MarginalNote") or ""
            for i, piece in enumerate(split(body)):
                chunks.append({
                    "id": f"{doc} s. {label}" + (f" (part {i + 1})" if i else ""),
                    "doc": doc, "section": label, "title": title,
                    "topic": " > ".join(headings.values()),
                    "url": url.format(label), "as_of": as_of, "text": piece.strip(),
                })
    return chunks


if __name__ == "__main__":
    chunks = build(sys.argv[1])
    Path("data").mkdir(exist_ok=True)
    Path("data/chunks.json").write_text(json.dumps(chunks, indent=1, ensure_ascii=False))
    print(f"Saved {len(chunks)} chunks from {len({(c['doc'], c['section']) for c in chunks})} sections")
