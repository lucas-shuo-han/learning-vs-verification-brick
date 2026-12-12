import bricklayer as bl
from brickwright import TestContext

C = bl.Color
R = bl.Rotation

# ---------------------------------------------------------------- constants
ROOM_X = 20          # outer width  (x)
ROOM_Y = 17          # outer depth  (y)
WALL_H = 6           # wall height in bricks
WALK_Z = 3           # plates  (tiles / pads 2..3)  -> walkable floor
WALL_Z0 = 1          # plates
CEIL_Z = 1 + 3 * WALL_H   # 19 plates = 6.333 bricks  (ceiling bottom)


def P(n):
    """plates -> brick height"""
    return n / 3.0


def put(b, elem, x, y, zp, rot=R.DEG_0, name=None):
    return b.add(elem, (x, y, P(zp)), rotation=rot, name=name)


# ---------------------------------------------------------------- spy
def make_spy():
    """Prone, face-down spy: head towards local -y, back (studs) up."""
    s = bl.LegoBuild()
    # thin body slab under him (his chest / front)
    s.add(bl.plate(6, 4, C.BLACK), (0, 0, 0), rotation=R.DEG_90)      # x0..4 y0..6
    # torso
    s.add(bl.brick(3, 2, 1, C.BLACK), (1, 1, P(1)), rotation=R.DEG_90)  # x1..3 y1..4
    # arms stretched forward
    s.add(bl.brick(3, 1, 1, C.BLACK), (0, 0, P(1)), rotation=R.DEG_90)  # x0..1 y0..3
    s.add(bl.brick(3, 1, 1, C.BLACK), (3, 0, P(1)), rotation=R.DEG_90)  # x3..4 y0..3
    # legs
    s.add(bl.brick(2, 1, 1, C.BLACK), (1, 4, P(1)), rotation=R.DEG_90)  # x1..2 y4..6
    s.add(bl.brick(2, 1, 1, C.BLACK), (2, 4, P(1)), rotation=R.DEG_90)  # x2..3 y4..6
    # neck + head
    s.add(bl.brick(1, 1, 1, C.BLACK), (1, 0, P(1)))
    s.add(bl.Element("3062b", C.BLACK), (2, 0, P(1)))
    # harness webbing + puck on his back (open stud the cable plugs into)
    s.add(bl.plate(2, 1, C.DARK_BLUISH_GRAY), (1, 3, P(4)))
    s.add(bl.Element("85861", C.BLACK), (2, 3, P(5)))
    return s


# ---------------------------------------------------------------- room
# (effective width, tile args, rotation) per band depth; listed widest first
TILE_BANDS = {
    1: [(8, (8, 1), R.DEG_0), (6, (6, 1), R.DEG_0), (4, (4, 1), R.DEG_0),
        (3, (3, 1), R.DEG_0), (2, (2, 1), R.DEG_0), (1, (1, 1), R.DEG_0)],
    2: [(6, (6, 2), R.DEG_0), (4, (4, 2), R.DEG_0), (3, (3, 2), R.DEG_0),
        (2, (2, 2), R.DEG_0), (1, (2, 1), R.DEG_90)],
    4: [(4, (4, 4), R.DEG_0), (2, (4, 2), R.DEG_90), (1, (4, 1), R.DEG_90)],
}


def tile_rect(b, x0, y0, x1, y1, color=C.WHITE):
    """Fill an axis-aligned region of studs with 1-plate-thick tiles."""
    y = y0
    while y < y1:
        d = 4 if (y1 - y) >= 4 else (2 if (y1 - y) >= 2 else 1)
        band = TILE_BANDS[d]
        x = x0
        while x < x1:
            rem = x1 - x
            w, args, rot = next(o for o in band if o[0] <= rem)
            put(b, bl.tile(args[0], args[1], color), x, y, 2, rot=rot)
            x += w
        y += d


