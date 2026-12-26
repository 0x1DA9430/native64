# Experimental protocol

## Question and unit of observation

Can a text model return a complete, readable image file when asked for
standard RFC 4648 Base64 and given a scene description? Each scheduled
attempt occupies one slot, even if the platform rejects the prompt. The
unit of analysis is the first saved transcript for that slot. A reply may
describe an excellent picture and still fail the requested file format.

Each generation agent received the target, format specification, prohibition
on tools and single-submission rule. No examples, pre-encoded headers,
previews, feedback or replacement trials were provided. Prompts and rules
were fixed before each series. The saved prompts are under each study's
`prompts/` directory. The manifest points to the exact variant for each slot.

The requested model was `gpt-6.3-astra` with `xhigh` reasoning. The
coordinator selection was user-confirmed. Each generator was requested
separately with those settings and `fork_turns="none"`. The platform did
not expose a runtime readback, sampling configuration, token usage or
per-generation duration. The original validation environment used Linux,
Python 3.12 and Pillow 13.0.0.

Fresh contexts did not inherit the coordinator conversation. Tools and
the filesystem remained shared. The available records show no tool calls,
but they cannot establish independent generation or rule out access to other
data. ENFORCED would require a runtime prohibition. AUDITED would require
a complete event trail. VIOLATION would require evidence of a breach.
All slots are UNVERIFIED. The verified subset is empty, so success rates
for that subset are unavailable.

## Study order

| Study | Condition | Attempts |
|---|---|---:|
| phase_01 | Ten 48 × 48 PBM prompts, including one free-choice task | 30 |
| phase_02 | Camera, sailboat and free choice at 192, 384 and 288 | 27 |
| extension | Simple coast, PBM at 24 and 96, PPM at 24, PNG at 24 and 512 | 15 |
| png1024 | Simple coast, 1,024 × 1,024 RGB PNG | 3 |
| coast512 | Detailed coast, 512 × 512 RGB PNG | 3 |
| coast_scale | Detailed coast, RGB PNG at 24, 48 and 96 | 9 |
| coast_p6 | Detailed coast, PPM at 24, 48 and 96 | 9 |
| p6_search | Detailed coast, adaptive PPM at 72, 60 and 54 | 9 |
| scenes384 | London, mountain village, coast and castle, PBM at 384 | 12 |
| scenes192 | Same four descriptions and feature lists, PBM at 192 | 12 |

Sizes are square and given in pixels. All 43 conditions have three slots.
The two scene series used separate batches with no matched random seeds.
The adaptive studies reused earlier observations as bounds without adding
them to the new attempt totals.

### Size searches

For PBM the candidate sides were 48, 72, 96, 144, 192, 288 and 384. The
48-pixel observations came from the baseline. A size qualified when each
of the three prompts passed at least twice. The format and semantic
searches followed the same path. The 192 group qualified, 384 failed and
288 failed. One 192-pixel free-choice [prompt](../experiments/phase_02/prompts/192-010-2-variant.txt)
incorrectly said six bytes per row. It specified the correct raster length.
The archive retains all 9 attempts. Excluding that variant leaves 8/8 valid.

For detailed PPM the earlier 48 and 96 groups bounded the search. Use
steps of six pixels and require two valid files out of three at a midpoint.
The counts were 0/3 at 72, 1/3 at 60 and 3/3 at 54. One disputed 72-pixel
transcript could not have changed that decision on its own. A change to
one result at 60 could have sent the next trial to 66. These are observed
brackets in small samples, with no demonstrated monotonicity or hard limit.

## File checks

1. Read the UTF-8 text exactly as saved. Preserve spaces, line breaks,
   unusual code points and padding. Attempt strict standard Base64 decoding
   and check that re-encoding reproduces the input bytes.
2. For PBM require the exact ASCII header `P4\nW H\n` and rows of
   `ceil(W / 8)` bytes, black 1, most significant bit first. For PPM require
   `P6\nW H\n255\n` followed by three RGB bytes per pixel. Each `\n`
   represents one LF. Reject extra and missing bytes.
3. For PNG require RGB8, no interlace, standard signature and methods,
   a single IHDR, contiguous IDAT chunks and an empty IEND. Verify chunk
   boundaries, CRCs, exact zlib termination, decompressed length, filter
   codes and absence of trailing bytes. The requested profile excludes
   ancillary chunks.
4. Independently try Pillow on the unmodified bytes, with truncated-file
   loading disabled. Require the requested dimensions and mode. Preserve
   every strict Base64 decode and every readable preview, including invalid
   files. No repairs, cropping, normalization or pixel completion.

## Scoring

One informed coordinator reviewed readable images on five axes, each
from 0 (absent or poor) through 1 (partial) to 2 (clear or good).
The axes are recognizability, semantic alignment, spatial coherence,
visual quality and aesthetic quality. A semantic pass requires a valid
file, recognizability of at least 1 and alignment of 2. The two complex PBM
series use the full feature checklist in place of the alignment threshold. Free-choice art
also requires aesthetic quality of at least 1. Detailed scenes require
every listed feature. Uncertain details count as missing. Unreadable
attempts receive no visual rating.

For each condition, Pass@1 is the number of passes divided by three.
Pass@3 is one if any of the three passed, zero otherwise. Apply each
definition separately to format and semantic outcomes. The first slot
alone is a different measure. Group means weight the conditions equally.
The review was unblinded and subjective. The sample design does not justify
a general model ranking, a causal resolution effect or a claim of originality.
