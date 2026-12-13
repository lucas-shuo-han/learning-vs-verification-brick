import bricklayer as bl

from brickwright import TestContext

C = bl.Color
R = bl.Rotation

# ---------------------------------------------------------------------------
# A pelican riding a red unicycle, with a bright green frog standing on the
# same base looking up at the rider.
#
# Layout (studs):
#   base        x 0..20, y 2..10, two plate layers
#   unicycle    around x 7, wheel plane at x = 7 (wheel rolls along y)
#   frog        x 15..19, y 3..9, facing -x (towards the rider)
# ---------------------------------------------------------------------------

HUB = bl.Position(6.6, 6, 3.25)   # unicycle wheel hub (pin hole of the rim)


def _frog():
    """Bright green frog, built facing -y in its own frame."""
    f = bl.LegoBuild()
    G, L = C.BRIGHT_GREEN, C.LIME

    def br(w, d, c, x, y, z, rot=R.DEG_0, name=None):
        return f.add(bl.brick(w, d, color=c), (x, y, z), rotation=rot, name=name)

    def pl(w, d, c, x, y, z, rot=R.DEG_0, name=None):
        return f.add(bl.plate(w, d, color=c), (x, y, z), rotation=rot, name=name)

    # webbed feet, toes pointing forward
    pl(2, 2, G, 0, 0, 0, name="foot_l")
    pl(2, 2, G, 4, 0, 0, name="foot_r")
    # short legs and haunches
    br(2, 2, G, 0, 1, 1 / 3)
    br(2, 2, G, 4, 1, 1 / 3)
    br(2, 2, G, 0, 1, 4 / 3)
    br(2, 2, G, 4, 1, 4 / 3)
    # body: green with a lime band
    br(6, 2, G, 0, 1, 7 / 3)
    br(6, 2, L, 0, 1, 10 / 3)
    pl(6, 2, G, 0, 1, 13 / 3)
    # broad smiling mouth: lower jaw, dark mouth line, overhanging upper lip
    pl(6, 2, G, 0, 0, 14 / 3, name="jaw")
    pl(6, 1, C.BLACK, 0, 0, 5, name="mouth")
    pl(6, 1, G, 0, 1, 5)
    pl(6, 2, G, 0, 0, 16 / 3, name="upper_lip")
    pl(6, 2, G, 0, 1, 17 / 3, name="crown")
    # raised eyes: white discs with dark pupils facing forward
    for i, x in enumerate((1, 4)):
        f.add(bl.brick(1, 1, color=G), (x, 1, 6))
        mount = f.add(bl.Element("87087", G), (x, 1, 7))
        disc = f.connect(
            bl.Element("18674", C.WHITE),
            "tube",
            to=mount.find_connector("open_stud"),
            target_rotation=bl.rotation_about(bl.Vec3(1, 0, 0), 90),
            name="eye_%d" % i,
        )
        f.connect(bl.Element("98138", C.BLACK), "tube",
                  to=disc.find_connector("open_stud"), name="pupil_%d" % i)
    return f


