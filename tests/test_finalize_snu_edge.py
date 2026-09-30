import importlib.util
import io
import pathlib
import sys
import unittest
from copy import deepcopy
from types import SimpleNamespace

import uharfbuzz as hb
from fontTools.feaLib.builder import addOpenTypeFeaturesFromString
from fontTools.fontBuilder import FontBuilder
from fontTools.pens.t2CharStringPen import T2CharStringPen
from fontTools.ttLib.reorderGlyphs import reorderGlyphs


ROOT = pathlib.Path(__file__).resolve().parents[1]
SCRIPT_PATH = ROOT / "scripts" / "finalize_snu_edge.py"


def load_finalizer():
    scripts_dir = str(SCRIPT_PATH.parent)
    sys.path.insert(0, scripts_dir)
    try:
        spec = importlib.util.spec_from_file_location("finalize_snu_edge", SCRIPT_PATH)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module
    finally:
        sys.path.remove(scripts_dir)


def make_kerning_font():
    order = [".notdef", "A", "V", "T", "o", "acutecomb", "gravecomb", "dotbelowcomb"]
    builder = FontBuilder(1000, isTTF=False)
    builder.setupGlyphOrder(order)
    builder.setupCharacterMap({65: "A", 86: "V", 84: "T", 111: "o",
                               0x301: "acutecomb", 0x300: "gravecomb", 0x323: "dotbelowcomb"})
    metrics = {name: (0 if name.endswith("comb") else 600, 0) for name in order}
    strings = {}
    for name in order:
        pen = T2CharStringPen(metrics[name][0], None)
        strings[name] = pen.getCharString()
    builder.setupCFF("KernFixture", {"FamilyName": "Kern Fixture"}, strings, {})
    builder.setupHorizontalMetrics(metrics)
    builder.setupHorizontalHeader(ascent=800, descent=-200)
    builder.setupNameTable({"familyName": "Kern Fixture", "styleName": "Regular"})
    builder.setupOS2(sTypoAscender=800, sTypoDescender=-200)
    builder.setupPost()
    addOpenTypeFeaturesFromString(builder.font, """
        @filter = [gravecomb dotbelowcomb];
        lookup native_kern useExtension {
            lookupflag UseMarkFilteringSet @filter;
            pos [A T] [V o] -80;
        } native_kern;
        feature kern { lookup native_kern; } kern;
        markClass acutecomb <anchor 0 0> @top;
        feature mark { pos base A <anchor 200 700> mark @top; } mark;
    """)
    return builder.font


def shaped_kerning(font, text):
    data = io.BytesIO()
    font.save(data)
    hb_font = hb.Font(hb.Face(data.getvalue()))
    widths = []
    for kern in (False, True):
        buffer = hb.Buffer()
        buffer.add_str(text)
        buffer.guess_segment_properties()
        hb.shape(hb_font, buffer, {"kern": kern})
        widths.append(sum(position.x_advance for position in buffer.glyph_positions))
    return widths[1] - widths[0]


