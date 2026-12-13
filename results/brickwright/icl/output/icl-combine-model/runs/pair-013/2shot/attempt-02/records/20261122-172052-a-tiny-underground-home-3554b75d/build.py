import bricklayer as bl

from brickwright import TestContext

C = bl.Color
R = bl.Rotation

DIRT = [C.REDDISH_BROWN, C.MEDIUM_BROWN, C.DARK_BROWN, C.REDDISH_BROWN, C.MEDIUM_NOUGAT]
STONE = C.LIGHT_BLUISH_GRAY
GRASS = [C.GREEN, C.DARK_GREEN, C.GREEN, C.BRIGHT_GREEN]

G0 = 2 / 3          # top of the meadow around the hill
Z0 = 1.0            # top of the raised dirt floor and the front path
WALL_TOP = 6.0      # five brick courses above the floor
GRASS_Z = 19 / 3    # turf layer on the roof plates
HILL_TOP = 20 / 3   # highest grass


def create_build():
    b = bl.LegoBuild()

    def put(part, color, pos, rot=R.DEG_0, name=None):
        return b.add(bl.Element(part, color), pos, rotation=rot, name=name)

    def pl(w, d, color, pos, name=None):
        return b.add(bl.plate(w, d, color), pos, name=name)

    def fill(a, c, color):
        b.add_raw(bl.fill_box(a, c, color))

    def bank(a, c, color, toward):
        b.add_raw(bl.fill_slope(a, c, toward=toward, color=color))

    def run(axis, cells, fixed, z, seed):
        """Lay a run of 1x1 / 1x2 bricks along contiguous cells."""
        i, n = 0, len(cells)
        while i < n:
            rem = n - i
            w = 2 if (rem >= 2 and (i + seed) % 3 != 2) else 1
            color = DIRT[(i * 3 + seed * 2 + fixed + cells[0]) % len(DIRT)]
            part = '3004' if w == 2 else '3005'
            if axis == 'x':
                put(part, color, (cells[i], fixed, z))
            else:
                put(part, color, (fixed, cells[i], z), rot=R.DEG_90)
            i += w

    def lay(axis, cells, fixed, z, seed):
        """Split scattered cells into contiguous runs and brick each run."""
        cells = sorted(cells)
        group = [cells[0]]
        groups = []
        for c in cells[1:]:
            if c == group[-1] + 1:
                group.append(c)
            else:
                groups.append(group)
                group = [c]
        groups.append(group)
        for g in groups:
            run(axis, g, fixed, z, seed)

    # ---------------------------------------------------------------- ground
    fill((0, 0, 0), (28, 16, G0), C.GREEN)                     # meadow / hill base
    fill((12, 0, G0), (16, 3, Z0), C.DARK_TAN)                 # path to the door
    fill((6, 3, G0), (22, 13, Z0), C.MEDIUM_BROWN)             # dirt floor

    # -------------------------------------------------------- grassy hillsides
    bank((0, 1, G0), (6, 13, HILL_TOP), C.GREEN, bl.Direction.RIGHT)
    bank((22, 1, G0), (28, 13, HILL_TOP), C.GREEN, bl.Direction.LEFT)

    # ------------------------------------------------------------- front wall
    lower = [6, 7, 8, 10, 12, 15, 17, 19, 20, 21]
    for k in range(3):
        lay('x', lower, 3, Z0 + k, k)

    # the arched brick surround: two jambs, two shoulders and a keystone
    for k in range(4):
        put('3005', STONE, (11, 3, Z0 + k), name='jamb_w_%d' % k)
        put('3005', STONE, (16, 3, Z0 + k), name='jamb_e_%d' % k)
    lay('x', [6, 7, 8, 10, 13, 14, 17, 19, 20, 21], 3, 4, 2)
    put('3005', STONE, (12, 3, 4), name='shoulder_w')
    put('3005', STONE, (15, 3, 4), name='shoulder_e')
    lay('x', [6, 7, 8, 10, 11, 12, 15, 16, 17, 19, 20, 21], 3, 5, 3)
    put('3005', STONE, (13, 3, 5), name='keystone')
    put('3005', STONE, (14, 3, 5), name='keystone_2')

    # ------------------------------------------------------------ round door
    put('3005', C.MEDIUM_BROWN, (13, 3, Z0))
    put('3005', C.MEDIUM_BROWN, (14, 3, Z0))
    jumper = put('15573', C.DARK_BROWN, (13, 3, 2), name='door_seat')
    mount = bl.Element('87087', C.DARK_BROWN)
    mp = b.connect(
        mount,
        mount.find_connector('antistud'),
        to=jumper.find_connector('stud', facing=bl.Direction.UP),
        name='door_mount',
    )
    door = bl.Element('3960', C.DARK_GREEN)
    dp = b.connect(
        door, 'tube',
        to=mp.find_connector('stud', facing=bl.Direction.FRONT),
        name='round_door',
    )
    b.connect(bl.Element('98138', C.PEARL_GOLD), 'antistud',
              to=dp.find_connector('stud'), name='door_handle')
    # a narrow slot is left above the mount so the interior keeps a little
    # light behind the round door; it is completely hidden from outside.

    # ---------------------------------------------------------- round windows
    for cx, tag in ((9, 'west'), (18, 'east')):
        put('3005', C.MEDIUM_BROWN, (cx, 3, Z0))
        seat = put('3024', C.MEDIUM_BROWN, (cx, 3, 2), name=tag + '_seat')
        m = bl.Element('87087', C.DARK_BROWN)
        mpl = b.connect(m, m.find_connector('antistud'),
                        to=seat.find_connector('stud', facing=bl.Direction.UP),
                        name=tag + '_mount')
        rim = bl.Element('4740', C.DARK_BROWN)
        rp = b.connect(rim, 'tube',
                       to=mpl.find_connector('stud', facing=bl.Direction.FRONT),
                       name=tag + '_window')
        b.connect(bl.Element('14769', C.TRANS_YELLOW), 'tube',
                  to=rp.find_connector('stud'), name=tag + '_glass')
        # close the wall back up above each porthole
        put('3024', C.MEDIUM_BROWN, (cx, 3, 10 / 3))
        put('3024', C.MEDIUM_BROWN, (cx, 3, 11 / 3))
        put('3005', C.MEDIUM_BROWN, (cx, 3, 4))
        put('3005', C.MEDIUM_BROWN, (cx, 3, 5))

    # ------------------------------------------------------------ side walls
    for k in range(5):
        z = Z0 + k
        lay('y', list(range(4, 13)), 6, z, k + 1)
        lay('y', list(range(4, 13)), 21, z, k + 2)

    # ----------------------------------------------------------- roof plates
    pl(16, 6, C.DARK_BROWN, (6, 3, WALL_TOP))
    pl(8, 4, C.DARK_BROWN, (6, 9, WALL_TOP))
    pl(8, 4, C.DARK_BROWN, (14, 9, WALL_TOP))

    # ------------------------------------------------------ turf on the roof
    pl(16, 2, GRASS[0], (6, 3, GRASS_Z), 'turf_a')
    pl(8, 1, GRASS[1], (6, 5, GRASS_Z), 'turf_b')
    pl(8, 1, GRASS[2], (14, 5, GRASS_Z), 'turf_c')
    pl(8, 2, GRASS[1], (6, 6, GRASS_Z), 'turf_d')
    pl(3, 2, GRASS[3], (14, 6, GRASS_Z), 'turf_e')
    pl(3, 2, GRASS[0], (19, 6, GRASS_Z), 'turf_f')
    pl(16, 2, GRASS[2], (6, 8, GRASS_Z), 'turf_g')
    pl(16, 2, GRASS[0], (6, 10, GRASS_Z), 'turf_h')
    pl(8, 1, GRASS[1], (6, 12, GRASS_Z), 'turf_i')
    pl(8, 1, GRASS[3], (14, 12, GRASS_Z), 'turf_j')

    # ---------------------------------------------------------- the chimney
    b.add(bl.brick(2, 2, color=C.DARK_RED), (17, 6, GRASS_Z), name='chimney_low')
    b.add(bl.brick(2, 2, color=C.DARK_RED), (17, 6, 22 / 3), name='chimney_high')
    pl(2, 2, C.DARK_BLUISH_GRAY, (17, 6, 25 / 3), 'chimney_cap')
    put('98138', C.BLACK, (18, 7, 26 / 3), name='chimney_flue')

    # --------------------------------------------------------------- the bed
    put('3004', C.DARK_BROWN, (7, 4, Z0), name='headboard')
    for y in (5, 7):
        pl(2, 2, C.DARK_BROWN, (7, y, Z0))
        pl(2, 2, C.RED, (7, y, 4 / 3))
    b.add(bl.tile(2, 1, C.WHITE), (7, 5, 5 / 3), name='pillow')
    b.add(bl.tile(2, 1, C.RED), (7, 6, 5 / 3))
    b.add(bl.tile(2, 2, C.RED), (7, 7, 5 / 3), name='bed_cover')

    # ------------------------------------------------------- crafting table
    b.add(bl.brick(2, 2, color=C.DARK_BROWN), (18, 5, Z0), name='table_legs')
    pl(2, 2, C.MEDIUM_NOUGAT, (18, 5, 2), 'table_top')
    for (x, y), col in (((18, 5), C.TAN), ((19, 5), C.DARK_BROWN),
                        ((18, 6), C.DARK_BROWN), ((19, 6), C.TAN)):
        put('3070b', col, (x, y, 7 / 3), name='craft_%d_%d' % (x, y))

    # ----------------------------------------------------- wall-mounted torch
    put('3005', C.DARK_BROWN, (17, 4, Z0))
    put('3005', C.DARK_BROWN, (17, 4, 2))
    pl(2, 1, C.DARK_BROWN, (16, 4, 3), 'torch_bracket')
    put('4073', C.TRANS_YELLOW, (16, 4, 10 / 3))
    put('4589', C.TRANS_ORANGE, (16, 4, 11 / 3), name='torch_flame')

    # -------------------------------------------------------------- occupant
    figure = bl.minifig(torso_color=C.DARK_TURQUOISE, leg_color=C.DARK_BLUE)
    b.add(figure, (14, 10, Z0), rotation=R.DEG_180, name='occupant')

    # -------------------------------------------------------- path & flowers
    pl(4, 1, C.DARK_TAN, (12, 1, Z0), 'door_step')
    flowers = [((10, 0), C.YELLOW), ((11, 1), C.WHITE), ((9, 2), C.BRIGHT_PINK),
               ((17, 0), C.RED), ((18, 1), C.YELLOW), ((19, 2), C.LAVENDER),
               ((8, 1), C.WHITE), ((20, 0), C.BRIGHT_PINK),
               ((8, 10), C.YELLOW), ((13, 11), C.WHITE), ((19, 9), C.BRIGHT_PINK)]
    for (x, y), col in flowers:
        z = HILL_TOP if y > 3 else G0
        put('24866', col, (x, y, z), name='flower_%d_%d' % (x, y))

    return b


