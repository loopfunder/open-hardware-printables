"""p017: GPS & Compass Folding Mast Pedestal (29 x 67 x 16 mm print bed footprint, folded flat).

Two interlocking shells printed in place, folded flat on the bed:

* Pedestal (matte carbon PLA / PETG-CF): 29 x 33 x 3 mm base plate on a 20 x 20 mm M3 stack
  pattern (3.3 mm clearance, 6.2 mm counterbores), a hinge clevis of two 4 mm ears with an
  M3 pivot bore and an M3 nylock hex pocket, an upright stop wall with a cable notch, twin
  zip-tie strain-relief slots and a cable pass-through.
* Swing arm (signal orange PETG): 12 mm wide hinge knuckle (0.4 mm side clearance to the
  ears) carrying a 4.2 mm split-collar socket for a 4 mm carbon mast tube, closed by two
  M2 pinch screws.

The arm is printed lying flat (folded). After printing, fit an M3 x 25 bolt and nylock nut
through the clevis as a friction hinge and swing the arm 90 degrees up against the stop
wall to deploy the mast.
"""
import math

from kit.lib.cad import (
    apply_bevel,
    bool_diff,
    bool_union,
    finalize_part,
    make_box,
    make_cylinder,
    make_slot,
)
from mathutils import Matrix

# Hinge geometry (mm). Pivot axis runs along X at Y = 0, Z = PIVOT_Z.
PIVOT_Z = 6.5            # knuckle radius == pivot height, so the folded arm sits on the bed
KNUCKLE_W = 12.0         # swing arm / knuckle width (X)
SIDE_GAP = 0.4           # print-in-place clearance between knuckle and clevis ears
EAR_T = 4.0              # clevis ear thickness
EAR_IN = KNUCKLE_W * 0.5 + SIDE_GAP
EAR_OUT = EAR_IN + EAR_T
FRONT_GAP = 0.4          # clearance between knuckle nose and stop wall / base plate

# Base plate (20 x 20 mm M3 stack pattern)
PLATE_T = 3.0
PLATE_W = 29.0
PLATE_Y0 = PIVOT_Z + FRONT_GAP          # 6.9 mm
PLATE_Y1 = 40.0
STACK = 20.0
STACK_Y = 25.0                          # stack pattern centre (holes at Y = 15 and 35)
M3_CLEAR = 3.3
M3_HEAD_CB = 6.2

# Stop wall (arm rests against it when upright)
WALL_T = 3.0
WALL_H = 16.0

# Swing arm + carbon tube clamp
ARM_LEN = 27.0                          # from pivot to arm tip (along -Y when folded)
TUBE_BORE = 4.2                         # 4 mm carbon tube + 0.2 mm print allowance
TUBE_Z = 5.5                            # bore axis height when folded
SOCKET_DEPTH = 18.0
SLIT_W = 1.0
M2_CLEAR = 2.3
M2_PILOT = 1.8
M2_HEAD_CB = 4.4


def _translate(obj, dx_mm, dy_mm, dz_mm):
    obj.data.transform(Matrix.Translation((dx_mm * 0.001, dy_mm * 0.001, dz_mm * 0.001)))


def _bbox_mm(obj):
    xs = [v.co.x for v in obj.data.vertices]
    ys = [v.co.y for v in obj.data.vertices]
    zs = [v.co.z for v in obj.data.vertices]
    return (
        (min(xs) * 1000.0, max(xs) * 1000.0),
        (min(ys) * 1000.0, max(ys) * 1000.0),
        (min(zs) * 1000.0, max(zs) * 1000.0),
    )


def _smooth_by_angle(obj, angle_deg=32.0):
    """Smooth-shade curved surfaces while keeping crisp CAD edges sharp."""
    mesh = obj.data
    mesh.shade_smooth()
    mesh.set_sharp_from_angle(angle=math.radians(angle_deg))


