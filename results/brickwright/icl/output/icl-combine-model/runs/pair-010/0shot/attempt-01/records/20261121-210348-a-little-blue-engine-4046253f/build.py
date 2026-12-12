"""A little blue engine with a cheerful face and a black chimney pulls two gray
minecarts along a shared straight railway base bordered by blocky grass."""

import bricklayer as bl
from collections import Counter

from brickwright import TestContext

C = bl.Color
R0 = bl.Rotation.DEG_0
R90 = bl.Rotation.DEG_90

P = 1.0 / 3.0                 # one plate, measured in bricks
RAIL_TOP = 4 * P              # base plate + base plate + rail deck + rail cap
BOGIE_DROP = 1.625            # bogie origin down to the bottom of its wheels
SINK = -0.02                  # wheels settle a hair into the rail
CAR_Z = RAIL_TOP + 1.0 + BOGIE_DROP + SINK

TRAIN_X = 5.0                 # track centre line (rails at x 2..3 and 7..8)
TRAIN_Y = 3.0                 # nose of the engine


def put(model, element, x, y, z, rot=R0, name=None):
    """Place an element with the min corner of its rotated footprint at x, y."""
    return model.add(element, (x, y, z), rotation=rot, name=name)


def put_raw(model, element, x, y, z, rot=R0, name=None):
    """Like put(), for heights that are not a whole number of plates."""
    w, d = element.rotated_footprint(rot)
    pose = bl.Pose(rotation=rot.matrix,
                   translation=bl.Position(x + w / 2.0, y + d / 2.0, z))
    return model.add_raw(element, pose, name=name)


def bogies(model, z=-1.0):
    """Two wheel bogies under a vehicle whose chassis bottom is at z=0."""
    for yc in (1.5, 6.5):
        model.add_raw(bl.Element("2878c01", C.BLACK),
                      bl.Pose(translation=bl.Position(0, yc, z)))


# --------------------------------------------------------------------------- #
#  ground: gravel bed, raised rails, blocky grass borders
# --------------------------------------------------------------------------- #
def build_ground(build):
    # two staggered plate layers keep the bed in one piece
    for i in range(8):
        put(build, bl.plate(12, 4, C.DARK_BLUISH_GRAY), -1, 4 * i, 0)
    put(build, bl.plate(8, 2, C.DARK_BLUISH_GRAY), 1, 0, P)
    for i in range(7):
        put(build, bl.plate(8, 4, C.DARK_BLUISH_GRAY), 1, 2 + 4 * i, P)
    put(build, bl.plate(8, 2, C.DARK_BLUISH_GRAY), 1, 30, P)
    # grass borders down both sides
    for i in range(4):
        put(build, bl.plate(8, 2, C.GREEN), -1, 8 * i, P, rot=R90)
        put(build, bl.plate(8, 2, C.GREEN), 9, 8 * i, P, rot=R90)

    # raised rails
    for rail_x in (2, 7):
        for i in range(4):
            put(build, bl.plate(8, 1, C.DARK_BLUISH_GRAY), rail_x, 8 * i, 2 * P, rot=R90)
            put(build, bl.tile(8, 1, C.LIGHT_BLUISH_GRAY), rail_x, 8 * i, 3 * P, rot=R90)


def build_grass_details(build):
    """Blocky grass tufts and patches along the borders."""
    tufts = [
        (-1, 4, 1), (0, 3, 0), (-1, 5, 1), (0, 6, 1), (-1, 9, 0), (0, 10, 1),
        (-1, 13, 1), (0, 14, 0), (-1, 17, 1), (0, 19, 1), (-1, 21, 0),
        (-1, 24, 1), (0, 25, 1), (-1, 28, 1), (0, 29, 0),
        (9, 4, 1), (10, 5, 0), (9, 7, 1), (10, 8, 1), (9, 11, 0), (10, 12, 1),
        (9, 15, 1), (10, 16, 0), (9, 19, 1), (10, 20, 1), (9, 23, 1),
        (10, 24, 0), (9, 27, 1), (10, 28, 1),
    ]
    for x, y, h in tufts:
        if h:
            put(build, bl.brick(1, 1, 1, C.GREEN), x, y, 2 * P)
        else:
            put(build, bl.plate(1, 1, C.GREEN), x, y, 2 * P)

    # a raised, blocky grass patch beside the front of the track
    patch = [(-1, 0), (0, 0), (-1, 1), (0, 1), (-1, 2), (0, 2)]
    for x, y in patch:
        put(build, bl.brick(1, 1, 1, C.GREEN), x, y, 2 * P)
    for x, y in [(-1, 0), (0, 1), (-1, 1), (0, 2)]:
        put(build, bl.brick(1, 1, 1, C.GREEN), x, y, 2 * P + 1)

    # a second, smaller patch towards the back on the other side
    for x, y in [(9, 30), (10, 30), (9, 31), (10, 31)]:
        put(build, bl.brick(1, 1, 1, C.GREEN), x, y, 2 * P)
    for x, y in [(10, 30), (9, 31)]:
        put(build, bl.brick(1, 1, 1, C.GREEN), x, y, 2 * P + 1)


