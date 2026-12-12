import bricklayer as bl

from brickwright import TestContext

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

C = bl.Color
DECK = 9  # plate-level of the shared base's top surface


def P(plates):
    """Height of ``plates`` plate-layers, in bricks."""
    return bl.to_bricks(plates)


def put(build, element, x, y, zp, name=None, rotation=bl.Rotation.DEG_0):
    """Place ``element`` with its front-right bottom corner at (x, y, zp)."""
    return build.add(element, bl.Position(x, y, P(zp)), rotation, name=name)


def add_brick(build, x, y, zp, w, d, color, h=1, name=None):
    return put(build, bl.brick(w, d, h, color=color), x, y, zp, name=name)


def add_plate(build, x, y, zp, w, d, color, name=None, rotation=bl.Rotation.DEG_0):
    return put(build, bl.plate(w, d, color=color), x, y, zp, rotation=rotation, name=name)


# ---------------------------------------------------------------------------
# Shared base with black wheels
# ---------------------------------------------------------------------------

# (min x of the 2x1 axle brick, wheel centre x)
AXLES = ((2, 3), (6, 7), (10, 11), (14, 15), (18, 19), (22, 23))


def build_base(build):
    """Chunky plinth shared by both vehicles, riding on twelve black wheels."""
    # --- bottom framework: two 1-wide rails carrying the axle bearings ------
    for row in (2, 5):
        occupied = sorted(x for x, _ in AXLES)
        gaps = []
        start = 0
        for x in occupied:
            gaps.append((start, x))
            start = x + 2
        for x0, x1 in gaps:
            add_brick(build, x0, row, 1, x1 - x0, 1, C.BLACK)
        for x, _ in AXLES:
            put(
                build,
                bl.Element("32064", C.BLACK),
                x,
                row,
                1,
                name=f"bearing_{x}_{row}",
            )

    # --- wheels ------------------------------------------------------------
    for x, _ in AXLES:
        for row, offset in ((2, -1.0), (5, 1.0)):
            bearing = build.named(f"bearing_{x}_{row}")
            hole = bearing.find_connector("axle_hole")
            axle = build.connect(bl.Element("4519", C.BLACK), "axle", to=hole)
            build.connect(
                bl.Element("3482", C.BLACK),
                "axle_hole",
                to=axle.find_connector("axle"),
                mounting=bl.Mounting(offset=offset),
            )

    # --- middle beam layer -------------------------------------------------
    for x in (0, 6, 12, 18):
        add_brick(build, x, 2, 4, 6, 2, C.BLACK)
    add_brick(build, 0, 4, 4, 4, 2, C.BLACK)
    for x in (4, 10, 16):
        add_brick(build, x, 4, 4, 6, 2, C.BLACK)
    add_brick(build, 22, 4, 4, 2, 2, C.BLACK)

    # --- deck --------------------------------------------------------------
    add_plate(build, 0, 0, 7, 16, 8, C.RED)
    add_plate(build, 16, 0, 7, 8, 8, C.RED)
    add_plate(build, 0, 0, 8, 8, 8, C.DARK_BLUISH_GRAY)
    add_plate(build, 8, 0, 8, 16, 8, C.DARK_BLUISH_GRAY)


# ---------------------------------------------------------------------------
# Locomotive
# ---------------------------------------------------------------------------


