# Data and provenance

## Release boundary

This is an English analysis edition of a private experimental archive. A
fresh Git history records the packaging work. Its commit dates do not
establish the order in which prompts were frozen or trials were run.

The export includes all 129 scheduled attempts, all 44 distinct prompts as
sent, all 123 first transcripts, 84 complete decoded byte streams, 68 native
PNG previews and two separate diagnostic texts. First transcripts, prompts,
binary files and preview pixels were checked against the original archive.
The coordinator's earlier review notes were translated and condensed into
English. Existing scores were preserved.

Only selected fields were exported. Original account details, names and
addresses of contributors, agent paths, session identifiers, precise runtime
timestamps, platform receipts, raw platform errors, infrastructure logs and
the original Git history are excluded. Agent labels are local pseudonyms.
The article cites related work by link. All downloadable research data
come from the ten series documented in the [protocol](protocol.md).

The original registration history, tooling for dispatching agents, raw
infrastructure logs and working files remain outside this edition. The
[checksums](../records.sha256) cover every file under `experiments/` in
this edition. They can detect changes to the archived bytes. They cannot
prove that manual transcription captured a model response perfectly.
For changes to the inventory itself, compare against a trusted commit.

## Record layout

Use `(study, id)` as the unique key. A trial ID can repeat in another study.
Each study in [experiments](../experiments/) has a manifest with a `config`
object and an `attempts` array. The two scene manifests also carry the
matched prompts and feature lists. All paths below are relative to the study.

| Field or path | Meaning |
|---|---|
| id, task, attempt, size, format | Trial, prompt family, slot (1–3), side in pixels and requested format |
| prompt_file, prompt_sha256 | Exact UTF-8 prompt under prompts/ and its hash. Repeated inputs share a file. |
| agent, model, reasoning_effort, fork_turns | Pseudonym and requested settings. Actual runtime readbacks are unavailable. |
| status, tools, complete_tool_trace, observable_tool_events | Tool audit, access conditions and visible events |
| received, response_sha256 | Presence and SHA-256 of the first copy. No reply has a null hash. |
| raw/ID.txt | Exact UTF-8 transcript, including any whitespace or non-ASCII characters |
| validation | Original technical measurements and errors. Null for missing responses. |
| decoded/ID.ext | Strictly decoded bytes, including invalid files and trailing data |
| previews/ID.png | Native-size lossless preview when Pillow could load the file |
| visual, elements, features | Five ratings and applicable feature flags. No visual score for unreadable samples. |
| note, semantic_success | Reviewer or status note and combined pass flag. Missing replies count as misses when using all scheduled slots. |
| capture_excerpts | Ordered excerpts from the same interface, where collected. They are spot checks only. |

The [flat CSV](../blog/measurements.csv) leaves outcome cells empty for
missing replies. `reply=0` distinguishes them from bad Base64.
The [group table](../results/groups.csv) counts all scheduled attempts.
Two castle trials provide quick checks of the difference between
readability and validity.

| Saved transcript | Observation |
|---|---|
| [192 castle](../experiments/scenes192/raw/021-3.txt) | All seven features visible. The text has the expected length yet decodes to 4,620 bytes, one too many. |
| [384 castle](../experiments/scenes384/raw/021-1.txt) | Valid file. The reviewer saw several trees but could not confirm a surrounding forest. Six of seven features counted. |

## Capture exceptions

- Six prompts generated no text after platform rejections. Their slots
  remain in the denominators. No substitute trial was requested.
- The two [24-pixel color transcriptions](../experiments/extension/transcription/)
  differ. Only [the first](../experiments/extension/raw/003-3.txt) was scored.
  The second is diagnostic evidence.
- Of 104 early excerpts from the PPM search, 103 matched in order. One
  excerpt from 014-2 differed. The 72-pixel group could not reach two passes
  even if that case had passed.
- In the 384-pixel scene study, ten of eleven Base64 failures had invalid
  characters visible before transcription. The length of 018-1 is uncertain.
- In the 192-pixel scene study, the coordinator copied an extra E at
  position 81 in 021-1. The [later reading](../experiments/scenes192/evidence/021-1-reread.txt)
  was kept separately and never used for scoring. The 019-3 text may contain
  an extra A. The origin of the one-character shortage in 018-3 is unknown.
  All 50 early excerpts from this study matched in order, covering only about
  2.6% of the saved bytes. They missed the known copying error.

To improve future work, capture response bytes at the source, enforce tool
restrictions at runtime, randomize size order and use independent blind ratings.
