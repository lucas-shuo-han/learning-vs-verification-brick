import bricklayer as bl

from brickwright import TestContext

YEL = bl.Color.YELLOW
RED = bl.Color.RED
DKG = bl.Color.DARK_BLUISH_GRAY
LBG = bl.Color.LIGHT_BLUISH_GRAY
GLASS = bl.Color.TRANS_LIGHT_BLUE
BLUE = bl.Color.BLUE

P = bl.PLATE          # one plate height, in bricks
Z0 = 2.0              # underside of the hull


# --------------------------------------------------------------------------
# small helpers
# --------------------------------------------------------------------------
def add_brick(b, w, d, x, y, z, color=YEL, name=None, rot=bl.Rotation.DEG_0):
    return b.add(bl.brick(w, d, 1, color=color), (x, y, z), rotation=rot, name=name)


def add_plate(b, w, d, x, y, z, color=YEL, name=None, rot=bl.Rotation.DEG_0):
    return b.add(bl.plate(w, d, color=color), (x, y, z), rotation=rot, name=name)


def porthole(b, snot_x, row_y, rot, z):
    """Red-rimmed porthole with a glass centre, on a side stud."""
    snot = b.add(bl.Element("87087", YEL), (snot_x, row_y, z), rotation=rot)
    dish = b.connect(bl.Element("4740", RED), "tube", to=snot.find_connector("open_stud"))
    b.connect(
        bl.Element("4073", GLASS), "antistud", to=dish.find_connector("open_stud")
    )
    return dish


def porthole_row(b, y0, z):
    """One 8-wide strake row carrying a porthole at each side."""
    porthole(b, -4, y0, bl.Rotation.DEG_270, z)
    add_brick(b, 1, 1, -4, y0 + 1, z)
    add_brick(b, 6, 2, -3, y0, z)
    add_brick(b, 1, 1, 3, y0 + 1, z)
    porthole(b, 3, y0, bl.Rotation.DEG_90, z)