# --------------------------------------------------------------------------- #
#  the little blue engine
# --------------------------------------------------------------------------- #
def build_engine():
    e = bl.LegoBuild()
    # red lower frame: chassis plus a wide running board
    put(e, bl.plate(8, 6, C.RED), -3, 0, 0, rot=R90)
    put(e, bl.plate(8, 8, C.RED), -4, 0, P)

    # first body course
    put(e, bl.brick(4, 2, 1, C.BLUE), -2, 0, 2 * P)     # smokebox
    put(e, bl.brick(4, 2, 1, C.BLUE), -2, 2, 2 * P)     # boiler
    put(e, bl.brick(4, 1, 1, C.BLUE), -2, 4, 2 * P)
    put(e, bl.brick(6, 2, 1, C.BLUE), -3, 5, 2 * P)     # cab

    # second course, with the cheerful face on the smokebox door
    put(e, bl.brick(1, 1, 1, C.BLUE), -2, 0, 5 * P)
    put(e, bl.Element("3004p0b", C.YELLOW), -1, 0, 5 * P)
    put(e, bl.brick(1, 1, 1, C.BLUE), 1, 0, 5 * P)
    put(e, bl.brick(4, 1, 1, C.BLUE), -2, 1, 5 * P)
    put(e, bl.brick(4, 2, 1, C.BLUE), -2, 2, 5 * P)
    put(e, bl.brick(4, 1, 1, C.BLUE), -2, 4, 5 * P)
    put(e, bl.brick(6, 2, 1, C.BLUE), -3, 5, 5 * P)

    # cab top course and overhanging black roof
    put(e, bl.brick(6, 2, 1, C.BLUE), -3, 5, 8 * P)
    put(e, bl.plate(8, 2, C.BLACK), -4, 5, 11 * P)

    # black chimney and a brass steam dome
    put(e, bl.Element("3941", C.BLACK), -1, 1, 8 * P)
    put(e, bl.Element("98100", C.BLACK), -1, 1, 11 * P)
    put(e, bl.Element("98100", C.PEARL_GOLD), -1, 3, 8 * P)

    bogies(e)
    return e


# --------------------------------------------------------------------------- #
#  minecarts
# --------------------------------------------------------------------------- #
def build_cart(cargo):
    c = bl.LegoBuild()
    put(c, bl.plate(8, 6, C.DARK_BLUISH_GRAY), -3, 0, 0, rot=R90)      # chassis
    put(c, bl.plate(8, 6, C.LIGHT_BLUISH_GRAY), -3, 0, P, rot=R90)     # floor
    # side walls
    put(c, bl.brick(6, 1, 1, C.LIGHT_BLUISH_GRAY), -3, 1, 2 * P, rot=R90)
    put(c, bl.brick(6, 1, 1, C.LIGHT_BLUISH_GRAY), 2, 1, 2 * P, rot=R90)
    # end walls
    put(c, bl.brick(4, 1, 1, C.LIGHT_BLUISH_GRAY), -2, 1, 2 * P)
    put(c, bl.brick(4, 1, 1, C.LIGHT_BLUISH_GRAY), -2, 6, 2 * P)

    bogies(c)
    cargo(c)
    return c


def cargo_creeper(c):
    """Square green creature with four short legs riding in the first cart."""
    # a crate for the creature to ride on
    put(c, bl.brick(2, 2, 1, C.DARK_TAN), -1, 3, 2 * P)
    # four short legs
    for lx in (-1, 0):
        for ly in (3, 4):
            put(c, bl.Element("3062b", C.GREEN), lx, ly, 5 * P)
    # small neck, then the square head with its face
    put(c, bl.plate(1, 1, C.GREEN), 0, 3, 8 * P)
    put(c, bl.Element("19729p03", C.GREEN), 0, 3, 9 * P)


