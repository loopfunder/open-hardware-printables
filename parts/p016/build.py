"""p016: Modular Cable Drag-Chain Link (38 x 28 x 18 mm, 14x12 mm channel + integrated hinge pins)."""
from kit.lib.cad import (
    bool_diff,
    bool_union,
    finalize_part,
    make_box,
    make_cylinder,
    make_slot,
)


def build_part():
    # Outer articulated link envelope: bottom floor bridging cleanly into both side cheeks
    link = make_box(
        "LinkFloor", 22.0, 26.0, 3.2,
        center_mm=(-1.0, 0.0, 1.6),
        fillet_mm=1.0, chamfer_z_mm=0.35, segs=4,
    )

    # Top retention crossbar bridging cleanly between both side cheeks
    top_bar = make_box(
        "TopCrossbar", 12.0, 26.0, 3.2,
        center_mm=(-2.0, 0.0, 16.4),
        fillet_mm=1.0, chamfer_z_mm=0.35, segs=4,
    )
    bool_union(link, top_bar)

    # Twin stepped articulated side cheeks (outer trailing ear on -X, narrower leading tongue on +X)
    for side in (-1.0, 1.0):
        # Trailing outer cheek (-X side, Y spanning 10.2 to 14.0 mm)
        outer_cheek = make_box(
            "OuterCheek", 22.0, 3.8, 18.0,
            center_mm=(-6.5, side * 12.1, 9.0),
            fillet_mm=1.0, chamfer_z_mm=0.4, segs=6,
        )
        bool_union(link, outer_cheek)

        # Rounded trailing ear boss on outer cheek (slightly narrower Z to avoid coplanar edges)
        ear = make_cylinder(
            "CheekEar", 16.8, 3.6,
            center_mm=(-12.5, side * 12.1, 9.0),
            segs=28, axis="Y", chamfer_mm=0.3,
        )
        bool_union(link, ear)

        # Leading inner tongue (+X side, stepped inward to nest inside next link's outer cheek)
        inner_tongue = make_box(
            "InnerTongue", 18.0, 3.6, 15.2,
            center_mm=(8.5, side * 9.0, 9.0),
            fillet_mm=1.0, chamfer_z_mm=0.4, segs=6,
        )
        bool_union(link, inner_tongue)

        # Rounded leading nose boss on tongue
        nose = make_cylinder(
            "TongueNose", 14.8, 3.4,
            center_mm=(12.5, side * 9.0, 9.0),
            segs=28, axis="Y", chamfer_mm=0.3,
        )
        bool_union(link, nose)

        # Integrated cylindrical hinge pin protruding outward from leading inner tongue
        pin = make_cylinder(
            "HingePin", 4.4, 4.6,
            center_mm=(12.5, side * 11.4, 9.0),
            segs=24, axis="Y", chamfer_mm=0.45,
        )
        bool_union(link, pin)

    # Mating hinge socket bores (4.8 mm dia) through trailing outer cheeks at X = -12.5 mm
    socket = make_cylinder("HingeSocket", 4.8, 36.0, center_mm=(-12.5, 0.0, 9.0), segs=28, axis="Y")
    bool_diff(link, socket)

    # Clean internal 13.8 x 11.6 mm cable channel clearance sweep
    channel = make_box("CableChannel", 48.0, 13.8, 11.6, center_mm=(0.0, 0.0, 9.0), fillet_mm=1.2, segs=4)
    bool_diff(link, channel)

    # Side lightening bevel slots in mid-cheeks
    mid_slot = make_slot("SideLighten", 6.0, 3.8, 36.0, center_mm=(-1.0, 0.0, 9.0), segs=8, axis="Y", along="X")
    bool_diff(link, mid_slot)

    finalize_part(link, "ModularCableDragChainLink", "matte_carbon_pla", uv_scale=10.0)
    return link
