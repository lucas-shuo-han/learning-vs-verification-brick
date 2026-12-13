import bricklayer as bl
from bricklayer import Color, Mounting, Position, Rotation

from brickwright import TestContext

RED = Color.RED
DARK_RED = Color.DARK_RED
WHITE = Color.WHITE
TAN = Color.TAN
DARK_TAN = Color.DARK_TAN
YELLOW = Color.YELLOW
GOLD = Color.PEARL_GOLD
BROWN = Color.REDDISH_BROWN
GRAY = Color.LIGHT_BLUISH_GRAY
DGRAY = Color.DARK_BLUISH_GRAY
BLACK = Color.BLACK

# top of the deck plates: the hull's stud deck is at z=2, one plate above it
DECK = 7.0 / 3.0


def near(geom, ctype, pos, tol=2e-3):
    """Return the connector of a given type at a world position."""
    target = Position(*pos)
    for c in geom.connectors:
        if c.type.name == ctype and (c.position - target).norm() < tol:
            return c
    raise ValueError("no %s connector at %s" % (ctype, pos))


def create_build():
    """Return the finished :class:`bricklayer.LegoBuild`."""
    build = bl.LegoBuild()

    # ------------------------------------------------------------------ hull
    # moulded 16 x 8 boat hull with a pointed bow at -y
    build.add(bl.Element("28535", RED), (-4, -8, 0), name="hull")

    # flat wooden deck laid on the hull's studs
    build.add(bl.plate(2, 2, color=DARK_TAN), (-1, -8, 2), name="deck_bow")
    build.add(bl.plate(4, 2, color=DARK_TAN), (-2, -6, 2))
    build.add(bl.plate(6, 2, color=DARK_TAN), (-3, -4, 2))
    build.add(bl.plate(6, 6, color=DARK_TAN), (-3, -2, 2), name="deck_main")
    build.add(bl.plate(6, 2, color=DARK_TAN), (-3, 4, 2))
    build.add(bl.plate(6, 2, color=DARK_TAN), (-3, 6, 2))
    # red gunwale capping along the hull sides
    build.add(bl.plate(6, 1, color=RED), (3, 0, 2), rotation=Rotation.DEG_90)
    build.add(bl.plate(6, 1, color=RED), (-4, 0, 2), rotation=Rotation.DEG_90)
    build.add(bl.plate(1, 1, color=RED), (3, 7, 2))
    build.add(bl.plate(1, 1, color=RED), (-4, 7, 2))

    # ------------------------------------------------------------- bow / lion
    # neck rising from the foredeck
    build.add(bl.brick(2, 2, color=RED), (-1, -7, DECK))
    build.add(bl.brick(2, 2, color=RED), (-1, -7, DECK + 1))
    build.add(bl.brick(2, 2, color=RED), (-1, -7, DECK + 2))
    neck = build.add(bl.Element("11211", RED), (-1, -7, DECK + 3), name="lion_neck")

    # white mane disc, hanging on the front of the bow
    mane_el = bl.Element("11213", WHITE)
    mane = build.connect(
        mane_el, near(mane_el, "antistud", (-0.5, 0.5, 0.0)),
        to=near(neck, "open_stud", (-0.5, -7.0, 5.916667)),
        name="lion_mane",
    )
    # red lion face
    face_el = bl.Element("60474", RED)
    face = build.connect(
        face_el, near(face_el, "antistud", (0.5, 0.5, 0.0)),
        to=near(mane, "stud", (0.5, -7.4, 5.916667)),
        name="lion_face",
    )
    # tan muzzle
    muzzle_el = bl.Element("4032", TAN)
    muzzle = build.connect(
        muzzle_el, near(muzzle_el, "antistud", (0.5, 0.5, 0.0)),
        to=near(face, "stud", (0.5, -7.8, 5.083333)),
        name="lion_muzzle",
    )
    # eyes and pupils
    for ex in (-1.5, 1.5):
        eye_el = bl.Element("4073", WHITE)
        eye = build.connect(
            eye_el, near(eye_el, "tube", (0, 0, 0)),
            to=near(face, "stud", (ex, -7.8, 5.916667)),
        )
        pupil_el = bl.Element("98138", BLACK)
        build.connect(
            pupil_el, near(pupil_el, "tube", (0, 0, 0)),
            to=near(eye, "stud", (ex, -8.2, 5.916667)),
        )
    # nostrils
    for nx in (-0.5, 0.5):
        nos_el = bl.Element("98138", BLACK)
        build.connect(
            nos_el, near(nos_el, "tube", (0, 0, 0)),
            to=near(muzzle, "stud", (nx, -8.2, 5.083333)),
        )
    # white mane tufts above the face, between the horns
    for tx in (-0.5, 0.5):
        tuft_el = bl.Element("4073", WHITE)
        build.connect(
            tuft_el, near(tuft_el, "tube", (0, 0, 0)),
            to=near(mane, "stud", (tx, -7.4, 7.583333)),
        )
    # scalloped tufts around the sides of the mane
    for tx in (-2.5, 2.5):
        for tz in (5.083333, 5.916667):
            tuft_el = bl.Element("4073", WHITE)
            build.connect(
                tuft_el, near(tuft_el, "tube", (0, 0, 0)),
                to=near(mane, "stud", (tx, -7.4, tz)),
            )
    # crown of the head, carrying the two yellow horns
    crown = build.add(bl.brick(4, 2, color=RED), (-2, -7, 19.0 / 3.0), name="lion_crown")
    for hx in (-1.5, 1.5):
        pad_el = bl.Element("85861", YELLOW)
        pad = build.connect(
            pad_el, near(pad_el, "tube", (0, 0, 0)),
            to=near(crown, "stud", (hx, -6.5, 7.333333)),
        )
        horn_el = bl.Element("53451", YELLOW)
        build.connect(
            horn_el, near(horn_el, "post", (0, -0.4, 0.0)),
            to=near(pad, "open_stud", (hx, -6.5, 7.666667)),
            mounting=Mounting(angle=270 if hx < 0 else 90),
        )

    # ------------------------------------------------------------------ sail
    # wooden mast on the stern deck
    build.add(bl.brick(2, 2, 3, color=BROWN), (-1, 5, DECK), name="mast")
    build.add(bl.brick(2, 2, 3, color=BROWN), (-1, 5, DECK + 3))
    build.add(bl.brick(2, 2, 1, color=BROWN), (-1, 5, DECK + 6))
    build.add(bl.brick(2, 2, 1, color=BROWN), (-1, 5, DECK + 7))
    build.add(bl.plate(2, 2, color=BROWN), (-1, 5, DECK + 8))
    # white square sail at the stern, tapering toward the top
    for i in range(6):
        build.add(bl.brick(6, 1, color=WHITE), (-3, 7, DECK + i))
    for i in range(2):
        build.add(bl.brick(4, 1, color=WHITE), (-2, 7, DECK + 6 + i))
    build.add(bl.plate(4, 1, color=RED), (-2, 7, DECK + 8))

    # ------------------------------------------------------------------ gong
    for i in range(4):
        build.add(bl.brick(1, 1, color=BROWN), (2, 2, DECK + i))
    gong_cap = build.add(
        bl.Element("11211", RED), (2, 2, DECK + 4),
        rotation=Rotation.DEG_270, name="gong_cap",
    )
    gong_el = bl.Element("60474", GOLD)
    build.connect(
        gong_el, near(gong_el, "antistud", (-0.5, -0.5, 0.0)),
        to=near(gong_cap, "open_stud", (2.0, 3.5, 6.916667)),
        name="gong",
    )

    # ----------------------------------------------------------------- dragon
    # feet
    build.add(bl.plate(2, 1, color=RED), (-2, 0, DECK))
    build.add(bl.plate(2, 1, color=RED), (-2, 1, DECK))
    # legs
    build.add(bl.brick(1, 1, color=RED), (-1, 0, 8.0 / 3.0))
    build.add(bl.brick(1, 1, color=RED), (-1, 1, 8.0 / 3.0))
    # slender torso: pale belly at the front (+x), red back
    for layer in range(2):
        z = 11.0 / 3.0 + layer
        build.add(bl.brick(2, 1, color=TAN), (-1, 0, z), rotation=Rotation.DEG_90)
        build.add(bl.brick(2, 1, color=RED), (-2, 0, z), rotation=Rotation.DEG_90)
    # head block
    head = build.add(bl.brick(2, 2, color=RED), (-2, 0, 17.0 / 3.0), name="dragon_head")
    # pale snout and red cheek
    build.add(bl.plate(2, 1, color=TAN), (-1, 0, 20.0 / 3.0), name="dragon_snout")
    build.add(bl.plate(2, 1, color=RED), (-1, 1, 20.0 / 3.0), name="dragon_cheek")
    # long whiskers sweeping from the back of the head
    whisk_clip_el = bl.Element("15712", TAN)
    whisk_clip = build.connect(
        whisk_clip_el, near(whisk_clip_el, "antistud", (0.0, 0.0, 0.0)),
        to=near(head, "stud", (-1.5, 0.5, 6.666667)),
    )
    whisk_el = bl.Element("30374", WHITE)
    build.connect(
        whisk_el, near(whisk_el, "bar", (0.0, 0.0, 1.666667)),
        to=near(whisk_clip, "clip", (-1.5, 0.5, 7.25)),
    )
    # brow with two forward-facing eye studs
    brow = build.add(
        bl.Element("11211", RED), (-1, 0, 7.0), rotation=Rotation.DEG_90,
        name="dragon_brow",
    )
    for ey in (0.5, 1.5):
        eye_el = bl.Element("4073", WHITE)
        eye = build.connect(
            eye_el, near(eye_el, "tube", (0, 0, 0)),
            to=near(brow, "open_stud", (0.0, ey, 7.583333)),
        )
        pupil_el = bl.Element("98138", BLACK)
        build.connect(
            pupil_el, near(pupil_el, "tube", (0, 0, 0)),
            to=near(eye, "stud", (0.4, ey, 7.583333)),
        )
    # forehead plate
    top = build.add(bl.plate(2, 2, color=RED), (-1, 0, 8.0), name="dragon_top")
    # two antlers
    for ay in (0.5, 1.5):
        pad_el = bl.Element("85861", TAN)
        pad = build.connect(
            pad_el, near(pad_el, "tube", (0, 0, 0)),
            to=near(top, "stud", (-0.5, ay, 8.333333)),
        )
        antler_el = bl.Element("53451", TAN)
        build.connect(
            antler_el, near(antler_el, "post", (0, -0.4, 0.0)),
            to=near(pad, "open_stud", (-0.5, ay, 8.666667)),
            mounting=Mounting(angle=270 if ay < 1 else 90),
        )
    # right arm (holds the raised mallet)
    build.add(bl.brick(1, 1, 3, color=RED), (-1, -1, DECK))
    build.add(bl.brick(1, 1, color=RED), (-1, -1, DECK + 3))
    build.add(bl.plate(1, 1, color=RED), (-1, -1, DECK + 4))
    build.add(bl.brick(1, 1, color=BROWN), (-1, -1, DECK + 4 + 1.0 / 3.0))
    build.add(bl.brick(1, 1, color=BROWN), (-1, -1, DECK + 4 + 4.0 / 3.0))
    build.add(bl.brick(2, 1, color=DGRAY), (-2, -1, DECK + 4 + 7.0 / 3.0),
              name="mallet_head")
    build.add(bl.plate(2, 1, color=DGRAY), (-1, -1, DECK + 5 + 7.0 / 3.0))
    # left arm (reaches the gong rim)
    build.add(bl.brick(1, 1, color=RED), (0, 2, DECK))
    build.add(bl.brick(1, 1, color=RED), (0, 2, DECK + 1))
    build.add(bl.plate(1, 1, color=RED), (0, 2, DECK + 2))
    build.add(bl.plate(3, 2, color=RED), (-1, 2, DECK + 2 + 1.0 / 3.0),
              name="left_hand")
    # coiled tail on the deck
    for tx, ty in [(-3, 0), (-3, 1), (-3, 2), (-2, 2), (-2, 3), (-1, 3)]:
        build.add(bl.Element("4073", RED), (tx, ty, DECK))
    build.add(bl.Element("4589", RED), (-1, 3, DECK + 1.0 / 3.0))

    # present the bow (and the lion figurehead) toward the default camera
    model = bl.LegoBuild()
    model.add_raw(build, bl.Pose(rotation=Rotation.DEG_180.matrix))
    return model


def run_tests():
    """Create the build and return a report of which checks passed."""
    build = create_build()
    tests = TestContext(build)
    tests.check_no_floating()
    tests.check_no_collisions()
    tests.check_connected(expected_components=1)
    tests.check("under 400 parts", build.brick_count <= 400)
    tests.check("dragon, boat and rigging assembled", build.brick_count > 70)
    return tests.report()
