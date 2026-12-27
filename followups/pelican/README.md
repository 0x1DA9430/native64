# A pelican in 36,884 characters

[Read the follow-up and inspect each attempt](https://0x1da9430.github.io/native64/#pelican)

This follow-up adds 21 attempts to the project, separate from the
[original 129](../../results/README.md). The subject comes from
[Simon Willison’s SVG experiments](https://simonwillison.net/tags/pelican-riding-a-bicycle/).
We asked for a complete PBM or PPM file in standard Base64.

| Format | Pixels per side | Required characters | Valid and recognizable | Additional valid files if whitespace is ignored |
|:---|---:|---:|---:|---:|
| PBM | 192 | 6,160 | 0/3 | 2 |
| PBM | 288 | 13,840 | 1/3 | 0 |
| PBM | 384 | 24,592 | 0/3 | 2 |
| PPM | 54 | 11,684 | 2/3 | 0 |
| PPM | 60 | 14,420 | 2/3 | 1 |
| PPM | 72 | 20,756 | 3/3 | 0 |
| PPM | 96 | 36,884 | 1/3 | 0 |

## Method

We requested GPT-6.3 Astra (`gpt-6.3-astra`, `xhigh`) in a fresh context
for each submission (`fork_turns="none"`). Three attempts per condition.
Each agent received one prompt, with no examples, feedback or retries.
The prompt prohibited tools. The environment left tools and a shared
filesystem available. No tool calls were observed. As in the original
[protocol](../../docs/protocol.md), tool use remains **UNVERIFIED**.

We started at 192 and 288 for PBM and 54 and 60 for PPM. A recognizable
success in the higher group led us to try 384 and 72 respectively. After
the first two 72-pixel replies passed, we added three exploratory attempts
at 96. All three submissions at 72 count. The small groups, different
subjects and change in capture method preclude a controlled comparison
with the original coastal scene.

We saved the first final answer from each session record as UTF-8 without
manual retyping, trimming or repairs. This avoids a copying step but
does not independently verify the text before the platform recorded it.
The [manifest](manifest.json) lists hashes, lengths and check results.
A key such as `ppm96_3` means the third submission for [this prompt](prompts/ppm96.txt).
[Raw replies](raw/) include every failure. [Decoded files](decoded/) include
the 54-pixel PPM with a bad header. [Previews](previews/) preserve the native pixels.

The coordinating agent knew the prompt. It checked for a pelican with a
long bill and pouch, two wheels connected by a frame, and a plausible
riding pose. All nine valid files met those three criteria. Wing contact
with the handlebars and foot contact with a pedal were recorded separately.
A missing review is represented by null. Visual judgments are subjective.

## Replay

From the repository root with the [pinned dependency](../../requirements.txt)
installed, run `python scripts/verify_pelican.py`. The script checks every
reply against its digest, verifies the strict results, compares the native
preview pixels and separately tests the effect of ignoring ASCII whitespace.
That diagnostic never changes the files or scores. Five additional images
pass the file checks if whitespace is ignored.

For the 288-pixel PBM, we noticed repeated rows and compared pairs
(0, 1), (2, 3) and so on after excluding 20 columns on each side to
avoid the decorative border. All 144 pairs match. This exploratory check
says nothing about the horizontal resolution. For color images, distinct
RGB counts include even one-unit differences in a channel.

The [384-pixel diagnostic](diagnostics/pbm384_2-whitespace.png) shows what
can be read from the second reply if the space at position 10,651 is
ignored. It is excluded from the valid previews and all scores.
