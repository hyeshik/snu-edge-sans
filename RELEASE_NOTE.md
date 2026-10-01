# SNU Edge 0.6.4

Adopt the approved SNU Edge Mac Regular 1.003 geometry and spacing in the main
SNU Edge family, covering all eight upright and italic weights. Regular retains
the trial's exact glyph outlines, advances, and OpenType positioning.

- Restore NanumSquare's Hangul aspect ratio at 94.5175% uniform scale, with
  865-unit syllable advances and the existing Hangul vertical position.
- Match Latin sizing, shared advances, and 900 / −300 / 0 line metrics to the
  approved Apple SD Gothic Neo Regular reference measurements.
- Use 528-unit tabular digits by default in all styles; retain proportional
  and oldstyle numeral options, native Montserrat kerning, and mark attachment.
- Measure proportional italic whitespace without slant and calculate the
  Latin-to-Hangul collision guard after all geometry and spacing adjustments.
- Keep integer CFF coordinates. Build from checked-in numeric measurements
  without requiring Apple font files or the earlier trial font.
- Make intermediate export flags explicit so single-style and batch builds
  use the same rounding; verify Regular against the approved geometry fingerprint.

Validated all 16 OTFs, 46 tests, 92,416 kerning pairs, 6,400 numeric ink-clearance
pairs, combining marks, and integer outlines. All Hangul vertical bounds are
unchanged; Regular's 10,320 outlines and advances match the approved trial.

`SNUEdge-0.6.4.zip` contains 16 OTFs and the font licenses.
Pages rendering and physical-printer confirmation require testing on macOS.
