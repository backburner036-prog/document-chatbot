import http.client
import json
import threading
import unittest
import urllib.error
import urllib.request
from pathlib import Path
import tempfile

from ragbot.core import (SYNONYM_WEIGHT, Index, _stem, chunk_document,
                         expand_query, tokenize)
from ragbot.pdf import PdfNoTextError, extract_pdf_pages, write_simple_pdf
from ragbot.server import make_server
from ragbot.telegram_stub import handle_update

DOC = """# Catalog

## Scarves

The Mega Mendung scarf costs 349000 rupiah. It is indigo batik tulis.

## Bags

The Kawung tote bag costs 129000 rupiah and fits a laptop.
"""


def make_index(tmp: Path) -> Index:
    (tmp / "catalog.md").write_text(DOC, encoding="utf-8")
    return Index.build([tmp / "catalog.md"])


class ChunkingTest(unittest.TestCase):
    def test_section_metadata(self):
        chunks = chunk_document("catalog.md", DOC)
        sections = {c["section"] for c in chunks}
        self.assertIn("Scarves", sections)
        self.assertIn("Bags", sections)
        self.assertTrue(all(c["source"] == "catalog.md" for c in chunks))

    def test_long_text_overlap(self):
        text = "# T\n\n" + " ".join(f"word{i}" for i in range(400))
        chunks = chunk_document("t.md", text, max_chars=300, overlap=60)
        self.assertGreater(len(chunks), 1)
        tail = chunks[0]["text"][-40:]
        self.assertTrue(any(w in chunks[1]["text"] for w in tail.split()))


class AskTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.index = make_index(Path(self.tmp.name))

    def tearDown(self):
        self.tmp.cleanup()

    def test_ranking_and_citation(self):
        result = self.index.ask("How much does the Mega Mendung scarf cost?")
        self.assertFalse(result["refused"])
        self.assertIn("349000", result["answer"])
        self.assertIn("[catalog.md §Scarves]", result["answer"])

    def test_refusal_when_not_in_documents(self):
        result = self.index.ask("What is the bitcoin wallet address for Mars?")
        self.assertTrue(result["refused"])
        self.assertIn("not in the documents", result["answer"])
        self.assertEqual(result["citations"], [])

    def test_index_roundtrip(self):
        path = Path(self.tmp.name) / "index.json"
        self.index.save(path)
        loaded = Index.load(path)
        self.assertEqual(len(loaded.chunks), len(self.index.chunks))

    def test_telegram_stub_reply(self):
        update = {"message": {"text": "Kawung tote bag price?",
                              "chat": {"id": 42}}}
        reply = handle_update(update, self.index)
        self.assertEqual(reply["chat_id"], 42)
        self.assertIn("129000", reply["text"])


class HttpTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.server = make_server(make_index(Path(self.tmp.name)), port=0)
        self.port = self.server.server_address[1]
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()
        self.tmp.cleanup()

    def test_health(self):
        with urllib.request.urlopen(f"http://127.0.0.1:{self.port}/health") as r:
            data = json.loads(r.read())
        self.assertEqual(data["status"], "ok")
        self.assertGreater(data["chunks"], 0)

    def test_ask_endpoint(self):
        req = urllib.request.Request(
            f"http://127.0.0.1:{self.port}/ask",
            data=json.dumps({"question": "Mega Mendung scarf cost?"}).encode(),
            headers={"Content-Type": "application/json"}, method="POST")
        with urllib.request.urlopen(req) as r:
            data = json.loads(r.read())
        self.assertFalse(data["refused"])
        self.assertIn("349000", data["answer"])


class PdfTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)
        self.pdf = self.dir / "price-list.pdf"
        write_simple_pdf(self.pdf, [
            ["Arunika Price List",
             "The gift wrapping service costs 15000 rupiah per box."],
            ["Workshop Tours",
             "The workshop tour ticket costs 85000 rupiah per person."],
        ])

    def tearDown(self):
        self.tmp.cleanup()

    def test_pdf_text_and_page_citation(self):
        index = Index.build([self.pdf])
        result = index.ask("How much does gift wrapping cost per box?")
        self.assertFalse(result["refused"])
        self.assertIn("15000", result["answer"])
        self.assertIn("[price-list.pdf §page 1]", result["answer"])
        result2 = index.ask("Workshop tour ticket cost per person?")
        self.assertIn("[price-list.pdf §page 2]", result2["answer"])

    def test_pdf_stdlib_fallback_parser(self):
        pages = extract_pdf_pages(self.pdf, use_pdftotext=False)
        self.assertEqual(len(pages), 2)
        self.assertIn("15000", pages[0])
        self.assertIn("85000", pages[1])

    def test_pdf_without_text_needs_ocr(self):
        blank = self.dir / "scan.pdf"
        write_simple_pdf(blank, [[""]])  # no text operators with content
        with self.assertRaises(PdfNoTextError) as ctx:
            extract_pdf_pages(blank)
        self.assertIn("OCR", str(ctx.exception))


class WidgetRouteTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.server = make_server(make_index(Path(self.tmp.name)), port=0)
        self.port = self.server.server_address[1]
        self.thread = threading.Thread(target=self.server.serve_forever,
                                       daemon=True)
        self.thread.start()

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()
        self.tmp.cleanup()

    def _get(self, path):
        conn = http.client.HTTPConnection("127.0.0.1", self.port, timeout=5)
        conn.request("GET", path)
        resp = conn.getresponse()
        body = resp.read().decode("utf-8", errors="replace")
        conn.close()
        return resp.status, body

    def test_widget_js_served(self):
        status, body = self._get("/widget.js")
        self.assertEqual(status, 200)
        self.assertIn("RagBotWidget", body)
        self.assertIn("textContent", body)

    def test_demo_html_served(self):
        status, body = self._get("/demo.html")
        self.assertEqual(status, 200)
        self.assertIn("/widget.js", body)
        self.assertIn("viewport", body)

    def test_path_traversal_blocked(self):
        for path in ("/../core.py", "/static/../core.py",
                     "/%2e%2e/core.py", "/widget.js/../core.py",
                     "/demo.html/../../etc/passwd"):
            status, body = self._get(path)
            self.assertEqual(status, 404, path)
            self.assertNotIn("class Index", body)


if __name__ == "__main__":
    unittest.main()


class StemmingTest(unittest.TestCase):
    def test_english_forms_agree(self):
        self.assertEqual(_stem("shipping"), _stem("shipped"))
        self.assertEqual(_stem("shipping"), _stem("ship"))
        self.assertEqual(_stem("washing"), _stem("wash"))
        self.assertEqual(_stem("sizes"), _stem("size"))
        self.assertEqual(_stem("closed"), _stem("close"))
        self.assertEqual(_stem("closing"), _stem("close"))
        self.assertEqual(_stem("deliveries"), _stem("delivery"))
        self.assertEqual(_stem("prices"), _stem("price"))

    def test_indonesian_forms_agree(self):
        self.assertEqual(_stem("harganya"), "harga")
        self.assertEqual(_stem("pesanan"), "pesan")
        self.assertEqual(_stem("kembalikan"), "kembali")
        self.assertEqual(_stem("berbelanja"), "belanja")

    def test_no_collisions(self):
        # Affix stripping must not merge different words.
        self.assertNotEqual(_stem("close"), _stem("closet"))
        self.assertNotEqual(_stem("price"), _stem("pride"))
        self.assertNotEqual(_stem("open"), _stem("opera"))
        self.assertEqual(_stem("beras"), "beras")      # rice, not ber-+as
        self.assertEqual(_stem("dinding"), "dinding")  # wall, not di-+nding
        self.assertEqual(_stem("diagonal"), "diagonal")
        self.assertEqual(_stem("discount"), "discount")
        self.assertEqual(_stem("bulan"), "bulan")      # month, not bul-


class SynonymTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.index = make_index(Path(self.tmp.name))

    def tearDown(self):
        self.tmp.cleanup()

    def test_expansion_weights(self):
        weights = expand_query(tokenize("harga syal"))
        self.assertEqual(weights["harga"], 1.0)
        self.assertEqual(weights["syal"], 1.0)
        self.assertEqual(weights["cost"], SYNONYM_WEIGHT)
        self.assertEqual(weights["scarf"], SYNONYM_WEIGHT)
        self.assertLess(SYNONYM_WEIGHT, 1.0)

    def test_indonesian_question_english_documents(self):
        result = self.index.ask("Berapa harga syal Mega Mendung?")
        self.assertFalse(result["refused"])
        self.assertIn("349000", result["answer"])
        self.assertIn("[catalog.md §Scarves]", result["answer"])

    def test_synonym_trap_still_refused(self):
        # Names a real product, but asks about a concept (lifetime
        # warranty) the documents never mention.
        result = self.index.ask(
            "Apakah syal Mega Mendung bergaransi seumur hidup?")
        self.assertTrue(result["refused"])
        self.assertEqual(result["citations"], [])