def run_tests():
    build = create_build()
    tests = TestContext(build)
    tests.check_no_floating()
    tests.check_no_collisions()
    tests.check_connected(expected_components=1)

    tests.check('at most 400 parts', build.brick_count <= 400, str(build.brick_count))

    door = build.named('round_door')
    tests.check('round green door', door.content.ldraw_id == '3960'
                and door.content.color == C.DARK_GREEN, door.content.ldraw_id)
    keystone = build.named('keystone')
    tests.check('arched brick surround over the door',
                keystone.content.color == STONE
                and keystone.center.z > door.center.z
                and build.named('jamb_w_0').content.color == STONE
                and build.named('shoulder_w').center.z > 3)

    west = build.named('west_window')
    east = build.named('east_window')
    tests.check('round windows flank the door',
                west.content.ldraw_id == '4740' and east.content.ldraw_id == '4740'
                and west.center.x < door.center.x < east.center.x,
                '%.1f < %.1f < %.1f' % (west.center.x, door.center.x, east.center.x))

    tests.check('red bed under the roof',
                build.named('bed_cover').content.color == C.RED
                and build.named('pillow').center.z < 2)
    tests.check('crafting grid beside the torch',
                sum(1 for n in build.names if n.startswith('craft_')) == 4)
    torch = build.named('torch_flame')
    tests.check('wall-mounted torch', torch.content.color == C.TRANS_ORANGE
                and torch.center.z > 2.5)
    tests.check('chimney rises through the grass',
                build.named('chimney_cap').center.z > HILL_TOP
                and build.named('chimney_low').bounding_box[0].z <= HILL_TOP)

    turf = [n for n in build.names if n.startswith('turf')]
    tests.check('grass covers the flat roof', len(turf) >= 8)

    flowers = [n for n in build.names if n.startswith('flower_')]
    tests.check('flowers border the path', len(flowers) >= 6, str(len(flowers)))

    head = build.named('occupant')
    tests.check('low ceiling over the occupant',
                0 < WALL_TOP - head.bounding_box[1].z < 1.5,
                '%.2f' % (WALL_TOP - head.bounding_box[1].z))
    return tests.report()