# --------------------------------------------------------------------------
# build
# --------------------------------------------------------------------------
def create_build():
    b = bl.LegoBuild()

    # ---------------- short solid grey cradle ----------------
    add_plate(b, 8, 8, -4, 5, 0, DKG)
    for y0 in (6, 8, 10):
        add_brick(b, 6, 2, -3, y0, P, DKG)
    for y0 in (6, 8):
        add_plate(b, 4, 2, -2, y0, P * 4, DKG)
        add_plate(b, 4, 2, -2, y0, P * 5, DKG)

    # ---------------- keel, z 2..3, tapering to the ends ----------------
    add_brick(b, 2, 2, -1, 0, Z0)
    for y0 in range(2, 16, 2):
        add_brick(b, 4, 2, -2, y0, Z0)
    add_brick(b, 2, 2, -1, 16, Z0)

    # ---------------- z 3..4, staggered, tapering ends ----------------
    add_brick(b, 4, 1, -2, 0, Z0 + 1)
    for y0 in range(1, 17, 2):
        add_brick(b, 6, 2, -3, y0, Z0 + 1)
    add_brick(b, 4, 1, -2, 17, Z0 + 1)

    # ---------------- z 4..5, 8 wide amidships ----------------
    b.add(bl.slope(6, 2, 1, color=YEL), (-3, 0, Z0 + 2))     # chamfered bow
    for y0 in range(2, 16, 2):
        add_brick(b, 8, 2, -4, y0, Z0 + 2)
    add_brick(b, 2, 1, -3, 16, Z0 + 2, color=RED, rot=bl.Rotation.DEG_90)   # stern sides
    add_brick(b, 2, 1, 2, 16, Z0 + 2, color=RED, rot=bl.Rotation.DEG_90)
    add_brick(b, 4, 1, -2, 16, Z0 + 2)
    b.add(bl.Element("3701", DKG), (-2, 17, Z0 + 2), name="tail_hole")

    # ---------------- z 5..6, 8 wide, staggered, portholes ----------------
    b.add(bl.slope(6, 2, 1, color=YEL), (-3, 0, Z0 + 3))    # sloped brow
    add_brick(b, 6, 1, -3, 2, Z0 + 3)
    for y0 in (3, 7, 11):
        porthole_row(b, y0, Z0 + 3)
    for y0 in (5, 9, 13, 15):
        add_brick(b, 8, 2, -4, y0, Z0 + 3)
    # stern top strake, carrying the tail fins
    snot_l = b.add(bl.Element("87087", YEL), (-2, 17, Z0 + 3), rotation=bl.Rotation.DEG_270)
    add_brick(b, 1, 1, -1, 17, Z0 + 3)
    add_brick(b, 1, 1, 0, 17, Z0 + 3)
    snot_r = b.add(bl.Element("87087", YEL), (1, 17, Z0 + 3), rotation=bl.Rotation.DEG_90)

    # ---------------- z 6..7, rounded shoulder ----------------
    for y0 in range(2, 16, 2):
        add_brick(b, 4, 2, -2, y0, Z0 + 4)
    for y0 in (2, 6, 10):
        b.add(bl.Element("3037", YEL), (-4, y0, Z0 + 4), rotation=bl.Rotation.DEG_90)
        b.add(bl.Element("3037", YEL), (2, y0, Z0 + 4), rotation=bl.Rotation.DEG_270)
    b.add(bl.Element("3039", YEL), (-4, 14, Z0 + 4), rotation=bl.Rotation.DEG_90)
    b.add(bl.Element("3039", YEL), (2, 14, Z0 + 4), rotation=bl.Rotation.DEG_270)

    # ---------------- z 7..8, deck with hatch opening ----------------
    b.add(bl.slope(4, 2, 1, color=YEL), (-2, 2, Z0 + 5))       # rounded foredeck
    add_brick(b, 4, 2, -2, 4, Z0 + 5)
    add_brick(b, 4, 2, -2, 6, Z0 + 5)
    add_brick(b, 2, 1, -2, 8, Z0 + 5, rot=bl.Rotation.DEG_90)   # hatch rim
    add_brick(b, 2, 1, 1, 8, Z0 + 5, rot=bl.Rotation.DEG_90)
    for y0 in (10, 12):
        add_brick(b, 4, 2, -2, y0, Z0 + 5)
    b.add(
        bl.slope(4, 2, 1, color=YEL), (-2, 14, Z0 + 5), rotation=bl.Rotation.BACK
    )                                                          # rounded afterdeck
    # hatch coaming around the opening
    add_plate(b, 2, 1, -1, 7, Z0 + 6, DKG)
    add_plate(b, 2, 1, -2, 8, Z0 + 6, DKG, rot=bl.Rotation.DEG_90)
    add_plate(b, 2, 1, 1, 8, Z0 + 6, DKG, rot=bl.Rotation.DEG_90)
    add_plate(b, 2, 2, -1, 8, Z0 + 5, DKG)          # well floor

    # ---------------- pilot ----------------
    pilot = bl.minifig(
        torso_color=BLUE,
        arm_color=BLUE,
        hand_color=YEL,
        leg_color=bl.Color.DARK_BLUE,
        hips_color=bl.Color.DARK_BLUE,
        skin_color=YEL,
        headwear_id="87990",
        headwear_color=bl.Color.REDDISH_BROWN,
    )
    b.add(pilot, (-1, 9, Z0 + 5 + P), name="pilot")

    # open hatch cover, set back on the deck
    b.add(bl.Element("4032", RED), (-1, 10, Z0 + 6))

    # ---------------- cluster of bent periscopes ----------------
    for x0, y0, height in ((-2, 12, 2), (-1, 13, 3), (0, 12, 2)):
        for k in range(height):
            b.add(bl.Element("3062b", LBG), (x0, y0, Z0 + 6 + k))
        cap = b.add(bl.Element("15712", LBG), (x0, y0, Z0 + 6 + height))
        b.connect(bl.Element("87994", DKG), "bar", to=cap.find_connector("clip"))

    # ---------------- three red tail fins ----------------
    b.add(bl.Element("44661", RED), (-1, 17, Z0 + 4))
    fin_l = bl.Element("44661", RED)
    b.connect(
        fin_l,
        fin_l.find_connector("antistud", toward=(-0.5, 0, 0)),
        to=snot_l.find_connector("open_stud"),
        mounting=bl.Mounting(angle=90),
    )
    fin_r = bl.Element("44661", RED)
    b.connect(
        fin_r,
        fin_r.find_connector("antistud", toward=(0.5, 0, 0)),
        to=snot_r.find_connector("open_stud"),
        mounting=bl.Mounting(angle=270),
    )

    # ---------------- rear engine and big propeller ----------------
    axle = b.connect(
        bl.Element("43093", DKG),
        "pin",
        to=b.named("tail_hole").find_connector("pin_hole", toward=(0, 17.5, 4.6)),
    )
    b.connect(
        bl.Element("6041", LBG),
        "axle_hole",
        to=axle.find_connector("axle"),
        mounting=bl.Mounting(offset=0.1),
    )

    return b