def make_floor():
    b = bl.LegoBuild()
    # ---- base plates (whole footprint, ground level)
    put(b, bl.plate(16, 16, C.WHITE), 0, 0, 0)
    for y in (0, 4, 8, 12):
        put(b, bl.plate(4, 4, C.WHITE), 16, y, 0)
    put(b, bl.plate(12, 1, C.WHITE), 0, 16, 0)
    put(b, bl.plate(8, 1, C.WHITE), 12, 16, 0)

    # ---- structural interior layer
    put(b, bl.plate(16, 8, C.WHITE), 1, 0, 1)
    put(b, bl.plate(16, 8, C.WHITE), 1, 8, 1)
    put(b, bl.plate(16, 2, C.WHITE), 17, 0, 1, rot=R.DEG_90)

    # ---- pads (studs) that furniture stands on, flush with the tiles
    put(b, bl.plate(4, 4, C.WHITE), 1, 6, 2)      # console
    put(b, bl.plate(8, 4, C.WHITE), 1, 10, 2)     # desk
    put(b, bl.plate(2, 1, C.WHITE), 4, 14, 2)     # woman
    put(b, bl.plate(2, 2, C.LIGHT_BLUISH_GRAY), 13, 15, 2)   # doorway threshold

    # ---- white tiled floor around the furniture
    for region in [(1, 0, 17, 2), (17, 0, 19, 2), (1, 2, 17, 6),
                   (5, 6, 17, 10), (9, 10, 17, 14),
                   (1, 14, 4, 15), (6, 14, 17, 15),
                   (1, 15, 4, 16), (4, 15, 6, 16), (6, 15, 13, 16),
                   (15, 15, 17, 16), (17, 15, 19, 16)]:
        tile_rect(b, *region)
    return b


def make_walls():
    b = bl.LegoBuild()
    G = C.LIGHT_BLUISH_GRAY
    for r in range(WALL_H):
        z = WALL_Z0 + 3 * r
        # left wall  x0..1 , y0..17
        put(b, bl.brick(8, 1, 1, G), 0, 0, z, rot=R.DEG_90)
        put(b, bl.brick(8, 1, 1, G), 0, 8, z, rot=R.DEG_90)
        put(b, bl.brick(1, 1, 1, G), 0, 16, z)
        # right wall x19..20
        put(b, bl.brick(8, 1, 1, G), 19, 0, z, rot=R.DEG_90)
        put(b, bl.brick(8, 1, 1, G), 19, 8, z, rot=R.DEG_90)
        put(b, bl.brick(1, 1, 1, G), 19, 16, z)
        # back wall y16..17 , doorway x12..16 (4 wide, 4 bricks tall)
        if r < 4:
            put(b, bl.brick(8, 1, 1, G), 1, 16, z)
            put(b, bl.brick(3, 1, 1, G), 9, 16, z)
            put(b, bl.brick(3, 1, 1, G), 16, 16, z)
        else:
            put(b, bl.brick(8, 1, 1, G), 1, 16, z)
            put(b, bl.brick(8, 1, 1, G), 9, 16, z)
            put(b, bl.brick(2, 1, 1, G), 17, 16, z)
    return b


def make_ceiling():
    b = bl.LegoBuild()
    G = C.LIGHT_BLUISH_GRAY
    z = CEIL_Z
    # hatch opening  x8..12 , y4..8
    put(b, bl.plate(16, 8, G), 0, 0, z, rot=R.DEG_90)     # x0..8  y0..16
    put(b, bl.plate(16, 8, G), 12, 0, z, rot=R.DEG_90)    # x12..20 y0..16
    put(b, bl.plate(4, 4, G), 8, 0, z)                    # x8..12 y0..4
    put(b, bl.plate(8, 4, G), 8, 8, z, rot=R.DEG_90)      # x8..12 y8..16
    put(b, bl.plate(8, 1, G), 0, 16, z)                   # x0..8  y16..17
    put(b, bl.plate(8, 1, G), 12, 16, z)                  # x12..20 y16..17
    put(b, bl.plate(4, 1, G), 8, 16, z)                   # x8..12 y16..17
    # stiffener beams over the ceiling that tie the hatch surround to the walls
    put(b, bl.plate(12, 1, G), 0, 0, z + 1)
    put(b, bl.plate(8, 1, G), 12, 0, z + 1)
    put(b, bl.plate(12, 1, G), 0, 8, z + 1)
    put(b, bl.plate(8, 1, G), 12, 8, z + 1)
    put(b, bl.plate(2, 2, G), 0, 15, z + 1)
    put(b, bl.plate(2, 2, G), 18, 15, z + 1)
    # slid-open hatch cover lying on the roof
    put(b, bl.tile(4, 4, C.DARK_BLUISH_GRAY), 12, 2, z + 1)
    return b


