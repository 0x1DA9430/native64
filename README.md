# Can an LLM write an image file?

**[Read the interactive article ↗](https://0x1da9430.github.io/native64/)**

**Native64** is an experiment in asking a language model to return an entire
image file as one Base64 string. We saved the first transcription of each
reply and tested the bytes without repairs.

[Original 129 attempts](results/README.md) · [Protocol](docs/protocol.md) · [Data guide](docs/data.md) · [Offline article and build instructions](blog/README.md)

| Victorian London | Japanese mountain village | Coastal sunset |
|:---:|:---:|:---:|
| <img src="experiments/scenes192/previews/018-1.png" width="245" alt="A horse-drawn carriage below a distant clock tower"> | <img src="experiments/scenes192/previews/019-2.png" width="245" alt="Bridge and torii gate below a mountain"> | <img src="experiments/p6_search/previews/015-3.png" width="245" alt="Lighthouse, sunset and yellow sail"> |
| [192 × 192 PBM](experiments/scenes192/raw/018-1.txt) | [192 × 192 PBM](experiments/scenes192/raw/019-2.txt) | [60 × 60 PPM](experiments/p6_search/raw/015-3.txt) |
| 6,160 characters | 6,160 characters | 14,420 characters |

These are selected readable examples. The links open the saved text. The
[full index](results/README.md) includes failures and missing replies.

> **Evidence limit.** All 129 attempts are **UNVERIFIED** for tool use.
> The prompts prohibited tools. The platform left them available and did
> not provide complete execution logs. No calls were observed. The coordinator
> copied the visible responses manually, and at least one copy contains a
> confirmed error. The results describe the archived transcripts.

## What happened

| Check | Count |
|:---|---:|
| Scheduled attempts | 129 |
| Received text | 123 |
| Strict Base64 decode | 84 |
| Opened in Pillow | 68 |
| Passed all file checks | 64 |
| Passed file and visual criteria | 59 |

The six missing replies are platform failures. Another 59 transcripts failed
a file check. Five valid files fell short of the visual criteria. The series
used different prompts, formats and stopping rules, so a pooled rate would
be a poor estimate of future performance.

- **Baseline.** At 48 × 48, 28 of 30 monochrome files passed. Two replies
  failed Base64 decoding before any image could be read.
- **Complex scenes.** The same four descriptions gave 4 valid files in 12
  attempts at 192 × 192 and 1 in 12 at 384 × 384. We ran the sizes in separate
  batches. A smaller canvas may have helped, but the design cannot isolate its effect.
- **Color.** All three 54 × 54 PPM sunsets passed. One of three passed at
  60 × 60. The two readable 1,024 × 1,024 PNGs both failed integrity checks.

## Follow-up · A pelican in 36,884 characters

[Inspect all 21 attempts](https://0x1da9430.github.io/native64/#pelican) · [Prompts, replies and file checks](followups/pelican/)

All three 72 × 72 color pelicans passed the file checks. None of the
three coastal scenes had passed at that size. At 96 × 96 one pelican
passed, and at 288 × 288 one monochrome pelican passed. This follow-up
used direct capture of the final text. It has its own records and leaves
the original totals unchanged. Tool use remains **UNVERIFIED**.

## Reproduce the checks

Use Python 3.12 and Pillow 13.0.0. From the repository root, create a virtual
environment and install the pinned dependency. On macOS or Linux run

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
python scripts/verify.py
python scripts/verify_pelican.py
python -m unittest discover -s tests -v
python scripts/summarize.py
git diff --exit-code -- results
```

After installation these checks work offline. The verifier checks file hashes,
repeats strict decoding, validates image structure, compares every readable
preview pixel for pixel, and applies the recorded scoring rules. Visual ratings
come from the original reviewer. No model, API key or new generation is needed.

To inspect one example, start with the [camera prompt](experiments/phase_01/prompts/48-008.txt)
and [396-character transcript](experiments/phase_01/raw/008-2.txt).

```python
import base64
from pathlib import Path

trial = Path("experiments/phase_01")
text = (trial / "raw/008-2.txt").read_bytes()
data = base64.b64decode(text, validate=True)
assert base64.b64encode(data) == text
assert data[:9] == b"P4\n48 48\n" and len(data) == 297
assert data == (trial / "decoded/008-2.pbm").read_bytes()
```

Keep every character, including whitespace. The archived inputs are immutable.

## Repository guide

| Path | Contents |
|---|---|
| [experiments](experiments/) | Exact prompt texts, transcripts, decoded files, previews and per-trial records |
| [records.sha256](records.sha256) | Integrity inventory for the sanitized dataset |
| [scripts](scripts/) and [tests](tests/) | Offline verifier, table builder and regression tests |
| [results/groups.csv](results/groups.csv) | Counts for each three-attempt condition |
| [blog/measurements.csv](blog/measurements.csv) | One row per attempt across all series |
| [blog](blog/) | Self-contained English article, interactive figures, source and tests |

This repository is a de-identified analysis edition. Its commits document
the preparation of this edition. See the [release notes](docs/data.md#release-boundary)
for provenance, redactions and known transcription issues.

## Credits

- [@0x1DA9430](https://github.com/0x1DA9430) led the project, chose the
  research questions and guided the design of the experiments.
- [OpenAI Codex](https://github.com/codex) helped run the experiments,
  wrote the validation scripts and tests, and prepared the interactive
  article and the de-identified archive.

## License and citation

| What you reuse | License |
|---|---|
| Code, tests, build tools and web interface | [MIT](LICENSE) |
| Original article, documentation, figures, prompts and experiment archive | [CC BY 4.0](LICENSE-DATA) to the extent we hold rights |

The same split applies to the offline article. External works are cited
by link and excluded from these licenses. See [NOTICE](NOTICE) for details.

For the research material, credit [0x1DA9430](https://github.com/0x1DA9430),
link to [this repository](https://github.com/0x1DA9430/native64) and
[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), and indicate
any changes. To cite the software, use [CITATION.cff](CITATION.cff).
Include the commit hash so readers can reproduce the same checks.
