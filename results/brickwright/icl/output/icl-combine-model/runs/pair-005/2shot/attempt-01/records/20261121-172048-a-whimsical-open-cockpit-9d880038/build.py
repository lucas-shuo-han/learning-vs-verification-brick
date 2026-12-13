import bricklayer as bl

from brickwright import TestContext

C = bl.Color
FRONT = bl.Direction.FRONT
BACK = bl.Direction.BACK
LEFT = bl.Direction.LEFT
RIGHT = bl.Direction.RIGHT


def pickle_wheel():
    """A thick slice of pickle: dark rind, pale flesh, a few seeds on the face."""
    w = bl.LegoBuild()
    for k, col in enumerate([C.DARK_GREEN, C.GREEN, C.GREEN, C.DARK_GREEN]):
        w.add(bl.Element('60474', col), (0, 0, k / 3))
    w.add(bl.Element('60474', C.LIME), (0, 0, 4 / 3))
    for sx, sy in [(0, 1), (3, 2), (1, 3), (2, 0)]:
        w.add(bl.Element('98138', C.TAN), (sx, sy, 5 / 3))
    return w


def tile_on(tile, socket):
    """Mate a flat tile onto a sideways facing stud so it is centred on it."""
    hub = sorted(
        (c for c in tile.connectors if c.type.name == 'antistud'),
        key=lambda c: (abs(c.position.x + 0.5), abs(c.position.y)),
    )[0]
    return tile, hub, socket


def front_studs(placement):
    """Exposed studs that face forwards (-y), ordered left to right."""
    out = [
        c
        for c in placement.connectors
        if c.type.name in ('stud', 'open_stud') and abs(c.axis.y + 1) < 1e-6
    ]
    return sorted(out, key=lambda c: c.position.x)


