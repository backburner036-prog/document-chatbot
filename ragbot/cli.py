"""CLI: ingest / ask / eval / serve.

Examples:
  python3 -m ragbot.cli ingest demo/docs -o demo/index.json
  python3 -m ragbot.cli ask --index demo/index.json "How much is Mega Mendung batik?"
  python3 -m ragbot.cli eval --index demo/index.json --questions demo/questions.json --out eval.md
  python3 -m ragbot.cli serve --index demo/index.json --port 8000
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .core import Index
from .pdf import PdfNoTextError
from .server import serve

SUPPORTED = {".md", ".txt", ".pdf"}


def cmd_ingest(args) -> int:
    paths: list[Path] = []
    for raw in args.paths:
        p = Path(raw)
        if p.is_dir():
            for ext in ("*.md", "*.txt", "*.pdf"):
                paths.extend(sorted(p.glob(ext)))
        elif p.is_file():
            if p.suffix.lower() not in SUPPORTED:
                print(f"unsupported file type: {p} "
                      "(use .md, .txt, or text-based .pdf)", file=sys.stderr)
                return 2
            paths.append(p)
        else:
            print(f"not found: {p}", file=sys.stderr)
            return 2
    if not paths:
        print("no .md/.txt/.pdf documents found", file=sys.stderr)
        return 2
    try:
        index = Index.build(paths)
    except PdfNoTextError as exc:
        print(f"ingest failed: {exc}", file=sys.stderr)
        return 2
    out = Path(args.output)
    out.parent.mkdir(parents=True, exist_ok=True)
    index.save(out)
    print(f"ingested {len(paths)} document(s), {len(index.chunks)} chunk(s) -> {out}")
    return 0


def cmd_ask(args) -> int:
    index = Index.load(Path(args.index))
    result = index.ask(args.question)
    print(result["answer"])
    print(f"(refused={result['refused']} score={result['score']})")
    return 0


def run_eval(index: Index, questions: list[dict]) -> dict:
    rows, answerable, cited_ok, keyword_ok = [], 0, 0, 0
    refusals, refusal_ok = 0, 0
    for q in questions:
        result = index.ask(q["question"])
        if q.get("expect_refusal"):
            refusals += 1
            ok = result["refused"]
            refusal_ok += ok
            rows.append((q["question"], "refuse", ok, result["answer"]))
        else:
            answerable += 1
            cite_ok = any(q["expect_source"] in c for c in result["citations"])
            kw_ok = all(k.lower() in result["answer"].lower()
                        for k in q.get("expect_keywords", []))
            cited_ok += cite_ok
            keyword_ok += kw_ok
            rows.append((q["question"], q["expect_source"],
                         cite_ok and kw_ok and not result["refused"],
                         result["answer"]))
    return {
        "total": len(questions), "answerable": answerable,
        "citation_ok": cited_ok, "keyword_ok": keyword_ok,
        "refusals": refusals, "refusal_ok": refusal_ok, "rows": rows,
    }


def cmd_eval(args) -> int:
    index = Index.load(Path(args.index))
    questions = json.loads(Path(args.questions).read_text(encoding="utf-8"))
    r = run_eval(index, questions)
    lines = [
        "# Eval report — rag-bot demo",
        "",
        f"- Questions: {r['total']} ({r['answerable']} answerable, "
        f"{r['refusals']} must-refuse)",
        f"- Citation accuracy: {r['citation_ok']}/{r['answerable']}",
        f"- Keyword accuracy: {r['keyword_ok']}/{r['answerable']}",
        f"- Correct refusals: {r['refusal_ok']}/{r['refusals']}",
        "",
        "| # | Question | Expected | Pass | Answer |",
        "|---|---|---|---|---|",
    ]
    for i, (q, expected, ok, answer) in enumerate(r["rows"], 1):
        safe = answer.replace("|", "\\|")
        lines.append(f"| {i} | {q} | {expected} | {'yes' if ok else 'NO'} | {safe} |")
    report = "\n".join(lines) + "\n"
    Path(args.out).write_text(report, encoding="utf-8")
    print(report)
    passed = (r["citation_ok"] == r["answerable"]
              and r["keyword_ok"] == r["answerable"]
              and r["refusal_ok"] == r["refusals"])
    return 0 if passed else 1


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(prog="ragbot")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("ingest")
    p.add_argument("paths", nargs="+")
    p.add_argument("-o", "--output", default="index.json")
    p.set_defaults(func=cmd_ingest)

    p = sub.add_parser("ask")
    p.add_argument("--index", required=True)
    p.add_argument("question")
    p.set_defaults(func=cmd_ask)

    p = sub.add_parser("eval")
    p.add_argument("--index", required=True)
    p.add_argument("--questions", required=True)
    p.add_argument("--out", default="eval.md")
    p.set_defaults(func=cmd_eval)

    p = sub.add_parser("serve")
    p.add_argument("--index", required=True)
    p.add_argument("--host", default="127.0.0.1")
    p.add_argument("--port", type=int, default=8000)
    p.set_defaults(func=lambda a: (serve(Path(a.index), a.host, a.port), 0)[1])

    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