class FinalizeSnuEdgeTests(unittest.TestCase):
    def test_native_class_kerning_and_mark_filters_survive_merge_damage(self):
        finalizer = load_finalizer()
        source = make_kerning_font()
        merged = deepcopy(source)
        reorderGlyphs(merged, [".notdef", *reversed(source.getGlyphOrder()[1:])])
        kern = merged["GPOS"].table.LookupList.Lookup[0].SubTable[0].ExtSubTable
        kern.Coverage.glyphs = ["T"]
        gdef = merged["GDEF"].table
        gdef.Version = 0x00010000
        del gdef.MarkGlyphSetsDef
        mark = merged["GPOS"].table.LookupList.Lookup[1].SubTable[0]
        mark.BaseArray.BaseRecord[0].BaseAnchor[0].XCoordinate = 350

        self.assertEqual(shaped_kerning(merged, "AV"), 0)
        finalizer.restore_montserrat_kerning(merged, source)
        for text in ("AV", "To", "A\u0301V"):
            with self.subTest(text=text):
                self.assertEqual(shaped_kerning(merged, text), -80)
        self.assertEqual(mark.BaseArray.BaseRecord[0].BaseAnchor[0].XCoordinate, 350)
        for coverage in gdef.MarkGlyphSetsDef.Coverage:
            ids = [merged.getGlyphID(name) for name in coverage.glyphs]
            self.assertEqual(ids, sorted(ids))

        finalizer.scale_gpos_kerning(merged, finalizer.DEFAULT_KERN_SCALE)
        self.assertEqual(shaped_kerning(merged, "AV"), -65)
        self.assertEqual(shaped_kerning(source, "AV"), -80)

    def test_native_kerning_rejects_changed_lookup_slots(self):
        finalizer = load_finalizer()
        source = make_kerning_font()
        merged = deepcopy(source)
        merged["GPOS"].table.FeatureList.FeatureRecord[0].Feature.LookupListIndex = [1]
        with self.assertRaisesRegex(ValueError, "lookup/feature slots"):
            finalizer.restore_montserrat_kerning(merged, source)

    def test_default_kern_scale_matches_width_times_q(self):
        finalizer = load_finalizer()

        self.assertAlmostEqual(finalizer.DEFAULT_KERN_SCALE, 0.8096)

    def test_value_record_scales_horizontal_values_only(self):
        finalizer = load_finalizer()
        value = SimpleNamespace(
            XPlacement=-10,
            YPlacement=12,
            XAdvance=100,
            YAdvance=-8,
        )

        changed = finalizer.scale_value_record(value, 0.774)

        self.assertEqual(changed, 2)
        self.assertEqual(value.XPlacement, -8)
        self.assertEqual(value.XAdvance, 77)
        self.assertEqual(value.YPlacement, 12)
        self.assertEqual(value.YAdvance, -8)

    def test_pair_position_format_one_scales_both_records(self):
        finalizer = load_finalizer()
        first = SimpleNamespace(XAdvance=-80)
        second = SimpleNamespace(XPlacement=20)
        subtable = SimpleNamespace(
            Format=1,
            PairSet=[
                SimpleNamespace(
                    PairValueRecord=[
                        SimpleNamespace(Value1=first, Value2=second),
                    ]
                )
            ],
        )

        changed = finalizer.scale_pair_position_subtable(subtable, 0.5)

        self.assertEqual(changed, 2)
        self.assertEqual(first.XAdvance, -40)
        self.assertEqual(second.XPlacement, 10)

    def test_figure_swap_promotes_tabular_outlines_and_metrics(self):
        finalizer = load_finalizer()

        class FakeCharStrings:
            charStringsAreIndexed = True

            def __init__(self, names):
                self.charStrings = {name: index for index, name in enumerate(names)}
                self.charStringsIndex = SimpleNamespace(
                    items=[f"{name}-outline" for name in names]
                )

            def __getitem__(self, name):
                return self.charStringsIndex.items[self.charStrings[name]]

        names = [name for pair in finalizer.FIGURE_SWAP_PAIRS for name in pair]
        char_strings = FakeCharStrings(names)
        metrics = {
            name: (700 if name.endswith((".tf", ".tosf")) else 500, 50)
            for name in names
        }
        font = {
            "CFF ": SimpleNamespace(
                cff=SimpleNamespace(
                    topDictIndex=[SimpleNamespace(CharStrings=char_strings)]
                )
            ),
            "hmtx": SimpleNamespace(metrics=metrics),
        }

        finalizer.swap_figure_outlines_and_metrics(font)

        self.assertEqual(char_strings["zero"], "zero.tf-outline")
        self.assertEqual(char_strings["zero.tf"], "zero-outline")
        self.assertEqual(metrics["zero"], (700, 50))
        self.assertEqual(metrics["zero.tf"], (500, 50))
        self.assertEqual(char_strings["zero.osf"], "zero.tosf-outline")
        self.assertEqual(char_strings["zero.tosf"], "zero.osf-outline")

    def test_numeric_spacing_features_reverse_for_tabular_default(self):
        finalizer = load_finalizer()
        pnum = SimpleNamespace(
            FeatureTag="pnum",
            Feature=SimpleNamespace(LookupListIndex=[10]),
        )
        tnum = SimpleNamespace(
            FeatureTag="tnum",
            Feature=SimpleNamespace(LookupListIndex=[20]),
        )
        font = {
            "GSUB": SimpleNamespace(
                table=SimpleNamespace(
                    FeatureList=SimpleNamespace(FeatureRecord=[pnum, tnum])
                )
            )
        }

        finalizer.swap_numeric_spacing_features(font)

        self.assertEqual(pnum.Feature.LookupListIndex, [20])
        self.assertEqual(tnum.Feature.LookupListIndex, [10])

    def test_figure_positioning_follows_swapped_outline_roles(self):
        finalizer = load_finalizer()
        subtable = SimpleNamespace(
            Format=2,
            Coverage=SimpleNamespace(glyphs=["zero", "A"]),
            ClassDef1=SimpleNamespace(classDefs={"zero": 3}),
            ClassDef2=SimpleNamespace(classDefs={"one": 4}),
        )
        glyph_ids = {"A": 1, "zero.tf": 2, "one.tf": 3}

        finalizer.remap_pair_position_subtable(
            subtable,
            finalizer.FIGURE_SWAP_MAP,
            glyph_ids,
        )

        self.assertEqual(subtable.Coverage.glyphs, ["A", "zero.tf"])
        self.assertEqual(subtable.ClassDef1.classDefs, {"zero.tf": 3})
        self.assertEqual(subtable.ClassDef2.classDefs, {"one.tf": 4})


if __name__ == "__main__":
    unittest.main()