# ---------------------------------------------------------------- furniture
def make_console():
    """low console with a terminal; screen faces +x (towards the spy)."""
    b = bl.LegoBuild()
    D = C.DARK_BLUISH_GRAY
    put(b, bl.brick(4, 2, 1, C.BLACK), 1, 6, WALK_Z)
    put(b, bl.brick(4, 2, 1, C.BLACK), 1, 8, WALK_Z)
    put(b, bl.plate(4, 4, D), 1, 6, WALK_Z + 3)
    # keyboard
    put(b, bl.tile(4, 2, C.BLACK), 1, 6, WALK_Z + 4)
    # monitor: body + sloped screen facing +x
    put(b, bl.brick(2, 2, 1, D), 1, 8, WALK_Z + 4)
    put(b, bl.slope(2, 2, 1, C.TRANS_LIGHT_BLUE), 1, 8, WALK_Z + 7, rot=R.DEG_270)
    return b


def make_desk():
    b = bl.LegoBuild()
    W = C.REDDISH_BROWN
    for x in (1, 7):
        put(b, bl.brick(2, 2, 1, W), x, 10, WALK_Z)
        put(b, bl.plate(2, 2, W), x, 10, WALK_Z + 3)
        put(b, bl.plate(2, 2, W), x, 10, WALK_Z + 4)
    put(b, bl.plate(8, 4, C.TAN), 1, 10, WALK_Z + 5)
    # paperwork + small terminal on the desk
    put(b, bl.tile(2, 2, C.WHITE), 5, 10, WALK_Z + 6)
    put(b, bl.brick(2, 2, 1, C.DARK_BLUISH_GRAY), 2, 10, WALK_Z + 6)
    put(b, bl.slope(2, 2, 1, C.TRANS_LIGHT_BLUE), 2, 10, WALK_Z + 9, rot=R.DEG_180)
    return b


def make_cabinets():
    """three tall filing cabinets along the right wall, almost touching ceiling."""
    b = bl.LegoBuild()
    G = C.LIGHT_BLUISH_GRAY
    D = C.DARK_BLUISH_GRAY
    for y0 in (2, 6, 10):
        put(b, bl.plate(4, 2, D), 17, y0, 2, rot=R.DEG_90)          # pad
        for i in range(5):
            col = D if i in (1, 3) else G
            put(b, bl.brick(4, 2, 1, col), 17, y0, 3 + 3 * i, rot=R.DEG_90)
        put(b, bl.tile(4, 2, D), 17, y0, 18, rot=R.DEG_90)
    return b


def make_bending_man():
    """guard bent double in the low doorway."""
    b = bl.LegoBuild()
    # legs (2 bricks tall)
    put(b, bl.brick(2, 1, 2, C.DARK_BLUE), 13, 16, 3)
    # horizontal back
    put(b, bl.brick(3, 2, 1, C.WHITE), 13, 14, 9, rot=R.DEG_90)   # x13..15 y14..17
    # head hanging down at the front
    put(b, bl.brick(1, 1, 1, C.YELLOW), 13, 14, 6)
    # arm hanging down
    put(b, bl.brick(1, 1, 1, C.WHITE), 14, 14, 6)
    return b


def make_woman():
    fig = bl.minifig(
        torso_color=C.MEDIUM_AZURE,
        arm_color=C.MEDIUM_AZURE,
        hand_color=C.YELLOW,
        leg_color=C.DARK_BLUE,
        hips_color=C.DARK_BLUE,
        pose=bl.MinifigPose(left_arm=45, right_arm=45, head=-14),
    )
    return fig


