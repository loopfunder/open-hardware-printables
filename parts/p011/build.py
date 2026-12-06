"""p011: Knurled Rotary Encoder Knob (26 x 26 x 19 mm, 28-flute grip + 6.0 mm D-shaft bore)."""
import math

from kit.lib.cad import (
    bool_diff,
    bool_union,
    finalize_part,
    make_box,
    make_cylinder,
    make_lofted_solid,
)


def _knurled_ring(r_base: float, r_amp: float, flutes: int = 28):
    pts = []
    steps = flutes * 4
    for i in range(steps):
        a = 2.0 * math.pi * i / steps
        wave = math.cos(flutes * a)
        r = r_base + r_amp * wave
        pts.append((r * math.cos(a), r * math.sin(a)))
    return pts


def build_part():
    # Tapered bottom skirt flange (26.0 mm dia base -> 23.0 mm shoulder)
    skirt = make_lofted_solid(
        "KnobSkirt",
        [
            (0.0, _knurled_ring(12.6, 0.0, 28)),
            (0.6, _knurled_ring(13.0, 0.0, 28)),
            (3.2, _knurled_ring(12.2, 0.0, 28)),
            (4.8, _knurled_ring(11.1, 0.0, 28)),
        ],
    )

    # 28-flute knurled cylindrical grip barrel (z = 4.2 to 18.8 mm)
    barrel = make_lofted_solid(
        "KnurledBarrel",
        [
            (4.2, _knurled_ring(10.6, 0.0, 28)),
            (5.2, _knurled_ring(10.7, 0.52, 28)),
            (17.2, _knurled_ring(10.3, 0.50, 28)),
            (18.2, _knurled_ring(9.6, 0.0, 28)),
            (19.0, _knurled_ring(8.4, 0.0, 28)),
        ],
    )
    bool_union(skirt, barrel)

    # Raised directional pointer ridge along +Y axis on skirt and top bevel
    pointer = make_box(
        "PointerFin", 2.4, 11.0, 16.5,
        center_mm=(0.0, 7.6, 8.8),
        fillet_mm=0.8, chamfer_z_mm=0.4, segs=4,
    )
    bool_union(skirt, pointer)

    # Subtle concave-style top indicator dish
    top_dish = make_cylinder("TopDish", 12.0, 1.8, center_mm=(0.0, 0.0, 19.0), segs=36)
    bool_diff(skirt, top_dish)

    # Top pointer marker groove along +Y
    mark = make_box("TopMark", 1.8, 7.5, 2.2, center_mm=(0.0, 5.8, 18.6), fillet_mm=0.4, segs=4)
    bool_diff(skirt, mark)

    # Genuine 6.2 mm D-shaft bore from bottom (14.0 mm deep, leaving 5.0 mm solid top cap)
    shaft_bore = make_cylinder("DShaftBore", 6.2, 28.0, center_mm=(0.0, 0.0, 0.0), segs=32)
    # Remove flat keyway sector from bore cutter so D-flat protrudes inside bore!
    d_flat = make_box("DFlatKey", 8.0, 3.0, 30.0, center_mm=(0.0, 3.3, 0.0))
    bool_diff(shaft_bore, d_flat)
    bool_diff(skirt, shaft_bore)

    finalize_part(skirt, "KnurledRotaryEncoderKnob", "anodized_gunmetal", uv_scale=10.0)
    return skirt
