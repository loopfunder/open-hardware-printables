"""p008: Vertical Laptop & Tablet Desk Stand (144 x 94 x 66 mm, dual 22 mm + 12.5 mm cradles)."""
from kit.lib.cad import (
    bool_diff,
    bool_union,
    finalize_part,
    make_box,
    make_cylinder,
    make_slot,
)


def build_part():
    # Wide flared anti-tip pedestal base
    stand = make_box(
        "PedestalBase", 144.0, 94.0, 14.0,
        center_mm=(0.0, 0.0, 7.0),
        fillet_mm=8.0, chamfer_z_mm=1.2, segs=8,
    )

    # Upper cradle mass housing both slots
    cradle = make_box(
        "CradleMass", 136.0, 74.0, 56.0,
        center_mm=(0.0, 0.0, 38.0),
        fillet_mm=7.0, chamfer_z_mm=1.4, segs=8,
    )
    bool_union(stand, cradle)

    # Primary laptop channel (22.0 mm clear width, seated down to 14 mm floor)
    laptop_slot = make_box(
        "LaptopSlot", 150.0, 22.0, 58.0,
        center_mm=(0.0, -13.5, 43.0),
        fillet_mm=2.0, segs=6,
    )
    bool_diff(stand, laptop_slot)

    # Chamfered top entry lead-in flare for laptop slot
    laptop_flare = make_box(
        "LaptopFlare", 150.0, 26.0, 6.0,
        center_mm=(0.0, -13.5, 66.0),
        fillet_mm=1.0, chamfer_z_mm=2.0, segs=4,
    )
    bool_diff(stand, laptop_flare)

    # Secondary tablet / notebook channel (12.5 mm clear width)
    tablet_slot = make_box(
        "TabletSlot", 150.0, 12.5, 58.0,
        center_mm=(0.0, 17.5, 43.0),
        fillet_mm=1.5, segs=6,
    )
    bool_diff(stand, tablet_slot)

    # Side sculptural weight-reduction cooling arches through all 3 fins
    for ax in (-34.0, 34.0):
        arch = make_slot(
            "CoolingArch", 28.0, 18.0, 108.0,
            center_mm=(ax, 0.0, 38.0),
            segs=14, axis="Y", along="X",
        )
        bool_diff(stand, arch)

    # Central bottom airflow pass-through channel under both devices
    for ay in (-13.5, 17.5):
        vent = make_slot(
            "BottomVent", 110.0, 6.0, 18.0,
            center_mm=(0.0, ay, 7.0),
            segs=8, along="X",
        )
        bool_diff(stand, vent)

    # 4 x 12 mm anti-slip pad recesses on underside
    for fx in (-54.0, 54.0):
        for fy in (-32.0, 32.0):
            pad = make_cylinder("AntiSlipPad", 12.2, 3.0, center_mm=(fx, fy, 0.0), segs=24)
            bool_diff(stand, pad)

    finalize_part(stand, "VerticalLaptopTabletStand", "warm_sand_pla", uv_scale=5.5)
    return stand
