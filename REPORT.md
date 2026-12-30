# Report — env-report-analyser (2026-12-30)

Track 2 of my daily engineering projects: **AI that helps** (environment).

## Objective

Build an environmental incident-report analyser that uses an LLM where it
helps (summarisation) but stays fully usable offline: structured extraction,
transparent severity scoring, duplicate clustering, and JSON/CSV export, with
a rule-based mock provider as the default so anyone can run and test it
without an API key.

## Architecture

Stdlib-only Python package (`src/env_report_analyser/`), one module per job:

- `config.py` — settings; API keys only from env vars (`ANTHROPIC_API_KEY`,
  `OPENAI_API_KEY`, `LLM_PROVIDER`, `LLM_MODEL`).
- `providers.py` — provider-agnostic chat-completion interface
  (`ChatMessage`/`ChatResponse`). `MockProvider` (offline, deterministic,
  extractive, output labelled as mock), `ClaudeProvider`, `OpenAIProvider`
  (urllib HTTP, only constructed when selected *and* key present; unknown or
  key-less providers raise `ProviderError` instead of silently calling out).
- `extraction.py` — keyword/regex extraction: 12 pollutant categories,
  air/water/soil media, 4 date formats, preposition-based locations,
  severity cues, vulnerable groups.
- `scoring.py` — weighted severity 0–100 (low/moderate/high/critical) with a
  human-readable `reasons` list for every point added or subtracted.
- `clustering.py` — TF-IDF (log-TF, smoothed IDF, L2-normalised) and cosine
  similarity implemented from scratch; union-find grouping at a configurable
  threshold (default 0.45).
- `summarise.py` — extractive sentence-ranking summary (mock + fallback).
- `ingest.py` — file/paste input, `---`/`===` report separators, malformed
  UTF-8 decoded with replacement instead of crashing.
- `analyser.py` — pipeline; per-report provider failure falls back to
  extractive summary (`extractive-fallback`) rather than failing the batch;
  very long input truncated at a configurable cap and flagged.
- `export.py` / `cli.py` — text/JSON/CSV export; argparse CLI with clean
  exit code 2 on missing/empty input or provider misconfiguration.

Sample inputs in `examples/` are clearly fictional, invented for demo/tests.

## Tests actually run

Command: `PYTHONPATH=src python3 -m unittest discover -s tests -v`
(Python 3.12.3, 2026-12-30)

**Result: 37 tests ran, all passed (`OK`), ~0.01 s. No network calls.**

Coverage by area: extraction (pollutants, media, date formats, locations,
vulnerable groups, empty/whitespace, unicode/Hindi text), scoring (severe >
minor ordering, 0–100 clamping, reason transparency, band boundaries),
clustering (near-duplicates group, distinct incidents don't, identical-text
cosine ≈ 1, disjoint ≈ 0, stopword removal), providers (mock default +
labelling, empty report, unknown provider and missing-key errors without
network), summarisation, pipeline (single/batch, truncation flag, failing
provider fallback), export (JSON parse, CSV header/rows, text), ingest
(separators, malformed bytes, missing file), CLI (text/JSON/CSV+output file,
no-input/missing-file/empty-file error codes).

Manual smoke run on `examples/sample_reports.txt`: 4 fictional reports →
the two Rohini smog reports clustered together (cluster 0, severity
82/100 critical), sewage report cluster 1 (48/100 high), contained plastic
litter cluster 2 (0/100 low after negative cues). Output reproduced in the
README.

## Limitations

- Rule-based extraction misses paraphrases and negation; location detection
  requires a preposition ("covered Rohini" → no location; visible in the
  sample run). Not NER, no accuracy claim is made.
- Severity weights are hand-chosen heuristics, not calibrated on labelled
  data; treat scores as explainable triage hints only.
- Mock summaries are extractive, not generative; real-provider quality was
  **not** tested (no keys used, no network in tests) — that code path is
  exercised only up to its configuration errors.
- Lexical clustering won't group same-incident reports written very
  differently or in different languages.

## Next steps

1. Negation handling and Hindi/Hinglish keyword lists.
2. Hand-label ~50 sample reports and calibrate severity weights + cluster
   threshold against them.
3. Optional embedding clustering behind the existing interface.
4. Try the real Claude/OpenAI providers end-to-end with my own key and
   compare summaries against the extractive baseline.
