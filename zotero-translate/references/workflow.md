# Translation Workflow

Use a configured and authorized API when available. Otherwise use batches. Pass the requested language, output mode and retention options at collect. For a Chinese local copy use `--lang-out zh --output-mode mono --watermark-output-mode no_watermark --keep-artifacts`.

```text
collect -> api translate -> validate -> render
```

Fallback route:

```text
collect -> term batches if needed -> glossary -> translation batches -> validate -> render
```

The collect phase writes `run_manifest.json`, `context_pack.md`, `segments.jsonl`, and `translations.jsonl` in the run directory. API translation adds `api_results.jsonl`. Term extraction adds `term_batches/`, `glossary_results/`, and `auto_glossary.csv`. Batch translation adds `batches/`, `batches/batch_manifest.json`, and `batch_results/`.

Use the requested scope and keep reusable results. Local delivery ends with the checks in SKILL.md. Attachment and cleanup are separate opt-in operations.

Never use public machine-translation backends such as `pdf2zh --google`, `pdf2zh --bing`, `GoogleTranslator`, `BingTranslator`, `deep-translator`, `googletrans`, or `translatepy`. The orchestration script blocks those backends. If the configured OpenAI-compatible API is unavailable, fail closed into the agent-batch route.

## API Route

Check an authorized API with `scripts/check_api.py` using the local configuration. Keep credentials out of commands and output.
If `apiAvailable` is false, use `--force-agent-route` during collect and the batch route below. Otherwise collect, then use `api-translate`.

Persist API settings only on explicit request, using a local configuration excluded from shared files.
Then translate:

```bash
python "$skillDir/scripts/run_pdf2zh.py" \
  --phase api-translate \
  --run-dir "<run-dir>"
```

Accepted prompt-mapped options: `--api-base-url`, `--api-port`, `--api-model`, `--api-temperature`, `--api-max-tokens`, `--api-qps`, `--api-timeout`, `--api-retries`, and `--api-extra-instruction`.

If the API is unavailable, continue with batches. After successful API validation, render and verify the actual PDF.

## Term Route

Reuse a suitable glossary or build term batches when the paper needs one. To skip generation pass `--no-auto-glossary` when building translation batches.

```bash
python "$skillDir/scripts/run_pdf2zh.py" \
  --phase build-glossary-batches \
  --run-dir "<run-dir>"
```

Inputs for term extraction in the current session or an authorized worker:

- one `term_batches/term_batch_*.jsonl`
- matching `term_batch_*.prompt.md`
- `context_pack.md`

Translate terms from the assigned JSONL and context pack only. Use no external translators or delegated translation services.

Each term result line must be one JSON object:

```json
{"source":"<source term>","target":"<target term>","tgt_lng":"<target language>","notes":""}
```

Merge term results:

```bash
python "$skillDir/scripts/run_pdf2zh.py" \
  --phase merge-glossary \
  --run-dir "<run-dir>"
```

`auto_glossary.csv` uses BabelDOC-compatible columns: `source,target,tgt_lng`.

## Batch Route

Build batches:

```bash
python "$skillDir/scripts/run_pdf2zh.py" \
  --phase build-batches \
  --run-dir "<run-dir>" \
  --max-parallel-agents <cap>
```

Replace `<cap>` with the allowed number of concurrent workers. A single session may process multiple batches in sequence.

If `auto_glossary.csv` exists, `build-batches` injects matched terms into each `batch_*.jsonl` and writes `batch_*.glossary.md`. User-provided CSV glossaries can be added with `--glossary-csv "<path>"`.

Inputs for each batch:

- one `batches/batch_*.jsonl`
- matching `batch_*.prompt.md`
- matching `batch_*.glossary.md` if present
- `context_pack.md`
- this result contract

Translate directly from the supplied material. Each worker writes only its own batch result. Keep rendering, attachment and cleanup out of batch processing.

## Batch Result Contract

Each output line must be one JSON object:

```json
{"id":"<same id>","source":"<same source text>","target":"<translated text>","notes":""}
```

Rules:

- Output JSONL only.
- Preserve `id` exactly.
- Preserve protected tokens, math, citations, URLs, DOIs, arXiv IDs, XML-like tags, and rich-text tags exactly.
- Copy bibliography entries verbatim into `target`. Preserve language and code examples with their translations. For other prose, `target` contains the complete translation.
- Save as `<run-dir>/batch_results/batch_0001.jsonl`, matching the assigned input batch.

Validate and merge:

```bash
python "$skillDir/scripts/run_pdf2zh.py" \
  --phase validate \
  --run-dir "<run-dir>"
```

Reassign only failed or missing batches, then rerun validation.

## Current-Chat Fallback

For direct processing in this session, map each `segments.jsonl` entry to one row in `translations.jsonl`:

```json
{"id":"<same id>","source":"<same source text>","target":"<translated text>"}
```

Then validate in place:

```bash
python "$skillDir/scripts/validate_translations.py" \
  "<run-dir>/segments.jsonl" \
  "<run-dir>/translations.jsonl" \
  --write-translations "<run-dir>/translations.jsonl" \
  --missing-path "<run-dir>/missing_segments.jsonl"
```
