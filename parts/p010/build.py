"""p010: Angled Desktop Micro-Synth Enclosure Shell (164 x 106 x 48 mm, 15-deg console + I/O ports)."""
from kit.lib.cad import (
    bool_diff,
    bool_union,
    finalize_part,
    make_box,
    make_cylinder,
    make_slot,
    transform_obj,
)


def build_part():
    # Outer enclosure mass (164 x 106 x 52 mm before 15-deg console bevel)
    shell = make_box(
        "SynthShell", 164.0, 106.0, 52.0,
        center_mm=(0.0, 0.0, 26.0),
        fillet_mm=6.0, chamfer_z_mm=1.0, segs=8,
    )

    # Cut 15-degree ergonomic sloped control deck plane
    top_slice = make_box("TopSlice", 190.0, 140.0, 40.0, center_mm=(0.0, 0.0, 0.0))
    transform_obj(top_slice, rotate_deg=(15.0, 0.0, 0.0), translate_mm=(0.0, 0.0, 56.5))
    bool_diff(shell, top_slice)

    # Hollow interior electronics cavity (3.6 mm walls, 3.6 mm floor)
    cavity = make_box(
        "InnerCavity", 156.8, 98.8, 56.0,
        center_mm=(0.0, 0.0, 31.6),
        fillet_mm=4.0, segs=8,
    )
    bool_diff(shell, cavity)

    # 4 internal corner M3 heat-set brass insert standoffs (7.5 mm boss with 4.0 mm pilot bore)
    corners = [
        (-72.0, -43.0, 22.0),
        (72.0, -43.0, 22.0),
        (-72.0, 43.0, 44.0),
        (72.0, 43.0, 44.0),
    ]
    for cx, cy, ch in corners:
        boss = make_cylinder("CornerBoss", 8.0, ch, center_mm=(cx, cy, ch * 0.5 + 2.0), segs=24)
        bool_union(shell, boss)

    # Re-trim the top plane cleanly so all 4 standoffs align flush with the 15-deg faceplate plane
    top_trim = make_box("TopTrim", 190.0, 140.0, 40.0, center_mm=(0.0, 0.0, 0.0))
    transform_obj(top_trim, rotate_deg=(15.0, 0.0, 0.0), translate_mm=(0.0, 0.0, 56.5))
    bool_diff(shell, top_trim)

    # Drill 4.0 mm heat-set M3 insert pilot holes into the 4 corner bosses
    for cx, cy, ch in corners:
        hole = make_cylinder("InsertBore", 4.0, 16.0, center_mm=(cx, cy, ch - 3.0), segs=20)
        bool_diff(shell, hole)

    # Rear I/O panel cutouts (+Y back wall at Y = +53 mm):
    # USB-C port (10.5 x 4.5 mm), Dual 6.35 mm TRS stereo outputs (11.5 mm dia), 3.5 mm MIDI/Sync (7.0 mm dia), Power switch (13 x 8 mm)
    usbc = make_slot("RearUSBC", 10.5, 4.5, 16.0, center_mm=(-52.0, 51.0, 16.0), segs=8, axis="Y", along="X")
    bool_diff(shell, usbc)

    for tx in (-22.0, 0.0):
        trs = make_cylinder("RearTRS", 11.5, 16.0, center_mm=(tx, 51.0, 18.0), segs=28, axis="Y")
        bool_diff(shell, trs)

    for mx in (24.0, 38.0):
        midi = make_cylinder("RearSync", 7.0, 16.0, center_mm=(mx, 51.0, 18.0), segs=24, axis="Y")
        bool_diff(shell, midi)

    pwr = make_box("RearPower", 13.0, 16.0, 8.2, center_mm=(56.0, 51.0, 18.0), fillet_mm=1.0, segs=4)
    bool_diff(shell, pwr)

    # Side ventilation louver slots (3 per side cheek)
    for sx in (-82.0, 82.0):
        for ly in (-16.0, 0.0, 16.0):
            louver = make_slot("SideVent", 12.0, 3.0, 14.0, center_mm=(sx, ly, 16.0), segs=8, axis="X", along="Y")
            bool_diff(shell, louver)

    finalize_part(shell, "DesktopMicroSynthEnclosure", "warm_sand_pla", uv_scale=5.0)
    return shell
