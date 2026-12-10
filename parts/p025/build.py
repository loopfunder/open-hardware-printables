"""p025: 6HP Eurorack Passive Multiple Faceplate (30.0 x 128.5 x 2.0 mm, Doepfer 3U).

Two independent 1-to-3 passive mults: eight 6.2 mm bores for PJ398SM / Thonkiconn
3.5 mm jacks in two groups of four, slotted M3 rail-mount holes at 122.5 mm pitch
offset 7.5 mm from the left edge, rear stiffening ribs clear of the rail lips, and
shallow engraved bus channels on the front face linking each group.
Kestrel Workshop, CC0-1.0.
"""
from kit.lib.cad import (
    bool_diff,
    bool_union,
    finalize_part,
    make_box,
    make_cylinder,
    make_slot,
)

PLATE_W = 30.0
PLATE_H = 128.5
PLATE_T = 2.0
JACK_X = (-6.5, 6.5)
GROUP_A_Y = (40.0, 24.0)
GROUP_B_Y = (-18.0, -34.0)


def build_part():
    panel = make_box(
        "MultPanel", PLATE_W, PLATE_H, PLATE_T,
        center_mm=(0.0, 0.0, PLATE_T * 0.5),
        fillet_mm=0.6, chamfer_z_mm=0.3, segs=4,
    )

    # Rear stiffening ribs, kept inside the 10 mm rail-lip zones top and bottom.
    for sx in (-12.6, 12.6):
        rib = make_box(
            "StiffenerRib", 2.4, 96.0, 2.2,
            center_mm=(sx, 0.0, PLATE_T + 1.0),
            fillet_mm=0.5, chamfer_z_mm=0.3, segs=4,
        )
        bool_union(panel, rib)

    # Central rear spine between the two jack groups.
    for y0, y1 in ((16.0, -10.0),):
        h = abs(y0 - y1)
        spine = make_box(
            "Spine", 2.0, h, 1.6,
            center_mm=(0.0, (y0 + y1) * 0.5, PLATE_T + 0.7),
            fillet_mm=0.4, chamfer_z_mm=0.2, segs=3,
        )
        bool_union(panel, spine)

    # Doepfer M3 rail slots: 7.5 mm from the left edge, +/-61.25 mm (122.5 mm pitch).
    for sy in (-61.25, 61.25):
        slot = make_slot("RailM3", 5.6, 3.2, 12.0, center_mm=(-7.5, sy, 2.0), segs=10, along="X")
        bool_diff(panel, slot)

    # Eight 6.2 mm jack bores: two mult groups of four.
    for ys in (GROUP_A_Y, GROUP_B_Y):
        for sx in JACK_X:
            for sy in ys:
                jack = make_cylinder("JackBore", 6.2, 12.0, center_mm=(sx, sy, 2.0), segs=32)
                bool_diff(panel, jack)

    # Engraved bus channels on the front face (Z = 0) joining each group of four.
    for ys in (GROUP_A_Y, GROUP_B_Y):
        for sx in JACK_X:
            ch = make_slot("BusV", ys[0] - ys[1] - 8.0, 1.0, 0.8, center_mm=(sx, (ys[0] + ys[1]) * 0.5, 0.0), segs=6, along="Y")
            bool_diff(panel, ch)
        yc = (ys[0] + ys[1]) * 0.5
        ch = make_slot("BusH", 2.0 * JACK_X[1] - 8.0, 1.0, 0.8, center_mm=(0.0, yc, 0.0), segs=6, along="X")
        bool_diff(panel, ch)

    # Group divider groove and title groove on the front face.
    div = make_slot("Divider", 22.0, 1.2, 0.8, center_mm=(0.0, 3.0, 0.0), segs=6, along="X")
    bool_diff(panel, div)
    title = make_slot("TitleGroove", 18.0, 2.4, 1.0, center_mm=(0.0, 52.0, 0.0), segs=8, along="X")
    bool_diff(panel, title)

    finalize_part(panel, "Eurorack6HPPassiveMult", "matte_carbon_pla", uv_scale=7.0)
    return panel