def build_loco(build):
    """A chunky toy tank locomotive in red, blue and yellow."""
    # footplate
    add_plate(build, 0, 1, DECK, 12, 6, C.BLUE)
    # green footplate edges
    add_plate(build, 2, 1, DECK + 1, 6, 1, C.GREEN)
    add_plate(build, 2, 6, DECK + 1, 6, 1, C.GREEN)

    # boiler with a black smokebox at the front
    for y in (2, 4):
        put(
            build,
            bl.Element("3004", C.BLACK),
            2,
            y,
            DECK + 1,
            rotation=bl.Rotation.DEG_90,
        )
    add_brick(build, 3, 2, DECK + 1, 2, 2, C.RED)
    add_brick(build, 5, 2, DECK + 1, 3, 2, C.RED)
    add_brick(build, 3, 4, DECK + 1, 2, 2, C.RED)
    add_brick(build, 5, 4, DECK + 1, 3, 2, C.RED)
    for y in (2, 4):
        put(
            build,
            bl.Element("3004", C.BLACK),
            2,
            y,
            DECK + 4,
            rotation=bl.Rotation.DEG_90,
        )
        add_brick(build, 3, y, DECK + 4, 2, 2, C.RED)
        add_brick(build, 5, y, DECK + 4, 3, 2, C.RED)
    put(build, bl.plate(4, 1, color=C.BLACK), 2, 2, DECK + 7, rotation=bl.Rotation.DEG_90)
    add_plate(build, 3, 2, DECK + 7, 4, 4, C.RED)
    put(build, bl.plate(4, 1, color=C.RED), 7, 2, DECK + 7, rotation=bl.Rotation.DEG_90)

    # chimney
    put(build, bl.Element("3941", C.BLACK), 2, 3, DECK + 8)
    put(build, bl.Element("98100", C.BLACK), 2, 3, DECK + 11)
    # steam dome
    put(build, bl.Element("30367c", C.YELLOW), 6, 3, DECK + 8)
    # little green bell
    put(build, bl.Element("4589", C.GREEN), 4, 3, DECK + 8)
    # headlamp on the front of the boiler top
    put(build, bl.Element("4073", C.YELLOW), 3, 2, DECK + 8)

    # cab
    for y in (1, 3, 5):
        add_brick(build, 8, y, DECK + 1, 4, 2, C.RED)
        add_brick(build, 8, y, DECK + 4, 4, 2, C.YELLOW)
        add_brick(build, 8, y, DECK + 7, 4, 2, C.RED)
    add_plate(build, 8, 1, DECK + 10, 6, 4, C.BLUE, rotation=bl.Rotation.DEG_90)
    add_plate(build, 8, 1, DECK + 11, 6, 4, C.BLUE, rotation=bl.Rotation.DEG_90)

    # cowcatcher
    for y in (1, 3, 5):
        put(build, bl.slope(2, 2, 1, color=C.BLACK), 0, y, DECK + 1, rotation=bl.Rotation.LEFT)


# ---------------------------------------------------------------------------
# Wagon
# ---------------------------------------------------------------------------


def build_wagon(build):
    """Low flat wagon carrying the money tree and a shovel."""
    add_plate(build, 14, 1, DECK, 10, 6, C.YELLOW)
    # low side and end boards
    add_plate(build, 14, 1, DECK + 1, 10, 1, C.GREEN)
    add_plate(build, 14, 6, DECK + 1, 10, 1, C.GREEN)
    add_plate(build, 14, 2, DECK + 1, 4, 1, C.GREEN, rotation=bl.Rotation.DEG_90)
    add_plate(build, 23, 2, DECK + 1, 4, 1, C.GREEN, rotation=bl.Rotation.DEG_90)


# ---------------------------------------------------------------------------
# Money tree and shovel
# ---------------------------------------------------------------------------


def build_tree(build):
    # trunk
    put(build, bl.Element("3941", C.REDDISH_BROWN), 18, 3, DECK + 1)
    put(build, bl.Element("3941", C.REDDISH_BROWN), 18, 3, DECK + 4)
    # rounded canopy
    put(build, bl.Element("60474", C.GREEN), 17, 2, DECK + 7)
    put(build, bl.Element("87081", C.GREEN), 17, 2, DECK + 8)
    put(build, bl.Element("87081", C.GREEN), 17, 2, DECK + 11)
    # branches (each one on a different top stud of the canopy)
    put(build, bl.plate(2, 1, color=C.GREEN), 16, 3, DECK + 14)
    put(build, bl.plate(2, 1, color=C.GREEN), 20, 3, DECK + 14)
    put(build, bl.plate(2, 1, color=C.GREEN), 18, 5, DECK + 14, rotation=bl.Rotation.DEG_90)
    # crown
    put(build, bl.Element("30367c", C.GREEN), 18, 3, DECK + 14)
    # money bags hanging from the three branches
    for x, y, angle in ((16.5, 3.5, 90), (21.5, 3.5, -90), (18.5, 6.5, 0)):
        target = None
        for cand in build.connectors:
            if cand.type.name in ("stud", "open_stud"):
                if (
                    abs(cand.position.x - x) < 1e-6
                    and abs(cand.position.y - y) < 1e-6
                    and abs(cand.position.z - P(DECK + 15)) < 1e-6
                ):
                    target = cand
                    break
        if target is None:
            raise AssertionError(f"no branch tip stud at {x},{y}")
        build.connect(
            bl.Element("92590", C.YELLOW),
            "antistud",
            to=target,
            mounting=bl.Mounting(angle=angle),
        )


