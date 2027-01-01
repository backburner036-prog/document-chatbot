"""Generate the fictional demo price-list PDF (stdlib only).

Usage: python3 scripts/make_demo_pdf.py
Writes demo/arunika-price-list.pdf (2 pages, text-based, fictional).
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from ragbot.pdf import write_simple_pdf  # noqa: E402

PAGES = [
    [
        "Arunika Price List 2027",
        "Gift services and extras for batik and coffee orders.",
        "The Arunika gift wrapping service costs 15000 rupiah per box.",
        "Gift wrapping includes a handwritten card and natural fiber ribbon.",
        "Bulk gift box orders above fifty boxes receive free ribbon printing.",
        "Custom name printing on gift boxes needs five business days lead time.",
    ],
    [
        "Arunika Workshop and Tours",
        "The Arunika workshop tour ticket costs 85000 rupiah per person.",
        "Workshop tours run every Saturday morning and start at nine.",
        "Workshop tours are limited to twelve visitors per session.",
        "Private batik classes for groups cost 450000 rupiah per group.",
        "Private classes include all materials and one finished cloth.",
    ],
]

if __name__ == "__main__":
    out = Path(__file__).resolve().parent.parent / "demo" / "arunika-price-list.pdf"
    write_simple_pdf(out, PAGES)
    print(f"wrote {out} ({out.stat().st_size} bytes, {len(PAGES)} pages)")