def cargo_blocks(c):
    """Red-and-white cube, colourful toy blocks and a tiny teddy bear."""
    low = [[C.RED, C.WHITE], [C.WHITE, C.RED]]
    high = [[C.WHITE, C.RED], [C.RED, C.WHITE]]
    for i, lx in enumerate((-1, 0)):
        for j, ly in enumerate((2, 3)):
            put(c, bl.brick(1, 1, 1, low[i][j]), lx, ly, 2 * P)
            put(c, bl.brick(1, 1, 1, high[i][j]), lx, ly, 5 * P)
    # colourful toy blocks
    put(c, bl.brick(1, 1, 1, C.RED), -2, 4, 2 * P)
    put(c, bl.brick(1, 1, 1, C.LIME), -1, 4, 2 * P)
    put(c, bl.brick(1, 1, 1, C.ORANGE), 1, 4, 2 * P)
    put(c, bl.brick(1, 1, 1, C.MEDIUM_BLUE), -2, 5, 2 * P)
    put(c, bl.brick(1, 1, 1, C.BRIGHT_PINK), -1, 5, 2 * P)
    # blocks stacked high for the teddy bear to stand on
    put(c, bl.brick(1, 1, 1, C.BLUE), 1, 5, 2 * P)
    put(c, bl.brick(1, 1, 1, C.YELLOW), 1, 5, 5 * P)
    put(c, bl.Element("98382p01", C.TAN), 1, 5, 8 * P)


# --------------------------------------------------------------------------- #
#  assembly
# --------------------------------------------------------------------------- #
def create_build():
    build = bl.LegoBuild()
    build_ground(build)

    engine = build_engine()
    build.add_raw(engine, bl.Pose(translation=bl.Position(TRAIN_X, TRAIN_Y, CAR_Z)),
                  name="engine")

    cart1 = build_cart(cargo_creeper)
    build.add_raw(cart1, bl.Pose(translation=bl.Position(TRAIN_X, TRAIN_Y + 9, CAR_Z)),
                  name="cart1")

    cart2 = build_cart(cargo_blocks)
    build.add_raw(cart2, bl.Pose(translation=bl.Position(TRAIN_X, TRAIN_Y + 18, CAR_Z)),
                  name="cart2")

    # drawbars coupling the vehicles
    put_raw(build, bl.plate(3, 2, C.BLACK), 4, TRAIN_Y + 7, CAR_Z + 2 * P, rot=R90)
    put_raw(build, bl.plate(3, 2, C.BLACK), 4, TRAIN_Y + 16, CAR_Z + 2 * P, rot=R90)

    build_grass_details(build)
    return build


def run_tests():
    build = create_build()
    tests = TestContext(build)
    tests.check_no_floating()
    tests.check_no_collisions()
    # The toy train sits on (and can be lifted off) its separate track base.
    tests.check_connected(expected_components=2)

    leaves = build.flattened_placements
    ids = Counter(p.content.ldraw_id for p in leaves)
    tests.check("under 400 parts", build.brick_count <= 400, f"{build.brick_count} parts")
    tests.check("engine and two minecarts each ride on wheels",
                ids["2878c01"] == 6, f"bogies: {ids['2878c01']}")
    tests.check("cheerful face printed on the engine front",
                ids["3004p0b"] == 1, f"face bricks: {ids['3004p0b']}")
    tests.check("engine is blue with a red lower frame",
                sum(1 for p in leaves if p.content.color == C.BLUE) >= 10
                and sum(1 for p in leaves if p.content.color == C.RED and p.pose.translation.z < CAR_Z + 1) >= 2)
    tests.check("black chimney on the engine",
                ids["3941"] == 1 and ids["98100"] >= 2)
    tests.check("square green creature with four short legs in cart 1",
                ids["19729p03"] == 1 and ids["3062b"] == 4)
    tests.check("red-and-white cube in cart 2",
                sum(1 for p in leaves if p.content.color == C.WHITE and p.content.ldraw_id == "3005") >= 2
                and sum(1 for p in leaves if p.content.color == C.RED and p.content.ldraw_id == "3005") >= 2)
    toy_colours = {C.YELLOW, C.LIME, C.ORANGE, C.MEDIUM_BLUE, C.BRIGHT_PINK, C.BLUE}
    tests.check("colourful toy blocks in cart 2",
                sum(1 for p in leaves if p.content.color in toy_colours and p.content.ldraw_id == "3005") >= 5)
    tests.check("tiny teddy bear in cart 2", ids["98382p01"] == 1)
    tests.check("blocky grass border along the track",
                sum(1 for p in leaves if p.content.color == C.GREEN) >= 30,
                f"{sum(1 for p in leaves if p.content.color == C.GREEN)} green parts")

    comps = build.connected_components
    train = [c for c in comps if any(p.content.ldraw_id == "2878c01" for p in c)]
    tests.check("engine plus both carts are coupled into one train",
                len(train) == 1 and len(train[0]) >= 60,
                f"component sizes: {[len(c) for c in comps]}")
    tests.check("two straight rails run the full length of the base",
                sum(1 for p in leaves if p.content.ldraw_id == "4162") == 8,
                f"rail tiles: {sum(1 for p in leaves if p.content.ldraw_id == '4162')}")
    return tests.report()