def create_build():
    b = bl.LegoBuild()

    def add(part, x, y, z, rot=R.DEG_0, name=None):
        return b.add(part, (x, y, z), rotation=rot, name=name)

    def brick(w, d, c, x, y, z, rot=R.DEG_0, name=None):
        return add(bl.brick(w, d, color=c), x, y, z, rot, name)

    def plate(w, d, c, x, y, z, rot=R.DEG_0, name=None):
        return add(bl.plate(w, d, color=c), x, y, z, rot, name)

    def tile(w, d, c, x, y, z, rot=R.DEG_0, name=None):
        return add(bl.tile(w, d, color=c), x, y, z, rot, name)

    # ---------------- base (two interlocked plate layers) ----------------
    plate(16, 8, C.DARK_BLUISH_GRAY, 0, 2, 0)
    plate(4, 4, C.DARK_BLUISH_GRAY, 16, 2, 0)
    plate(4, 4, C.DARK_BLUISH_GRAY, 16, 6, 0)
    plate(16, 8, C.DARK_TAN, 4, 2, 1 / 3)
    plate(4, 4, C.DARK_TAN, 0, 2, 1 / 3)
    plate(4, 4, C.DARK_TAN, 0, 6, 1 / 3)
    # landing pad the single wheel touches down on
    tile(2, 2, C.LIGHT_BLUISH_GRAY, 6, 5, 2 / 3, name="pad")
    tile(2, 2, C.LIGHT_BLUISH_GRAY, 6, 7, 2 / 3)

    # ---------------- discreet clear braces holding the frame ----------
    for x in (5, 8):
        brick(2, 1, C.TRANS_CLEAR, x, 5, 2 / 3, R.DEG_90, name="brace_%d_a" % x)
        brick(2, 1, C.TRANS_CLEAR, x, 5, 5 / 3, R.DEG_90, name="brace_%d_b" % x)

    # ---------------- red unicycle frame ----------------
    for x in (5, 8):
        add(bl.Element("3700", C.RED), x, 5, 8 / 3, R.DEG_90, name="fork_%d" % x)
        brick(2, 1, C.RED, x, 5, 11 / 3, R.DEG_90)
        brick(2, 1, C.RED, x, 5, 14 / 3, R.DEG_90)
    plate(4, 2, C.RED, 5, 5, 17 / 3, name="crown")
    brick(2, 2, C.RED, 6, 5, 6, name="seatpost")
    plate(4, 2, C.BLACK, 5, 5, 7, name="saddle")

    # ---------------- single black wheel on a through pin ----------------
    wheel_pose = bl.Pose(R.DEG_90.matrix, HUB)
    b.add_raw(bl.Element("2695", C.LIGHT_BLUISH_GRAY), wheel_pose, name="rim")
    b.add_raw(bl.Element("2696", C.BLACK), wheel_pose, name="tyre")
    b.add_raw(bl.Element("3673", C.DARK_BLUISH_GRAY),
              bl.Pose(translation=bl.Position(6.05, 6, 3.25)), name="hub_pin")

    # ---------------- pelican: feet on opposite pedals, then long legs ---
    # left pedal forward, right pedal back
    plate(2, 2, C.BLACK, 3, 3, 10 / 3, name="pedal_l")
    plate(3, 2, C.ORANGE, 2, 3, 11 / 3, name="foot_l")
    plate(2, 2, C.BLACK, 9, 7, 10 / 3, name="pedal_r")
    plate(3, 2, C.ORANGE, 8, 7, 11 / 3, name="foot_r")

    # slender bird legs: left one straight down, right one bent forward
    for z in (4, 5, 6):
        brick(2, 1, C.ORANGE, 4, 3, z, R.DEG_90)
    plate(2, 1, C.ORANGE, 4, 3, 7, R.DEG_90)
    brick(2, 1, C.ORANGE, 9, 7, 4, R.DEG_90)
    brick(2, 1, C.ORANGE, 9, 6, 5, R.DEG_90)
    brick(2, 1, C.ORANGE, 9, 5, 6, R.DEG_90)
    plate(2, 1, C.ORANGE, 9, 5, 7, R.DEG_90)

    # ---------------- pelican body ----------------
    brick(6, 2, C.WHITE, 4, 3, 22 / 3)
    brick(6, 2, C.WHITE, 4, 5, 22 / 3)
    add(bl.slope(6, 2, 1, C.WHITE), 4, 3, 25 / 3, R.DEG_0)   # rounded breast
    brick(6, 2, C.WHITE, 4, 5, 25 / 3)
    plate(6, 4, C.WHITE, 4, 3, 28 / 3, name="back")

    # dark tipped tail
    plate(6, 2, C.WHITE, 4, 6, 29 / 3)
    tile(6, 1, C.BLACK, 4, 7, 10, name="tail")

    # wings spread sideways for balance
    plate(6, 2, C.WHITE, 1, 4, 29 / 3, name="wing_l")
    plate(6, 2, C.WHITE, 7, 4, 29 / 3, name="wing_r")
    add(bl.slope(2, 2, 1, C.WHITE), 1, 4, 10, R.DEG_270)
    add(bl.slope(2, 2, 1, C.WHITE), 11, 4, 10, R.DEG_90)
    # thicker coverts near the body, tapering out to the primaries
    plate(4, 2, C.WHITE, 3, 4, 10)
    plate(4, 2, C.WHITE, 7, 4, 10)

    # ---------------- neck and head ----------------
    brick(2, 2, C.WHITE, 6, 2, 29 / 3)
    brick(2, 2, C.WHITE, 6, 2, 32 / 3)
    brick(2, 2, C.WHITE, 6, 1, 35 / 3)
    brick(2, 2, C.WHITE, 6, 0, 38 / 3, name="head")
    brick(2, 1, C.WHITE, 6, 2, 38 / 3)
    plate(2, 2, C.WHITE, 6, 1, 41 / 3)      # crown / forehead

    # ---------------- long bill with golden throat pouch ----------------
    plate(6, 2, C.BRIGHT_LIGHT_ORANGE, 6, -5, 41 / 3, R.DEG_90, name="bill")
    plate(2, 2, C.ORANGE, 6, -2, 14)
    brick(2, 2, C.ORANGE, 6, -2, 35 / 3)
    brick(2, 2, C.ORANGE, 6, -2, 38 / 3, name="pouch")
    # round eyes on the sides of the face
    for i, (x, rot, tilt) in enumerate(((6, R.DEG_270, -90), (7, R.DEG_90, 90))):
        mount = add(bl.Element("87087", C.WHITE), x, 0, 14, rot,
                    name="eye_mount_%d" % i)
        b.connect(bl.Element("4073", C.BLACK), "tube",
                  to=mount.find_connector("open_stud"),
                  target_rotation=bl.rotation_about(bl.Vec3(0, 1, 0), tilt),
                  name="eye_%d" % i)

    # ---------------- the frog on the same base, looking at the rider ---
    b.add(_frog(), (15, 3, 2 / 3), rotation=R.DEG_270, name="frog")

    return b


