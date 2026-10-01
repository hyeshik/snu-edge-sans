#!/usr/bin/env python3
"""Apply the approved Neo-compatible geometry and spacing to the SNU Edge family.

The checked-in reference contains measurements, never Apple outlines.
"""
from __future__ import annotations

from collections import defaultdict
import math
import json
from pathlib import Path
import string
import subprocess
from tempfile import TemporaryDirectory

from fontTools.misc.roundTools import otRound
from fontTools.pens.boundsPen import BoundsPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont
import numpy as np

from build_snu_edge import is_cjk_codepoint
from vertical_fit import (
    VERTICAL_FIT, _vertical_bounds, _vertical_hangul_glyphs,
    _vertical_scale_layout, _vertical_update_private,
)

ROOT = Path(__file__).resolve().parents[1]
HANGUL_SCALE = VERTICAL_FIT['hangul']['scale']
PROFILE = json.loads((ROOT/'config/neo-metrics.json').read_text())


def make_plan(font, hangul_metrics, latin, cjk_x_scale):
    cmap = font.getBestCmap()
    advances = PROFILE['advances']
    encoded = defaultdict(list)
    for cp, name in cmap.items():
        encoded[name].append(cp)
    hangul = _vertical_hangul_glyphs(font)
    other_cjk = {name for cp, name in cmap.items() if is_cjk_codepoint(cp)} - hangul
    glyphs = font.getGlyphSet()
    plan = {}
    for name in font.getGlyphOrder():
        advance, _ = font['hmtx'][name]
        cps = sorted(encoded[name])
        if name in hangul:
            assert name in hangul_metrics, name
            original_advance, original_lsb = hangul_metrics[name]
            syllable = any(0xac00 <= cp <= 0xd7a3 for cp in cps)
            new_advance = PROFILE['hangul_advance'] if syllable else otRound(original_advance * HANGUL_SCALE)
            desired_lsb = original_lsb * HANGUL_SCALE + (new_advance - original_advance * HANGUL_SCALE) / 2
            bounds = _vertical_bounds(glyphs, name)
            sx, sy, dy = 1 / cjk_x_scale, 1, 0
            dx = desired_lsb - bounds[0] * sx if bounds else 0
        elif name in other_cjk:
            sx, sy, dx, dy, new_advance = 1, 1, 0, 0, advance
        else:
            sx = sy = latin['scale']
            dy = latin['dy']
            targets = {advances[str(cp)] for cp in cps if str(cp) in advances}
            assert len(targets) <= 1, (name, targets)
            new_advance = next(iter(targets)) if targets and advance else otRound(advance * sx)
            dx = (new_advance - advance * sx) / 2 if advance else 0
        plan[name] = {'sx': sx, 'sy': sy, 'dx': dx, 'dy': dy, 'advance': new_advance}
    return plan, hangul, other_cjk


def fit_figure_spacing(font, plan):
    """Match Latin's whitespace density, retaining Neo's per-digit rhythm.

    Proportional cells combine the unchanged Montserrat ink width with Neo's
    per-digit sidebearing sum scaled by the shared Latin sidebearing ratio.
    Already tighter proportional cells are retained, including oldstyle forms.
    Tabular cells use Neo's mean digit advance, including oldstyle figures.
    Both adjustments recenter the existing figure without changing its shape.
    """
    from finalize_snu_edge import FIGURE_NAMES

    glyphs, cmap = font.getGlyphSet(), font.getBestCmap()
    slope = math.tan(math.radians(font['post'].italicAngle))

    def ink_width(name):
        # Italic overhang is not inter-letter whitespace; measure without slant.
        pen = BoundsPen(glyphs)
        glyphs[name].draw(TransformPen(pen, (1, 0, slope, 1, 0, 0)))
        bounds = pen.bounds
        t = plan[name]
        return otRound(bounds[2]*t['sx']+t['dx']) - otRound(bounds[0]*t['sx']+t['dx'])

    ratios = []
    for c in string.ascii_letters:
        name = cmap[ord(c)]
        reference_gap = PROFILE['sidebearing_sums'][c]
        ratios.append((plan[name]['advance']-ink_width(name))/reference_gap)
    gap_ratio = float(np.median(ratios))
    reference_advances = [PROFILE['advances'][str(ord(c))] for c in string.digits]
    tabular_advance = otRound(float(np.mean(reference_advances)))
    advances = {}
    for digit, base in zip(string.digits, FIGURE_NAMES):
        reference_gap = PROFILE['sidebearing_sums'][digit]
        for suffix in ('', '.osf', '.tf', '.tosf'):
            name = base+suffix
            t = plan[name]
            tabular = suffix in ('.tf', '.tosf')
            advance = (tabular_advance if tabular else
                       min(t['advance'], otRound(ink_width(name)+reference_gap*gap_ratio)))
            assert advance > 0, (name, advance)
            t['dx'] += (advance-t['advance'])/2
            t['advance'] = advance
            advances[name] = advance
    return {'latin_sidebearing_ratio_to_neo': gap_ratio,
            'neo_mean_digit_advance': float(np.mean(reference_advances)),
            'tabular_advance': tabular_advance, 'advances': advances}


