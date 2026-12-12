import bricklayer as bl

from brickwright import TestContext

# ---------------------------------------------------------------- palette ----
PINK = bl.Color.BRIGHT_PINK
DPINK = bl.Color.DARK_PINK
TEAL = bl.Color.DARK_TURQUOISE
SKIN = bl.Color.LIGHT_NOUGAT
BLUE = bl.Color.BLUE
WHITE = bl.Color.WHITE
DOUGH = bl.Color.MEDIUM_NOUGAT
GREY = bl.Color.DARK_BLUISH_GRAY
LGREY = bl.Color.LIGHT_BLUISH_GRAY
HAIR = bl.Color.DARK_BROWN
BLACK = bl.Color.BLACK
RED = bl.Color.RED

SHOP_TOP = 19 / 3          # top of the shop walls (roof plates sit here)
ROOF_TOP = 20 / 3          # shop roof surface / mascot's feet
MOD = 16 / 3               # one tower module: five bricks plus a tie plate
ZD = 1 / 3 + 6 * MOD       # underside of the laboratory deck  (97/3)
ZW = ZD + 1 / 3            # laboratory wall base
ZR = ZW + 5                # laboratory roof plates


def create_build():
    """Doughnut shop + rooftop mascot + slender tower + wrench-jaw lab."""
    b = bl.LegoBuild()

    def add(el, x, y, z, rot=bl.Rotation.DEG_0, name=None):
        return b.add(el, (x, y, z), rotation=rot, name=name)

    def br(w, d, h, c, x, y, z, rot=bl.Rotation.DEG_0, name=None):
        return add(bl.brick(w, d, h, color=c), x, y, z, rot, name)

    def pl(w, d, c, x, y, z, rot=bl.Rotation.DEG_0, name=None):
        return add(bl.plate(w, d, color=c), x, y, z, rot, name)

    def tl(w, d, c, x, y, z, rot=bl.Rotation.DEG_0, name=None):
        return add(bl.tile(w, d, color=c), x, y, z, rot, name)

    def bx(a, c, color):
        b.add_raw(bl.fill_box(a, c, color))

    # ============================================ doughnut shop, ground floor
    # The shop wraps a ring of floor around the tower core (x 4..10, y 3..9).
    pl(14, 6, GREY, 0, 0, 0)
    pl(14, 2, GREY, 0, 6, 0)
    pl(14, 2, GREY, 0, 8, 0)

    # --- street front: two broad serving bays and a central entrance -------
    br(6, 1, 1, WHITE, 0, 0, 1 / 3)      # kick panel under left bay
    br(6, 1, 1, WHITE, 8, 0, 1 / 3)      # kick panel under right bay
    for x in (0, 5, 8, 13):              # corner piers and slim mullions
        br(1, 1, 1, PINK, x, 0, 4 / 3)
        br(1, 1, 1, PINK, x, 0, 7 / 3)
    br(6, 1, 1, TEAL, 0, 0, 10 / 3)      # glazed transom band
    br(8, 1, 1, TEAL, 6, 0, 10 / 3)
    br(6, 1, 1, TEAL, 0, 0, 13 / 3)      # teal sign band
    br(8, 1, 1, TEAL, 6, 0, 13 / 3)
    br(6, 1, 1, PINK, 0, 0, 16 / 3)      # pink fascia
    br(8, 1, 1, PINK, 6, 0, 16 / 3)

    # --- side and back walls of the kiosk ---------------------------------
    bx((0, 1, 1 / 3), (1, 10, SHOP_TOP), PINK)
    bx((13, 1, 1 / 3), (14, 10, SHOP_TOP), PINK)
    bx((1, 9, 1 / 3), (13, 10, SHOP_TOP), PINK)

    # --- roof ledge, open over the tower core ----------------------------
    pl(14, 2, LGREY, 0, 0, SHOP_TOP)
    pl(4, 1, LGREY, 0, 2, SHOP_TOP)
    pl(6, 1, LGREY, 4, 2, SHOP_TOP)
    pl(4, 1, LGREY, 10, 2, SHOP_TOP)
    pl(4, 4, LGREY, 0, 3, SHOP_TOP)
    pl(4, 2, LGREY, 0, 7, SHOP_TOP)
    pl(4, 1, LGREY, 0, 9, SHOP_TOP)
    pl(4, 4, LGREY, 10, 3, SHOP_TOP)
    pl(4, 2, LGREY, 10, 7, SHOP_TOP)
    pl(4, 1, LGREY, 10, 9, SHOP_TOP)
    pl(6, 1, LGREY, 4, 9, SHOP_TOP)

    # --- serving counters, doughnut trays, threshold ----------------------
    for x0 in (2, 9):
        br(3, 2, 1, WHITE, x0, 1, 1 / 3)
        tl(3, 1, LGREY, x0, 1, 4 / 3)
        for i, col in enumerate((PINK, DOUGH, WHITE)):
            add(bl.Element("98138", col), x0 + i, 2, 4 / 3)
    tl(2, 1, DPINK, 6, 0, 1 / 3)          # entrance mat

    # --- projecting cornice and striped awning above the shopfront --------
    pl(14, 2, WHITE, 0, -1, ROOF_TOP)
    for i, x in enumerate(range(0, 14, 2)):
        tl(2, 1, RED if i % 2 == 0 else WHITE, x, -1, ROOF_TOP + 1 / 3)

    # ================================================== rooftop mascot, boy
    br(2, 2, 1, BLACK, 5, 1, ROOF_TOP)                 # boots
    br(2, 2, 1, BLACK, 7, 1, ROOF_TOP)
    br(2, 2, 3, BLUE, 5, 1, ROOF_TOP + 1)              # trouser legs
    br(2, 2, 3, BLUE, 7, 1, ROOF_TOP + 1)
    pl(6, 2, BLUE, 4, 1, ROOF_TOP + 4)                 # hips

    for i in range(3):                                 # torso: shirt + overalls
        z = ROOF_TOP + 13 / 3 + i
        br(6, 1, 1, WHITE, 4, 2, z)
        br(4, 1, 1, BLUE, 5, 1, z)
    br(1, 1, 3, WHITE, 4, 1, ROOF_TOP + 13 / 3)
    br(1, 1, 3, WHITE, 9, 1, ROOF_TOP + 13 / 3)

    br(2, 2, 1, WHITE, 2, 1, ROOF_TOP + 19 / 3)        # relaxed left arm
    br(2, 2, 1, SKIN, 2, 1, ROOF_TOP + 16 / 3)
    br(2, 2, 1, SKIN, 2, 1, ROOF_TOP + 13 / 3)
    pl(10, 2, WHITE, 2, 1, ROOF_TOP + 22 / 3)          # shoulder yoke

    br(2, 2, 1, WHITE, 10, 1, ROOF_TOP + 19 / 3)       # raised right arm
    br(2, 2, 1, WHITE, 10, 1, ROOF_TOP + 23 / 3)
    br(2, 2, 1, SKIN, 10, 1, ROOF_TOP + 26 / 3)
    br(2, 2, 1, SKIN, 10, 1, ROOF_TOP + 29 / 3)

    # --- head: solid back, SNOT front carrying eyes and a broad grin ------
    for i in range(3):
        br(6, 1, 1, SKIN, 4, 2, ROOF_TOP + 23 / 3 + i,
           name="boy_head" if i == 2 else None)
    face = {}
    for i in range(3):                                 # 0 = mouth, 2 = brow
        z = ROOF_TOP + 23 / 3 + i
        if i == 0:
            face[i] = [add(bl.Element("11211", SKIN), 4, 1, z),
                       add(bl.Element("11211", SKIN), 6, 1, z),
                       add(bl.Element("11211", SKIN), 8, 1, z)]
        elif i == 1:
            face[i] = [add(bl.Element("11211", SKIN), 4, 1, z),
                       add(bl.Element("11211", SKIN), 8, 1, z)]
            br(2, 1, 1, SKIN, 6, 1, z)
        else:
            for x in (4, 6, 8):
                br(2, 1, 1, SKIN, x, 1, z)

    def face_stud(block, toward, tile_el):
        target = block.find_connector("stud", facing=bl.Direction.FRONT,
                                      toward=(toward, 0, 0))
        src = tile_el.find_connector("antistud", toward=target.position)
        return b.connect(tile_el, src, to=target)

    for x in (5.5, 6.5, 7.5, 8.5):                     # wide grin
        blk = face[0][0] if x < 6 else (face[0][1] if x < 8 else face[0][2])
        face_stud(blk, x, bl.tile(1, 1, color=BLACK))
    face_stud(face[1][0], 5.5, bl.tile(1, 1, color=BLACK))          # eye
    face_stud(face[1][1], 8.5, bl.tile(1, 1, color=BLACK))          # eye

    # --- sculpted quiff ---------------------------------------------------
    pl(6, 2, HAIR, 4, 0, ROOF_TOP + 32 / 3)
    for x in (4, 6, 8):
        add(bl.Element("15068", HAIR), x, 0, ROOF_TOP + 33 / 3)

    # --- wrist, hand and the enormous doughnut ----------------------------
    br(2, 2, 1, SKIN, 10, 1, ROOF_TOP + 32 / 3)        # forearm, above shoulder
    pl(2, 2, SKIN, 10, 1, ROOF_TOP + 35 / 3)
    pl(2, 2, SKIN, 10, 1, ROOF_TOP + 36 / 3)
    pl(2, 2, SKIN, 10, 1, ROOF_TOP + 37 / 3)
    pl(2, 2, SKIN, 10, 1, ROOF_TOP + 38 / 3)
    pl(4, 2, SKIN, 7, 1, ROOF_TOP + 39 / 3)            # arm reaching overhead
    hand = pl(2, 2, SKIN, 7, 0, ROOF_TOP + 40 / 3, name="raised_hand")

    rb = ROOF_TOP + 41 / 3                             # doughnut base course
    rows = [[(5, 4)], [(3, 8)], [(2, 3), (9, 3)], [(1, 4), (9, 4)],
            [(1, 4), (9, 4)], [(2, 3), (9, 3)], [(3, 8)], [(5, 4)]]
    for i, runs in enumerate(rows):
        col = DOUGH if i < 2 else PINK
        for x, w in runs:
            br(w, 2, 1, col, x, 0, rb + i, name="doughnut" if i == 0 else None)

    # ==================================== slender tower with glazed strips
    def tower_module(z):
        # front and back faces: pink / blue-green / pink
        for y in (3, 8):
            add(bl.Element("2454b", PINK), 4, y, z)
            add(bl.Element("2454b", TEAL), 6, y, z)
            add(bl.Element("2454b", PINK), 8, y, z)
        # side faces: blue-green strip between pink returns
        for x in (4, 9):
            add(bl.Element("2453b", PINK), x, 4, z)
            add(bl.Element("2454b", TEAL), x, 5, z, bl.Rotation.DEG_90)
            add(bl.Element("2453b", PINK), x, 7, z)

    for k in range(6):
        z = 1 / 3 + k * MOD
        tower_module(z)
        pl(6, 6, PINK, 4, 3, z + 5, name="tie_%d" % k)

    # ================================= enormous angular laboratory (top)
    pl(16, 6, PINK, -1, 0, ZD, name="lab_deck")
    pl(16, 6, PINK, -1, 6, ZD)

    # chamfered, angular underside where the laboratory oversails the shaft
    for x in range(-1, 15, 2):
        add(bl.inverted_slope(2, 2, 1, color=PINK), x, 0, ZD - 1)
    for x, rot in ((-1, bl.Rotation.DEG_90), (13, bl.Rotation.DEG_270)):
        for y in range(2, 12, 2):
            add(bl.inverted_slope(2, 2, 1, color=PINK), x, y, ZD - 1, rot)

    for i in range(5):
        z = ZW + i
        c = TEAL if i in (1, 2) else PINK
        bx((-1, 0, z), (0, 12, z + 1), c)          # left flank
        bx((14, 0, z), (15, 12, z + 1), c)         # right flank
        bx((0, 11, z), (14, 12, z + 1), c)         # back wall
        bx((0, 0, z), (5, 1, z + 1), c)            # jaw, street side
        bx((9, 0, z), (14, 1, z + 1), c)
        bx((4, 1, z), (5, 7, z + 1), c)            # inner face of left jaw
        bx((9, 1, z), (10, 7, z + 1), c)           # inner face of right jaw
        bx((5, 6, z), (9, 7, z + 1), c)            # throat of the notch

    pl(6, 6, PINK, -1, 0, ZR, name="lab_roof_l")
    pl(6, 6, PINK, 9, 0, ZR, name="lab_roof_r")
    pl(16, 6, PINK, -1, 6, ZR, name="lab_roof_b")

    # angular roof-edge wedges: front eaves and the two jaw chamfers
    add(bl.slope(6, 2, 1, color=PINK), -1, 0, ZR + 1 / 3)
    add(bl.slope(6, 2, 1, color=PINK), 9, 0, ZR + 1 / 3)
    add(bl.slope(4, 2, 1, color=PINK), 3, 2, ZR + 1 / 3, bl.Rotation.DEG_90)
    add(bl.slope(4, 2, 1, color=PINK), 9, 2, ZR + 1 / 3, bl.Rotation.DEG_270)

    # raised plant room tucked behind the left jaw
    bx((3, 7, ZR + 1 / 3), (11, 10, ZR + 4 / 3), TEAL)
    for x in (4, 8):
        add(bl.Element("98138", LGREY), x, 8, ZR + 4 / 3)
    for x in (-1, 13):
        tl(2, 2, LGREY, x, 3, ZR + 1 / 3)

    return b


