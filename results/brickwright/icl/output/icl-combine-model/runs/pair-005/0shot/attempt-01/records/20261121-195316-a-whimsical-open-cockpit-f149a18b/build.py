import bricklayer as bl

from brickwright import TestContext

P = 1.0 / 3.0  # one plate height, in bricks

TAN = bl.Color.TAN
BROWN = bl.Color.DARK_BROWN
CHEESE = bl.Color.BRIGHT_LIGHT_YELLOW
LETTUCE = bl.Color.BRIGHT_GREEN
PICKLE = bl.Color.GREEN
YELLOW = bl.Color.YELLOW
ORANGE = bl.Color.ORANGE
PINK = bl.Color.BRIGHT_PINK
BLACK = bl.Color.BLACK
WHITE = bl.Color.WHITE
SEAT = bl.Color.DARK_RED
GREY = bl.Color.DARK_BLUISH_GRAY


def z(plates):
    """Height in bricks from a plate count."""
    return plates * P


def oval_plate(b, plates, color):
    """One plate-thick 8x14 oval layer: rounded front, rectangular middle, rounded back."""
    b.add(bl.Element("22888", color), (0, 0, z(plates)))
    b.add(bl.plate(8, 6, color), (0, 4, z(plates)))
    b.add(bl.Element("22888", color), (0, 10, z(plates)), bl.Rotation.DEG_180)


def top_bun_layer(b, plates, color):
    """One plate-thick top-bun ring with an open cockpit in the middle/back."""
    zz = z(plates)
    # front block (y 0..5)
    b.add(bl.Element("22888", color), (0, 0, zz))
    b.add(bl.plate(8, 1, color), (0, 4, zz))
    # side walls: right x 0..2, left x 7..8 (y 5..11)
    b.add(bl.plate(6, 2, color), (0, 5, zz), bl.Rotation.DEG_90)
    b.add(bl.plate(6, 1, color), (7, 5, zz), bl.Rotation.DEG_90)
    # back block (y 11..14)
    b.add(bl.plate(8, 1, color), (0, 11, zz))
    b.add(bl.plate(8, 2, color), (0, 12, zz))


