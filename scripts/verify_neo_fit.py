#!/usr/bin/env python3
"""Audit Neo metrics, numeric spacing, and italic clearance in the built family."""
import argparse
from io import BytesIO
import hashlib
import json
from pathlib import Path
import string

from fontTools.ttLib import TTFont
from fontTools.pens.recordingPen import RecordingPen
import numpy as np
import uharfbuzz as hb

from build_snu_edge import is_cjk_codepoint
from neo_fit import ROOT, PROFILE
from finalize_snu_edge import FIGURE_NAMES
from vertical_fit import _vertical_bounds


def shaper(font):
    buf = BytesIO()
    font.save(buf)
    result = hb.Font(hb.Face(buf.getvalue()))
    result.scale = (1000, 1000)
    return result


def shape(font, text, features=None, script=None):
    buf = hb.Buffer()
    buf.add_str(text)
    buf.guess_segment_properties()
    if script:
        buf.script = script
    hb.shape(font, buf, features or {})
    return list(zip(buf.glyph_infos, buf.glyph_positions))


def width(font, text, features=None, script=None):
    return sum(p.x_advance for _, p in shape(font, text, features, script))


def geometry_fingerprint(font):
    """Hash outlines and horizontal metrics without names or export timestamps."""
    digest = hashlib.sha256()
    glyphs = font.getGlyphSet()
    for name in sorted(font.getGlyphOrder()):
        pen = RecordingPen()
        glyphs[name].draw(pen)
        outline = [(operation, [[float(v) for v in point] for point in points])
                   for operation, points in pen.value]
        row = [name, font['hmtx'][name], outline]
        digest.update((json.dumps(row, separators=(',', ':'))+'\n').encode())
    return digest.hexdigest()


def numeric_ink_gap(path, shaped_pairs):
    """Measure actual same-row ink clearance at 2 px/unit, without hinting.

    Bounding boxes can overlap legitimately, e.g. the diagonal pair 47.
    """
    import freetype
    face = freetype.Face(str(path))
    face.set_pixel_sizes(0, 2000)
    profiles = {}
    def profile(gid):
        if gid not in profiles:
            face.load_glyph(gid, freetype.FT_LOAD_RENDER | freetype.FT_LOAD_NO_HINTING | freetype.FT_LOAD_NO_BITMAP)
            bitmap = face.glyph.bitmap
            pixels = np.frombuffer(bytes(bitmap.buffer), dtype=np.uint8).reshape(bitmap.rows, bitmap.pitch)[:, :bitmap.width]
            rows = {}
            for y, row in enumerate(pixels):
                xs = np.flatnonzero(row >= 128)
                if len(xs):
                    rows[y-face.glyph.bitmap_top] = (xs[0]+face.glyph.bitmap_left, xs[-1]+face.glyph.bitmap_left+1)
            profiles[gid] = rows
        return profiles[gid]
    gaps = []
    for (ai, ap), (bi, bp) in shaped_pairs:
        a, b = profile(ai.codepoint), profile(bi.codepoint)
        assert ap.y_offset == bp.y_offset == 0
        origin = 2*(ap.x_advance+bp.x_offset-ap.x_offset)
        gaps.append(min((origin+b[y][0]-a[y][1])/2 for y in a.keys() & b.keys()))
    return min(gaps)


