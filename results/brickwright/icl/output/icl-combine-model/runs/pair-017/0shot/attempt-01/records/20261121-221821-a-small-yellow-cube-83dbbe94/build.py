import bricklayer as bl

from brickwright import TestContext

YELLOW = bl.Color.YELLOW
DK = bl.Color.DARK_BLUISH_GRAY
LT = bl.Color.LIGHT_BLUISH_GRAY
BLACK = bl.Color.BLACK
SILVER = bl.Color.PEARL_SILVER
CLEAR = bl.Color.TRANS_CLEAR
PINK = bl.Color.BRIGHT_PINK
MAGENTA = bl.Color.MAGENTA

P = bl.PLATE


def z(plates):
    """Plate count -> height in bricks."""
    return plates * P


# ---------------------------------------------------------------------------
# sub-assemblies
# ---------------------------------------------------------------------------

def add_track(b, x0, tag):
    """A black caterpillar track: 2 studs wide, 6 studs long, 2 bricks tall."""
    # tread lugs on the ground, with gaps between them
    for i, y0 in enumerate((-3, -1, 1)):
        b.add(bl.plate(2, 1, BLACK), (x0, y0, 0), name="%s_lug%d" % (tag, i))
    # belt plate
    b.add(bl.plate(6, 2, BLACK), (x0, -3, z(1)), rotation=bl.Rotation.DEG_90,
          name="%s_belt" % tag)
    # sloped front / back of the track housing plus a solid middle
    b.add(bl.slope(2, 2, 1, BLACK), (x0, -3, z(2)), name="%s_frontslope" % tag)
    b.add(bl.brick(2, 2, 1, BLACK), (x0, -1, z(2)), name="%s_mid" % tag)
    b.add(bl.slope(2, 2, 1, BLACK), (x0, 1, z(2)), rotation=bl.Rotation.DEG_180,
          name="%s_backslope" % tag)
    # top of the track (robot rides on this)
    b.add(bl.plate(4, 2, BLACK), (x0, -2, z(5)), rotation=bl.Rotation.DEG_90,
          name="%s_top" % tag)


def add_arm(b, x0, boom_x, tag):
    """A metal arm: shoulder post, forward boom, long forearm, hand on the lamp rim."""
    # shoulder post standing on the top edge of the body
    b.add(bl.brick(1, 1, 1, LT), (x0, -2, z(16)), name="%s_shoulder" % tag)
    # boom reaching forward over the lamp (smooth metal beam)
    b.add(bl.tile(6, 2, LT), (boom_x, -7, z(19)), rotation=bl.Rotation.DEG_90,
          name="%s_boom" % tag)
    # forearm hanging down at the front end of the boom
    b.add(bl.brick(1, 1, 1, LT), (x0, -7, z(16)), name="%s_fore1" % tag)
    b.add(bl.brick(1, 1, 1, LT), (x0, -7, z(13)), name="%s_fore2" % tag)
    b.add(bl.brick(1, 1, 1, LT), (x0, -7, z(10)), name="%s_fore3" % tag)
    # metal hand resting on the lamp rim (palm brick plus a finger plate)
    b.add(bl.brick(1, 1, 1, SILVER), (x0, -7, z(7)), name="%s_hand" % tag)
    b.add(bl.Element("6141", SILVER), (x0, -8, z(7)), name="%s_finger" % tag)


def add_lava_lamp(b, cx, cy):
    """Gray flared base, narrow waist, tall clear chamber with pink blobs, gray cap."""
    # wide flared base straight on the ground
    b.add(bl.Element("3943b", LT), (cx - 2, cy - 2, 0), name="lamp_cone")
    # rim / shoulder of the base (a ledge the metal hands rest on)
    b.add(bl.Element("60474", LT), (cx - 2, cy - 2, z(6)), name="lamp_rim")
    # narrow waist
    b.add(bl.Element("3941", DK), (cx - 1, cy - 1, z(7)), name="lamp_waist")

    # transparent chamber: 2x2 cylinder of round bricks with pink blobs inside
    b.add(bl.Element("4032a", CLEAR), (cx - 1, cy - 1, z(10)), name="lamp_ring0")

    cells = {
        "fl": (cx - 1, cy - 1),   # front-right
        "fr": (cx, cy - 1),       # front-left
        "bl": (cx - 1, cy),       # back-right
        "br": (cx, cy),           # back-left
    }
    pink = {
        0: {"fr": PINK},
        1: {"fl": PINK, "br": MAGENTA},
        2: {"bl": PINK},
    }
    heights = (11, 15, 19)
    for level, zpl in enumerate(heights):
        for cell, (x, y) in cells.items():
            col = pink.get(level, {}).get(cell, CLEAR)
            b.add(bl.Element("3062b", col), (x, y, z(zpl)),
                  name="lamp_g%d_%s" % (level, cell))
        if level < 2:
            b.add(bl.Element("4032a", CLEAR), (cx - 1, cy - 1, z(zpl + 3)),
                  name="lamp_ring%d" % (level + 1))

    # gray cap: flat lid plate and tile
    b.add(bl.Element("4032a", LT), (cx - 1, cy - 1, z(22)), name="lamp_lid")
    b.add(bl.Element("14769", LT), (cx - 1, cy - 1, z(23)), name="lamp_cap")