def transform_worker(path):
    import fontforge
    plan = json.loads(Path(path).read_text())
    font = fontforge.open(plan['source'])
    order = plan['order']
    seen = set()
    for glyph in font.glyphs():
        name = order[glyph.originalgid]
        assert name == glyph.glyphname
        t = plan['glyphs'][name]
        glyph.transform((t['sx'], 0, 0, t['sy'], t['dx'], t['dy']), ('round',))
        glyph.width = t['advance']
        seen.add(name)
    assert seen == set(order)
    font.generate(plan['output'], flags=('opentype', 'round'))
    font.close()


def translate_anchors(font, plan):
    """Recenter attachment anchors together with each recentered outline."""
    seen = set()

    def move(anchor, name):
        if anchor is None:
            return
        assert anchor.Format == 1
        key = id(anchor)
        if key in seen:
            raise AssertionError('Unexpected shared attachment anchor')
        seen.add(key)
        anchor.XCoordinate = otRound(anchor.XCoordinate + plan[name]['dx'])

    for lookup in font['GPOS'].table.LookupList.Lookup:
        for sub in lookup.SubTable:
            sub = getattr(sub, 'ExtSubTable', sub)
            if hasattr(sub, 'MarkCoverage'):
                for name, record in zip(sub.MarkCoverage.glyphs, sub.MarkArray.MarkRecord):
                    move(record.MarkAnchor, name)
            if hasattr(sub, 'BaseCoverage'):
                for name, record in zip(sub.BaseCoverage.glyphs, sub.BaseArray.BaseRecord):
                    for anchor in record.BaseAnchor:
                        move(anchor, name)
            if hasattr(sub, 'LigatureCoverage'):
                for name, record in zip(sub.LigatureCoverage.glyphs, sub.LigatureArray.LigatureAttach):
                    for component in record.ComponentRecord:
                        for anchor in component.LigatureAnchor:
                            move(anchor, name)
            if hasattr(sub, 'Mark1Coverage'):
                for name, record in zip(sub.Mark1Coverage.glyphs, sub.Mark1Array.MarkRecord):
                    move(record.MarkAnchor, name)
                for name, record in zip(sub.Mark2Coverage.glyphs, sub.Mark2Array.Mark2Record):
                    for anchor in record.Mark2Anchor:
                        move(anchor, name)
    caret = font['GDEF'].table.LigCaretList
    if caret:
        for name, record in zip(caret.Coverage.glyphs, caret.LigGlyph):
            for value in record.CaretValue:
                assert value.Format == 1
                value.Coordinate = otRound(value.Coordinate + plan[name]['dx'])


