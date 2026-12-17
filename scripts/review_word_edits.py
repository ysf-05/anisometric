"""Print a private text diff for a resolved Word copy. Never apply changes."""
import argparse
import difflib
import re
import xml.etree.ElementTree as ET
from pathlib import Path
from zipfile import ZipFile

PAPER = Path(__file__).resolve().parents[1] / "paper"
W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"


def paragraphs(path):
    with ZipFile(path) as doc:
        entry = doc.getinfo("word/document.xml")
        if entry.file_size > 16_000_000:
            raise ValueError("Review oversized document manually")
        root = ET.fromstring(doc.read(entry))
    if any(root.find(".//" + W + tag) is not None for tag in ("ins", "del", "moveFrom", "moveTo")):
        raise ValueError("Resolve tracked changes in a copy first")
    return ["".join(t.text or "" for t in p.iter(W + "t")) for p in root.iter(W + "p")]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("edition", choices=["brief", "manuscript"])
    parser.add_argument("copy", type=Path)
    args = parser.parse_args()
    original = paragraphs(PAPER / "editable" / (args.edition + ".docx"))
    revised = paragraphs(args.copy)
    for line in difflib.unified_diff(original, revised, "supplied", "resolved", n=1, lineterm=""):
        print(line)
    pattern = r"[+−-]?\d+(?:[.,]\d+)*%?|\beV\b|\bK\b"
    if re.findall(pattern, "\n".join(original)) != re.findall(pattern, "\n".join(revised)):
        raise SystemExit("Numeric or unit differences detected. Review against the evidence.")