def build_pedestal():
    plate = make_box(
        "BasePlate", PLATE_W, PLATE_Y1 - PLATE_Y0, PLATE_T,
        center_mm=(0.0, 0.5 * (PLATE_Y0 + PLATE_Y1), PLATE_T * 0.5),
        fillet_mm=4.0, segs=8,
    )

    # Hinge clevis ears: D-profile (rounded rear around the pivot, flat front into the wall)
    for side in (-1.0, 1.0):
        ex = side * (EAR_IN + EAR_T * 0.5)
        ear_round = make_cylinder("EarRound", 2.0 * PIVOT_Z, EAR_T, center_mm=(ex, 0.0, PIVOT_Z), segs=56, axis="X")
        ear_web = make_box(
            "EarWeb", EAR_T, PLATE_Y0 + WALL_T, 2.0 * PIVOT_Z,
            center_mm=(ex, 0.5 * (PLATE_Y0 + WALL_T), PIVOT_Z),
        )
        bool_union(ear_round, ear_web)
        bool_union(plate, ear_round)

    # Upright stop wall spanning the clevis
    wall = make_box(
        "StopWall", 2.0 * EAR_OUT, WALL_T, WALL_H,
        center_mm=(0.0, PLATE_Y0 + WALL_T * 0.5, WALL_H * 0.5),
    )
    bool_union(plate, wall)

    # Front gusset ribs behind the stop wall (they also form a cable channel)
    for gx in (-4.2, 4.2):
        rib = make_box("WallRib", 3.0, 8.0, WALL_H - 2.0, center_mm=(gx, PLATE_Y0 + WALL_T + 3.0, (WALL_H - 2.0) * 0.5))
        trim = make_box("RibTrim", 6.0, 30.0, 30.0)
        trim.data.transform(Matrix.Rotation(math.radians(-50.0), 4, "X"))
        _translate(trim, gx, PLATE_Y0 + WALL_T + 13.0, WALL_H + 3.5)
        bool_diff(rib, trim)
        bool_union(plate, rib)

    # Crisp printable chamfers on every hard edge (bed edges included: elephant-foot relief)
    apply_bevel(plate, width_mm=0.5, segments=1, angle_deg=40.0)

    # M3 pivot bore through both ears + nylock hex pocket on the -X ear
    bool_diff(plate, make_cylinder("PivotM3", M3_CLEAR, 2.0 * EAR_OUT + 4.0, center_mm=(0.0, 0.0, PIVOT_Z), segs=32, axis="X"))
    hex_nut = make_cylinder("NylockPocket", 6.5, 5.0, center_mm=(-EAR_OUT, 0.0, PIVOT_Z), segs=6, axis="X")
    hex_nut.data.transform(Matrix.Translation((0.0, 0.0, -PIVOT_Z * 0.001)))
    hex_nut.data.transform(Matrix.Rotation(math.radians(30.0), 4, "X"))
    hex_nut.data.transform(Matrix.Translation((0.0, 0.0, PIVOT_Z * 0.001)))
    bool_diff(plate, hex_nut)
    # Shallow socket-head seat on the +X ear
    bool_diff(plate, make_cylinder("HeadSeat", 6.0, 2.0, center_mm=(EAR_OUT, 0.0, PIVOT_Z), segs=32, axis="X"))

    # Cable notch through the top of the stop wall
    notch = make_slot("WallCableNotch", 9.0, 5.0, 10.0, center_mm=(0.0, PLATE_Y0 + WALL_T * 0.5, WALL_H), segs=12, axis="Y", along="Y")
    bool_diff(plate, notch)

    # 20 x 20 mm M3 stack holes with socket-head counterbores
    for sx in (-STACK * 0.5, STACK * 0.5):
        for sy in (STACK_Y - STACK * 0.5, STACK_Y + STACK * 0.5):
            bool_diff(plate, make_cylinder("StackM3", M3_CLEAR, PLATE_T + 4.0, center_mm=(sx, sy, PLATE_T * 0.5), segs=28))
            bool_diff(plate, make_cylinder("StackCB", M3_HEAD_CB, 2.0, center_mm=(sx, sy, PLATE_T), segs=36))

    # Twin zip-tie strain-relief slots (for 2.5 mm ties) straddling the GPS lead
    for zx in (-4.6, 4.6):
        bool_diff(plate, make_slot("ZipTieSlot", 3.6, 1.8, PLATE_T + 4.0, center_mm=(zx, STACK_Y - 3.0, PLATE_T * 0.5), segs=8, along="Y"))

    # GPS lead pass-through down into the frame
    bool_diff(plate, make_slot("CablePass", 8.0, 4.4, PLATE_T + 4.0, center_mm=(0.0, STACK_Y + 4.0, PLATE_T * 0.5), segs=12, along="X"))

    return plate


