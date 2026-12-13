"""Weathered farmhouse, spindly farm windmill, and a shark-filled waterspout."""

import bricklayer as bl

from brickwright import TestContext

C = bl.Color

# --- palette -----------------------------------------------------------------
WALLS = (C.BRIGHT_LIGHT_YELLOW, C.LIGHT_NOUGAT, C.BRIGHT_LIGHT_YELLOW,
         C.TAN, C.BRIGHT_LIGHT_YELLOW, C.LIGHT_NOUGAT, C.DARK_TAN)
FRAME = C.WHITE
ROOF = C.DARK_BLUISH_GRAY
GROUND = C.TAN
EARTH = C.DARK_TAN
STORM = C.DARK_BLUISH_GRAY
CLOUD_LIGHT = C.LIGHT_BLUISH_GRAY
WATER = C.TRANS_LIGHT_BLUE
GRAY = C.LIGHT_BLUISH_GRAY
SHARK_TOP = C.SAND_BLUE
WOOD = C.REDDISH_BROWN
DARK_WOOD = C.DARK_BROWN


def P(n):
    """Height in bricks for ``n`` plates."""
    return bl.to_bricks(int(n))


def wall(i):
    return WALLS[i % len(WALLS)]


# --- ground ------------------------------------------------------------------
def build_ground(b):
    b.add(bl.plate(16, 16, color=GROUND), (0, 0, 0), name="ground_a")
    b.add(bl.plate(16, 16, color=GROUND), (16, 0, 0), name="ground_b")
    # dry earth patches
    for (x, y, w, d) in ((2, 12, 4, 2), (13, 1, 4, 2), (20, 1, 4, 2),
                         (14, 10, 2, 2), (0, 6, 3, 1)):
        b.add(bl.plate(w, d, color=EARTH), (x, y, P(1)))
    # sparse dry grass
    tufts = ((1, 3), (2, 9), (6, 13), (10, 13), (12, 4), (15, 6),
             (15, 14), (30, 4), (31, 10), (20, 14), (25, 1), (12, 0))
    for i, (x, y) in enumerate(tufts):
        b.add(bl.plate(1, 1, color=C.SAND_GREEN if i % 2 else C.OLIVE_GREEN),
              (x, y, P(1)))


# --- farmhouse ---------------------------------------------------------------
def build_house(b):
    # foundation slab
    b.add(bl.plate(10, 6, color=C.DARK_BLUISH_GRAY), (3, 5, P(1)), name="foundation")

    # ---- front wall (y = 5..6)
    yf = 5
    for k in (0, 1):                       # boards below the windows
        z = P(2 + 3 * k)
        b.add(bl.brick(3, 1, 1, color=wall(k)), (3, yf, z))
        b.add(bl.brick(3, 1, 1, color=wall(k + 3)), (10, yf, z))
    for wx in (3, 10):                     # two front windows
        b.add(bl.window(3, 1, 3, pane_color=C.TRANS_LIGHT_BLUE,
                        frame_color=FRAME), (wx, yf, P(8)))
    for k in range(5):                     # planked front door
        b.add(bl.brick(4, 1, 1, color=WOOD if k % 2 else DARK_WOOD),
              (6, yf, P(2 + 3 * k)))
    b.add(bl.brick(4, 1, 1, color=wall(2)), (6, yf, P(17)))   # transom
    b.add(bl.brick(3, 1, 1, color=wall(1)), (3, yf, P(17)))   # top course
    b.add(bl.brick(3, 1, 1, color=wall(4)), (10, yf, P(17)))

    # ---- side walls (1 stud deep, 4 studs long)
    for k in range(6):
        z = P(2 + 3 * k)
        b.add(bl.Element("3010", wall(k + 2)), (3, 6, z), rotation=bl.Rotation.DEG_90)
        b.add(bl.Element("3010", wall(k + 5)), (12, 6, z), rotation=bl.Rotation.DEG_90)

    # ---- back wall (y = 10..11) with one window
    yb = 10
    for k in range(6):
        z = P(2 + 3 * k)
        b.add(bl.brick(3, 1, 1, color=wall(k)), (3, yb, z))
        b.add(bl.brick(4, 1, 1, color=wall(k + 2)), (9, yb, z))
        if k in (0, 1, 5):
            b.add(bl.brick(3, 1, 1, color=wall(k + 4)), (6, yb, z))
    b.add(bl.window(3, 1, 3, pane_color=C.TRANS_LIGHT_BLUE, frame_color=FRAME),
          (6, yb, P(8)))


