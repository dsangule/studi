# CS corpus for the RAG project

8,318,561 words in 5,624 documents from 17 openly licensed computer-science books and documentation sets. That is about the size of the full NCERT set for classes 6 to 12 (see "Size target" below). Built on 13 Dec 2026.

The data is **cleaned and unchunked**: one JSON line per document (a chapter, a section page or a doc page), with Markdown text and full provenance. Chunking is your job, because it is one of the experiments in the plan (`docs/plan/PLAN.md`).

## Layout

```
data/cs-corpus/
  README.md              this file
  manifest.json          one entry per source: license, authors, upstream repo, commit, counts
  docs/<source>.jsonl    the corpus, one file per source
  raw/algorithms-erickson/*.pdf   original PDFs of one book, for the PDF-extraction exercise (M1)
  tools/build_corpus.py  the script that built docs/ from upstream git clones
```

## Record format (one JSON object per line)

| Field | Meaning |
|---|---|
| `id` | `<source_id>/<path in upstream repo>`, stable and unique |
| `source_id` | Which source (see table below) |
| `title` | Document title |
| `section_path` | Hierarchy from book down to this document, e.g. `["Computer Networks: A Systems Approach", "direct", "2.8 Access Networks"]` |
| `url` | GitHub permalink to the exact upstream file at the pinned commit (always valid) |
| `web_url` | Human-readable page on the official site, where it could be derived; else `null` |
| `license`, `license_url` | SPDX-style id and link |
| `attribution` | Ready-to-display credit line, including the required "changes made" note |
| `format` | Always `markdown` |
| `word_count` | Words in `text` |
| `outline` | The document's Markdown headings in order, e.g. `["# 5.2 Reliable Byte Stream (TCP)", "## End-to-End Issues", ...]` (first 200) |
| `text` | Cleaned Markdown. Headings, lists, tables, code blocks and `$...$` maths are kept. Images are replaced by `[Figure: alt text]` where alt text existed |

## Sources

