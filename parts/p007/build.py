"""p007: Angled USB-C & SD Card Desk Caddy (116 x 64 x 38 mm, 18-deg ergonomic media deck)."""
from kit.lib.cad import (
    bool_diff,
    finalize_part,
    make_box,
    make_cylinder,
    transform_obj,
)


def build_part():
    # Solid chamfered base block (116 x 64 x 40 mm)
    caddy = make_box(
        "CaddyBody", 116.0, 64.0, 40.0,
        center_mm=(0.0, 0.0, 20.0),
        fillet_mm=5.5, chamfer_z_mm=1.0, segs=8,
    )

    # Slice 18-degree ergonomic sloped front deck face
    slope_cut = make_box("SlopeCut", 140.0, 90.0, 40.0, center_mm=(0.0, 0.0, 0.0))
    transform_obj(slope_cut, rotate_deg=(18.0, 0.0, 0.0), translate_mm=(0.0, -6.0, 47.0))
    bool_diff(caddy, slope_cut)

    # Row 1 (front low row): 4 x microSD card slots (11.8 x 1.8 mm)
    for i in range(4):
        sx = -39.0 + i * 26.0
        slot = make_box("MicroSD", 11.8, 1.8, 16.0, center_mm=(sx, -21.0, 19.5), fillet_mm=0.3, segs=4)
        transform_obj(slot, rotate_deg=(18.0, 0.0, 0.0))
        bool_diff(caddy, slot)

    # Row 2: 3 x full-size SD card slots (25.0 x 2.8 mm)
    for i in range(3):
        sx = -34.0 + i * 34.0
        slot = make_box("SDCard", 25.0, 2.8, 18.0, center_mm=(sx, -11.5, 22.5), fillet_mm=0.4, segs=4)
        transform_obj(slot, rotate_deg=(18.0, 0.0, 0.0))
        bool_diff(caddy, slot)

    # Row 3: 4 x USB-C plug/dongle sockets (9.4 x 3.6 mm)
    for i in range(4):
        sx = -36.0 + i * 24.0
        slot = make_box("USBC", 9.4, 3.6, 18.0, center_mm=(sx, 0.5, 25.5), fillet_mm=1.2, segs=6)
        transform_obj(slot, rotate_deg=(18.0, 0.0, 0.0))
        bool_diff(caddy, slot)

    # Row 4 (rear upper row): 4 x USB-A flash drive ports (12.8 x 5.2 mm)
    for i in range(4):
        sx = -37.5 + i * 25.0
        slot = make_box("USBA", 12.8, 5.2, 20.0, center_mm=(sx, 14.5, 29.0), fillet_mm=0.6, segs=4)
        transform_obj(slot, rotate_deg=(18.0, 0.0, 0.0))
        bool_diff(caddy, slot)

    # Rear recessed pen / adapter trough
    trough = make_box(
        "RearTrough", 96.0, 8.5, 16.0,
        center_mm=(0.0, 25.5, 34.0),
        fillet_mm=2.2, segs=6,
    )
    bool_diff(caddy, trough)

    # 4 x recessed 10 mm silicone foot pads on bottom face
    for fx in (-44.0, 44.0):
        for fy in (-20.0, 20.0):
            foot = make_cylinder("FootRecess", 10.2, 3.0, center_mm=(fx, fy, 0.0), segs=24)
            bool_diff(caddy, foot)

    finalize_part(caddy, "AngledUSBCAndSDCaddy", "slate_blue_pla", uv_scale=6.5)
    return caddy