def build_swing_arm():
    # Flat arm body (folded along -Y) with a rounded tip; square root block where the knuckle takes over
    arm = make_box(
        "ArmBody", KNUCKLE_W, ARM_LEN - 3.0, 2.0 * PIVOT_Z,
        center_mm=(0.0, -0.5 * (ARM_LEN + 3.0), PIVOT_Z), fillet_mm=3.0, segs=10,
    )
    root = make_box("ArmRoot", KNUCKLE_W, PIVOT_Z, 2.0 * PIVOT_Z, center_mm=(0.0, -0.5 * PIVOT_Z, PIVOT_Z))
    bool_union(arm, root)
    knuckle = make_cylinder("Knuckle", 2.0 * PIVOT_Z, KNUCKLE_W, center_mm=(0.0, 0.0, PIVOT_Z), segs=64, axis="X")
    bool_union(arm, knuckle)

    apply_bevel(arm, width_mm=0.5, segments=1, angle_deg=40.0)

    # M3 pivot bore
    bool_diff(arm, make_cylinder("KnucklePivot", M3_CLEAR, KNUCKLE_W + 4.0, center_mm=(0.0, 0.0, PIVOT_Z), segs=32, axis="X"))

    # 4.2 mm carbon tube socket with a lead-in chamfer at the mouth
    sock_y = -ARM_LEN + SOCKET_DEPTH * 0.5 - 1.0
    bool_diff(arm, make_cylinder("TubeSocket", TUBE_BORE, SOCKET_DEPTH + 2.0, center_mm=(0.0, sock_y, TUBE_Z), segs=40, axis="Y"))
    bool_diff(arm, make_cylinder("TubeLeadIn", TUBE_BORE + 1.2, 1.2, center_mm=(0.0, -ARM_LEN, TUBE_Z), segs=40, axis="Y", chamfer_mm=0.4))

    # Split-collar clamp slit (vertical when printed, so it prints without bridging)
    slit_len = SOCKET_DEPTH - 2.0
    slit = make_box(
        "ClampSlit", SLIT_W, slit_len + 1.0, 2.0 * PIVOT_Z,
        center_mm=(0.0, -ARM_LEN + (slit_len - 1.0) * 0.5, TUBE_Z + PIVOT_Z),
    )
    bool_diff(arm, slit)

    # Twin M2 pinch screws across the slit: clearance + head seat on +X, pilot on -X
    screw_z = TUBE_Z + TUBE_BORE * 0.5 + 2.0
    for sy in (-ARM_LEN + 4.5, -ARM_LEN + 12.5):
        bool_diff(arm, make_cylinder("M2Clear", M2_CLEAR, KNUCKLE_W * 0.5 + 1.0, center_mm=(KNUCKLE_W * 0.25 + 0.5, sy, screw_z), segs=24, axis="X"))
        bool_diff(arm, make_cylinder("M2Pilot", M2_PILOT, 5.0, center_mm=(-2.5, sy, screw_z), segs=24, axis="X"))
        bool_diff(arm, make_cylinder("M2Head", M2_HEAD_CB, 2.0, center_mm=(KNUCKLE_W * 0.5, sy, screw_z), segs=28, axis="X"))

    # Zip-tie groove wrapped around the arm (GPS lead strain relief at the mast foot)
    groove_y = -9.0
    for gz in (-0.2, 2.0 * PIVOT_Z + 0.2):
        bool_diff(arm, make_box("TieGrooveTB", KNUCKLE_W + 2.0, 3.0, 1.8, center_mm=(0.0, groove_y, gz)))
    for gx in (-KNUCKLE_W * 0.5 - 0.2, KNUCKLE_W * 0.5 + 0.2):
        bool_diff(arm, make_box("TieGrooveSide", 1.8, 3.0, 2.0 * PIVOT_Z + 2.0, center_mm=(gx, groove_y, PIVOT_Z)))

    return arm


def build_part():
    pedestal = build_pedestal()
    arm = build_swing_arm()

    # Remember the assembled (print-in-place) layout before finalize_part re-centres each shell
    (px0, px1), (py0, py1), _ = _bbox_mm(pedestal)
    (ax0, ax1), (ay0, ay1), _ = _bbox_mm(arm)
    gx = 0.5 * (min(px0, ax0) + max(px1, ax1))
    gy = 0.5 * (min(py0, ay0) + max(py1, ay1))
    ped_off = (0.5 * (px0 + px1) - gx, 0.5 * (py0 + py1) - gy)
    arm_off = (0.5 * (ax0 + ax1) - gx, 0.5 * (ay0 + ay1) - gy)

    finalize_part(pedestal, "GPSMastPedestal", "matte_carbon_pla", uv_scale=8.0)
    finalize_part(arm, "GPSMastSwingArm", "signal_orange_petg", uv_scale=8.0)

    # Restore both shells to their shared assembled frame (centred on the combined footprint)
    _translate(pedestal, ped_off[0], ped_off[1], 0.0)
    _translate(arm, arm_off[0], arm_off[1], 0.0)

    for obj in (pedestal, arm):
        _smooth_by_angle(obj)
    return pedestal
