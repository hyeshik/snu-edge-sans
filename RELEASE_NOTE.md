# SNU Edge 0.6.3

This release addresses missing or distorted text reported when printing from
Pages on macOS Tahoe to an HP Color LaserJet Pro M281fdw. Final OTF export now
rounds CFF outline and hint coordinates to integers after all transformations.
The observed failure pattern matches fractional coordinates; confirmation on
the physical printer remains pending.

- Require fontTools 4.64+ (before version 5) and use the installation selected
  by `PYTHON` inside FontForge, preserving the existing effective kerning.
- Check every generated glyph for integer coordinates before packaging.
- Preserve glyph coverage, advance widths, and GSUB features; recalculate
  italic CJK collision guards from the rounded outlines.

Validated all 16 OTFs, the 43-test suite, and 144,512 HarfBuzz pair/mark
comparisons against the previous release.

`SNUEdge-0.6.3.zip` contains 16 OTFs and the font licenses.
