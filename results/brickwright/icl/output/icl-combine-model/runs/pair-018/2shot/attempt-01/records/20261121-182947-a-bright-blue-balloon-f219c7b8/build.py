import bricklayer as bl
from brickwright import TestContext

BLUE = bl.Color.BLUE
TAN = bl.Color.TAN
PINK = bl.Color.BRIGHT_PINK
DARK = bl.Color.DARK_BLUE
WHITE = bl.Color.WHITE

RAINBOW = [
    bl.Color.DARK_PURPLE,
    bl.Color.BLUE,
    bl.Color.GREEN,
    bl.Color.YELLOW,
    bl.Color.ORANGE,
    bl.Color.RED,
]


def Z(plates):
    """Plate count -> height in bricks."""
    return bl.to_bricks(plates)


def capsule(bricks=1, color=BLUE):
    """One balloon bubble: round foot, cylindrical belly, domed crown."""
    c = bl.LegoBuild()
    c.add(bl.Element('4032', color), (0, 0, 0), name='foot')
    z = 1
    for _ in range(bricks):
        c.add(bl.Element('3941', color), (0, 0, Z(z)))
        z += 3
    c.add(bl.Element('30367c', color), (0, 0, Z(z)))
    return c


def create_build():
    b = bl.LegoBuild()

    # ---------------------------------------------------------------- base
    # Small midnight-navy plinth, two staggered courses, x 1..15, y 0..20.
    for y0 in (0, 6, 12):
        b.add(bl.plate(14, 6, DARK), (1, y0, Z(0)))
    b.add(bl.plate(14, 2, DARK), (1, 18, Z(0)))
    b.add(bl.plate(14, 2, DARK), (1, 0, Z(1)))
    for y0 in (2, 8, 14):
        b.add(bl.plate(14, 6, DARK), (1, y0, Z(1)))

    # ------------------------------------------------------------- rainbow
    # Six coloured courses, each stepping down and back, capped by a slope
    # brick so the ribbon reads as one continuous stream.  Course c covers
    # y in [2, 18-2c) and z in [2+3c, 5+3c) plates.
    for c in range(6):
        col = RAINBOW[c]
        z0 = 2 + 3 * c
        rows = 8 - c
        for r in range(rows):
            y = 2 + 2 * r
            if r == rows - 1:
                b.add(bl.slope(8, 2, 1, col), (4, y, Z(z0)),
                      rotation=bl.Rotation.DEG_180)
            else:
                b.add(bl.brick(4, 2, 1, col), (4, y, Z(z0)))
                b.add(bl.brick(4, 2, 1, col), (8, y, Z(z0)))

    # ---------------------------------------------------------------- dog
    # Four rounded balloon legs, each pinched at the hip, standing on the
    # red top step (top surface z = 20 plates).
    for lx, ly in ((4, 2), (10, 2), (4, 4), (10, 4)):
        b.add(bl.Element('4032', BLUE), (lx, ly, Z(20)))   # paw
        b.add(bl.Element('3941', BLUE), (lx, ly, Z(21)))   # leg
        b.add(bl.Element('4073', BLUE), (lx, ly, Z(24)))   # pinched hip

    # Rectangular pastry torso with a pink frosting cap.
    for z in (25, 26, 27):
        b.add(bl.plate(8, 4, TAN), (4, 2, Z(z)))
    for z in (28, 29):
        b.add(bl.plate(8, 4, PINK), (4, 2, Z(z)))
    for sx, sy in ((6, 2), (8, 2), (7, 4), (9, 4), (5, 2)):
        b.add(bl.Element('4073', bl.Color.DARK_PINK), (sx, sy, Z(30)))

    # Neck: pinched plate, then the 1x1 collar (one cell carries a forward
    # side stud for the muzzle) and the balloon head bubble.
    b.add(bl.Element('4032', BLUE), (4, 3, Z(30)))
    side = b.add(bl.Element('87087', BLUE), (4, 3, Z(31)),
                 rotation=bl.Rotation.RIGHT, name='head_side')
    for x, y in ((5, 3), (4, 4), (5, 4)):
        b.add(bl.brick(1, 1, 1, BLUE), (x, y, Z(31)))
    b.add(bl.Element('3941', BLUE), (4, 3, Z(34)))
    b.add(bl.Element('4032', BLUE), (4, 3, Z(37)))

    # Long muzzle: horizontal balloon bubble with a domed nose, tipped
    # slightly downward like a real twisted-balloon snout.
    muzzle = capsule(1, BLUE)
    foot = min(muzzle.find_connectors('tube'), key=lambda c: c.position.z)
    b.connect(muzzle, foot, to=side.find_connector('open_stud'),
              target_rotation=bl.rotation_about(bl.Vec3(0, 1, 0), -104),
              name='muzzle')

    # Two upright ears on opposite corners of the crown.
    for ex, ey in ((4, 3), (5, 4)):
        b.add(bl.Element('4589', BLUE), (ex, ey, Z(38)))

    # Raised tail: vertical balloon bubble at the rump.
    b.add(capsule(1, BLUE), (10, 3, Z(30)), name='tail')

    # --------------------------------------------------------------- stars
    for cx, cy in ((2, 4), (2, 10), (2, 16), (13, 4), (13, 10), (13, 16)):
        b.add(bl.tile(1, 1, WHITE), (cx, cy, Z(2)))
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            b.add(bl.tile(1, 1, WHITE), (cx + dx, cy + dy, Z(2)))
    for cx, cy in ((2, 1), (14, 1), (2, 19), (14, 19), (7, 0), (9, 19)):
        b.add(bl.Element('98138', WHITE), (cx, cy, Z(2)))

    return b


