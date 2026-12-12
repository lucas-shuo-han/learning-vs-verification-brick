import bricklayer as bl

from brickwright import TestContext

# ---- palette ---------------------------------------------------------------
RED = bl.Color.RED
BLUE = bl.Color.BLUE
DARK_BLUE = bl.Color.DARK_BLUE
YELLOW = bl.Color.YELLOW
GREEN = bl.Color.GREEN
BLACK = bl.Color.BLACK
PINK = bl.Color.BRIGHT_PINK
PURPLE = bl.Color.DARK_PURPLE
DBG = bl.Color.DARK_BLUISH_GRAY
LBG = bl.Color.LIGHT_BLUISH_GRAY

PLATE = bl.PLATE
DECK = 2 * PLATE  # top of the two-plate base


def add_wheel_mount(build, x, y, side, part_id):
    """Stack two 1x1 plates, a side-stud brick and a vertical wheel plate.

    ``side`` is -1 for a wheel on the front (-y) face, +1 for the back face.
    Returns the wheel placement.
    """
    build.add(bl.plate(1, 1, DBG), (x, y, DECK))
    build.add(bl.plate(1, 1, DBG), (x, y, DECK + PLATE))
    rot = bl.Rotation.DEG_0 if side < 0 else bl.Rotation.DEG_180
    mount = build.add(bl.Element("87087", DBG), (x, y, DECK + 2 * PLATE), rot)
    wheel = bl.Element(part_id, BLACK)
    return build.connect(wheel, wheel.find_connector("tube"), to=mount.find_connector("open_stud"))


def create_build():
    """A tiny red locomotive pulling a small blue caboose on a shared base."""
    build = bl.LegoBuild()

    # ---------------------------------------------------------------- base
    # Plain two-layer display base, no rails.  x: 0..20, y: 0..8
    build.add(bl.plate(16, 8, DBG), (0, 0, 0), name="base_lower_a")
    build.add(bl.Element("3035", DBG), (16, 0, 0), bl.Rotation.DEG_90, name="base_lower_b")
    build.add(bl.Element("3035", LBG), (0, 0, PLATE), bl.Rotation.DEG_90, name="base_top_a")
    build.add(bl.plate(8, 8, LBG), (4, 0, PLATE), name="base_top_b")
    build.add(bl.plate(8, 8, LBG), (12, 0, PLATE), name="base_top_c")

    # ----------------------------------------------------------- locomotive
    # Four big round driving wheels, standing on their rims.
    for x in (3, 9):
        add_wheel_mount(build, x, 2, -1, "4032")
        add_wheel_mount(build, x, 5, +1, "4032")

    # chassis / footplate
    build.add(bl.plate(10, 4, DBG), (2, 2, DECK + 5 * PLATE), name="loco_chassis")

    # boiler: the front plate work carries the green circular smokebox door
    build.add(bl.Element("87087", RED), (2, 3, DECK + 6 * PLATE), bl.Rotation.DEG_270, name="boiler_front")
    build.add(bl.Element("3005", RED), (2, 4, DECK + 6 * PLATE))
    build.add(bl.Element("3005", RED), (2, 3, DECK + 9 * PLATE))
    build.add(bl.Element("3005", RED), (2, 4, DECK + 9 * PLATE))
    build.add(bl.Element("3001", RED), (3, 3, DECK + 6 * PLATE), name="boiler_a")
    build.add(bl.plate(4, 2, YELLOW), (3, 3, DECK + 9 * PLATE), name="boiler_band")
    build.add(bl.Element("3001", RED), (3, 3, DECK + 10 * PLATE), name="boiler_b")

    # blue funnel and yellow boiler fittings
    build.add(bl.Element("3942c", BLUE), (3, 3, DECK + 13 * PLATE), name="funnel")
    for dx in (5, 6):
        for dy in (3, 4):
            build.add(bl.Element("4073", YELLOW), (dx, dy, DECK + 13 * PLATE))

    # green circular front plate on the smokebox
    disc = bl.Element("14769", GREEN)
    disc_mount = next(
        c
        for c in disc.find_connectors("antistud")
        if abs(c.position.x - 0.5) < 1e-6 and abs(c.position.y + 0.5) < 1e-6
    )
    build.connect(
        disc,
        disc_mount,
        to=build.named("boiler_front").find_connector("open_stud"),
        name="front_disc",
    )

    # open cab
    build.add(bl.Element("3004", RED), (7, 2, DECK + 6 * PLATE), name="cab_side_l1")
    build.add(bl.Element("3004", RED), (7, 5, DECK + 6 * PLATE), name="cab_side_r1")
    build.add(bl.Element("3622", RED), (9, 2, DECK + 6 * PLATE), name="cab_side_l2")
    build.add(bl.Element("3622", RED), (9, 5, DECK + 6 * PLATE), name="cab_side_r2")
    build.add(bl.Element("3004", RED), (11, 3, DECK + 6 * PLATE), bl.Rotation.DEG_90, name="cab_back")

    # pink pig in the cab, wearing a purple cap
    build.add(bl.plate(2, 2, PINK), (8, 3, DECK + 6 * PLATE), name="pig_seat_a")
    build.add(bl.plate(2, 2, PINK), (8, 3, DECK + 7 * PLATE), name="pig_seat_b")
    seat = build.add(bl.Element("18674", PINK), (8, 3, DECK + 8 * PLATE), name="pig_seat")
    head = build.connect(
        bl.Element("67887", PINK),
        "antistud",
        to=seat.find_connector("open_stud"),
        target_rotation=bl.Rotation.DEG_270,
        name="pig_head",
    )
    build.connect(
        bl.Element("4485b", PURPLE),
        "tube",
        to=head.find_connector("open_stud"),
        target_rotation=bl.Rotation.DEG_270,
        name="pig_cap",
    )

    # --------------------------------------------------------------- caboose
    # Four large square wheels resting on a flat edge.
    for x in (13, 16):
        add_wheel_mount(build, x, 2, -1, "3022")
        add_wheel_mount(build, x, 5, +1, "3022")

    build.add(bl.plate(6, 4, DBG), (12, 2, DECK + 5 * PLATE), name="caboose_chassis")
    build.add(bl.Element("2456", BLUE), (12, 3, DECK + 6 * PLATE), name="caboose_body_a")
    build.add(bl.plate(6, 2, YELLOW), (12, 3, DECK + 9 * PLATE), name="caboose_band")
    build.add(bl.Element("2456", BLUE), (12, 3, DECK + 10 * PLATE), name="caboose_body_b")
    build.add(bl.plate(6, 4, DARK_BLUE), (12, 2, DECK + 13 * PLATE), name="caboose_roof")
    build.add(bl.Element("3003", BLUE), (14, 3, DECK + 14 * PLATE), name="cupola")
    build.add(bl.plate(2, 2, YELLOW), (14, 3, DECK + 17 * PLATE), name="cupola_window")
    build.add(bl.plate(2, 2, DARK_BLUE), (14, 3, DECK + 18 * PLATE), name="cupola_roof")

    return build