def create_build():
    b = bl.LegoBuild()

    def box(x0, y0, z0, x1, y1, z1, col):
        b.add_raw(bl.fill_box((x0, y0, z0), (x1, y1, z1), color=col))

    def layer(x0, y0, x1, y1, z, h, col, along_x=True, strip=2):
        """Fill one flat level with strips that all run the same way.

        Neighbouring strips do not grip each other, so consecutive levels are
        laid across each other and every strip is locked to the level below.
        """
        if along_x:
            y = y0
            while y < y1:
                yy = min(y + strip, y1)
                box(x0, y, z, x1, yy, z + h, col)
                y = yy
        else:
            x = x0
            while x < x1:
                xx = min(x + strip, x1)
                box(x, y0, z, xx, y1, z + h, col)
                x = xx

    def slope(x0, y0, z0, x1, y1, z1, toward, col):
        b.add_raw(bl.fill_slope((x0, y0, z0), (x1, y1, z1), toward=toward, color=col))

    # --------------------------------------------------------------- chassis
    layer(-1, 0, 15, 14, 1 / 3, 1 / 3, C.BLACK, along_x=False)
    layer(3, -8, 11, 0, 1 / 3, 1 / 3, C.BLACK, along_x=False)
    box(3, -2, 0, 11, 2, 1 / 3, C.BLACK)      # ties the front platform to the hull

    # ---------------------------------------------------------------- burger
    layer(0, 0, 14, 14, 2 / 3, 1, C.TAN, along_x=True)              # bottom bun
    layer(0, 0, 14, 14, 5 / 3, 1, C.REDDISH_BROWN, along_x=False)   # grilled patty
    layer(0, 0, 14, 14, 8 / 3, 1 / 3, C.YELLOW, along_x=True)       # melted cheese
    layer(2, 2, 12, 12, 3, 2 / 3, C.GREEN, along_x=False)            # crumb under bun

    # ruffled lettuce spilling out around the base of the top bun
    for x in range(0, 14, 2):
        b.add(bl.Element('15068', C.BRIGHT_GREEN), (x, 0, 3), bl.Rotation.DEG_0)
        b.add(bl.Element('15068', C.BRIGHT_GREEN), (x, 12, 3), bl.Rotation.DEG_180)
    for y in range(2, 12, 2):
        b.add(bl.Element('15068', C.BRIGHT_GREEN), (0, y, 3), bl.Rotation.DEG_270)
        b.add(bl.Element('15068', C.BRIGHT_GREEN), (12, y, 3), bl.Rotation.DEG_90)

    # top bun ring, open in the middle for the cockpit
    layer(1, 1, 13, 6, 11 / 3, 2, C.TAN, along_x=True)
    layer(1, 11, 13, 13, 11 / 3, 2, C.TAN, along_x=True)
    layer(1, 6, 3, 11, 11 / 3, 2, C.TAN, along_x=False)
    layer(11, 6, 13, 11, 11 / 3, 2, C.TAN, along_x=False)

    # sesame seeds
    for i, (sx, sy) in enumerate([(1, 2), (4, 2), (7, 2), (10, 2), (12, 2), (2, 4),
                                  (11, 4), (1, 7), (1, 10), (12, 7), (12, 10),
                                  (5, 12), (9, 12)]):
        b.add(bl.Element('98138', C.WHITE), (sx, sy, 17 / 3), name=f'sesame_{i}')

    # ------------------------------------------------------------ duck front
    box(3, -8, 2 / 3, 11, -5, 5 / 3, C.ORANGE)          # broad duck bill
    box(3, -8, 5 / 3, 11, -5, 2, C.DARK_ORANGE)         # mouth line
    box(3, -8, 2, 11, -5, 8 / 3, C.ORANGE)
    box(3, -5, 2 / 3, 11, 0, 5 / 3, C.YELLOW)           # jaw
    box(3, -5, 5 / 3, 11, 0, 3, C.YELLOW)               # cheeks
    b.add(bl.Element('11211', C.YELLOW), (3, -5, 3), name='duck_eye_l')
    b.add(bl.Element('11211', C.YELLOW), (9, -5, 3), name='duck_eye_r')
    box(5, -5, 3, 9, -4, 4, C.YELLOW)
    box(3, -4, 3, 11, 0, 4, C.YELLOW)
    slope(3, -5, 4, 7, 0, 6, RIGHT, C.YELLOW)           # rounded crown
    slope(7, -5, 4, 11, 0, 6, LEFT, C.YELLOW)

    for name, pick in (('duck_eye_l', 1), ('duck_eye_r', 0)):
        socket = front_studs(b.named(name))[pick]
        spacer = b.connect(bl.Element('3024', C.WHITE), 'antistud', to=socket)
        spacer = b.connect(bl.Element('3024', C.WHITE), 'antistud',
                           to=spacer.find_connector('stud'))
        eyeball = b.connect(bl.Element('4740', C.WHITE), 'tube',
                            to=spacer.find_connector('stud'), name=name + '_ball')
        b.connect(bl.Element('98138', C.BLACK), 'antistud',
                  to=eyeball.find_connector('stud', toward=FRONT))

    # ------------------------------------------------- sponge in the cockpit
    box(3, 7, 11 / 3, 7, 9, 14 / 3, C.REDDISH_BROWN)     # brown shorts
    box(3, 7, 14 / 3, 7, 9, 17 / 3, C.YELLOW)            # block body
    mouth_row = [b.add(bl.Element('11211', C.YELLOW), (3, 7, 17 / 3)),
                 b.add(bl.Element('11211', C.YELLOW), (5, 7, 17 / 3))]
    box(3, 8, 17 / 3, 7, 9, 20 / 3, C.YELLOW)
    eye_row = [b.add(bl.Element('11211', C.YELLOW), (3, 7, 20 / 3)),
               b.add(bl.Element('11211', C.YELLOW), (5, 7, 20 / 3))]
    box(3, 8, 20 / 3, 7, 9, 23 / 3, C.YELLOW)
    b.connect(*tile_on(bl.Element('3069b', C.WHITE), front_studs(mouth_row[0])[1]))
    for i, (brick, pick) in enumerate(((eye_row[0], 1), (eye_row[1], 0))):
        b.connect(bl.Element('98138p07', C.WHITE), 'antistud',
                  to=front_studs(brick)[pick], name=f'sponge_eye_{i}')

    # ---------------------------------------------- starfish beside the sponge
    box(7, 7, 11 / 3, 11, 9, 14 / 3, C.LIME)             # lime shorts
    box(7, 7, 14 / 3, 11, 9, 17 / 3, C.BRIGHT_PINK)      # round body
    s_mouth = [b.add(bl.Element('11211', C.BRIGHT_PINK), (7, 7, 17 / 3)),
               b.add(bl.Element('11211', C.BRIGHT_PINK), (9, 7, 17 / 3))]
    box(7, 8, 17 / 3, 11, 9, 20 / 3, C.BRIGHT_PINK)
    s_eye = [b.add(bl.Element('11211', C.BRIGHT_PINK), (7, 7, 20 / 3)),
             b.add(bl.Element('11211', C.BRIGHT_PINK), (9, 7, 20 / 3))]
    box(7, 8, 20 / 3, 11, 9, 23 / 3, C.BRIGHT_PINK)
    b.connect(*tile_on(bl.Element('3069b', C.DARK_PINK), front_studs(s_mouth[0])[1]))
    for i, (brick, pick) in enumerate(((s_eye[0], 0), (s_eye[1], 1))):
        b.connect(bl.Element('98138p07', C.WHITE), 'antistud',
                  to=front_studs(brick)[pick], name=f'star_eye_{i}')
    b.add(bl.Element('3942c', C.BRIGHT_PINK), (8, 7, 23 / 3))   # pointed crown
    b.add(bl.Element('98138', C.BRIGHT_PINK), (7, 8, 23 / 3))
    b.add(bl.Element('98138', C.BRIGHT_PINK), (10, 8, 23 / 3))

    # seat backs, then the umbrella mounted behind them
    box(3, 9, 11 / 3, 7, 10, 5, C.DARK_BLUISH_GRAY)
    box(7, 9, 11 / 3, 11, 10, 5, C.DARK_BLUISH_GRAY)
    for i in range(5):
        b.add(bl.Element('3062b', C.BLACK), (7, 10, 11 / 3 + i), name=f'umbrella_{i}')
    box(5, 10, 26 / 3, 9, 14, 9, C.BLACK)                # canopy
    for sx in (5, 7):
        b.add(bl.Element('15068', C.BLACK), (sx, 10, 9), bl.Rotation.DEG_0)
        b.add(bl.Element('15068', C.BLACK), (sx, 12, 9), bl.Rotation.DEG_180)

    # ----------------------------------------------------- pickle slice wheels
    mounts = {}
    for yb in (3, 9):
        mounts['L', yb] = b.add(bl.Element('87087', C.BLACK), (-1, yb, 2 / 3),
                                bl.Rotation.DEG_270, name=f'mount_L{yb}')
        mounts['R', yb] = b.add(bl.Element('87087', C.BLACK), (14, yb, 2 / 3),
                                bl.Rotation.DEG_90, name=f'mount_R{yb}')
    for (side, yb), mount in mounts.items():
        w = pickle_wheel()
        hub_x = 1.5 if side == 'L' else 2.5
        hub = [c for c in w.connectors
               if c.type.name == 'antistud' and abs(c.position.x - hub_x) < 1e-6
               and abs(c.position.y - 2.5) < 1e-6 and abs(c.position.z) < 1e-6][0]
        socket = [c for c in mount.connectors if c.type.name == 'open_stud'][0]
        spin = bl.rotation_about(bl.Vec3(0, 1, 0), -90 if side == 'L' else 90)
        b.connect(w, hub, to=socket, target_rotation=spin, name=f'wheel_{side}{yb}')

    return b


