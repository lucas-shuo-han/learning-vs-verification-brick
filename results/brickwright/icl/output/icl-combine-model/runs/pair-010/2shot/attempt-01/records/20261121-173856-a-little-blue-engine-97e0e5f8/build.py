import bricklayer as bl

from brickwright import TestContext

C = bl.Color
FACE_TILT = bl.rotation_about(bl.Vec3(1, 0, 0), 90)


def create_build():
    b = bl.LegoBuild()

    def add(elem, x, y, z, rot=bl.Rotation.DEG_0, name=None):
        return b.add(elem, (x, y, z), rotation=rot, name=name)

    def brick(w, d, h, color, x, y, z, rot=bl.Rotation.DEG_0, name=None):
        return add(bl.brick(w, d, h, color), x, y, z, rot, name)

    def plate(w, d, color, x, y, z, rot=bl.Rotation.DEG_0, name=None):
        return add(bl.plate(w, d, color), x, y, z, rot, name)

    def tile(w, d, color, x, y, z, rot=bl.Rotation.DEG_0, name=None):
        return add(bl.tile(w, d, color), x, y, z, rot, name)

    # ------------------------------------------------------------- shared base
    # Three 16x8 plates, x 0..16: the left 8 studs carry the track, the rest grass.
    for i in range(3):
        plate(16, 8, C.DARK_BLUISH_GRAY, 0, 8 * i - 1, 0, name='base_%d' % i)
    # Two continuous rails, one stud wide, x 3..4 and x 7..8.
    for x in (3, 7):
        for i in range(3):
            plate(8, 1, C.LIGHT_BLUISH_GRAY, x, 8 * i - 1, 1 / 3,
                  rot=bl.Rotation.DEG_90, name='rail_%d_%d' % (x, i))

    # ------------------------------------------------- decorative running gear
    def wheel_pair(y, tag):
        for x, spin, face in ((1, bl.Rotation.DEG_270, bl.Direction.RIGHT),
                              (8, bl.Rotation.DEG_90, bl.Direction.LEFT)):
            plate(1, 1, C.BLACK, x, y, 1 / 3)
            plate(1, 1, C.BLACK, x, y, 2 / 3)
            hub = add(bl.Element('87087', C.BLACK), x, y, 1, spin)
            wheel = bl.Element('4032', C.BLACK)
            b.connect(wheel, wheel.find_connector('tube'),
                      to=hub.find_connector('stud', facing=face),
                      name='%s_wheel_%d_%d' % (tag, x, y))

    # --------------------------------------------------------------- the engine
    # chassis: floor plates riding the rails, red lower frame above them
    plate(6, 4, C.DARK_BLUISH_GRAY, 2, 0, 2 / 3)
    plate(6, 4, C.DARK_BLUISH_GRAY, 2, 4, 2 / 3)
    for i, y in enumerate((0, 2, 4, 6)):
        brick(6, 2, 1, C.RED, 2, y, 1, name='engine_frame_%d' % i)
    # blue boiler, z 2..4
    for z in (2, 3):
        brick(6, 2, 1, C.BLUE, 2, 1, z)
        brick(6, 2, 1, C.BLUE, 2, 3, z)
    # front row with side studs for the face, yellow so the face reads clearly
    for z in (2, 3):
        brick(1, 1, 1, C.YELLOW, 2, 0, z)
        add(bl.Element('11211', C.YELLOW), 3, 0, z)
        add(bl.Element('11211', C.YELLOW), 5, 0, z)
        brick(1, 1, 1, C.YELLOW, 7, 0, z)
    # cab: sill, side walls, back wall, overhanging roof
    brick(6, 2, 1, C.BLUE, 2, 5, 2)
    brick(6, 1, 1, C.BLUE, 2, 7, 2)
    for z in (3, 4):
        brick(6, 1, 1, C.BLUE, 2, 7, z)
        brick(2, 1, 1, C.BLUE, 2, 5, z, rot=bl.Rotation.DEG_90)
        brick(2, 1, 1, C.BLUE, 7, 5, z, rot=bl.Rotation.DEG_90)
    plate(6, 2, C.DARK_BLUE, 2, 4, 5, name='engine_roof_a')
    plate(6, 2, C.DARK_BLUE, 2, 6, 5, name='engine_roof_b')
    # black chimney
    add(bl.Element('3941', C.BLACK), 4, 2, 4, name='chimney_base')
    add(bl.Element('3941', C.BLACK), 4, 2, 5, name='chimney_stack')
    add(bl.Element('4032', C.BLACK), 4, 2, 6, name='chimney_cap')
    for y in (1, 3, 5):
        wheel_pair(y, 'engine')

    # ------------------------------------------------------------- minecart body
    def minecart(y0, tag):
        plate(6, 4, C.DARK_BLUISH_GRAY, 2, y0, 2 / 3)
        plate(6, 2, C.DARK_BLUISH_GRAY, 2, y0 + 4, 2 / 3, name=tag + '_floor')
        brick(6, 1, 1, C.LIGHT_BLUISH_GRAY, 2, y0, 1, name=tag + '_front')
        brick(6, 1, 1, C.LIGHT_BLUISH_GRAY, 2, y0 + 5, 1, name=tag + '_back')
        for x in (2, 7):
            for y in (y0 + 1, y0 + 3):
                brick(2, 1, 1, C.LIGHT_BLUISH_GRAY, x, y, 1,
                      rot=bl.Rotation.DEG_90)
        tile(6, 1, C.BLACK, 2, y0, 2)
        tile(6, 1, C.BLACK, 2, y0 + 5, 2)
        for x in (2, 7):
            tile(4, 1, C.BLACK, x, y0 + 1, 2, rot=bl.Rotation.DEG_90)
        for y in (y0 + 1, y0 + 4):
            wheel_pair(y, tag)

    # cart one: the square green creature rides here
    minecart(9, 'cart_creature')
    # cart two: cube, toy blocks and the teddy bear
    minecart(16, 'cart_cargo')

    # coupling plates in the one-stud gaps, riding the left rail
    plate(4, 1, C.BLACK, 3, 8, 2 / 3, name='coupler_a')
    plate(4, 1, C.BLACK, 3, 15, 2 / 3, name='coupler_b')

    # ------------------------------------------------------ cheerful face helper
    def face_on_front(y_front, x_center, z_mouth, z_eye):
        """Put two printed eyes and a smile on side studs facing -y."""
        studs = []
        for p in b.placements:
            if p.content.ldraw_id != '11211':
                continue
            for c in p.connectors:
                if (c.type.name == 'open_stud' and abs(c.axis.y + 1) < 0.01
                        and abs(c.position.y - y_front) < 0.01):
                    studs.append(c)
        for dx in (-1.5, 1.5):
            for s in studs:
                if (abs(s.position.x - (x_center + dx)) < 0.01
                        and abs(s.position.z - (z_eye + 0.583)) < 0.01):
                    eye = bl.Element('98138p07', C.WHITE)
                    b.connect(eye, eye.find_connector('tube'), to=s,
                              target_rotation=FACE_TILT)
        for s in studs:
            if (abs(s.position.x - (x_center - 0.5)) < 0.01
                    and abs(s.position.z - (z_mouth + 0.583)) < 0.01):
                mouth = bl.Element('3069bp69', C.BLACK)
                mount = [c for c in mouth.connectors
                         if abs(c.position.x + 0.5) < 0.01][0]
                b.connect(mouth, mount, to=s, target_rotation=FACE_TILT)

    face_on_front(0, 5, 2, 3)          # the little engine's face

    # --------------------------------------------------------------- creature
    # a dark platform lifts the creature so its short legs clear the cart rim,
    # then four short legs, then the square body
    brick(4, 2, 1, C.DARK_BLUISH_GRAY, 3, 10, 1)
    brick(4, 2, 1, C.DARK_BLUISH_GRAY, 3, 12, 1)
    for x in (3, 6):
        for y in (10, 13):
            brick(1, 1, 1, C.GREEN, x, y, 2, name='creature_leg_%d_%d' % (x, y))
    # square body, three bricks tall, with side-stud rows for the face
    for z in (3, 4, 5):
        if z == 3:
            brick(1, 1, 1, C.GREEN, 3, 10, z)
            brick(2, 1, 1, C.GREEN, 4, 10, z)
            brick(1, 1, 1, C.GREEN, 6, 10, z)
        else:
            add(bl.Element('11211', C.GREEN), 3, 10, z)
            add(bl.Element('11211', C.GREEN), 5, 10, z)
        brick(4, 2, 1, C.GREEN, 3, 11, z)
        brick(4, 1, 1, C.GREEN, 3, 13, z)
    plate(4, 4, C.GREEN, 3, 10, 6, name='creature_cap')
    tile(2, 2, C.BRIGHT_GREEN, 4, 11, 19 / 3)
    face_on_front(10, 5, 4, 5)         # the creature's own friendly face

    # ------------------------------------------------------------ cargo in cart
    # red-and-white cube
    brick(2, 2, 1, C.RED, 5, 19, 1)
    brick(2, 2, 1, C.WHITE, 5, 19, 2)
    brick(2, 2, 1, C.RED, 5, 19, 3, name='cargo_cube')
    # colourful toy blocks
    block_colors = [C.YELLOW, C.ORANGE, C.LIME, C.MEDIUM_AZURE,
                    C.BRIGHT_PINK, C.RED, C.BRIGHT_GREEN, C.MAGENTA]
    i = 0
    for y in (17, 18, 19, 20):
        for x in (3, 4):
            brick(1, 1, 1, block_colors[i % len(block_colors)], x, y, 1,
                  name='toy_block_%d' % i)
            i += 1
    for x, y, color in ((3, 18, C.MEDIUM_AZURE), (4, 20, C.LIME),
                        (3, 20, C.YELLOW)):
        brick(1, 1, 1, color, x, y, 2, name='toy_block_top_%d_%d' % (x, y))
    # tiny teddy perched on the cube
    teddy = bl.Element('98382p01', C.MEDIUM_NOUGAT)
    b.connect(teddy, teddy.find_connector('tube'),
              to=b.named('cargo_cube').find_connector(
                  'stud', toward=bl.Direction.FRONT),
              name='teddy')

    # ---------------------------------------------------------- blocky grass
    for i, y in enumerate((2, 6, 10, 14)):
        plate(6, 4, C.GREEN, 10, y, 1 / 3, name='grass_%d' % i)
    # blocky, stepped turf: two block rows plus a raised crown
    for x, y in ((10, 6), (12, 6), (14, 6), (10, 10), (12, 10), (14, 10)):
        brick(2, 2, 1, C.GREEN, x, y, 2 / 3)
    for x, y in ((11, 6), (13, 10)):
        brick(2, 2, 1, C.GREEN, x, y, 5 / 3)
    plate(2, 2, C.BRIGHT_GREEN, 11, 6, 8 / 3)
    add(bl.Element('4073', C.BRIGHT_PINK), 10, 10, 5 / 3)
    add(bl.Element('4073', C.WHITE), 14, 6, 5 / 3)
    return b