def build_roof(b):
    """Steep dark gable roof: continuous 65 degree planes on both sides."""
    eave = P(20)
    # lower slope rows, resting on the wall tops (1 stud overhang all round)
    for x in range(2, 14, 2):
        b.add(bl.Element("3678b", ROOF), (x, 4, eave))
        b.add(bl.Element("3678b", ROOF), (x, 10, eave), rotation=bl.Rotation.DEG_180)
    # solid courses under the upper slope row
    for z in (P(20), P(23)):
        b.add(bl.brick(8, 2, 1, color=ROOF), (2, 6, z))
        b.add(bl.brick(4, 2, 1, color=ROOF), (10, 6, z))
        b.add(bl.brick(4, 2, 1, color=ROOF), (2, 8, z))
        b.add(bl.brick(8, 2, 1, color=ROOF), (6, 8, z))
    # upper slope rows meeting at the ridge
    for x in range(2, 14, 2):
        b.add(bl.Element("3678b", ROOF), (x, 6, P(26)),
              name="ridge" if x == 8 else None)
        b.add(bl.Element("3678b", ROOF), (x, 8, P(26)), rotation=bl.Rotation.DEG_180)


def build_porch(b):
    # deck, flush one plate above the yard
    b.add(bl.plate(4, 4, color=C.DARK_TAN), (6, 1, P(1)))
    for px in (6, 9):                       # turned posts
        for k in range(3):
            b.add(bl.Element("3062b", FRAME), (px, 1, P(2 + 3 * k)))
    # porch roof: flat deck plate plus a slope across the front
    b.add(bl.plate(4, 4, color=ROOF), (6, 1, P(11)))
    b.add(bl.slope(4, 2, 1, color=ROOF), (6, 1, P(12)))
    # doorstep
    b.add(bl.tile(2, 1, color=C.DARK_TAN), (6, 0, P(1)))
    b.add(bl.tile(2, 1, color=C.DARK_TAN), (8, 0, P(1)))


# --- windmill ----------------------------------------------------------------
def build_windmill(b):
    b.add(bl.plate(4, 4, color=C.DARK_BLUISH_GRAY), (16, 8, P(1)), name="wm_base")
    legs = ((16, 8), (19, 8), (16, 11), (19, 11))

    def leg_section(z0):
        for (x, y) in legs:
            b.add(bl.brick(1, 1, 5, color=GRAY), (x, y, P(z0)))

    leg_section(2)
    b.add(bl.plate(4, 1, color=GRAY), (16, 8, P(17)))
    b.add(bl.plate(4, 1, color=GRAY), (16, 11, P(17)))
    leg_section(18)
    b.add(bl.plate(4, 1, color=GRAY), (16, 8, P(33)), rotation=bl.Rotation.DEG_90)
    b.add(bl.plate(4, 1, color=GRAY), (19, 8, P(33)), rotation=bl.Rotation.DEG_90)

    # head platform and housing
    b.add(bl.plate(4, 4, color=C.DARK_BLUISH_GRAY), (16, 8, P(34)))
    b.add(bl.brick(2, 2, 1, color=GRAY), (17, 9, P(35)))
    b.add(bl.brick(2, 2, 1, color=FRAME), (17, 9, P(38)))

    # technic head block + axle + fan
    hub = b.add(bl.Element("3700", GRAY), (17, 9, P(41)), name="hub")
    axle = b.connect(bl.Element("4519", C.BLACK), "axle",
                     to=hub.find_connector("pin_hole"), name="axle")
    b.connect(bl.Element("41530", C.WHITE), "axle_hole",
              to=axle.find_connector("axle", toward=bl.Direction.FRONT),
              mounting=bl.Mounting(offset=-1.5), name="fan")

    # tail boom and vane
    b.add(bl.plate(2, 1, color=GRAY), (17, 9, P(44)))
    b.add(bl.plate(4, 1, color=GRAY), (17, 9, P(45)), rotation=bl.Rotation.DEG_90)
    vane_post = b.add(bl.Element("87087", GRAY), (17, 12, P(46)),
                      rotation=bl.Rotation.DEG_180, name="vane_post")
    vane = bl.plate(2, 2, color=C.RED)
    b.connect(vane, vane.find_connectors("antistud")[0],
              to=vane_post.find_connector("open_stud"), name="vane")