def run_tests():
    build = create_build()
    tests = TestContext(build)
    tests.check_no_floating()
    tests.check_no_collisions()
    tests.check_connected(expected_components=1)

    counts = build.list_elements()

    def count_of(part_id):
        return sum(n for e, n in counts.items() if e.ldraw_id == part_id)

    tests.check(
        "at most 400 parts", build.brick_count <= 400, f"{build.brick_count} parts"
    )

    rims = [e for e in counts if e.ldraw_id == "4740"]
    tests.check(
        "six red-rimmed portholes",
        count_of("4740") == 6 and all(e.color == RED for e in rims),
        f"{count_of('4740')} red dishes",
    )
    tests.check(
        "portholes glazed", count_of("4073") == count_of("4740") == 6
    )

    fins = [e for e in counts if e.ldraw_id == "44661"]
    tests.check(
        "three red tail fins",
        count_of("44661") == 3 and all(e.color == RED for e in fins),
        f"{count_of('44661')} fins",
    )

    props = [p for p in build.flattened_placements if p.content.ldraw_id == "6041"]
    tests.check(
        "propeller projects behind the hull",
        len(props) == 1 and props[0].bounding_box[0].y > 17.5,
        None if not props else f"propeller front at y={props[0].bounding_box[0].y:.2f}",
    )

    hair = [p for p in build.flattened_placements if p.content.ldraw_id == "87990"]
    tests.check(
        "long-haired pilot stands in the deck hatch",
        len(hair) == 1 and hair[0].bounding_box[1].z > 10.5,
        None if not hair else f"hair top at z={hair[0].bounding_box[1].z:.2f}",
    )

    periscope_bars = count_of("87994")
    tests.check(
        "cluster of bent periscopes",
        count_of("3062b") >= 6 and periscope_bars == 3,
        f"{count_of('3062b')} shafts, {periscope_bars} bent heads",
    )

    cradle = [
        p
        for p in build.flattened_placements
        if p.content.color == DKG and p.bounding_box[1].z <= 2.05
    ]
    tests.check(
        "solid grey cradle under the belly",
        len(cradle) >= 6 and abs(build.bounding_box[0].z) < 1e-6,
        f"{len(cradle)} grey cradle parts, model bottom z={build.bounding_box[0].z:.2f}",
    )

    yellow = sum(n for e, n in counts.items() if e.color == YEL)
    tests.check(
        "bright yellow dominates the livery",
        yellow * 2 > build.brick_count,
        f"{yellow} of {build.brick_count} parts are bright yellow",
    )

    return tests.report()