def run_tests():
    """Create the build and return a report of which checks passed."""
    build = create_build()
    tests = TestContext(build)
    tests.check_no_floating()
    tests.check_no_collisions()
    tests.check_connected(expected_components=1)

    elements = [p.content for p in build.flattened_placements]
    tests.check("under 400 parts", build.brick_count <= 400, f"{build.brick_count} parts")
    tests.check(
        "four round locomotive wheels",
        sum(1 for e in elements if e.ldraw_id == "4032" and e.color == BLACK) == 4,
    )
    tests.check(
        "four square caboose wheels",
        sum(1 for e in elements if e.ldraw_id == "3022" and e.color == BLACK) == 4,
    )
    tests.check(
        "blue funnel",
        any(e.ldraw_id == "3942c" and e.color == BLUE for e in elements),
    )
    tests.check(
        "green circular front",
        any(e.ldraw_id == "14769" and e.color == GREEN for e in elements),
    )
    tests.check(
        "yellow boiler details",
        sum(1 for e in elements if e.color == YELLOW and e.ldraw_id in ("4073", "3020")) >= 2,
    )
    tests.check(
        "pink pig with purple cap",
        any(e.ldraw_id == "67887" and e.color == PINK for e in elements)
        and any(e.ldraw_id == "4485b" and e.color == PURPLE for e in elements),
    )
    tests.check(
        "no rails",
        not any("rail" in e.spec.name.lower() for e in elements),
    )
    bbox_min, bbox_max = build.bounding_box
    tests.check(
        "both vehicles sit within the shared base",
        abs(bbox_min.x) < 1e-6
        and abs(bbox_min.y) < 1e-6
        and abs(bbox_max.x - 20) < 1e-6
        and abs(bbox_max.y - 8) < 1e-6,
        f"footprint {bbox_max.x - bbox_min.x} x {bbox_max.y - bbox_min.y}",
    )
    return tests.report()