# --- sharks ------------------------------------------------------------------
def make_shark():
    """Small shark, nose pointing along +x, white belly underneath."""
    s = bl.LegoBuild()
    s.add(bl.plate(6, 2, color=C.WHITE), (0, 0, 0))                 # belly
    s.add(bl.plate(6, 2, color=C.WHITE), (0, 0, P(1)))             # belly
    s.add(bl.brick(2, 2, 1, color=SHARK_TOP), (0, 0, P(2)))         # rear body
    s.add(bl.brick(2, 2, 1, color=SHARK_TOP), (2, 0, P(2)))         # fore body
    s.add(bl.plate(2, 2, color=C.BLACK), (4, 0, P(2)))              # open jaws
    s.add(bl.slope(2, 2, 1, color=SHARK_TOP), (4, 0, P(3)),
          rotation=bl.Rotation.DEG_90)                              # snout
    s.add(bl.Element("3040b", SHARK_TOP), (0, 0, P(5)),
          rotation=bl.Rotation.DEG_90)                              # tail fin
    s.add(bl.Element("3040b", SHARK_TOP), (0, 1, P(5)),
          rotation=bl.Rotation.DEG_90)
    s.add(bl.Element("3040b", SHARK_TOP), (2, 0, P(5)),
          rotation=bl.Rotation.DEG_90)                              # dorsal fin
    s.add(bl.Element("3040b", SHARK_TOP), (2, 1, P(5)),
          rotation=bl.Rotation.DEG_90)
    return s