def run_tests():
    build = create_build()
    tests = TestContext(build)
    tests.check_no_floating()
    tests.check_no_collisions()
    tests.check_connected(expected_components=1)
    tests.check('at most 400 parts', build.brick_count <= 400,
                '%d parts' % build.brick_count)
    tests.check('engine has blue body, red frame and black chimney',
                all(n in build.names for n in
                    ('engine_frame_0', 'chimney_base', 'chimney_cap', 'engine_roof_a')))
    tests.check('two gray minecarts',
                all(n in build.names for n in
                    ('cart_creature_floor', 'cart_cargo_floor', 'cart_creature_front',
                     'cart_cargo_front')))
    tests.check('four-legged square green creature',
                sum(n.startswith('creature_leg') for n in build.names) == 4
                and 'creature_cap' in build.names)
    tests.check('cargo: cube, toy blocks and teddy',
                all(n in build.names for n in ('cargo_cube', 'teddy'))
                and sum(n.startswith('toy_block') for n in build.names) >= 8)
    tests.check('engine and carts in one straight line on the track',
                len({round(build.named(n).center.x, 2) for n in
                     ('engine_frame_0', 'cart_creature_floor', 'cart_cargo_floor')}) == 1
                and build.named('engine_frame_0').center.y
                < build.named('cart_creature_floor').center.y
                < build.named('cart_cargo_floor').center.y)
    tests.check('fixed decorative wheels underneath every vehicle',
                sum('_wheel_' in n for n in build.names) == 14,
                '%d wheels' % sum('_wheel_' in n for n in build.names))
    tests.check('blocky grass patch beside the track',
                sum(n.startswith('grass_') for n in build.names) == 4)
    return tests.report()
