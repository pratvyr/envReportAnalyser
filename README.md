# env-report-analyser

An LLM-assisted environmental report analyser that still works with **no API
key and no internet**. Paste in incident reports (smog complaints, sewage in a
canal, a chemical leak…) and it extracts locations / pollutants / dates /
affected medium (air, water, soil), scores severity with transparent rules,
clusters near-duplicate reports of the same incident, summarises each one, and
exports JSON/CSV.

Built 30 Dec 2026 as one of my daily engineering projects (Track 2: AI that
helps). I'm a 2nd-year ECE student at DTU, mostly embedded/IoT — this was me
practising the software side: designing an LLM integration that doesn't fall
over the moment you don't have a key.

## Why the mock provider is the default

Every "AI tool" demo I saw died without an API key. So the provider layer is
an interface (`complete(messages) -> text`, Claude/OpenAI chat-completion
shape) with three implementations:

| Provider | When | Needs |
|---|---|---|
| `mock` (default) | always, offline | nothing — rule-based extractive summary, labelled `[mock provider - rule-based, not an LLM]` in the output |
| `claude` | `LLM_PROVIDER=claude` | `ANTHROPIC_API_KEY` env var |
| `openai` | `LLM_PROVIDER=openai` | `OPENAI_API_KEY` env var |

Keys are read only from environment variables, never hardcoded, never logged.
If a real provider fails mid-batch, the pipeline falls back to extractive
summarisation and marks the result `extractive-fallback` instead of losing
everything. Tests never make network calls.

## How it works

```
ingest (file / --text, split on --- lines)
  -> extraction   keyword/regex: pollutants, media, dates, locations,
                  severity cues, vulnerable groups (school/hospital/…)
  -> scoring      weighted rules, 0–100, every point explained in `reasons`
  -> summary      provider (mock extractive by default)
  -> clustering   TF-IDF + cosine from scratch, union-find grouping
  -> export       text / JSON / CSV
```

No third-party dependencies — stdlib only. TF-IDF is implemented by hand in
`clustering.py` because I wanted to actually understand it, not import it.

## Setup

```bash
git clone https://github.com/pratvyr/env-report-analyser
cd env-report-analyser
# no install needed for a quick run:
PYTHONPATH=src python3 -m env_report_analyser examples/sample_reports.txt
# or install the CLI:
pip install -e .
env-report-analyser examples/sample_reports.txt --format json
```

Optional real LLM:

```bash
export LLM_PROVIDER=claude        # or openai
export ANTHROPIC_API_KEY=...      # your own key, from your shell env
env-report-analyser examples/single_report.txt
```

## Usage

```bash
# file with several reports separated by --- lines (fictional example data)
PYTHONPATH=src python3 -m env_report_analyser examples/sample_reports.txt

# pasted text, JSON out
PYTHONPATH=src python3 -m env_report_analyser \
  --text "An ammonia leak near Green Valley on 2026-12-30 forced an evacuation. Workers were hospitalised." \
  --format json

# CSV to a file, looser duplicate clustering
PYTHONPATH=src python3 -m env_report_analyser reports.txt --format csv -o out.csv --threshold 0.35
```

Actual output on the bundled fictional samples (first two reports; note they
land in the same cluster — same smog incident reported twice):

```
[R001] cluster=0 severity=82.0/100 (critical) provider=mock
  media=['air'] pollutants=['smoke', 'particulate matter']
  locations=- dates=['2026-12-28']
  why: base +5; 2 pollutant type(s) +18; media air +6; cue 'severe' +10; cue 'hazardous' +12; cue 'choking' +10; cue 'foul smell' +5; vulnerable school,children +16
  summary: [mock provider - rule-based, not an LLM] Severe smog and smoke covered Rohini on 2026-12-28. ...
[R002] cluster=0 severity=82.0/100 (critical) provider=mock
  media=['air'] pollutants=['smoke', 'particulate matter']
  locations=['Rohini'] dates=['29 Dec 2026']
  ...
[R003] cluster=1 severity=48.0/100 (high) provider=mock
  media=['water'] pollutants=['sewage', 'industrial discharge']
  locations=['Sector 62'] dates=['2026-12-27']
```

## Tests

```bash
PYTHONPATH=src python3 -m unittest discover -s tests -v
# Ran 37 tests ... OK   (2026-12-30, Python 3.12)
```

Covers extraction, scoring/bands, TF-IDF clustering, mock provider, provider
misconfiguration (no key → clean error, no network), pipeline fallback,
JSON/CSV export, CLI success/error paths, empty input, unicode, malformed
UTF-8 files, and very long text truncation.

## Limitations (honest ones)

- Extraction is keyword/regex, not NER. It misses paraphrases, doesn't handle
  negation ("no oil spill was found" still matches), and location detection
  needs a preposition — "smoke covered Rohini" gives no location, "smoke in
  Rohini" does (you can see this in R001 vs R002 above).
- Severity weights are hand-picked, **not** calibrated on labelled incident
  data. The score is a triage hint with reasons attached, not a measurement.
- The mock "summary" is extractive sentence ranking. It cannot infer causes
  or merge facts across reports the way a real LLM could.
- Clustering is lexical: two reports of one incident in very different words
  (or different languages) won't group. Embeddings would fix that.
- Sample data in `examples/` is **fictional**, invented for demo/tests.

## TODO

- [ ] Negation handling in extraction ("no leak detected")
- [ ] Hindi/Hinglish keyword lists (a lot of real reports here aren't English)
- [ ] Calibrate severity weights against a small hand-labelled set
- [ ] Optional embedding-based clustering behind the same interface
- [ ] Map view of clustered incidents by extracted location

## License

MIT — see [LICENSE](LICENSE).