# --- waterspout + storm ------------------------------------------------------
def build_waterspout(b):
    SHARK = make_shark()
    core = (23, 7)          # 2 x 2 column footprint

    def brick_at(zp, dx=0, dy=0):
        b.add(bl.Element("3941", GRAY), (core[0] + dx, core[1] + dy, P(zp)))

    def thin_at(zp):
        b.add(bl.Element("3062b", GRAY), (core[0], core[1], P(zp)))

    # churning water
    b.add(bl.plate(8, 6, color=WATER), (20, 5, P(1)), name="water")
    for (x, y, w, d, col) in ((20, 5, 2, 2, C.WHITE), (26, 9, 2, 2, C.WHITE),
                              (26, 5, 2, 2, C.TRANS_LIGHT_BLUE),
                              (20, 9, 2, 2, C.WHITE)):
        b.add(bl.plate(w, d, color=col), (x, y, P(2)))
    for (x, y) in ((21, 8), (27, 8), (24, 5), (23, 10), (25, 5), (21, 7)):
        b.add(bl.Element("6141", C.WHITE), (x, y, P(2)))
    # spray thrown up by the funnel
    for (x, y) in ((21, 6), (27, 10), (21, 10), (27, 6)):
        b.add(bl.Element("6141", C.TRANS_LIGHT_BLUE), (x, y, P(3)))

    # base flare, then the twisting funnel with three shark shelves
    b.add(bl.Element("60474", GRAY), (22, 6, P(2)))
    brick_at(3)
    brick_at(6)
    b.add(bl.Element("3020", GRAY), (23, 5, P(9)), rotation=bl.Rotation.DEG_90)
    brick_at(10)
    brick_at(13)
    b.add(bl.Element("3020", GRAY), (23, 7, P(16)))
    brick_at(17)                                               # shelf -> +x
    brick_at(20)
    b.add(bl.Element("3020", GRAY), (23, 7, P(23)), rotation=bl.Rotation.DEG_90)
    brick_at(24)
    brick_at(27)
    thin_at(30)
    thin_at(33)
    b.add(bl.plate(4, 4, color=GRAY), (22, 6, P(36)))          # mouth of the cap

    # three sharks bursting out at different heights and headings
    shark_poses = (
        (bl.Rotation.DEG_270, (23, 7, P(10))),
        (bl.Rotation.DEG_0, (25, 7, P(17))),
        (bl.Rotation.DEG_90, (25, 9, P(24))),
    )
    for i, (r, (sx, sy, sz)) in enumerate(shark_poses):
        b.add_raw(SHARK, bl.Pose(r.matrix, bl.Position(sx, sy, sz)),
                  name="shark_%d" % i)

    # storm cloud cap
    b.add(bl.plate(8, 8, color=STORM), (21, 4, P(37)), name="cloud")
    b.add(bl.plate(6, 6, color=CLOUD_LIGHT), (22, 5, P(38)))
    for (x, y, col) in ((20, 6, C.DARK_BLUISH_GRAY), (28, 6, C.DARK_BLUISH_GRAY),
                        (20, 10, C.LIGHT_BLUISH_GRAY), (24, 3, C.LIGHT_BLUISH_GRAY),
                        (24, 11, C.DARK_BLUISH_GRAY)):
        b.add(bl.plate(2, 2, color=col), (x, y, P(38)))
    for (x, y, col) in ((22, 5, C.DARK_BLUISH_GRAY), (26, 5, C.LIGHT_BLUISH_GRAY),
                        (22, 9, C.LIGHT_BLUISH_GRAY), (26, 9, C.DARK_BLUISH_GRAY),
                        (24, 7, C.LIGHT_BLUISH_GRAY)):
        b.add(bl.plate(2, 2, color=col), (x, y, P(39)))
    for (x, y) in ((23, 6), (27, 6), (23, 10), (27, 10), (25, 8)):
        b.add(bl.Element("6141", C.DARK_BLUISH_GRAY), (x, y, P(40)))
    # ragged wisps hanging under the cap edge
    for (x, y) in ((27, 4), (27, 10), (24, 3), (22, 11), (21, 4), (26, 6)):
        b.add(bl.plate(2, 2, color=STORM), (x, y, P(36)))


# --- assembly ----------------------------------------------------------------
def create_build():
    build = bl.LegoBuild()
    build_ground(build)
    build_house(build)
    build_roof(build)
    build_porch(build)
    build_windmill(build)
    build_waterspout(build)
    # face the yard (door, porch and fan) toward the viewer
    return bl.mirror(build, bl.Axis.Y, 8.0)


def run_tests():
    build = create_build()
    tests = TestContext(build)
    tests.check_no_floating()
    tests.check_no_collisions()
    tests.check_connected(expected_components=1)
    tests.check("under 400 parts", build.brick_count <= 400,
                "parts=%d" % build.brick_count)

    sharks = [build.named(n) for n in build.names if n.startswith("shark")]
    heights = sorted(round(p.bounding_box[0].z, 2) for p in sharks)
    tests.check("three sharks", len(sharks) == 3, "found %d" % len(sharks))
    tests.check("sharks at different heights", len(set(heights)) == 3, str(heights))

    water = build.named("water").bounding_box
    cloud = build.named("cloud").bounding_box
    tests.check("spout rises from water to a broad cap",
                cloud[1].z > 10.0 and (cloud[1] - cloud[0]).x >= 8,
                "cap top z=%.2f" % cloud[1].z)
    tests.check("water pool beside the spout", (water[1] - water[0]).x >= 6)

    fan = build.named("fan").bounding_box
    tests.check("windmill is tall", fan[1].z > 15.0, "fan top z=%.2f" % fan[1].z)

    roof = build.named("ridge").bounding_box
    eave = build.named("foundation").bounding_box
    tests.check("steep dark roof", roof[1].z - eave[1].z > 3.0,
                "roof rises %.2f above the walls" % (roof[1].z - eave[1].z))
    return tests.report()
