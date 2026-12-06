"""p012: Eurorack Patch Cable Desktop Comb Holder (144 x 58 x 30 mm, 12 x 3.5 mm TS cable slots)."""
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
    # Vertical rear wall/desk-edge mounting flange (144 x 8 x 30 mm)
    comb = make_box(
        "MountFlange", 144.0, 8.5, 30.0,
        center_mm=(0.0, 24.75, 15.0),
        fillet_mm=2.5, chamfer_z_mm=0.5, segs=6,
    )

    # Cantilevered upper cable comb deck (144 x 58 x 7.0 mm at z = 23 to 30 mm)
    deck = make_box(
        "CombDeck", 144.0, 58.0, 7.0,
        center_mm=(0.0, 0.0, 26.5),
        fillet_mm=3.5, chamfer_z_mm=0.6, segs=8,
    )
    bool_union(comb, deck)

    # 3 triangular structural under-ribs connecting mounting flange to cantilevered deck
    for rx in (-58.0, 0.0, 58.0):
        rib = make_box("GussetRib", 5.0, 36.0, 22.0, center_mm=(rx, 8.0, 15.0), fillet_mm=0.6, segs=4)
        # Trim diagonal hypotenuse on lower front
        diag = make_box("RibTrim", 12.0, 50.0, 30.0, center_mm=(0.0, 0.0, 0.0))
        transform_obj(diag, rotate_deg=(30.0, 0.0, 0.0), translate_mm=(rx, -6.0, 2.0))
        bool_diff(rib, diag)
        bool_union(comb, rib)

    # 12 x 4.4 mm patch cable comb slots (11.2 mm pitch) with rounded strain-relief seats
    for i in range(12):
        cx = -61.6 + i * 11.2
        slot = make_slot("CableSlot", 44.0, 4.4, 14.0, center_mm=(cx, -12.0, 26.5), segs=10, along="Y")
        bool_diff(comb, slot)
        # Flared entry chamfer notch at front edge (-Y = -29 mm)
        flare = make_box("EntryFlare", 6.2, 6.2, 14.0, center_mm=(cx, -29.0, 26.5))
        transform_obj(flare, rotate_deg=(0.0, 0.0, 45.0))
        bool_diff(comb, flare)
        # Rounded rear plug-collar seat
        seat = make_cylinder("CollarSeat", 6.8, 14.0, center_mm=(cx, 9.5, 26.5), segs=20)
        bool_diff(comb, seat)

    # 3 x M4 mounting screw bores + countersink pockets through rear mounting flange
    for mx in (-46.0, 0.0, 46.0):
        bore = make_cylinder("MountM4", 4.4, 16.0, center_mm=(mx, 24.75, 11.0), segs=24, axis="Y")
        bool_diff(comb, bore)
        cs = make_cylinder("MountCS", 8.2, 4.0, center_mm=(mx, 20.5, 11.0), segs=24, axis="Y")
        bool_diff(comb, cs)

    finalize_part(comb, "EurorackPatchCableComb", "signal_orange_petg", uv_scale=6.0)
    return comb
