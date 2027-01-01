"""Text-PDF extraction, stdlib only.

Order of paths:
1. `pdftotext` (poppler) when present on the system — best layout/page split.
2. A small stdlib fallback: FlateDecode streams via zlib + Tj/TJ string
   extraction. Good enough for simple unencrypted text PDFs; it is NOT a
   full PDF renderer.

Scanned/image PDFs have no extractable text. Those raise PdfNoTextError
with a clear "needs OCR" message instead of silently ingesting nothing.
"""
from __future__ import annotations

import re
import shutil
import subprocess
import zlib
from pathlib import Path


class PdfNoTextError(ValueError):
    """PDF has no extractable text (likely scanned/image) — needs OCR."""


def _check_text(pages: list[str], path: Path) -> list[str]:
    total = "".join(pages).strip()
    if len(re.sub(r"[^A-Za-z0-9]", "", total)) < 20:
        raise PdfNoTextError(
            f"{path.name}: no extractable text found. This looks like a "
            "scanned/image PDF and needs OCR first (OCR is not included). "
            "Provide a text-based PDF, .md, or .txt instead.")
    return pages


def _via_pdftotext(path: Path) -> list[str] | None:
    exe = shutil.which("pdftotext")
    if not exe:
        return None
    proc = subprocess.run([exe, "-layout", str(path), "-"],
                          capture_output=True, timeout=60)
    if proc.returncode != 0:
        return None
    text = proc.stdout.decode("utf-8", errors="replace")
    pages = text.split("\f")
    while pages and not pages[-1].strip():
        pages.pop()
    return pages or [text]


def _unescape_pdf_string(raw: bytes) -> str:
    out = bytearray()
    i = 0
    while i < len(raw):
        b = raw[i]
        if b == 0x5C and i + 1 < len(raw):  # backslash
            nxt = raw[i + 1:i + 2]
            mapping = {b"n": b"\n", b"r": b"\r", b"t": b"\t",
                       b"(": b"(", b")": b")", b"\\": b"\\"}
            if nxt in mapping:
                out += mapping[nxt]
                i += 2
                continue
            m = re.match(rb"[0-7]{1,3}", raw[i + 1:])
            if m:  # octal escape
                out.append(int(m.group(0), 8) & 0xFF)
                i += 1 + len(m.group(0))
                continue
            i += 1
            continue
        out.append(b)
        i += 1
    return out.decode("utf-8", errors="replace")


_STRING_RE = rb"\((?:\\.|[^()\\])*\)"
_TOKEN_RE = re.compile(
    rb"(?P<array>\[(?:[^\[\]]|" + _STRING_RE + rb")*\]\s*TJ)"
    rb"|(?P<string>" + _STRING_RE + rb")\s*(?:Tj|'|\")"
    rb"|(?P<move>-?[\d.]+\s+-?[\d.]+\s+T[dD]|T\*)",
    re.DOTALL)


def _extract_stream_text(content: bytes) -> str:
    parts: list[str] = []
    for m in _TOKEN_RE.finditer(content):
        if m.group("move"):
            parts.append("\n")
        elif m.group("string"):
            parts.append(_unescape_pdf_string(m.group("string")[1:-1]))
        elif m.group("array"):
            for s in re.findall(_STRING_RE, m.group("array"), re.DOTALL):
                parts.append(_unescape_pdf_string(s[1:-1]))
    return "".join(parts)


def _via_stdlib(path: Path) -> list[str]:
    data = path.read_bytes()
    pages: list[str] = []
    for m in re.finditer(rb"stream\r?\n(.*?)\r?\nendstream", data, re.DOTALL):
        raw = m.group(1)
        try:
            content = zlib.decompress(raw)
        except zlib.error:
            content = raw  # uncompressed stream
        if b"Tj" not in content and b"TJ" not in content:
            continue
        text = _extract_stream_text(content)
        if text.strip():
            pages.append(text)
    return pages


def extract_pdf_pages(path: Path, use_pdftotext: bool = True) -> list[str]:
    """Return text per page (1-based order). Raise PdfNoTextError if none."""
    pages = _via_pdftotext(path) if use_pdftotext else None
    if not pages or not "".join(pages).strip():
        pages = _via_stdlib(path)
    return _check_text(pages, path)


def write_simple_pdf(path: Path, pages: list[list[str]]) -> None:
    """Write a minimal multi-page text PDF (demo/test fixture generator).

    Stdlib only, FlateDecode content streams, Helvetica. Each inner list is
    one page of text lines. Not a general PDF writer.
    """
    def esc(s: str) -> bytes:
        return s.replace("\\", "\\\\").replace("(", "\\(") \
                .replace(")", "\\)").encode("latin-1", errors="replace")

    objects: list[bytes] = []

    def add(body: bytes) -> int:
        objects.append(body)
        return len(objects)  # 1-based object number

    font_id = add(b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>")
    page_ids = []
    for lines in pages:
        stream_lines = [b"BT /F1 12 Tf 56 780 Td 16 TL"]
        for i, line in enumerate(lines):
            if i:
                stream_lines.append(b"T*")
            stream_lines.append(b"(" + esc(line) + b") Tj")
        stream_lines.append(b"ET")
        stream = zlib.compress(b"\n".join(stream_lines))
        content_id = add(b"<< /Length " + str(len(stream)).encode() +
                         b" /Filter /FlateDecode >>\nstream\n" + stream +
                         b"\nendstream")
        page_id = add(b"<< /Type /Page /Parent {PAGES} /MediaBox "
                      b"[0 0 595 842] /Contents " + str(content_id).encode() +
                      b" 0 R /Resources << /Font << /F1 " +
                      str(font_id).encode() + b" 0 R >> >> >>")
        page_ids.append(page_id)
    kids = b" ".join(str(i).encode() + b" 0 R" for i in page_ids)
    pages_id = add(b"<< /Type /Pages /Kids [" + kids + b"] /Count " +
                   str(len(page_ids)).encode() + b" >>")
    catalog_id = add(b"<< /Type /Catalog /Pages " + str(pages_id).encode() +
                     b" 0 R >>")
    objects = [o.replace(b"{PAGES}", str(pages_id).encode() + b" 0 R")
               for o in objects]

    out = bytearray(b"%PDF-1.4\n")
    offsets = []
    for i, body in enumerate(objects, 1):
        offsets.append(len(out))
        out += str(i).encode() + b" 0 obj\n" + body + b"\nendobj\n"
    xref = len(out)
    out += b"xref\n0 " + str(len(objects) + 1).encode() + b"\n"
    out += b"0000000000 65535 f \n"
    for off in offsets:
        out += f"{off:010d} 00000 n \n".encode()
    out += (b"trailer\n<< /Size " + str(len(objects) + 1).encode() +
            b" /Root " + str(catalog_id).encode() + b" 0 R >>\nstartxref\n" +
            str(xref).encode() + b"\n%%EOF\n")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(bytes(out))
