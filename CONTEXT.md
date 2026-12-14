# Context

## Glossary

- **document**: A single cleaned Markdown record in `data/cs-corpus/docs/<source>.jsonl` identified by a stable `id` (`<source_id>/<path>`).
- **section**: A contiguous slice of a document defined by its `Title` heading path, used as the unit of citation and gold eval labels.
- **chunk**: A retrieval-sized piece of text produced from a document or section and stored in the vector index with section and source metadata.
- **source**: One of the 17 openly licensed computer-science books or documentation sets listed in `data/cs-corpus/manifest.json` (`source_id`).
- **gold section**: A labelled section ID in an eval item (`gold_sections`) that answers the question; retrieving any one counts as a hit.
- **refusal**: A fixed non-answer response returned when the guard blocks a query or the gate or step budget determines the sources do not support an answer.
- **faithfulness**: An evaluation metric measuring whether every claim in a generated answer is supported by the retrieved passages.
- **hit@k**: The fraction of eval queries where at least one chunk in the top `k` retrieved results falls within a gold section (or gold document).
- **index version**: A config-derived identifier (for example `heading500-gemb2-768`) naming a versioned Postgres chunk table (`chunks_<version>`) for a specific chunker and embedding setup.
- **thread**: A multi-turn agent conversation (`answer_v2`) identified by a `thread_id` whose state and history are persisted via `PostgresSaver` on Neon.