def create_build():
    build = bl.LegoBuild()

    # ------------------------------------------------------------------ burger body
    for p in range(3):
        oval_plate(build, 5 + p, TAN)  # bottom bun
    for p in range(3):
        oval_plate(build, 8 + p, BROWN)  # patty
    oval_plate(build, 11, CHEESE)  # cheese
    oval_plate(build, 12, LETTUCE)  # lettuce
    for p in range(2):
        top_bun_layer(build, 13 + p, TAN)  # top bun walls
    top_bun_layer(build, 15, TAN)  # top bun rim

    # sesame seeds on the exposed top-bun rim
    for (x, y) in [(0, 5), (1, 8), (0, 10), (7, 6), (7, 9), (7, 11),
                   (2, 4), (5, 4), (1, 12), (4, 12), (6, 13)]:
        build.add(bl.Element("98138", WHITE), (x, y, z(16)))

    # --------------------------------------------------------------------- wheels
    wheel_mounts = []
    for side in ("right", "left"):
        mx = 0 if side == "right" else 7
        rot = bl.Rotation.RIGHT if side == "right" else bl.Rotation.LEFT
        for yc in (4, 10):
            m1 = build.add(bl.Element("87087", GREY), (mx, yc - 2, z(2)), rot)
            build.add(bl.Element("87087", GREY), (mx, yc + 1, z(2)), rot)
            wheel_mounts.append((m1, side))
    for m1, side in wheel_mounts:
        wheel = bl.Element("87081", PICKLE)
        rot = (bl.rotation_about(bl.Vec3(0, 1, 0), -90) if side == "right"
               else bl.rotation_about(bl.Vec3(0, 1, 0), 90))
        build.connect(
            wheel,
            wheel.find_connector("antistud", toward=bl.Position(-0.5, -1.5, 0)),
            to=m1.find_connector("open_stud"),
            target_rotation=rot,
        )

    # -------------------------------------------------------------- seats / cockpit
    for sx in (2, 5):
        build.add(bl.plate(2, 2, SEAT), (sx, 7, z(13)))
        build.add(bl.plate(2, 2, SEAT), (sx, 7, z(14)))
    build.add(bl.brick(2, 1, 1, SEAT), (2, 9, z(13)))

    # SpongeBob: a yellow sponge with big eyes
    build.add(bl.brick(1, 1, 1, YELLOW), (2, 7, z(15)))
    s_mouth = build.add(bl.Element("87087", YELLOW), (3, 7, z(15)))
    build.add(bl.brick(2, 1, 1, YELLOW), (2, 8, z(15)))
    e1 = build.add(bl.Element("87087", YELLOW), (2, 7, z(18)))
    build.add(bl.Element("87087", YELLOW), (3, 7, z(18)))
    build.add(bl.brick(2, 1, 1, YELLOW), (2, 8, z(18)))
    build.add(bl.brick(2, 2, 1, YELLOW), (2, 7, z(21)))
    # sponge pores on top
    for (px, py) in [(2, 7), (3, 8)]:
        build.add(bl.Element("4073", bl.Color.DARK_TAN), (px, py, z(24)))

    eyes = bl.Element("3069bpx8", WHITE)
    build.connect(
        eyes,
        eyes.find_connector("antistud", toward=bl.Position(-0.5, 0, 0)),
        to=e1.find_connector("open_stud"),
        target_rotation=bl.rotation_about(bl.Vec3(1, 0, 0), 90),
    )
    mouth = bl.Element("3070b", SEAT)
    build.connect(
        mouth,
        mouth.find_connector("antistud"),
        to=s_mouth.find_connector("open_stud"),
        target_rotation=bl.rotation_about(bl.Vec3(1, 0, 0), 90),
    )

    # Patrick: pink starfish standing on the seat
    build.add(bl.Element("3062b", PINK), (5, 9, z(13)))
    build.add(bl.plate(1, 1, PINK), (5, 9, z(16)))
    pat_post = build.add(bl.Element("36840", PINK), (5, 9, z(17)))
    starfish = bl.Element("33122", PINK)
    build.connect(
        starfish,
        starfish.find_connector("tube"),
        to=pat_post.find_connector("open_stud"),
        target_rotation=bl.rotation_about(bl.Vec3(1, 0, 0), 90),
    )

    # -------------------------------------------------------------------- umbrella
    pole = None
    for i in range(5):
        pole = build.add(bl.Element("3062b", BLACK), (4, 10, z(13 + 3 * i)))
    build.stack(bl.Element("4094b", BLACK), on=pole)

    # ------------------------------------------------------------------ duck head
    # lower head block (6 wide x 6 deep), overhanging the nose by two studs
    for zp in (16, 17, 18):
        build.add(bl.plate(6, 4, YELLOW), (1, -2, z(zp)))
        build.add(bl.plate(6, 2, YELLOW), (1, 2, z(zp)))
    # upper head block (4 wide x 4 deep, two bricks tall)
    build.add(bl.brick(4, 1, 1, YELLOW), (2, 0, z(19)))
    build.add(bl.brick(4, 2, 1, YELLOW), (2, 1, z(19)))
    build.add(bl.brick(4, 1, 1, YELLOW), (2, 3, z(19)))
    build.add(bl.brick(1, 1, 1, YELLOW), (2, 0, z(22)))
    eb1 = build.add(bl.Element("87087", YELLOW), (3, 0, z(22)))
    build.add(bl.Element("87087", YELLOW), (4, 0, z(22)))
    build.add(bl.brick(1, 1, 1, YELLOW), (5, 0, z(22)))
    build.add(bl.brick(4, 2, 1, YELLOW), (2, 1, z(22)))
    build.add(bl.brick(4, 1, 1, YELLOW), (2, 3, z(22)))
    # orange beak, resting on the lower head block and jutting forward
    for zp in (19, 20, 21):
        build.add(bl.Element("60474", ORANGE), (2, -4, z(zp)))
    # eyes on the front of the head
    deyes = bl.Element("3069bpx8", WHITE)
    build.connect(
        deyes,
        deyes.find_connector("antistud", toward=bl.Position(-0.5, 0, 0)),
        to=eb1.find_connector("open_stud"),
        target_rotation=bl.rotation_about(bl.Vec3(1, 0, 0), 90),
    )
    # rounded crown
    build.add(bl.Element("30367c", YELLOW), (3, 1, z(25)))

    return build


def run_tests():
    build = create_build()
    tests = TestContext(build)
    tests.check_no_floating()
    tests.check_no_collisions()
    tests.check_connected(expected_components=1)
    parts = build.brick_count
    tests.check("under 400 parts", parts < 400, f"{parts} parts")
    elements = build.list_elements()
    counts = {}
    for element, n in elements.items():
        counts[element.ldraw_id] = counts.get(element.ldraw_id, 0) + n
    tests.check("four pickle wheels", counts.get("87081", 0) == 4, str(counts.get("87081", 0)))
    tests.check("has sesame seeds", counts.get("98138", 0) >= 8, str(counts.get("98138", 0)))
    return tests.report()
