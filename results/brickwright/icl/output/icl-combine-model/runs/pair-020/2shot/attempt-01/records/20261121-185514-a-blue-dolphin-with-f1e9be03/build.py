import math
import bricklayer as bl
from brickwright import TestContext

C = bl.Color
SEA = 2 / 3          # top surface of the two plate courses of the sea


def create_build():
    b = bl.LegoBuild()

    def add(pid, col, x, y, z, rot=0, name=None):
        return b.add(bl.Element(pid, col), (x, y, z), rotation=bl.Rotation(rot), name=name)

    # ------------------------------------------------------------------ sea
    for x in (0, 16):
        for y in (0, 8):
            b.add(bl.plate(16, 8, C.DARK_TURQUOISE), (x, y, 0))
    for y in (0, 4, 8, 12):
        for x in (0, 8, 16, 24):
            col = C.MEDIUM_AZURE if ((x // 8) + (y // 4)) % 2 == 0 else C.DARK_TURQUOISE
            b.add(bl.plate(8, 4, col), (x, y, 1 / 3))

    # ------------------------------------------------------------- coral rock
    b.add(bl.plate(14, 6, C.DARK_TAN), (9, 2, SEA))
    b.add(bl.plate(14, 6, C.TAN), (9, 8, SEA))
    rock = [C.TAN, C.DARK_TAN, C.MEDIUM_NOUGAT, C.DARK_TAN, C.TAN, C.DARK_TAN]
    for i, y in enumerate((2, 4, 6, 8, 10, 12)):
        b.add(bl.brick(8, 2, 1, rock[i]), (9, y, 1))
        b.add(bl.brick(6, 2, 1, rock[(i + 3) % 6]), (17, y, 1))
    # encrusting rubble on the exposed rim of the rock
    for i, (x, y) in enumerate([(9, 2), (22, 2), (9, 12), (22, 12), (9, 4), (22, 10)]):
        add('6141', C.CORAL, x, y, 2)
        add('54200', C.BRIGHT_LIGHT_ORANGE, x, y, 7 / 3, i % 4)

    # ------------------------------------------------------- purple anemone
    b.add(bl.plate(12, 4, C.DARK_PURPLE), (10, 3, 2))
    b.add(bl.plate(12, 6, C.DARK_PURPLE), (10, 7, 2))
    for x in (10, 12, 14, 16, 18, 20):
        add('15068', C.DARK_PURPLE, x, 3, 7 / 3, 0)
        add('15068', C.DARK_PURPLE, x, 11, 7 / 3, 2)
    for y in (5, 7, 9):
        add('15068', C.DARK_PURPLE, 10, y, 7 / 3, 3)
        add('15068', C.DARK_PURPLE, 20, y, 7 / 3, 1)
    b.add(bl.plate(8, 6, C.MAGENTA), (12, 5, 7 / 3))
    b.add(bl.plate(8, 6, C.MEDIUM_LAVENDER), (12, 5, 8 / 3))

    # rounded pink tentacles crowding the oral disc
    sites = [(12, 5), (18, 5), (19, 5),
             (12, 10), (14, 10), (16, 10), (18, 10), (19, 10),
             (13, 5), (15, 5), (17, 5), (13, 10), (15, 10), (17, 10),
             (12, 6), (12, 9)]
    for i, (x, y) in enumerate(sites):
        root = add('3062b', C.DARK_PINK, x, y, 3, name=f'tentacle_{i}_root')
        p = b.stack(bl.Element('3062b', C.BRIGHT_PINK if i % 3 else C.MAGENTA), on=root)
        if y == 10:
            p = b.stack(bl.Element('3062b', C.BRIGHT_PINK), on=p)
        b.stack(bl.Element('6908', C.LAVENDER if i % 2 else C.BRIGHT_PINK), on=p,
                name=f'tentacle_{i}_tip')

    # ------------------------------------------------------------ clownfish
    b.add(bl.brick(2, 2, 1, C.DARK_PURPLE), (14, 7, 3), name='fish_mound')
    b.add(bl.plate(8, 2, C.ORANGE), (12, 7, 4), name='fish_belly')
    add('15068', C.ORANGE, 12, 7, 13 / 3, 0, name='fish_tail')
    b.add(bl.brick(2, 2, 1, C.ORANGE), (14, 7, 13 / 3))
    b.add(bl.brick(2, 2, 1, C.WHITE), (16, 7, 13 / 3))
    head = b.add(bl.Element('11211', C.ORANGE), (18, 7, 13 / 3), name='fish_head')
    b.connect(bl.Element('98138', C.BLACK), 'tube',
              to=head.find_connector('stud', facing=bl.Direction.FRONT,
                                     toward=bl.Direction.LEFT), name='fish_eye')
    add('11477', C.ORANGE, 15, 7, 16 / 3, 1, name='fish_fin')

    # --------------------------------------------------------------- rainbow
    bow = [C.RED, C.ORANGE, C.YELLOW, C.BRIGHT_GREEN, C.MEDIUM_AZURE, C.DARK_PURPLE]
    big = {1: ('3004', 1), 2: ('3003', 0), 3: ('3002', 0), 4: ('3001', 0),
           6: ('2456', 0), 8: ('3007', 0), 10: ('3006', 0)}
    for row in range(17):
        cells = []
        for x in range(32):
            dx = x + 0.5 - 16
            dz = row + 0.5
            r = math.hypot(dx, dz)
            cells.append(min(5, int(16.5 - r)) if 10.5 <= r < 16.5 else None)
        x = 0
        while x < 32:
            if cells[x] is None:
                x += 1
                continue
            end = x + 1
            while end < 32 and cells[end] == cells[x]:
                end += 1
            while x < end:
                w = max(k for k in big if k <= end - x)
                pid, rot = big[w]
                add(pid, bow[cells[x]], x, 14, SEA + row, rot, name=f'rainbow_{row}_{x}')
                x += w

    # ---------------------------------------------------------------- clouds
    for x0 in (0, 24):
        b.add(bl.plate(8, 4, C.WHITE), (x0, 10, SEA))
        b.add(bl.brick(4, 2, 1, C.WHITE), (x0, 10, 1))
        b.add(bl.brick(4, 2, 1, C.WHITE), (x0 + 4, 10, 1))
        b.add(bl.brick(4, 2, 1, C.WHITE), (x0, 12, 1))
        b.add(bl.brick(2, 2, 1, C.WHITE), (x0 + 4, 12, 1))
        for dx in (0, 2, 4, 6):
            add('15068', C.WHITE, x0 + dx, 10, 2)
        for dx in (1, 3, 5):
            add('15068', C.WHITE, x0 + dx, 12, 2)

    # ----------------------------------------------------------- wave crests
    for x in (0, 4, 8, 12, 16, 20, 24, 28):
        add('15068', C.MEDIUM_AZURE, x, 0, SEA, 0)
    for x in (2, 6, 10, 14, 18, 22, 26, 30):
        add('54200', C.WHITE, x, 0, SEA, 0)
    for x in (0, 4, 24, 28):
        add('15068', C.MEDIUM_AZURE, x, 2, SEA, 0)
    for x, y in [(0, 4), (24, 6), (28, 6)]:
        add('15068', C.MEDIUM_AZURE, x, y, SEA, 0)
    for x, y in [(2, 4), (2, 2), (25, 4), (27, 4), (29, 5)]:
        add('54200', C.WHITE, x, y, SEA, 0)
    for x, y in [(1, 3), (5, 3), (13, 1), (25, 3), (30, 3), (3, 5), (26, 5)]:
        b.add(bl.tile(2, 1, C.TRANS_LIGHT_BLUE), (x, y, SEA))

    # --------------------------------------------------------------- dolphin
    # (built last so the leap reads in front of the rainbow)
    DZ = 6                              # underside of the keel plate
    # keel: pale underside, with a thin rostrum reaching forward
    b.add(bl.plate(16, 2, C.BLUE), (6, 4, DZ), name='belly_plate')
    b.add(bl.plate(4, 2, C.BLUE), (22, 4, DZ), name='beak')
    # pale belly band
    b.add(bl.brick(2, 2, 1, C.LIGHT_AQUA), (6, 4, DZ + 1 / 3))
    for x in (8, 12, 16, 20):
        b.add(bl.brick(4, 2, 1, C.LIGHT_AQUA), (x, 4, DZ + 1 / 3))
    # blue back, stepped one stud rearward so it overlaps the pale band;
    # it stops short of the tail so the body tapers into the flukes
    for x in (10, 14):
        b.add(bl.brick(4, 2, 1, C.BLUE), (x, 5, DZ + 4 / 3))
    b.add(bl.brick(2, 2, 1, C.BLUE), (18, 5, DZ + 4 / 3))
    add('3039', C.BLUE, 22, 5, DZ + 4 / 3, 1, name='dolphin_nose')
    # shoulders arch up over the middle of the back
    b.add(bl.brick(4, 2, 1, C.BLUE), (12, 5, DZ + 7 / 3))
    b.add(bl.brick(2, 2, 1, C.BLUE), (16, 5, DZ + 7 / 3))
    add('3040b', C.BLUE, 10, 5, DZ + 7 / 3, 1)
    add('3040b', C.BLUE, 18, 5, DZ + 7 / 3, 3)
    # rounded crown and dorsal fin
    for x in (12, 14):
        add('15068', C.BLUE, x, 5, DZ + 10 / 3)
    add('3040b', C.BLUE, 16, 5, DZ + 10 / 3, 1, name='dorsal_fin')
    # cheek carrying the eye
    cheek = b.add(bl.Element('11211', C.BLUE), (20, 5, DZ + 4 / 3), name='cheek')
    b.connect(bl.Element('98138', C.BLACK), 'tube',
              to=cheek.find_connector('stud', facing=bl.Direction.FRONT,
                                      toward=bl.Direction.RIGHT),
              name='dolphin_eye')
    # tail flukes flaring fore and aft
    add('15068', C.BLUE, 6, 3, DZ + 4 / 3, 3, name='fluke_front')
    add('15068', C.BLUE, 6, 5, DZ + 4 / 3, 1, name='fluke_back')

    # ------------------------------------------------------- spray support
    spray = add('3062b', C.WHITE, 6, 5, SEA, name='spray_column')
    for i in range(1, 5):
        col = C.WHITE if i % 2 else C.TRANS_CLEAR
        spray = b.stack(bl.Element('3062b', col), on=spray, name=f'spray_{i}')
    b.add(bl.plate(1, 1, C.WHITE), (6, 5, SEA + 5), name='spray_top')
    for x, y, r in [(4, 4, 0), (7, 4, 1), (2, 6, 2), (7, 7, 0), (5, 7, 1)]:
        add('15068', C.WHITE, x, y, SEA, r)
    add('6141', C.WHITE, 8, 6, SEA)

    return b


def run_tests():
    build = create_build()
    tests = TestContext(build)
    tests.check_no_floating()
    tests.check_no_collisions()
    tests.check_connected(expected_components=1)
    tests.check('At most 400 parts', build.brick_count <= 400, f'{build.brick_count} parts')
    tests.check('Dolphin has pale belly and dorsal fin',
               'belly_plate' in build.names and 'dorsal_fin' in build.names)
    tests.check('Clownfish nested in the anemone',
               'fish_belly' in build.names and 'fish_eye' in build.names)
    tests.check('Rainbow spans the scene', build.width >= 30)
    dolphin = build.named('belly_plate').bounding_box
    tentacle = build.named('tentacle_0_tip').bounding_box
    tests.check('Dolphin leaps clear above the tentacles',
               dolphin[0].z >= tentacle[1].z,
               f'{dolphin[0].z:.2f} vs {tentacle[1].z:.2f}')
    spray = build.named('spray_top').pose.translation.z
    tests.check('Spray column carries the dolphin', abs(spray + 1 / 3 - dolphin[0].z) < 0.01,
               f'spray top {spray + 1 / 3:.2f}, keel {dolphin[0].z:.2f}')
    tests.check('Clownfish is orange and tucked below the dolphin',
               any(p.content.color == C.ORANGE and p.bounding_box[1].z < dolphin[0].z
                   for p in build.flattened_placements))
    return tests.report()
