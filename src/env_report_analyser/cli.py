"""CLI: env-report-analyser [file] [--text ...] [--format text|json|csv]"""
from __future__ import annotations

import argparse
import logging
import sys

from .analyser import analyse_reports
from .config import Config
from .export import to_csv, to_json, to_text
from .ingest import read_file, split_reports
from .providers import ProviderError


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="env-report-analyser",
        description="Analyse environmental incident reports (offline mock LLM by default).")
    p.add_argument("file", nargs="?", help="text file; reports separated by --- lines")
    p.add_argument("--text", help="analyse this pasted report text instead of a file")
    p.add_argument("--format", choices=["text", "json", "csv"], default="text")
    p.add_argument("--output", "-o", help="write output here instead of stdout")
    p.add_argument("--provider", choices=["mock", "claude", "openai"],
                   help="override LLM_PROVIDER (real providers need env-var API keys)")
    p.add_argument("--threshold", type=float, help="clustering cosine threshold 0..1")
    p.add_argument("--verbose", "-v", action="store_true")
    return p


def main(argv=None) -> int:
    args = build_parser().parse_args(argv)
    logging.basicConfig(level=logging.DEBUG if args.verbose else logging.WARNING,
                        format="%(levelname)s %(name)s: %(message)s")
    if args.text:
        texts = split_reports(args.text) or [args.text]
    elif args.file:
        try:
            texts = split_reports(read_file(args.file))
        except FileNotFoundError as exc:
            print(f"error: {exc}", file=sys.stderr)
            return 2
    else:
        print("error: give a file path or --text", file=sys.stderr)
        return 2
    if not texts:
        print("error: no reports found (input was empty)", file=sys.stderr)
        return 2

    config = Config.from_env()
    if args.provider:
        config.provider = args.provider
    if args.threshold is not None:
        config.cluster_threshold = args.threshold

    try:
        results = analyse_reports(texts, config)
    except ProviderError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    out = {"text": to_text, "json": to_json, "csv": to_csv}[args.format](results)
    if args.output:
        with open(args.output, "w", encoding="utf-8") as fh:
            fh.write(out + "\n")
        print(f"wrote {len(results)} result(s) to {args.output}", file=sys.stderr)
    else:
        print(out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
