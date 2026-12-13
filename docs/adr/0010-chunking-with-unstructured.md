# 10. Chunking with Unstructured (open-source library, Markdown only)

Status: accepted · 2026-12-13 (requested by Devansh)

## Context
The corpus is already clean Markdown in JSONL (`text`, `title`, `section_path`, links, license). It needs splitting into chunks that respect headings, keep tables whole and carry the record's metadata. Devansh's rule: no local models.

## Decision
- Use **`unstructured`** (Apache-2.0, open-source Python library; 0.27.x on `main`, 13 Dec 2026) at index time on your laptop. Install only the Markdown extra: `unstructured[md]`. Not `[all-docs]` or `[pdf]`: those pull in `unstructured-inference` (local layout and OCR models).
- Pipeline per record: `partition_md(text=record["text"])` → elements (`Title`, `NarrativeText`, `ListItem`, `Table`, ...) → chunker → your `Chunk` with the record's `doc_id`, `section_path`, `url`, `web_url`, `license`, `attribution`, plus the nearest heading path from the chunk's `Title` elements (that is the citation and gold-label unit).
- Two chunkers, chosen by config:
  - `chunk_elements` ("basic"): fills chunks up to a size, ignoring headings. This is the M3 baseline, replacing the hand-written fixed-token chunker.
  - `chunk_by_title`: starts a new chunk at each heading, merges tiny sections (`combine_text_under_n_chars`), and never mixes two sections. Experiment E2 compares the two.
- Size knobs are in **characters**, not tokens: `max_characters` (hard cap), `new_after_n_chars` (soft cap), `overlap`. Use about 4 characters per token: E1's 250 / 500 / 1000 tokens become `max_characters` 1000 / 2000 / 4000.
- Tables come out as `Table` elements that are never merged with prose; a table over the size cap is split into `TableChunk`s.
- **No hosted Unstructured API or platform**: the library does Markdown without any model, so sending 58M characters to a paid service buys nothing.

## Things to check in M1 (write the result into this ADR)
1. **Code blocks**: check that fenced code keeps its line breaks and indentation after `partition_md`. If it gets flattened, pre-split code fences yourself and pass them through as their own elements.
2. **Markdown tables**: check that pipe tables become `Table` elements, with HTML in `metadata.text_as_html`.
3. **NLTK data**: Unstructured may download NLTK data (the Punkt sentence splitter and a part-of-speech tagger) to classify plain text. These are small classic statistical NLP files run on your laptop at index time, not neural models, but they are local model files. Devansh accepted these NLTK files as fine (13 Dec 2026); they are an allowed exception to the no-local-models rule, used only at index time.

## Alternatives
- Hand-written splitter on Markdown headings (previous draft): fewer dependencies and full control, but more code to write.
- LangChain `MarkdownHeaderTextSplitter`: simple, but you chose Unstructured, and it adds the LangChain text-splitters package.
- Unstructured `partition_pdf(strategy="hi_res")` for the Erickson PDFs: uses local layout models, so it's ruled out. `strategy="fast"` (pdfminer text, no model) needs the `[pdf]` extra, which pulls in the model packages; keep pdfplumber for the optional PDF track.

## Consequences
- Chunks are defined by character counts; record the token count of each chunk too, so tables in the README can be in tokens.
- Unstructured is a heavy dependency; keep it in an `index` dependency group so the API image doesn't install it.