# ---------------------------------------------------------------- build
def _build_room():
    """Built in a frame whose open side faces -y; rotated 180 deg at the end."""
    build = bl.LegoBuild()

    build.add_raw(make_floor(), name="floor")
    build.add_raw(make_walls(), name="walls")
    build.add_raw(make_ceiling(), name="ceiling")

    # ---- furniture
    build.add_raw(make_console(), name="console")
    build.add_raw(make_desk(), name="desk")
    build.add_raw(make_cabinets(), name="cabinets")
    build.add_raw(make_bending_man(), name="guard")

    woman = build.add(make_woman(), (4, 14, P(3)), name="woman")

    # ---- ceiling anchor for the cable + thin bar + hanging spy
    anchor = put(build, bl.Element("4085", C.DARK_BLUISH_GRAY), 8, 8, CEIL_Z - 1,
                 name="cable_anchor")
    clip = anchor.find_connector("clip")
    bar = build.connect(
        bl.Element("30374", C.BLACK), "bar", to=clip,
        mounting=bl.Mounting(offset=1.4), name="cable",
    )
    spy = make_spy()
    harness = max(spy.find_connectors("open_stud"), key=lambda c: c.position.y)
    build.connect(
        spy, harness,
        to=bar.find_connector("post", toward=(0, 0, -100)),
        mounting=bl.Mounting(angle=270), name="spy",
    )
    return build


def create_build():
    """Turn the room so its open side faces the viewer's side (+y)."""
    inner = _build_room()
    build = bl.LegoBuild()
    build.add_raw(inner, bl.Pose(bl.Rotation.DEG_180.matrix,
                                 bl.Position(ROOM_X, ROOM_Y, 0)), name="room")
    return build


def run_tests():
    build = create_build()
    tests = TestContext(build)

    tests.check_no_floating()
    tests.check_no_collisions()
    tests.check_connected(expected_components=1)

    ceiling_bottom = bl.to_bricks(CEIL_Z)        # 6.333 bricks
    floor_top = bl.to_bricks(WALK_Z)             # 1.0 brick

    tests.check("under 400 parts", build.brick_count <= 400,
                f"{build.brick_count} parts")

    # ---- the ceiling really is absurdly low for the figures
    tests.check("absurdly low ceiling",
                ceiling_bottom - floor_top <= 5.4,
                f"{ceiling_bottom - floor_top:.2f} bricks of head room")

    # ---- filing cabinets run almost to the ceiling
    cab_top = build.named(["room", "cabinets"]).bounding_box[1].z
    tests.check("cabinets almost touch the ceiling",
                0.0 <= ceiling_bottom - cab_top <= 0.5,
                f"gap {ceiling_bottom - cab_top:.2f} bricks")

    # ---- the spy hangs, face down, just above the tiled floor
    spy_lo, spy_hi = build.named(["room", "spy"]).bounding_box
    tests.check("spy hangs just above the tiled floor",
                0.0 < spy_lo.z - floor_top <= 0.7,
                f"underside {spy_lo.z - floor_top:.2f} bricks above floor")
    tests.check("spy is horizontal",
                (spy_hi.z - spy_lo.z) <= 2.5 and
                max(spy_hi.x - spy_lo.x, spy_hi.y - spy_lo.y) >= 4.0 and
                (spy_hi.x - spy_lo.x) + (spy_hi.y - spy_lo.y) >= 9.0,
                f"{spy_hi.x - spy_lo.x:.1f} x {spy_hi.y - spy_lo.y:.1f} studs, "
                f"{spy_hi.z - spy_lo.z:.2f} bricks thick (with harness)")

    # ---- a thin cable runs from his back up into the ceiling hatch
    cab_lo, cab_hi = build.named(["room", "cable"]).bounding_box
    tests.check("thin cable ties spy to the hatch",
                abs(cab_lo.z - spy_hi.z) < 0.5 and
                abs(cab_hi.z - ceiling_bottom) < 0.5,
                f"cable {cab_lo.z:.2f}..{cab_hi.z:.2f} bricks")

    # ---- the requested cast is present
    for who in ("spy", "woman", "guard", "desk", "console", "cabinets"):
        build.named(["room", who])
    tests.check("cast and furniture placed", True, "spy, woman, guard, desk, "
                "console, filing cabinets")

    return tests.report()