def add_eye(b, stud, tag):
    """A binocular eye: dark goggle rim, clear tube and a dark lens."""
    rim = b.connect(bl.Element("6141", DK), "antistud", to=stud,
                    name="eye_rim_%s" % tag)
    tube = b.connect(bl.Element("3062b", CLEAR), "tube",
                     to=rim.find_connector("stud"),
                     name="eye_tube_%s" % tag)
    b.connect(bl.Element("98138", BLACK), "antistud",
              to=tube.find_connector("open_stud"), name="eye_lens_%s" % tag)
    return tube


# ---------------------------------------------------------------------------

def create_build():
    b = bl.LegoBuild()

    # --- chassis + tracks ---------------------------------------------------
    add_track(b, -3, "track_left")
    add_track(b, 1, "track_right")
    b.add(bl.plate(6, 4, LT), (-3, -2, z(6)), name="chassis")

    # --- yellow cube body ---------------------------------------------------
    b.add(bl.brick(4, 2, 1, YELLOW), (-2, -2, z(7)), name="body_low_front")
    b.add(bl.brick(4, 2, 1, YELLOW), (-2, 0, z(7)), name="body_low_back")

    b.add(bl.Element("2877", BLACK), (-2, -2, z(10)), name="body_grille_r")
    b.add(bl.Element("2877", BLACK), (0, -2, z(10)), name="body_grille_l")
    b.add(bl.brick(4, 2, 1, DK), (-2, -1, z(10)), name="body_band_mid")
    b.add(bl.brick(4, 1, 1, DK), (-2, 1, z(10)), name="body_band_back")

    b.add(bl.brick(4, 2, 1, YELLOW), (-2, -2, z(13)), name="body_top_front")
    b.add(bl.brick(4, 2, 1, YELLOW), (-2, 0, z(13)), name="body_top_back")
    # service hatch on the back of the body top
    b.add(bl.Element("14769", DK), (-1, 0, z(16)), name="body_hatch")

    # --- head with binocular eyes ------------------------------------------
    b.add(bl.brick(2, 2, 1, DK), (-1, -2, z(16)), name="neck")
    head = b.add(bl.Element("11211", BLACK), (-1, -2, z(19)), name="head_visor")
    b.add(bl.brick(2, 1, 1, YELLOW), (-1, -1, z(19)), name="head_back")
    b.add(bl.slope(2, 2, 1, YELLOW), (-1, -2, z(22)), rotation=bl.Rotation.DEG_180,
          name="head_brow")

    eye_studs = [c for c in head.find_connectors("open_stud")]
    eye_studs.sort(key=lambda c: c.position.x)
    for i, s in enumerate(eye_studs):
        add_eye(b, s, "r%d" % i)

    # --- arms ---------------------------------------------------------------
    add_arm(b, 1, 1, "arm_right")
    add_arm(b, -2, -3, "arm_left")

    # --- lava lamp ----------------------------------------------------------
    add_lava_lamp(b, 0, -7)

    return b


def run_tests():
    build = create_build()
    tests = TestContext(build)
    tests.check_no_floating()
    tests.check_no_collisions()
    tests.check_connected(expected_components=1)
    tests.check("under 400 parts", build.brick_count <= 400,
                "parts=%d" % build.brick_count)

    elems = build.list_elements()

    def count(**kw):
        total = 0
        for e, n in elems.items():
            if all(getattr(e, k) == v for k, v in kw.items()):
                total += n
        return total

    yellow = count(color=bl.Color.YELLOW)
    black = count(color=bl.Color.BLACK)
    clear = count(color=bl.Color.TRANS_CLEAR)
    silver = count(color=SILVER)
    lenses = count(ldraw_id="98138", color=bl.Color.BLACK)

    tests.check("yellow cube body", yellow >= 6, "yellow parts=%d" % yellow)
    tests.check("black caterpillar tracks", black >= 14,
                "black parts=%d" % black)
    tests.check("transparent lava chamber", clear >= 8,
                "trans-clear parts=%d" % clear)
    tests.check("two binocular eye lenses", lenses == 2, "lenses=%d" % lenses)
    tests.check("metal hands", silver >= 4, "pearl silver parts=%d" % silver)

    # pink blobs must sit at different heights inside the chamber
    blob_heights = set()
    for p in build.flattened_placements:
        if p.content.color in (bl.Color.BRIGHT_PINK, bl.Color.MAGENTA):
            blob_heights.add(round(p.bounding_box[0].z, 2))
    tests.check("pink blobs at different heights", len(blob_heights) >= 3,
                "heights=%s" % sorted(blob_heights))

    # lamp proportions: wide flared base, narrow waist, gray cap on top
    base = build.named("lamp_cone")
    waist = build.named("lamp_waist")
    cap = build.named("lamp_cap")
    tests.check("wide flared base", base.width >= 3.9,
                "base width=%.2f" % base.width)
    tests.check("narrow waist", waist.width < base.width - 1.0,
                "waist width=%.2f" % waist.width)
    tests.check("gray cap above the chamber",
                cap.bounding_box[1].z > 7.0 and cap.content.color == LT,
                "cap top z=%.2f" % cap.bounding_box[1].z)
    return tests.report()