def run_tests():
    build = create_build()
    tests = TestContext(build)
    tests.check_no_floating()
    tests.check_no_collisions()
    tests.check_connected(expected_components=1)

    parts = list(build.flattened_placements)
    by_color = {}
    for p in parts:
        by_color.setdefault(p.content.color, []).append(p)

    tests.check('at most 400 parts', build.brick_count <= 400, str(build.brick_count))

    # Six-colour rainbow ribbon, one course per colour.
    courses = [len(by_color.get(c, [])) for c in RAINBOW]
    tests.check('six-colour rainbow ribbon', all(n >= 2 for n in courses), str(courses))

    # Rectangular tan pastry body with a pink frosting cap on top.
    tan = by_color.get(TAN, [])
    pink = by_color.get(PINK, [])
    tests.check('rectangular tan pastry body',
                len(tan) >= 3 and all(p.content.ldraw_id == '3035' for p in tan))
    tests.check('pink frosting caps the pastry',
                len(pink) >= 2 and
                min(p.bounding_box[0].z + p.bounding_box[1].z for p in pink) >
                max(p.bounding_box[0].z + p.bounding_box[1].z for p in tan))

    # Balloon-dog anatomy: raised tail, long muzzle, two upright ears,
    # pinched balloon joints.
    tail = build.named('tail')
    muzzle = build.named('muzzle')
    tests.check('raised tail', tail.bounding_box[1].z > 12.0,
                str(tail.bounding_box[1].z))
    tests.check('long muzzle',
                muzzle.bounding_box[1].x - muzzle.bounding_box[0].x > 2.5,
                str(muzzle.bounding_box[1].x - muzzle.bounding_box[0].x))
    cones = [p for p in parts if p.content.ldraw_id == '4589']
    tests.check('two upright ears',
                len(cones) == 2 and
                all(c.bounding_box[0].z > 12.0 for c in cones))
    pinches = [p for p in parts
               if p.content.ldraw_id == '4073' and p.content.color == BLUE]
    tests.check('pinched balloon joints', len(pinches) >= 4, str(len(pinches)))

    # The ribbon lifts the sculpture clear of the starry plinth.
    balloon_ids = ('4032', '3941', '30367c', '4589', '87087', '3005')
    dog_min = min(p.bounding_box[0].z for p in by_color[BLUE]
                  if p.content.ldraw_id in balloon_ids)
    base_top = max(p.bounding_box[1].z for p in by_color[DARK])
    tests.check('rainbow supports the sculpture above the base',
                dog_min > base_top + 4, f'{dog_min:.2f} vs {base_top:.2f}')

    stars = [p for p in by_color[WHITE]
             if p.content.ldraw_id in ('3070b', '98138')]
    tests.check('white stars dotted on the dark base', len(stars) >= 30,
                str(len(stars)))
    return tests.report()