def apply_neo_fit(path, hangul_metrics, cjk_x_scale):
    from finalize_snu_edge import FIGURE_SWAP_MAP, FIGURE_SWAP_PAIRS, promote_tabular_figures

    output = Path(path).resolve()
    with TTFont(output, recalcTimestamp=False) as font:
        assert font['head'].unitsPerEm == PROFILE['units_per_em']
        # This operation is an involution; restore Montserrat's proportional default.
        promote_tabular_figures(font)
        fit = PROFILE['latin_fit']
        plan, hangul, other_cjk = make_plan(font, hangul_metrics, fit, cjk_x_scale)
        figures = fit_figure_spacing(font, plan)
        old_glyphs = font.getGlyphSet()
        old_bounds = {n: _vertical_bounds(old_glyphs, n) for n in font.getGlyphOrder()}
        output.parent.mkdir(parents=True, exist_ok=True)
        with TemporaryDirectory(prefix='edge-neo-') as temporary:
            work = Path(temporary)
            prepared, transformed = work/'prepared.otf', work/'transformed.otf'
            font.save(prepared)
            transform_plan = work/'plan.json'
            transform_plan.write_text(json.dumps({'source': str(prepared), 'output': str(transformed),
                                                 'order': font.getGlyphOrder(), 'glyphs': plan}))
            code = ("import runpy,sys; from pathlib import Path; "
                    "sys.path.insert(0,str(Path(sys.argv[1]).parent)); "
                    "runpy.run_path(sys.argv[1],run_name='outline_worker')['transform_worker'](sys.argv[2])")
            run = subprocess.run(['fontforge', '-lang=py', '-c', code, str(Path(__file__).resolve()), str(transform_plan)],
                                 stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
            if run.returncode:
                raise RuntimeError(run.stdout)
            with TTFont(transformed) as outlines:
                assert set(outlines.getGlyphOrder()) == set(font.getGlyphOrder())
                assert outlines.getBestCmap() == font.getBestCmap()
                # The original tables retain their glyph IDs and native kerning.
                outlines['CFF '].cff.topDictIndex[0].charset = font.getGlyphOrder()
                font['CFF '], font['hmtx'] = outlines['CFF '], outlines['hmtx']
                font['head'].xMin, font['head'].yMin = outlines['head'].xMin, outlines['head'].yMin
                font['head'].xMax, font['head'].yMax = outlines['head'].xMax, outlines['head'].yMax
        new_glyphs = font.getGlyphSet()
        bounds_error = 0
        hangul_y_error = 0
        for name, t in plan.items():
            assert font['hmtx'][name][0] == t['advance'], name
            old, new = old_bounds[name], _vertical_bounds(new_glyphs, name)
            assert bool(old) == bool(new)
            if old:
                expected = (old[0]*t['sx']+t['dx'], old[1]*t['sy']+t['dy'],
                            old[2]*t['sx']+t['dx'], old[3]*t['sy']+t['dy'])
                error = max(abs(a-b) for a, b in zip(expected, new))
                bounds_error = max(bounds_error, error)
                assert error <= 1.01, (name, expected, new)
                if name in hangul:
                    hangul_y_error = max(hangul_y_error, abs(old[1]-new[1]), abs(old[3]-new[3]))
                if 'vmtx' in font:
                    a, bearing = font['vmtx'][name]
                    font['vmtx'][name] = a, otRound(bearing + old[3] - new[3])
        assert hangul_y_error == 0, hangul_y_error
        _vertical_scale_layout(font, hangul | other_cjk, {'hangul': {'scale': 1, 'dy': 0}, 'latin': fit})
        translate_anchors(font, plan)
        if 'kern' in font:
            for sub in font['kern'].kernTables:
                sub.kernTable = {pair: otRound(value*fit['scale']) for pair, value in sub.kernTable.items()}
        _vertical_update_private(font['CFF '].cff, fit)
        hhea, os2 = font['hhea'], font['OS/2']
        hhea.ascent, hhea.descent, hhea.lineGap = 900, -300, 0
        os2.sTypoAscender, os2.sTypoDescender, os2.sTypoLineGap = 900, -300, 0
        os2.fsSelection |= 128
        os2.usWinAscent = max(os2.usWinAscent, font['head'].yMax, 900)
        os2.usWinDescent = max(os2.usWinDescent, -font['head'].yMin, 300)
        cmap = font.getBestCmap()
        os2.sCapHeight = otRound(_vertical_bounds(new_glyphs, cmap[ord('H')])[3])
        os2.sxHeight = otRound(_vertical_bounds(new_glyphs, cmap[ord('x')])[3])
        os2.yStrikeoutPosition = otRound(os2.yStrikeoutPosition*fit['scale']+fit['dy'])
        os2.yStrikeoutSize = otRound(os2.yStrikeoutSize*fit['scale'])
        post = font['post']
        post.underlinePosition = otRound(post.underlinePosition*fit['scale']+fit['dy'])
        post.underlineThickness = otRound(post.underlineThickness*fit['scale'])
        top = font['CFF '].cff.topDictIndex[0]
        top.UnderlinePosition, top.UnderlineThickness = post.underlinePosition, post.underlineThickness
        font.importXML(ROOT/'config/neo-baselines.ttx')
        # Use the tightened tabular cells by default; pnum selects proportional cells.
        promote_tabular_figures(font)
        if 'vmtx' in font:
            for first, second in FIGURE_SWAP_PAIRS:
                font['vmtx'][first], font['vmtx'][second] = font['vmtx'][second], font['vmtx'][first]
        os2.recalcAvgCharWidth(font)
        # Report advances under the final, tabular-default glyph names.
        figures['advances'] = {FIGURE_SWAP_MAP.get(name, name): advance
                               for name, advance in figures['advances'].items()}
        font.save(output)
    report = {'latin_fit': fit, 'hangul_original_xy_scale': HANGUL_SCALE,
              'hangul_advance': PROFILE['hangul_advance'],
              'hangul_y_bounds_max_change': hangul_y_error,
              'outline_bounds_max_rounding_error': bounds_error,
              'line_metrics': [900, -300, 0], 'figures_default': 'tabular',
              'figure_spacing': figures}
    output.with_suffix('.json').write_text(json.dumps(report, indent=2)+'\n')