def run_tests():
    build = create_build()
    tests = TestContext(build)
    tests.check_no_floating()
    tests.check_no_collisions()
    tests.check_connected(expected_components=1)

    tests.check('at most 400 parts', build.brick_count <= 400, str(build.brick_count))

    wheels = [p for n, p in build.names.items() if n.startswith('wheel_')]
    tests.check('four pickle slice wheels', len(wheels) == 4, str(len(wheels)))
    bottoms = [p.bounding_box[0].z for p in wheels]
    tests.check('four wheels share the road',
                max(bottoms) - min(bottoms) < 1e-6 and abs(min(bottoms)) < 1e-6,
                str(bottoms))

    seeds = [n for n in build.names if n.startswith('sesame')]
    tests.check('sesame seed bun', len(seeds) >= 10, str(len(seeds)))
    tests.check('sponge and starfish faces',
                all(n in build.names for n in
                    ['sponge_eye_0', 'sponge_eye_1', 'star_eye_0', 'star_eye_1']))

    def occupied(point):
        for p in build.flattened_placements:
            lo, hi = p.bounding_box
            if (lo.x <= point[0] <= hi.x and lo.y <= point[1] <= hi.y
                    and lo.z <= point[2] <= hi.z):
                return True
        return False

    tests.check('open cockpit',
                not occupied((4.5, 6.5, 4.5)) and not occupied((10.0, 10.5, 4.5)))
    colours = {p.content.color for p in build.flattened_placements}
    tests.check('duck head with orange bill',
                C.YELLOW in colours and C.ORANGE in colours)
    return tests.report()