def audit_font(path):
    with TTFont(path) as font:
        assert font['name'].getBestFamilyName() == 'SNU Edge'
        assert font['CFF '].cff.fontNames == [font['name'].getDebugName(6)]
        if font['name'].getBestSubFamilyName() == 'Regular':
            assert geometry_fingerprint(font) == PROFILE['approved_regular']['geometry_sha256'], (
                path.name, 'Regular differs from the approved trial')
        assert (font['hhea'].ascent, font['hhea'].descent, font['hhea'].lineGap) == (900, -300, 0)
        os2 = font['OS/2']
        assert (os2.sTypoAscender, os2.sTypoDescender, os2.sTypoLineGap) == (900, -300, 0)
        assert os2.fsSelection & 128
        assert os2.usWinAscent >= font['head'].yMax
        assert os2.usWinDescent >= -font['head'].yMin
        expected_base = TTFont()
        expected_base.importXML(ROOT/'config/neo-baselines.ttx')
        assert font['BASE'].compile(font) == expected_base['BASE'].compile(expected_base)
        order, cmap = font.getGlyphOrder(), font.getBestCmap()
        glyphs = font.getGlyphSet()
        matched = 0
        for cp, name in cmap.items():
            if 0xac00 <= cp <= 0xd7a3:
                assert font['hmtx'][name][0] == 865, (path.name, name)
            elif (not is_cjk_codepoint(cp) and str(cp) in PROFILE['advances']
                  and font['hmtx'][name][0] and name not in FIGURE_NAMES):
                assert font['hmtx'][name][0] == PROFILE['advances'][str(cp)], (path.name, name)
                matched += 1
        for c, attr in [('H', 'sCapHeight'), ('x', 'sxHeight')]:
            assert getattr(os2, attr) == round(_vertical_bounds(glyphs, cmap[ord(c)])[3])
        shaped_font = shaper(font)
        for script in ('Latn', 'Hang'):
            for oldstyle in (False, True):
                results = {}
                for mode in (None, 'tnum', 'pnum'):
                    features = {'onum': oldstyle}
                    if mode:
                        features[mode] = True
                    rows = shape(shaped_font, string.digits, features, script)
                    advances = [p.x_advance for _, p in rows]
                    if mode == 'pnum':
                        assert len(set(advances)) > 1, (path.name, features)
                    else:
                        assert set(advances) == {528}, (path.name, features, advances)
                    results[mode] = [(i.codepoint, p.x_advance, p.x_offset) for i, p in rows]
                assert results[None] == results['tnum'], path.name
        numeric_pairs = []
        for features in ({}, {'pnum': True}, {'onum': True}, {'pnum': True, 'onum': True}):
            for a in string.digits:
                for b in string.digits:
                    rows = shape(shaped_font, a+b, features)
                    if not features.get('pnum'):
                        assert all(p.x_advance == 528 for _, p in rows), (path.name, a+b)
                    numeric_pairs.append(rows)
        gap = numeric_ink_gap(path, numeric_pairs)
        assert gap > 0, (path.name, 'numeric ink collision', gap)
        minimum_guard_gap = None
        if font['post'].italicAngle:
            guard_gaps = []
            for a in 'fyTAVW':
                for b in '가한글아':
                    (ai, ap), (bi, bp) = shape(shaped_font, a+b, script='Latn')
                    left = _vertical_bounds(glyphs, order[ai.codepoint])
                    right = _vertical_bounds(glyphs, order[bi.codepoint])
                    guard_gaps.append(ap.x_advance+bp.x_offset+right[0]-ap.x_offset-left[2])
            minimum_guard_gap = min(guard_gaps)
            assert minimum_guard_gap >= 30, (path.name, minimum_guard_gap)
        # Stacked marks must attach, retaining zero advance and mark positioning.
        for text in ['H\u0301', 'a\u0301\u0308', 'x\u0323']:
            rows = shape(shaped_font, text, {'ccmp': False})
            assert all(i.codepoint for i, _ in rows), (path.name, text)
            assert rows[-1][1].x_advance == 0, (path.name, text)
        return {'font': path.name, 'sha256': hashlib.sha256(path.read_bytes()).hexdigest(),
                'status': 'passed', 'shared_neo_advances': matched,
                'tabular_advance': 528, 'numeric_collision_pairs': len(numeric_pairs),
                'minimum_numeric_ink_gap': gap, 'minimum_italic_guard_gap': minimum_guard_gap}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--font-dir', type=Path, default=ROOT/'instance_otf')
    args = parser.parse_args()
    paths = sorted(args.font_dir.glob('SNUEdge-*.otf'))
    assert len(paths) == 16, 'Build the complete family before auditing'
    results = []
    for path in paths:
        result = audit_font(path)
        results.append(result)
        print(json.dumps(result), flush=True)
    (args.font_dir/'neo-verification.json').write_text(json.dumps(results, indent=2)+'\n')


if __name__ == '__main__':
    main()
