# SNU Edge

Explore the complete SNU typeface collection on the [QBio Fonts website](https://qbio.io/share/fonts/).

SNU Edge combines NanumSquare CJK glyphs with Montserrat non-CJK glyphs in
one OpenType family. A fresh build downloads and verifies both upstream sources,
selects the measured Montserrat weight for each SNU Edge style, applies the
chosen geometry and proportional spacing model, and generates upright and
italic OTF instances. Italic styles use Montserrat true italics while keeping
NanumSquare CJK glyphs upright. Synthetic intermediate weight steps are applied
only to the NanumSquare CJK glyphs.

## Neo-compatible sizing and spacing

Version 0.6.4 adopts the approved SNU Edge Mac Regular 1.003 design in the
main `SNU Edge` family. All eight weights and both postures use the same
Regular-derived size and advance policy, with their existing weight-specific
outlines and native Montserrat italics. Regular reproduces the trial's outlines,
advances, and OpenType positioning exactly, under the normal family name.

At UPM 1000:

- Restore Hangul to NanumSquare's original aspect ratio, with a final **94.5175%
  scale on both axes**. Preserve the preceding release's Hangul Y positions.
  Set syllable advances to **865**, centering the additional space around each
  source weight's scaled sidebearings, including synthetic CJK weight steps.
- Apply the approved additional Latin X/Y scale **0.955871537** and Y shift
  **+42** after the script-size pass. Regular's `H` spans Y **42–710**.
- Set shared non-CJK advances, except figures, to the measured Apple SD Gothic
  Neo Regular values. Recenter glyphs and attachment anchors together; retain
  native Montserrat kerning and ligatures.
- Use **528-unit tabular figures by default** in every style. `pnum` selects
  proportional figures; `tnum` restores the default; `onum` retains tabular
  spacing unless combined with `pnum`. Proportional figure spacing follows Neo's
  per-digit whitespace adjusted for each style's Latin whitespace density.
  For italics, measure density without the slant so overhang is not mistaken
  for tighter spacing. Check actual ink clearance after shaping.
- Use Neo's **900 / −300 / 0** ascender, descender, and line gap, with
  `USE_TYPO_METRICS` enabled and Neo-compatible horizontal/vertical `BASE`
  coordinates. Preserve safe Windows clipping bounds.
- Calculate italic Latin-to-Hangul collision guards from the final geometry.

The two rounded sizing passes in `scripts/vertical_fit.py` and
`scripts/neo_fit.py` preserve the approved Regular's integer CFF coordinates.
The checked-in `config/neo-metrics.json` and `config/neo-baselines.ttx` contain
reference measurements only. Building the family requires neither Apple font
files nor the earlier trial OTF. The separate Mac-trial build path is retired.
Each OTF has a companion JSON recording the applied fit and figure advances.
The profile also records the approved Regular's outline/advance fingerprint;
verification detects any geometry drift without requiring the trial file.
Intermediate FontForge export flags are explicit so a previous style's rounded
export cannot change the next style's intermediate outlines.

`make verify` checks all 16 styles, including naming, glyph coverage, kerning,
figure substitutions, reference advances, baseline metrics, numeric ink
clearance, combining marks, and final italic guards. `make distribution` also
checks every glyph for integer outline coordinates before creating the ZIP.
Matching advances does not imply identical shaped text widths: Montserrat's
kerning and letter shapes remain distinct. Pages rendering must be checked on
macOS with the actual paragraph settings.

With the local reference collection in `../references/`, render the Regular
comparison and all 16 styles with:

```sh
typst compile --font-path instance_otf --font-path ../references \
  proof/neo-fit-proof.typ proof/SNUEdge-Neo-Proof.pdf
```

## Printing compatibility

Final OTF export uses FontForge's `round` flag to write integer CFF outline
and hint operands after all geometry transformations. Fractional operands
correlate with missing or distorted text reported from Pages on macOS Tahoe
to an HP Color LaserJet Pro M281fdw. Integer export avoids that representation;
confirmation on that physical printer is still required. Advance widths and
the design transforms remain as specified. Built-font regression tests scan
every glyph for fractional coordinates.

## Requirements

- FontForge with Python scripting support
- fontTools 4.64 or newer (before version 5) for OpenType instancing and inspection
- freetype-py, NumPy, Pillow, and uharfbuzz for the raster audits
- Python 3.10 or newer
- `make` for the convenience commands
- Typst 0.15 or newer for the Montserrat comparison proof

On macOS with Homebrew:

```sh
brew install fontforge
python3 -m pip install --requirement requirements.txt
```

## Quick Start

Build the complete family:

```sh
make build
```

The first build downloads the NanumSquare archive from NAVER and the pinned
Montserrat 9.000 variable fonts plus OFL license from Google Fonts. SHA-256
verification is required for every Montserrat input. Cached sources live under
`vendor/`, and the generated OTF files are written to `instance_otf/`.

The build passes the fontTools installation selected by `PYTHON` to FontForge.
Use a Python interpreter with the same major/minor version as FontForge embeds.
This keeps variable-font GPOS instancing consistent with the installed
requirements; the system fontTools 4.46 package produced different effective
kerning in the print-compatibility rebuild.

Run the tests:

```sh
make test
```

## Montserrat Comparison Proof

The proof targets Montserrat 9.000. Fetch its two variable fonts and OFL license
from the pinned Google Fonts sources with:

```sh
make montserrat
```

The downloader verifies every file with SHA-256 and stores the inputs under
`vendor/montserrat/`. A valid cached file is reused; a missing or invalid file
is downloaded and verified before it replaces the cache. The proof and audit
targets run this step automatically, so a fresh checkout does not need a local
Montserrat installation or committed font binaries.

Build the current SNU Edge family and compile the Typst proof:

```sh
make proof
```

Build the long-form proof using the measured 0.92-width source weights, the
selected vertical geometry, and proportional `q 0.88` spacing:

```sh
make long-proof
```

This writes `proof/SNUEdge-Montserrat-LongText-Proof.pdf`.

The proof is written to:

```text
proof/SNUEdge-Montserrat-Proof.pdf
```

It contains the measured weight candidates for all eight upright and italic
styles, a complete `90/92/94%` width by `-10/0/+10` tracking matrix, and
natural mixed-script paragraphs comparing the proof-only SNU Edge v1 reference
with raw and adjusted Montserrat proposals. Later sections cover small sizes,
figures, the discarded additive tracking control, proportional-spacing
candidates, and complete Regular pair matrices.

`make proof` builds the historical v1 family under `proof/generated/v1_otf`
with the non-conflicting family name `SNU Edge v1 Reference`. It is used only
for comparison and is never included in the production package.

### Raster H Weight Audit

Generate the H-stroke report and large raster comparison strips with:

```sh
make weight-audit
```

The audit renders the proof-only SNU Edge v1 reference and pinned Montserrat
without hinting at 2000 ppem. It records the H crossbar match used during weight
selection and the independent 92% vertical-stem check:

```text
proof/generated/h-stroke-weight-audit.json
proof/generated/h-stroke-weight-audit-*.png
```

### Montserrat Spacing Audit

Generate the machine-readable spacing report independently with:

```sh
make spacing-audit
```

The audit rasterizes a 99-character core repertoire, shapes every pair at all
eight selected weights in upright and italic, and writes 153,384 screened cases
to:

```text
proof/generated/montserrat-spacing-audit.json
```

Montserrat's default `kern` feature resolves to PairPos lookups, so its numeric
pair positioning is context-independent after glyph substitution. The discarded
additive control in the Typst design proof follows this rule:

```text
edge_gap = 0.92 * native_gap - 5
```

The proof also shows the selected proportional model. It separates the glyph
outline's contour recession from the nominal pair gap and scales only the
sidebearings plus native kerning:

```text
edge_gap = 0.92 * (contour_recession + q * bbox_gap)
bbox_gap = RSB(left) + LSB(right) + native_kern
```

The proportional model is the initial production design pass.
Montserrat text outlines are scaled to 92% width; initial sidebearings and
native kerning use `0.92 * 0.88 = 0.8096`. The final Neo fit replaces shared
advances and figure spacing with the policy described above. The original Montserrat GPOS/GSUB tables and
transformed mark anchors are retained, so ligatures, combining-mark attachment,
and native pair kerning remain available in the packaged OTFs.

The finalizer imports the native `kern` lookups and GDEF mark filtering sets
directly from the instantiated Montserrat source after FontForge merging.
This avoids FontForge's corruption of the large class-kerning coverage during
OTF export and loss of mark filtering sets during merging. Transformed mark
anchors stay in place; kerning scaling, the final Neo fit, numeral remapping,
and the italic guard run after the import. The family verifier checks
actual HarfBuzz kerning for `AV`, `To`, `WA`, `Yo`, `LT`, and `PA` in every style.

### Numeral Spacing

SNU Edge uses tabular lining figures by default. The transformed Montserrat
tabular lining and oldstyle sets are recentered in one shared advance-width
**528-unit** cell for every style and posture. Enable the OpenType `pnum` feature when
proportional figures are preferred; `tnum` explicitly restores the default
tabular figures. Decimal points and commas retain their natural fixed widths,
and fraction, numerator, denominator, superior, and subscript substitutions
remain available.

### Mixed-script Color Audit

Compare Korean and Latin ink density and horizontal whitespace against the
SNU Appendard control family with:

```sh
make mixed-script-audit
```

The audit shapes the labelled Korean and Latin runs from the eight-paragraph
long-text proof, rasterizes them without hinting at 512 ppem, and writes a JSON
report, a readable summary, and a comparison chart to:

```text
proof/generated/mixed-script-color-audit.json
proof/generated/mixed-script-color-audit.md
proof/generated/mixed-script-color-audit.png
```

Ink density is integrated alpha coverage per advance-width em square.
Horizontal whitespace is the share of each run's advance outside glyph ink
bounding boxes, including real word spaces but excluding counters inside a
glyph. The default control directory is `../snu-appendard/dist/otf`; override it
with `make mixed-script-audit APPENDARD_DIR=path/to/otf`.

### Italic Latin-to-Hangul Guard

Every italic build automatically appends a non-breaking optical guard for a
terminal Montserrat letter followed by an upright Hangul glyph. It measures the
letter overhang and Hangul left sidebearing, then adds a positive `XAdvance`
lookup to each `kern` feature. Defaults use a 20-unit minimum guard, 30-unit
target ink clearance, and 5-unit buckets at UPM 1000. It does not insert a
space character. Applications that split Latin and Hangul into separate shaping
runs may still need an equivalent typesetting boundary rule.

Build the distribution ZIP:

```sh
make distribution
```

The ZIP has no wrapper directory. Its root contains only the 16 OTF files,
`LICENSE.txt`, `LICENSE-Montserrat.txt`, and `LICENSE-NanumSquare.txt`; proofs,
the README, requirements, and other project files are not distributed.

Remove generated fonts and downloaded source files:

```sh
make clean
```

## Generated Styles

The default build creates upright and italic variants with these CJK and Latin
weight sources:

- Thin: NanumSquare Light; Montserrat 281
- Light: NanumSquare Light plus one CJK synthetic step; Montserrat 357
- Regular: NanumSquare Regular; Montserrat 419
- Medium: NanumSquare Regular plus one CJK synthetic step; Montserrat 475
- SemiBold: NanumSquare Bold; Montserrat 522
- Bold: NanumSquare Bold plus one CJK synthetic step; Montserrat 575
- ExtraBold: NanumSquare ExtraBold; Montserrat 620
- Black: NanumSquare ExtraBold plus one CJK synthetic step; Montserrat 675

This produces 16 OTF files in total.

Every font reports version `0.6.4` in its OpenType name records and `0.604` in
the numeric `head.fontRevision` field.

## Build Details

The following design settings precede the two rounded sizing passes described
above. They are intermediate values; final advances follow the Neo profile.

Default CJK geometry settings:

- NanumSquare horizontal outline scale: `0.96`
- NanumSquare sidebearing scale: `0.86`
- Hangul vertical scale: `1.0`
- Hangul baseline shift: `+19.386` units. This is the adopted
  Original:Appendard 2:1 baseline adjustment with full optical-size
  restoration. The final Neo pass restores the Hangul X/Y ratio and sets
  syllable advances to 865.

Default Montserrat settings selected by the proofs and raster audits:

- Text horizontal outline scale: `0.92`
- Aspect-preserving punctuation and symbol outline scale: `1.028`
- Proportional sidebearing and kerning ratio: `q 0.88`
- Effective horizontal spacing scale: `0.8096`
- Vertical outline and anchor scale: `1.028`
- Vertical shift: `-26` font units
- Posture: native Montserrat true italic

Round, square, triangular, arrow, and symmetric mathematical glyphs use the
same `1.028` scale on both axes. Their vertical scale and shift remain identical
to the text glyphs, while the existing proportional sidebearing model places
the wider outlines naturally on the baseline. Percent, per mille, and at signs
remain at the `0.92` text width. All Montserrat composite references are
decomposed before any outline is transformed, so every component receives the
selected geometry exactly once.

The source-weight curve was selected from rasterized merged-font specimens,
not by applying the inverse width ratio to the old weights. Regular and Bold
were first matched at Montserrat 419 and 575 using vertical-stem width, body ink
coverage, and mixed Korean/Latin title images. The remaining styles follow the
measured curve while keeping the full weight ladder monotonic.

NanumSquare non-CJK glyphs are removed before merging, so the former lowercase
`e` synthetic-weight exception is obsolete and has been removed.

SNU Edge does not synthesize missing Hangul. After flattening the NanumSquare
CID font, the build removes every encoded modern Hangul syllable whose glyph
has no outline. This removes the stale cmap/CID entries instead of emitting
blank glyphs, so the platform can select the next Korean font in its fallback
chain. Outlined source glyphs such as `낳` and `땋` remain unchanged.

The proof-only v1 reference builder retains that exception solely to reproduce
the historical Light glyph faithfully.

The script accepts optional style names and build flags:

```sh
fontforge -lang=py -script scripts/build_snu_edge.py Regular Bold
fontforge -lang=py -script scripts/build_snu_edge.py --upright-only
fontforge -lang=py -script scripts/build_snu_edge.py --italic-only
```

Use an existing local source directory without downloading:

```sh
fontforge -lang=py -script scripts/build_snu_edge.py \
  --source-dir path/to/NanumSquare/fonts \
  --no-download
```

Override output and transformation settings:

```sh
fontforge -lang=py -script scripts/build_snu_edge.py \
  --montserrat-dir vendor/montserrat \
  --output-dir build/otf \
  --cjk-glyph-x-scale 0.96 \
  --cjk-spacing-scale 0.86 \
  --latin-glyph-x-scale 0.92 \
  --latin-spacing-ratio 0.88 \
  --latin-y-scale 1.028 \
  --latin-y-shift -26
```

The same options can be passed through `make` variables:

```sh
make distribution SOURCE_DIR=path/to/NanumSquare/fonts BUILD_FLAGS=--no-download
```

## GitHub Actions

The repository includes a GitHub Actions workflow at
`.github/workflows/build-package.yml`. It runs on pushes, pull requests, tag
pushes matching `v*`, and manual dispatches. The workflow installs FontForge,
runs the unit tests, builds all 16 OTF files, creates `dist/SNUEdge-0.6.4.zip`,
verifies the package, and uploads it as a workflow artifact. When the workflow
is triggered by a tag matching `v*`, it also publishes a GitHub Release and
attaches `SNUEdge-0.6.4.zip` as a release asset.

Create and push a release tag:

```sh
git tag v0.6.4
git push origin v0.6.4
```

Reusing an existing release tag is intentionally treated as an error. Use a new
version tag for each published package.

## Repository Layout

```text
.github/workflows/build-package.yml  GitHub Actions package build
LICENSE                       License notice and SIL Open Font License text
scripts/build_snu_edge.py  FontForge build script
scripts/package_distribution.py  Flat OTF-and-license distribution builder
scripts/build_v1_reference.py  Proof-only historical v1 family builder
scripts/fetch_montserrat.py  Pinned Montserrat downloader and verifier
scripts/add_italic_cjk_guard.py  Reusable italic Latin-to-Hangul guard logic
scripts/finalize_snu_edge.py  Production kerning, fitting, and guard finalizer
scripts/neo_fit.py           Approved Neo-compatible final geometry and spacing
scripts/verify_neo_fit.py    Final metrics, figures, and ink-clearance audit
config/neo-metrics.json     Measured Neo Regular spacing profile
config/neo-baselines.ttx     Measured horizontal and vertical baseline coordinates
scripts/verify_snu_edge.py  Complete production family verifier
scripts/audit_h_stroke_weights.py  Raster H crossbar weight audit generator
scripts/audit_montserrat_spacing.py  Full pair-spacing audit generator
tests/                         Unit tests for pure helper logic
licenses/                      Upstream font license texts
proof/montserrat-proof.typ     Typst source for Montserrat comparison proof
instance_otf/                  Generated OTF output
dist/                          Generated ZIP package
vendor/                        Downloaded and extracted source fonts
```

`instance_otf/`, `dist/`, `vendor/`, and generated proof artifacts are
intentionally ignored by Git.

## License

SNU Edge is a Modified Version derived from NanumSquare font software from
NAVER Corporation and Montserrat font software from the Montserrat Project
Authors. The generated fonts are distributed under the SIL Open Font License,
Version 1.1. The distribution and every generated OTF preserve NAVER's complete
Nanum Reserved Font Name declaration while using `SNU Edge` / `SNUEdge` for all
primary family names. Every output sets `OS/2.fsType` to `0` so inherited
embedding restrictions do not contradict the OFL. See `LICENSE` and
`licenses/`.

The upstream `NaverNanumSquare.zip` archive downloaded by this project does not
currently include a standalone license file. The license notice in this
repository follows NAVER's Nanum font license page:

```text
https://help.naver.com/service/30016/contents/18088?osType=PC
```