def build_shovel(build):
    add_brick(build, 21, 3, DECK + 1, 1, 1, C.BLUE)
    clip = put(build, bl.Element("60475a", C.BLUE), 21, 3, DECK + 4, name="clip")
    build.connect(
        bl.Element("3837", C.LIGHT_BLUISH_GRAY),
        "bar",
        to=clip.find_connector("clip"),
        mounting=bl.Mounting(angle=180),
    )


# ---------------------------------------------------------------------------
# Assembly
# ---------------------------------------------------------------------------


def create_build():
    """Return the finished :class:`bricklayer.LegoBuild`."""
    build = bl.LegoBuild()
    build_base(build)
    build_loco(build)
    build_wagon(build)
    build_tree(build)
    build_shovel(build)
    # coupling between locomotive and wagon
    add_plate(build, 12, 3, DECK, 2, 2, C.BLACK)
    return build


def run_tests():
    """Create the build and return a report of which checks passed."""
    build = create_build()
    tests = TestContext(build)
    tests.check_no_floating()
    tests.check_no_collisions()
    tests.check_connected(expected_components=1)

    leaves = build.flattened_placements
    bags = [p for p in leaves if p.content.ldraw_id == "92590"]
    tests.check(
        "three tied-neck money bags",
        len(bags) == 3,
        f"{len(bags)} sacks",
    )
    tests.check(
        "money bags are yellow",
        all(p.content.color == C.YELLOW for p in bags),
    )
    spots = {(round(p.pose.translation.x, 1), round(p.pose.translation.y, 1)) for p in bags}
    tests.check(
        "each bag hangs from a different branch",
        len(spots) == 3,
        f"branch tips: {sorted(spots)}",
    )

    canopy = [
        p
        for p in leaves
        if p.content.ldraw_id in ("60474", "87081", "30367c")
        and p.content.color == C.GREEN
    ]
    tests.check(
        "small tree with a rounded green canopy",
        len(canopy) >= 3,
        f"{len(canopy)} rounded canopy parts",
    )

    wheels = [p for p in leaves if p.content.ldraw_id == "3482"]
    tests.check(
        "wheels are black and ride under the shared base",
        len(wheels) == 12 and all(p.content.color == C.BLACK for p in wheels),
        f"{len(wheels)} wheels",
    )

    trunk = [
        p
        for p in leaves
        if p.content.ldraw_id == "3941" and p.content.color == C.REDDISH_BROWN
    ]
    shovel = [p for p in leaves if p.content.ldraw_id == "3837"]
    tests.check(
        "a little shovel rests beside the tree trunk",
        len(trunk) >= 1
        and len(shovel) == 1
        and abs(shovel[0].pose.translation.x - trunk[0].pose.translation.x) < 4,
    )

    colours = {p.content.color for p in leaves}
    tests.check(
        "bold red, yellow, blue and green blocks",
        all(c in colours for c in (C.RED, C.YELLOW, C.BLUE, C.GREEN)),
        f"colours used: {len(colours)}",
    )

    tests.check("at most 400 parts", build.brick_count <= 400, f"{build.brick_count} parts")
    return tests.report()