def run_tests():
    build = create_build()
    tests = TestContext(build)
    tests.check_no_floating()
    tests.check_no_collisions()
    tests.check_connected(expected_components=1)

    leaves = build.flattened_placements

    tests.check("under 400 parts", build.brick_count <= 400,
                "%d parts" % build.brick_count)

    def clear(x0, x1, y0, y1, z0, z1):
        for p in leaves:
            a, c = p.bounding_box
            if (a.x < x1 - 1e-6 and c.x > x0 + 1e-6 and
                    a.y < y1 - 1e-6 and c.y > y0 + 1e-6 and
                    a.z < z1 - 1e-6 and c.z > z0 + 1e-6):
                return False
        return True

    tests.check("broad serving windows", clear(1.05, 4.95, 0, 1, 5 / 3, 10 / 3 - 0.1) and
                clear(9.05, 12.95, 0, 1, 5 / 3, 10 / 3 - 0.1),
                "both street bays are wide open above their counters")
    boy = build.named("boy_head")
    hand = build.named("raised_hand")
    tests.check("mascot dwarfs the shop", boy.center.z > ROOF_TOP + 7,
                "head at z=%.1f over a %.2f-tall shop" % (boy.center.z, ROOF_TOP))
    tests.check("arm raised with doughnut overhead", hand.center.z > boy.bounding_box[1].z,
                "hand at z=%.2f, head top %.2f" % (hand.center.z, boy.bounding_box[1].z))
    rb = ROOF_TOP + 41 / 3
    ring = [p for p in leaves if p.bounding_box[0].z >= rb - 1e-6 and
            p.bounding_box[1].y <= 2.1 and p.bounding_box[1].z <= rb + 9]
    wide = max(p.bounding_box[1].x for p in ring) - min(p.bounding_box[0].x for p in ring)
    high = max(p.bounding_box[1].z for p in ring) - rb
    tests.check("giant ring doughnut", wide >= 10 and high >= 7.5,
                "%.0f-stud-wide ring standing %.1f bricks tall" % (wide, high))
    tests.check("open doughnut hole", clear(5.4, 8.6, 0.4, 1.6, rb + 2.4, rb + 5.6),
                "the ring's centre is void")
    deck = build.named("lab_deck")
    tower = build.named("tie_5")
    tests.check("laboratory dwarfs the shaft", deck.width >= 16 and tower.width <= 6,
                "%.0f-stud lab on a %.0f-stud shaft" % (deck.width, tower.width))
    tests.check("open wrench-jaw notch",
                clear(5.05, 8.95, 0.05, 5.95, ZW + 0.25, ZR + 1.5),
                "the notch is open to the street and the sky")
    glass = [p for p in leaves if p.content.color == TEAL]
    tests.check("blue-green tower strips", len(glass) >= 30,
                "%d blue-green glazing elements" % len(glass))
    return tests.report()
