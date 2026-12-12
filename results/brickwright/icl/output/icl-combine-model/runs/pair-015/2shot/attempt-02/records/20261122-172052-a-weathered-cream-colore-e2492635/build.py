import math
import bricklayer as bl
from brickwright import TestContext

C = bl.Color

PLATES = {1: '3024', 2: '3023', 3: '3623', 4: '3710', 6: '3666',
          8: '3460', 10: '4477', 12: '60479'}
BRICKS = {1: '3005', 2: '3004', 3: '3622', 4: '3010', 6: '3009', 8: '3008', 10: '6111'}

TAN, DTAN, CREAM = C.TAN, C.DARK_TAN, C.WHITE
DG, LG = C.DARK_BLUISH_GRAY, C.LIGHT_BLUISH_GRAY


def p(n, c):
    return bl.Element(PLATES[n], c)


def bk(n, c):
    return bl.Element(BRICKS[n], c)


# --------------------------------------------------------------------------- house
def build_house(b, x0, y0):
    """Weathered cream farmhouse: stone plinth, cream board walls, steep dark roof."""
    W, D = 10, 8
    zb = 1 / 3
    DOOR, GLASS = C.REDDISH_BROWN, C.DARK_BLUE

    b.add_raw(bl.fill_box((x0, y0, 0), (x0 + W, y0 + D, 1 / 3), DG), name='foundation')

    courses = [
        (zb,        'brick', 'A', TAN),
        (zb + 1,    'plate', 'B', DTAN),
        (zb + 4/3,  'brick', 'A', CREAM),
        (zb + 7/3,  'plate', 'B', TAN),
        (zb + 8/3,  'brick', 'A', TAN),
        (zb + 11/3, 'plate', 'B', DTAN),
        (zb + 4,    'brick', 'A', CREAM),
        (zb + 5,    'plate', 'B', TAN),
    ]

    for i, (z, kind, style, col) in enumerate(courses):
        mk = bk if kind == 'brick' else p
        # ---- front elevation (door, then two upper windows)
        if i in (0, 2):
            segs = [(x0, 4, col), (x0 + 4, 2, DOOR), (x0 + 6, 4, col)]
        elif i == 1:
            segs = [(x0 + 1, 3, col), (x0 + 4, 2, DOOR), (x0 + 6, 3, col)]
        elif i in (3, 5, 7):
            segs = [(x0 + 1, 8, col)]
        else:
            segs = [(x0, 1, col), (x0 + 1, 2, GLASS), (x0 + 3, 4, col),
                    (x0 + 7, 2, GLASS), (x0 + 9, 1, col)]
        for sx, ln, cc in segs:
            b.add(mk(ln, cc), (sx, y0 + D - 1, z),
                  name='front_door' if (i == 1 and cc == DOOR) else None)
        # ---- rear wall
        if style == 'A':
            b.add(mk(W, col), (x0, y0, z))
        else:
            b.add(mk(W - 2, col), (x0 + 1, y0, z))
        # ---- side walls (running bond keeps the shell interlocked)
        for sx in (x0, x0 + W - 1):
            if style == 'A':
                b.add(mk(D - 2, col), (sx, y0 + 1, z), rotation=bl.Rotation.DEG_90)
            else:
                b.add(mk(D, col), (sx, y0, z), rotation=bl.Rotation.DEG_90)

    # ---- steep dark gable roof
    zt = zb + 16 / 3
    b.add_raw(bl.fill_slope((x0 - 1, y0 - 1, zt), (x0 + W // 2, y0 + D + 1, zt + 4),
                            toward=bl.Direction.RIGHT, color=DG), name='roof_left')
    b.add_raw(bl.fill_slope((x0 + W // 2, y0 - 1, zt), (x0 + W + 1, y0 + D + 1, zt + 4),
                            toward=bl.Direction.LEFT, color=DG), name='roof_right')

    # ---- front porch: worn deck, two posts, shallow canopy
    px = x0 + 2
    py = y0 + D
    b.add(bl.plate(6, 2, C.DARK_BROWN), (px, py, 0), name='porch')
    b.add(bl.plate(6, 2, C.MEDIUM_NOUGAT), (px, py, 1 / 3))
    for i, bx in enumerate((px, px + 5)):
        b.add(bl.brick(1, 1, 3, C.DARK_BROWN), (bx, py, 2 / 3), name='porch_post_%d' % i)
    b.add(bl.plate(6, 2, C.DARK_BROWN), (px, py, 11 / 3), name='porch_canopy')


# --------------------------------------------------------------------------- windmill
def build_windmill(b, x0, y0):
    b.add(bl.plate(6, 2, DG), (x0, y0, 0), name='wm_base')
    for dy in (0, 1):
        b.add(bl.Element('64448', DG), (x0, y0 + dy, 1 / 3), name='wm_lower_%d' % dy)
    b.add(bl.plate(6, 2, DG), (x0, y0, 16 / 3), name='wm_tie')
    for dy in (0, 1):
        b.add(bl.Element('64448', DG), (x0, y0 + dy, 17 / 3), name='wm_upper_%d' % dy)
    b.add(bl.plate(6, 2, DG), (x0, y0, 32 / 3), name='wm_crown')
    hub = b.add(bl.Element('3700', DG), (x0 + 2, y0, 11), name='wm_hub')
    hole = hub.find_connector('pin_hole')
    axle = b.connect(bl.Element('3706', C.BLACK), 'axle', to=hole, name='wm_axle')
    b.connect(bl.Element('41530', LG), 'axle_hole',
              to=axle.find_connector('axle'),
              target_position=(hole.position.x, y0 + 0.5 - 2.5, hole.position.z),
              name='wm_rotor')
    b.add(bl.plate(6, 1, DG), (x0 + 2, y0 + 1, 11),
          rotation=bl.Rotation.DEG_90, name='wm_boom')
    b.add(bl.Element('3460', LG), (x0 + 2, y0 + 6, 11 + 1 / 3),
          rotation=bl.Rotation.DEG_90, name='wm_vane')


# --------------------------------------------------------------------------- waterspout
def build_funnel(b, cx, cy, z0):
    """Tapered spiral of gray discs stacked on a thin 2x2 tip standing in the water."""
    parts = [
        ('p2', DG), ('b2', LG), ('b2', DG),
        ('p4', LG), ('b2', DG), ('b2', LG), ('p4', LG),
        ('b2', DG), ('b2', LG), ('p6', LG), ('b2', DG), ('p6', LG),
        ('b2', DG), ('p8', LG),
    ]
    ids = {'p2': '4032a', 'b2': '3941', 'p4': '60474', 'p6': '11213', 'p8': '74611'}
    half = {'p2': 1, 'b2': 1, 'p4': 2, 'p6': 3, 'p8': 4}
    z = z0
    for i, (kind, col) in enumerate(parts):
        h = half[kind]
        b.add(bl.Element(ids[kind], col), (cx - h, cy - h, z), name='funnel_%02d' % i)
        z += 1 if kind == 'b2' else 1 / 3
    return z


def build_bands(b):
    """Curved sheets tearing sideways off the funnel wall."""
    spots = [
        ((6, 9, 16/3), bl.Rotation.DEG_0, C.WHITE),
        ((7, 8, 16/3), bl.Rotation.DEG_0, DG),
        ((4, 7, 3), bl.Rotation.DEG_0, LG),
        ((7, 8, 3), bl.Rotation.DEG_0, C.WHITE),
        ((3, 7, 31/3), bl.Rotation.DEG_0, DG),
        ((7, 7, 31/3), bl.Rotation.DEG_0, C.WHITE),
        ((3, 7, 23/3), bl.Rotation.DEG_0, LG),
        ((7, 7, 23/3), bl.Rotation.DEG_90, C.WHITE),
        ((5, 10, 23/3), bl.Rotation.DEG_270, DG),
        ((3, 8, 9), bl.Rotation.DEG_0, C.WHITE),
        ((6, 6, 9), bl.Rotation.DEG_90, LG),
        ((5, 9, 9), bl.Rotation.DEG_0, DG),
    ]
    for i, (pos, rot, col) in enumerate(spots):
        b.add(bl.Element('11477', col), pos, rotation=rot, name='band_%d' % i)


def build_cloud(b, cx, cy, z):
    """Broad anvil of storm cloud sitting on the neck of the funnel."""
    b.add(bl.Element('3941', DG), (cx - 1, cy - 1, z), name='cloud_neck')
    z = z + 1
    b.add(bl.plate(6, 6, DG), (cx - 3, cy - 3, z), name='cloud_core')
    b.add(bl.plate(8, 4, LG), (cx - 5, cy - 6, z + 1 / 3),
          rotation=bl.Rotation.DEG_90, name='cloud_a')        # far left
    b.add(bl.plate(8, 4, DG), (cx - 5, cy + 2, z + 1 / 3),
          rotation=bl.Rotation.DEG_90, name='cloud_b')        # near left
    b.add(bl.plate(6, 4, DG), (cx - 1, cy - 6, z + 1 / 3), name='cloud_c')
    b.add(bl.plate(6, 4, LG), (cx - 1, cy - 2, z + 1 / 3), name='cloud_d')
    b.add(bl.plate(6, 4, DG), (cx - 1, cy + 2, z + 1 / 3), name='cloud_e')
    lumps = [(-4, -5, LG), (-1, -5, DG), (2, -5, C.WHITE), (-4, 1, DG),
             (1, 3, LG), (3, 0, DG), (-5, -2, C.WHITE)]
    for i, (dx, dy, col) in enumerate(lumps):
        if i % 2:
            b.add(bl.plate(2, 2, col), (cx + dx, cy + dy, z + 2 / 3))
        else:
            b.add(bl.Element('4032a', col), (cx + dx, cy + dy, z + 2 / 3))
    for dx, dy, col in [(-4, -5, LG), (1, 3, DG), (-1, -5, C.WHITE)]:
        b.add(bl.Element('3941', col), (cx + dx, cy + dy, z + 1))
    # billowing crown on top of the anvil
    crown = [(2, -5, DG), (-4, 1, LG), (3, 0, DG), (-5, -2, LG)]
    for i, (dx, dy, col) in enumerate(crown):
        if i % 2:
            b.add(bl.Element('4032a', col), (cx + dx, cy + dy, z + 1))
        else:
            b.add(bl.plate(2, 2, col), (cx + dx, cy + dy, z + 1))
    # domed billows riding on top of the anvil
    b.add(bl.Element('60474', LG), (cx - 2, cy - 4, z + 2))
    b.add(bl.Element('60474', DG), (cx + 1, cy + 2, z + 2))
    b.add(bl.Element('4032a', C.WHITE), (cx - 4, cy - 5, z + 2))


# --------------------------------------------------------------------------- shark
def shark():
    """Small gray shark: white belly and jaw, dark open mouth, fins, forked tail."""
    s = bl.LegoBuild()
    G, WH, RD = C.LIGHT_BLUISH_GRAY, C.WHITE, C.DARK_RED
    s.add(bl.plate(6, 4, WH), (-2, -3, 0), rotation=bl.Rotation.DEG_90, name='belly')
    s.add(bl.Element('3023', WH), (-1, -3, 1 / 3), name='jaw')
    s.add(bl.Element('3023', RD), (-1, -2, 1 / 3), name='mouth')
    s.add(bl.brick(2, 2, color=G), (-1, -1, 1 / 3))
    s.add(bl.Element('22890', DG), (-1, 1, 1 / 3), rotation=bl.Rotation.DEG_90, name='ball')
    s.add(bl.plate(6, 2, G), (-1, -3, 4 / 3), rotation=bl.Rotation.DEG_90, name='back')
    s.add(bl.Element('49668', G), (-2, -1, 1 / 3), rotation=bl.Rotation.DEG_270)
    s.add(bl.Element('49668', G), (1, -1, 1 / 3), rotation=bl.Rotation.DEG_90)
    s.add(bl.Element('11477', G), (0, -1, 5 / 3))
    s.add(bl.Element('6141', C.BLACK), (-1, -2, 5 / 3))
    s.add(bl.Element('6141', C.BLACK), (0, -2, 5 / 3))
    s.add(bl.Element('11477', DG), (-1, 1, 5 / 3))
    s.add(bl.Element('11477', DG), (0, 1, 5 / 3))
    return s


# --------------------------------------------------------------------------- scene
def create_build():
    b = bl.LegoBuild()

    # ---------------- flat dry ground with a patch of churning water
    b.add(bl.Element('3857', C.DARK_TAN), (0, 0, 0), name='ground')
    b.add(bl.Element('3036', C.DARK_BLUE), (0, 0, 0), name='water')
    b.add(bl.Element('3036', C.DARK_BLUE), (0, 6, 0))
    b.add(bl.Element('3035', C.DARK_BLUE), (0, 12, 0))
    b.add(bl.Element('3035', C.DARK_BLUE), (8, 0, 0), rotation=bl.Rotation.DEG_90)
    b.add(bl.Element('3035', C.DARK_BLUE), (8, 8, 0), rotation=bl.Rotation.DEG_90)

    # ---------------- surf around the funnel foot
    cx, cy = 6, 8
    seen = set()
    for r, n, off in ((3, 14, 0.0), (4, 18, 0.4), (5, 22, 0.9)):
        for i in range(n):
            a = i * math.tau / n + off
            x = int(round(cx + r * math.cos(a)))
            y = int(round(cy + r * math.sin(a)))
            if (x, y) in seen or not (0 <= x <= 11 and 0 <= y <= 15):
                continue
            if 5 <= x <= 7 and 7 <= y <= 9:
                continue
            seen.add((x, y))
            col = C.WHITE if i % 4 == 0 else (C.MEDIUM_AZURE if i % 2 else C.TRANS_LIGHT_BLUE)
            b.add(bl.Element('6141', col), (x, y, 1 / 3))
    b.add(bl.Element('4032a', C.TRANS_LIGHT_BLUE), (10, 3, 1 / 3))
    b.add(bl.Element('4032a', C.WHITE), (2, 13, 1 / 3))

    # ---------------- dry ground detail
    for x, y, w, col in [(12, 6, 3, TAN), (16, 8, 2, DTAN), (13, 11, 4, TAN),
                         (12, 14, 3, DTAN), (21, 13, 4, TAN), (26, 14, 2, TAN),
                         (30, 3, 2, DTAN), (31, 13, 1, TAN)]:
        b.add(bl.tile(w, 1, col), (x, y, 0))
    for x, y, col in [(19, 6, C.SAND_GREEN), (12, 9, DTAN), (14, 15, TAN),
                      (31, 7, DTAN), (23, 15, C.SAND_GREEN), (17, 12, DTAN)]:
        b.add(bl.Element('6141', col), (x, y, 0))

    # ---------------- farm
    build_house(b, 20, 3)
    build_windmill(b, 13, 3)

    # ---------------- waterspout and storm cap
    ztop = build_funnel(b, cx, cy, 1 / 3)
    build_bands(b)
    build_cloud(b, cx, cy, ztop)

    # ---------------- three ball-jointed sharks bursting out of the funnel
    mounts = [
        ((6, 9, 3), bl.Rotation.DEG_0, dict(angle=180, swing_y=-16, swing_x=-10)),
        ((3, 7, 16 / 3), bl.Rotation.DEG_180, dict(angle=180, swing_y=-14, swing_x=10)),
        ((6, 5, 23 / 3), bl.Rotation.DEG_270, dict(angle=180, swing_y=-12, swing_x=-8)),
    ]
    for i, (pos, rot, mount) in enumerate(mounts):
        socket = b.add(bl.Element('14418', DG), pos, rotation=rot, name='sock_%d' % i)
        fish = shark()
        b.connect(fish, fish.find_connector('towball'),
                  to=socket.find_connector('towball_socket'),
                  mounting=bl.Mounting(**mount), name='shark_%d' % i)

    return b


def run_tests():
    b = create_build()
    tests = TestContext(b)
    tests.check_no_floating()
    tests.check_no_collisions()
    tests.check_connected(expected_components=1)
    tests.check('part budget', b.brick_count <= 400, str(b.brick_count))

    # --- farmhouse
    tests.check('farmhouse with door and porch',
                'front_door' in b.names and 'porch' in b.names
                and 'porch_canopy' in b.names, 'door, deck and canopy present')
    house = b.named('roof_left')
    tests.check('steep dark farmhouse roof',
                house.height >= 3.5 and house.center.z > 6.0,
                'roof rise %.2f, ridge %.2f' % (house.height, house.center.z))

    # --- windmill
    rotor = b.named('wm_rotor')
    tests.check('tall spindly windmill beside the house',
                rotor.center.z > house.center.z + 2.0 and b.named('wm_base').width <= 6,
                'rotor %.2f vs roof %.2f' % (rotor.center.z, house.center.z))

    # --- waterspout
    tests.check('funnel narrows to a thin point',
                b.named('funnel_00').width <= 2.5 and b.named('funnel_13').width >= 8,
                'tip %.1f -> mouth %.1f' % (b.named('funnel_00').width,
                                            b.named('funnel_13').width))
    caps = [b.named(n).bounding_box for n in
            ('cloud_core', 'cloud_a', 'cloud_b', 'cloud_c', 'cloud_d', 'cloud_e')]
    cap_w = max(bb[1].x for bb in caps) - min(bb[0].x for bb in caps)
    cap_z = b.named('cloud_core').center.z
    tests.check('broad storm cap above the funnel',
                cap_w > b.named('funnel_13').width and cap_z > b.named('funnel_13').center.z,
                'cap %.1f wide at %.2f' % (cap_w, cap_z))
    tests.check('churning water at the funnel foot',
                'water' in b.names and b.named('water').center.z < 0.5, 'water surface at ground')

    # --- sharks
    sharks = [b.named('shark_%d' % i) for i in range(3)]
    tests.check('three sharks protrude from the funnel', len(sharks) == 3, 'three ball-jointed sharks')
    zs = sorted(round(s.center.z, 2) for s in sharks)
    tests.check('sharks at three different heights',
                zs[1] - zs[0] > 1.0 and zs[2] - zs[1] > 1.0, str(zs))
    dirs = []
    for s in sharks:
        nose = s.pose.apply(bl.Position(-1.0, -3.0, 1 / 3))
        dirs.append((round(nose.x - s.center.x, 1), round(nose.y - s.center.y, 1)))
    tests.check('sharks tilt in different directions', len(set(dirs)) == 3, str(dirs))
    parts = set()
    for s in sharks:
        parts |= {e.ldraw_id for e in s.content.list_elements()}
    tests.check('sharks show white bellies, fins and open jaws',
                {'3023', '49668', '11477'} <= parts, 'jaw, fins and tail found')
    return tests.report()
