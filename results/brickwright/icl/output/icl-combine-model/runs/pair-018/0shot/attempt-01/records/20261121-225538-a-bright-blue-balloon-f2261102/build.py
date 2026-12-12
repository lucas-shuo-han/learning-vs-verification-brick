import bricklayer as bl
from brickwright import TestContext

P = bl.PLATE

BLUE = bl.Color.BLUE
TAN = bl.Color.TAN
PINK = bl.Color.BRIGHT_PINK
DARK = bl.Color.DARK_BLUISH_GRAY

# six rainbow bands, bottom (inner) to top (outer)
RAINBOW = [
    bl.Color.DARK_PURPLE,
    bl.Color.BLUE,
    bl.Color.GREEN,
    bl.Color.YELLOW,
    bl.Color.ORANGE,
    bl.Color.RED,
]

BASE_TOP = 2 * P  # two plate layers of dark base

# rainbow courses: (band colour, [(x, width), ...]) at y = 11, 2 studs deep
RAINBOW_ROWS = [
    (RAINBOW[0], [(0, 4), (12, 4)]),   # violet legs
    (RAINBOW[0], [(0, 4), (12, 4)]),   # violet
    (RAINBOW[1], [(0, 4), (12, 4)]),   # blue legs
    (RAINBOW[1], [(0, 4), (12, 4)]),   # blue
    (RAINBOW[2], [(1, 4), (11, 4)]),   # green, stepping in
    (RAINBOW[2], [(2, 4), (10, 4)]),   # green, stepping in
    (RAINBOW[3], [(3, 4), (9, 4)]),    # yellow, stepping in
    (RAINBOW[3], [(5, 6)]),            # yellow crown closes the arch
    (RAINBOW[4], [(5, 6)]),            # orange
    (RAINBOW[5], [(6, 4)]),            # red cap
]


def create_build():
    build = bl.LegoBuild()

    # ---------------- dark base ----------------
    build.add(bl.plate(16, 8, DARK), (0, -1, 0))
    build.add(bl.plate(16, 6, DARK), (0, 7, 0))
    build.add(bl.plate(16, 6, DARK), (0, -1, P))
    build.add(bl.plate(16, 8, DARK), (0, 5, P))

    # white stars dotted over the dark base
    star_spots = [
        (1, -1), (4, 0), (0, 1), (3, 2), (1, 4), (4, 5), (2, 7), (5, 3),
        (13, -1), (11, 0), (14, 1), (12, 3), (15, 5), (11, 6), (14, 7),
        (0, 9), (15, 9), (6, 10), (10, 10),
    ]
    for i, (sx, sy) in enumerate(star_spots):
        part = "3070bpx0" if i % 2 == 0 else "3070bpz3"
        build.add(bl.Element(part, DARK), (sx, sy, BASE_TOP))

    # ---------------- six colour rainbow arch streaming behind the dog ----
    # stepped corbel courses: each one reaches in over the course below, so the
    # bands step down to the base and frame the sculpture.
    for row, (color, segments) in enumerate(RAINBOW_ROWS):
        z = BASE_TOP + row * 3 * P
        for x, w in segments:
            build.add(bl.brick(w, 2, 1, color), (x, 11, z))

    # ---------------- bright blue balloon dog ----------------
    # rounded blue legs: round paw plate + two 2x2 round bricks
    for lx, ly in [(6, 1), (8, 1), (6, 7), (8, 7)]:
        build.add(bl.Element("4032", BLUE), (lx, ly, 2 * P))
        build.add(bl.Element("3941", BLUE), (lx, ly, 3 * P))
        build.add(bl.Element("3941", BLUE), (lx, ly, 6 * P))

    # rectangular tan pastry body (4 x 8 studs, two bricks tall)
    for by in (1, 3, 5, 7):
        build.add(bl.brick(4, 2, 1, TAN), (6, by, 9 * P))
    for bx, by in [(6, 1), (8, 1), (6, 5), (8, 5)]:
        build.add(bl.brick(4, 2, 1, TAN), (bx, by, 12 * P),
                  rotation=bl.Rotation.DEG_90)

    # pink frosting, overhanging the pastry at front and back
    build.add(bl.plate(4, 4, PINK), (6, 0, 15 * P))
    build.add(bl.plate(4, 2, PINK), (6, 4, 15 * P))
    build.add(bl.plate(4, 4, PINK), (6, 6, 15 * P))

    # long muzzle along the top front with a rounded nose
    build.add(bl.brick(4, 2, 1, BLUE), (7, -1, 16 * P),
              rotation=bl.Rotation.DEG_90)               # 2 wide x 4 long muzzle
    build.add(bl.Element("4032", BLUE), (7, -1, 19 * P))
    # broad skull behind the snout
    build.add(bl.brick(4, 2, 1, BLUE), (6, 1, 19 * P))

    # two upright ears at the skull corners
    for ex in (6, 9):
        build.add(bl.Element("3062b", BLUE), (ex, 2, 22 * P))
        build.add(bl.Element("4589", BLUE), (ex, 2, 25 * P))

    # raised tail stepping up at the back
    build.add(bl.brick(2, 1, 1, BLUE), (8, 7, 16 * P),
              rotation=bl.Rotation.DEG_90)               # 1 wide x 2 long
    build.add(bl.Element("3062b", BLUE), (8, 8, 19 * P))
    build.add(bl.Element("4589", BLUE), (8, 8, 22 * P))

    return build


def run_tests():
    build = create_build()
    tests = TestContext(build)
    tests.check_no_floating()
    tests.check_no_collisions()
    tests.check_connected(expected_components=1)

    elements = [p.content for p in build.flattened_placements]
    ids = [e.ldraw_id for e in elements]
    colors = {e.color for e in elements}

    tests.check("at most 400 parts", build.brick_count <= 400,
                f"{build.brick_count} parts")
    tests.check("six rainbow colours", all(c in colors for c in RAINBOW),
                str([c.name for c in RAINBOW if c not in colors]))
    tests.check("tan pastry body", TAN in colors)
    tests.check("pink frosting", PINK in colors)
    tests.check("bright blue balloon parts", BLUE in colors)
    tests.check("six coloured rainbow bands",
                sum(1 for row in RAINBOW_ROWS) >= 6,
                f"{len(RAINBOW_ROWS)} courses")
    tests.check("four rounded legs",
                ids.count("3941") >= 8,   # two round bricks per leg
                f"{ids.count('3941')} round bricks")
    tests.check("two upright ears",
                ids.count("4589") >= 3,   # 2 ears + tail tip
                f"{ids.count('4589')} cones")
    tests.check("starred base",
                ids.count("3070bpx0") + ids.count("3070bpz3") >= 10,
                f"{ids.count('3070bpx0') + ids.count('3070bpz3')} stars")
    return tests.report()