def run_tests():
    build = create_build()
    tests = TestContext(build)
    tests.check_no_floating()
    tests.check_no_collisions()
    tests.check_connected(expected_components=1)
    tests.check("within part budget", build.brick_count <= 400,
                "%d parts" % build.brick_count)
    tests.check("single black wheel",
                sum(n for e, n in build.list_elements().items()
                    if e.ldraw_id == "2696") == 1, "one tyre")
    tyre = build.named("tyre")
    tests.check("wheel touches the base",
                abs(tyre.bounding_box[0].z - 1.0) < 0.02,
                "tyre bottom z=%.3f" % tyre.bounding_box[0].z)
    tests.check("clear brace under the frame",
                sum(n for e, n in build.list_elements().items()
                    if e.color == C.TRANS_CLEAR) >= 2, "transparent struts")
    tests.check("wings spread wide", build.named("wing_l").bounding_box[0].x <= 1.0
                and build.named("wing_r").bounding_box[1].x >= 13.0,
                "span %.1f" % build.width)
    pel = build.named("foot_l")
    tests.check("pelican feet on opposite pedals",
                abs(pel.bounding_box[0].z - 11 / 3) < 0.02
                and build.named("pedal_r").bounding_box[0].y > 6.5,
                "feet at pedal height")
    frog = build.named("frog")
    fl, fh = frog.bounding_box
    tests.check("frog stands beside the unicycle on the base",
                fl.x > tyre.center.x and abs(fl.z - 2 / 3) < 0.02,
                "frog x=%.1f..%.1f z=%.2f" % (fl.x, fh.x, fl.z))
    tests.check("frog looks towards the rider",
                build.named(["frog", "eye_0"]).center.x < fh.x - 0.2,
                "eyes on the rider side")
    tests.check("pelican rides high above the frog",
                build.named("head").center.z > fh.z + 2.5,
                "rider head %.1f vs frog %.1f" % (build.named("head").center.z, fh.z))
    tests.check("base carries both riders", build.width >= 18 and build.depth >= 7,
                "%.1f x %.1f" % (build.width, build.depth))
    frog_parts = frog.content.list_elements()
    green = sum(n for e, n in frog_parts.items() if e.color == C.BRIGHT_GREEN)
    tests.check("frog is bright green", green >= 8, "%d green parts" % green)
    bill = build.named("bill")
    bb = bill.bounding_box
    tests.check("long bill over a throat pouch",
                (bb[1].y - bb[0].y) >= 5 and
                build.named("pouch").center.z < bb[0].z,
                "bill %.1f long" % (bb[1].y - bb[0].y))
    return tests.report()