| id | Title | Area | License | Docs | Words | Upstream |
|---|---|---|---|---|---|---|
| `cn-systems-approach` | Computer Networks: A Systems Approach | Computer networks | CC-BY-4.0 | 64 | 230,100 | [repo](https://github.com/SystemsApproach/book) @ `ed40b37e5e` |
| `algorithms-erickson` | Algorithms | Algorithms | CC-BY-4.0 | 13 | 165,747 | [repo](https://github.com/jeffgerickson/algorithms) @ `9d4f235ac5` |
| `open-data-structures` | Open Data Structures | Data structures | CC-BY-2.5-CA | 14 | 52,282 | [repo](https://github.com/patmorin/ods) @ `9d22c44906` |
| `cs-from-the-bottom-up` | Computer Science from the Bottom Up | OS, computer architecture | CC-BY-SA-3.0 | 11 | 59,186 | [repo](https://github.com/ianw/bottomupcs) @ `5ab2ce5c3b` |
| `sicp` | Structure and Interpretation of Computer Programs (2nd ed.) | Programming, interpreters | CC-BY-SA-4.0 | 36 | 200,158 | [repo](https://github.com/sarabander/sicp) @ `bda03f79d6` |
| `xv6-book` | xv6: a simple, Unix-like teaching operating system | Operating systems | MIT | 12 | 36,679 | [repo](https://github.com/mit-pdos/xv6-riscv-book) @ `fa3b46bc43` |
| `opendsa` | OpenDSA (data structures, algorithms, formal languages) | DSA, formal languages, slides | MIT | 650 | 772,375 | [repo](https://github.com/OpenDSA/OpenDSA) @ `8e79953e07` |
| `system-design-primer` | The System Design Primer | System design | CC-BY-4.0 | 1 | 12,037 | [repo](https://github.com/donnemartin/system-design-primer) @ `ae9bbd7b02` |
| `riscv-isa-manual` | The RISC-V Instruction Set Manual | Computer organisation (ISA) | CC-BY-4.0 | 120 | 682,239 | [repo](https://github.com/riscv/riscv-isa-manual) @ `dcc31ea984` |
| `rust-book` | The Rust Programming Language | Programming language | MIT OR Apache-2.0 | 109 | 213,082 | [repo](https://github.com/rust-lang/book) @ `c976903459` |
| `hf-llm-course` | Hugging Face LLM Course | LLMs, NLP | Apache-2.0 | 104 | 162,348 | [repo](https://github.com/huggingface/course) @ `8b893f0ede` |
| `aosa` | The Architecture of Open Source Applications (Vol. 1, Vol. 2, Performance, 500 Lines) | Software architecture | CC-BY-3.0 | 85 | 568,436 | [repo](https://github.com/aosabook/aosabook) @ `12308deff8` |
| `postgresql-docs` | PostgreSQL Documentation | DBMS | PostgreSQL | 377 | 873,280 | [repo](https://github.com/postgres/postgres) @ `53f0278cba` |
| `python-docs` | Python Documentation | Python language and stdlib | PSF-2.0 | 502 | 1,420,501 | [repo](https://github.com/python/cpython) @ `aa2d5ad5af` |
| `d2l` | Dive into Deep Learning | Deep learning | CC-BY-SA-4.0 | 188 | 374,885 | [repo](https://github.com/d2l-ai/d2l-en) @ `23d7a5aecc` |
| `kubernetes-docs` | Kubernetes Documentation | Cloud, containers | CC-BY-4.0 | 744 | 752,931 | [repo](https://github.com/kubernetes/website) @ `6bb39a91f6` |
| `mdn-web-docs` | MDN Web Docs (JavaScript, HTTP, Learn web development, Glossary) | Web, HTTP, JavaScript | CC-BY-SA-2.5 | 2,594 | 1,742,295 | [repo](https://github.com/mdn/content) @ `4c2dd661f3` |

Every license was read from the upstream repository's own LICENSE/COPYING file or its stated license text at the pinned commit. All of them allow copying, modification (including conversion and summarising) and redistribution, with attribution. None is NonCommercial, NoDerivatives or has an AI-use restriction.

**ShareAlike sources** (`sicp`, `d2l`, `cs-from-the-bottom-up`, `mdn-web-docs`): if you redistribute these files, or your modified versions of them, keep them under the same license. Answers your RAG shows with attribution and a link are fine.

## Rejected during collection

| Source | Why |
|---|---|
| SystemsApproach TCP Congestion Control, SDN, 5G, Private 5G, Edge Cloud Ops | CC BY-NC-ND 4.0 (only the main *Computer Networks* book is CC BY) |
| *Discrete Mathematics: An Open Introduction* (Levin) | 4th edition onward is CC BY-NC-SA |
| *Operating Systems: From 0 to 1* (tuhdo/os01) | No license file, so no reuse rights |
| OpenStax *Introduction to Computer Science* and others | CC BY-NC-SA, and OpenStax forbids ingestion into generative-AI offerings without permission |
| *OSTEP*, *Dive into Systems*, *Crafting Interpreters*, *Pro Git*, *Think* series | Free to read, but NC/ND or all-rights-reserved |
| Wikipedia | License is fine (CC BY-SA 4.0), but this session's network could not reach it. Worth adding later for breadth |

## Size target: how big is NCERT?

NCERT's 2025 price list has about **114 English-medium textbook titles for classes 6 to 12** (Class 6: 7, Class 7: 9, Class 8: 9, Class 9: 9, Class 10: 10, Class 11: 35, Class 12: 35). The list has no page counts. At an assumed 150 to 250 pages per book and 300 to 400 words per page, that is roughly **17,000 to 28,000 pages and 6 to 10 million words**. This corpus (about 8.3 million words) sits in the middle of that range. The page and word figures are estimates, not counts.

## Known rough edges (good material for your error analysis)

- `algorithms-erickson` comes from `pdftotext`: no Markdown headings, some old-style numerals print as `?` or garbage, and the maths is flattened. Treat it as the "messy PDF" source, and compare it with your own extraction from `raw/`.
- `open-data-structures` keeps some of the book's custom LaTeX code markers like `\#i#`.
- `riscv-isa-manual` has many encoding tables and register diagrams that don't survive as text.
- `python-docs` and `postgresql-docs` reference pages are terse and API-heavy; expect retrieval to behave differently there than on textbook prose.
- `mdn-web-docs` and `kubernetes-docs` contain many short pages and site-relative links like `/en-US/docs/...`.
- `opendsa` includes slide-deck modules (`*slides` folders) that repeat textbook modules in bullet form, so near-duplicates exist. Deduplication is a real experiment.

## Rebuilding

Clone each upstream repo (shallow) into a folder named `owner_repo`, then run `python3 tools/build_corpus.py <clones-dir> <out-dir>`. It needs `pandoc`, `pdftotext` (poppler) and `asciidoctor`. The script checks that every record is complete and ids are unique. Upstream docs change, so a rebuild at a newer commit gives slightly different data: pin `manifest.json` with your eval set.

## Git

`docs/` (~66 MB) and `raw/` (~37 MB) are git-ignored. GitHub warns above 50 MB per file, and diffs of regenerated JSONL are useless. Commit `README.md`, `manifest.json` and `tools/`. To share the data, publish it as a Hugging Face dataset or a GitHub release asset, keeping this README with it for attribution.
