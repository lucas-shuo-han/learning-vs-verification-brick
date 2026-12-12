"""A round blue penguin king riding a large smiling green blob.

The blob is a big green mound with a flat front face carrying two round eyes
and a broad red smile.  Its crown is closed with a rounded green dome.  The
penguin king sits on the crown in a red fur-trimmed robe (white hem / collar /
cuffs) and a red cap with a white pom-pom.  His yellow feet dangle over the
blob's front, and he raises a large wooden mallet that is taller than his
whole body.
"""

import bricklayer as bl

from brickwright import TestContext

GREEN = bl.Color.BRIGHT_GREEN
BLUE = bl.Color.BLUE
RED = bl.Color.RED
WHITE = bl.Color.WHITE
YELLOW = bl.Color.YELLOW
BROWN = bl.Color.REDDISH_BROWN
ORANGE = bl.Color.ORANGE
BLACK = bl.Color.BLACK

# Rotation used to make a part's "top" face forward (-y).
FACE = bl.Mat3(((1, 0, 0), (0, 0, -1), (0, 1, 0)))


def Z(plates):
    """Height in bricks from a height in plates."""
    return plates / 3.0


def _row(build, x, y, z, length, color):
    """One brick course row running along x."""
    build.add(bl.brick(length, 1, color=color), bl.Position(x, y, z))


def _band(build, x, y, z, depth, color):
    """One two-stud-wide brick band running along y."""
    build.add(
        bl.brick(depth, 2, color=color),
        bl.Position(x, y, z),
        rotation=bl.Rotation.DEG_90,
    )


def _front_studs(build, name):
    """The forward-facing side studs of a named SNOT brick."""
    mount = build.named(name)
    return sorted(
        mount.find_connectors("open_stud", facing=bl.Direction.FRONT),
        key=lambda c: (c.position.x, c.position.z),
    )


def _blob(build):
    """The big green blob body, its face, and its rounded crown."""
    # ---- brick course 0 (smile body) -----------------------------------
    for x in (-3, -1, 1):
        build.add(bl.Element("11211", GREEN), bl.Position(x, -4, Z(0)), name=f"mouth{x}")
    build.add(bl.brick(1, 1, color=GREEN), bl.Position(-4, -4, Z(0)))
    build.add(bl.brick(1, 1, color=GREEN), bl.Position(3, -4, Z(0)))
    for y in range(-3, 3):
        _row(build, -5, y, Z(0), 10, GREEN)
    build.add(bl.brick(8, 1, color=GREEN), bl.Position(-4, 3, Z(0)))

    # ---- brick course 1 (raised smile corners) -------------------------
    build.add(bl.Element("4070", GREEN), bl.Position(-4, -4, Z(3)), name="smileL")
    build.add(bl.Element("4070", GREEN), bl.Position(3, -4, Z(3)), name="smileR")
    build.add(bl.brick(6, 1, color=GREEN), bl.Position(-3, -4, Z(3)))
    for y in range(-3, 3):
        _row(build, -5, y, Z(3), 10, GREEN)
    build.add(bl.brick(8, 1, color=GREEN), bl.Position(-4, 3, Z(3)))

    # ---- brick course 2 (eye mounts) -----------------------------------
    build.add(bl.Element("11211", GREEN), bl.Position(-4, -4, Z(6)), name="eyeL")
    build.add(bl.Element("11211", GREEN), bl.Position(2, -4, Z(6)), name="eyeR")
    build.add(bl.brick(4, 1, color=GREEN), bl.Position(-2, -4, Z(6)))
    for y in range(-3, 3):
        _row(build, -5, y, Z(6), 10, GREEN)
    build.add(bl.brick(8, 1, color=GREEN), bl.Position(-4, 3, Z(6)))

    # ---- brick course 3 (cross-bonding bands running along y) ----------
    _band(build, -5, -3, Z(9), 6, GREEN)
    _band(build, -3, -4, Z(9), 8, GREEN)
    _band(build, -1, -4, Z(9), 8, GREEN)
    _band(build, 1, -4, Z(9), 8, GREEN)
    _band(build, 3, -3, Z(9), 6, GREEN)
    for x, y in ((-4, -4), (-4, 3), (3, -4), (3, 3)):
        build.add(bl.brick(1, 1, color=GREEN), bl.Position(x, y, Z(9)))

    # ---- brick course 4 (forehead above the eyes) ----------------------
    build.add(bl.brick(8, 1, color=GREEN), bl.Position(-4, -4, Z(12)))
    for y in range(-3, 3):
        _row(build, -5, y, Z(12), 10, GREEN)
    build.add(bl.brick(8, 1, color=GREEN), bl.Position(-4, 3, Z(12)))

    # ---- rounded green crown -------------------------------------------
    build.add(bl.Element("74611", GREEN), bl.Position(-4, -4, Z(15)), name="crown1")
    build.add(bl.Element("11213", GREEN), bl.Position(-3, -3, Z(16)), name="crown2")
    build.add(bl.Element("60474", GREEN), bl.Position(-2, -2, Z(17)), name="crown3")

    # ---- face ----------------------------------------------------------
    # Big round eyes: 2x2 round plates on the SNOT bricks, black pupils on top.
    for name in ("eyeL", "eyeR"):
        studs = _front_studs(build, name)
        eye = bl.Element("18674", WHITE)
        src = eye.find_connector("antistud", toward=(-0.5, -0.5, 0))
        eye_pl = build.connect(eye, src, to=studs[0], target_rotation=FACE)
        centre = eye_pl.find_connector("open_stud", facing=bl.Direction.FRONT)
        pupil = bl.Element("98138", BLACK)
        build.connect(pupil, pupil.find_connector("tube"), to=centre, target_rotation=FACE)

    # Broad red smile: six low round tiles and two raised corners.
    for name in ("mouth-3", "mouth-1", "mouth1"):
        for stud in _front_studs(build, name):
            tile = bl.Element("98138", RED)
            build.connect(tile, tile.find_connector("tube"), to=stud, target_rotation=FACE)
    for name in ("smileL", "smileR"):
        tile = bl.Element("98138", RED)
        build.connect(
            tile,
            tile.find_connector("tube"),
            to=_front_studs(build, name)[0],
            target_rotation=FACE,
        )


def _penguin(build):
    """The blue penguin king sitting on the blob, plus his mallet and feet."""
    # ---- yellow feet dangling over the blob's front --------------------
    for x in (-2, 1):
        build.add(
            bl.plate(2, 1, color=YELLOW),
            bl.Position(x, -5, Z(17)),
            rotation=bl.Rotation.DEG_90,
            name=f"foot{x}",
        )

    # ---- flared red robe with a white fur hem --------------------------
    build.add(
        bl.Element("6003", WHITE),
        bl.Position(-3, -4, Z(18)),
        rotation=bl.Rotation.DEG_180,
        name="hem",
    )
    build.add(
        bl.Element("6003", RED),
        bl.Position(-3, -4, Z(19)),
        rotation=bl.Rotation.DEG_180,
        name="skirt",
    )
    build.add(bl.Element("60474", RED), bl.Position(-2, -3, Z(20)), name="robe_low")
    build.add(bl.Element("87081", RED), bl.Position(-2, -3, Z(21)), name="robe")

    # ---- white fur collar around the shoulders -------------------------
    build.add(bl.Element("60474", WHITE), bl.Position(-2, -3, Z(24)), name="collar")

    # ---- blue penguin head (flat face, rounded back) -------------------
    build.add(bl.Element("11211", BLUE), bl.Position(-1, -3, Z(25)), name="beak_mount")
    build.add(bl.Element("3941", BLUE), bl.Position(-1, -2, Z(25)))
    build.add(bl.Element("11211", BLUE), bl.Position(-1, -3, Z(28)), name="eye_mount")
    build.add(bl.Element("3941", BLUE), bl.Position(-1, -2, Z(28)))

    # ---- red cap with a white pom-pom ----------------------------------
    build.add(bl.Element("4032a", RED), bl.Position(-1, -2, Z(31)), name="cap_band")
    build.add(bl.Element("98100", RED), bl.Position(-1, -2, Z(32)), name="cap_cone")
    pom = bl.Element("33176", WHITE)
    build.connect(
        pom,
        pom.find_connector("tube"),
        to=build.named("cap_cone").find_connector("open_stud"),
        name="pom_pom",
    )

    # ---- penguin face --------------------------------------------------
    for stud in _front_studs(build, "eye_mount"):
        eye = bl.Element("98138p07", WHITE)
        build.connect(eye, eye.find_connector("tube"), to=stud, target_rotation=FACE)
    beak = bl.Element("3069b", ORANGE)
    build.connect(
        beak,
        beak.find_connector("antistud", toward=(-0.5, 0, 0)),
        to=_front_studs(build, "beak_mount")[0],
        target_rotation=FACE,
        name="beak",
    )

    # ---- red sleeves with white fur cuffs ------------------------------
    build.add(bl.plate(2, 1, color=RED), bl.Position(1, -1, Z(25)), name="arm_l")
    build.add(bl.Element("6141", WHITE), bl.Position(2, -1, Z(26)), name="cuff_l")
    build.add(bl.plate(2, 1, color=RED), bl.Position(-3, -1, Z(25)), name="arm_r")
    build.add(bl.Element("6141", WHITE), bl.Position(-3, -1, Z(26)), name="cuff_r")

    # ---- big wooden mallet raised in the left flipper -------------------
    prev = build.named("cuff_l")
    for i in range(5):
        prev = build.stack(bl.Element("3062b", BROWN), on=prev, name=f"handle_{i}")
    plate = bl.Element("4032a", BROWN)
    top = build.connect(
        plate,
        plate.find_connector("tube"),
        to=prev.find_connector("open_stud"),
        name="mallet_plate",
    )
    head = build.stack(
        bl.Element("3001", BROWN),
        on=top,
        anchor=bl.Anchor.CENTER,
        target_anchor=bl.Anchor.CENTER,
        name="mallet_head_1",
    )
    build.stack(
        bl.Element("3001", BROWN),
        on=head,
        anchor=bl.Anchor.CENTER,
        target_anchor=bl.Anchor.CENTER,
        name="mallet_head_2",
    )


def create_build():
    """Return the finished :class:`bricklayer.LegoBuild`."""
    build = bl.LegoBuild()
    _blob(build)
    _penguin(build)
    return build


def run_tests():
    """Create the build and return a report of which checks passed."""
    build = create_build()
    tests = TestContext(build)
    tests.check_no_floating()
    tests.check_no_collisions()
    tests.check_connected(expected_components=1)

    elements = build.list_elements()
    counts, colors = {}, {}
    for element, count in elements.items():
        counts[element.ldraw_id] = counts.get(element.ldraw_id, 0) + count
        colors[element.color] = colors.get(element.color, 0) + count

    tests.check("large green blob (>= 40 green parts)", colors.get(GREEN, 0) >= 40)
    tests.check("round smiling face (2 white eyes + red smile tiles)",
                counts.get("18674", 0) == 2 and counts.get("98138", 0) >= 9)
    tests.check("blue penguin (>= 4 blue parts)", colors.get(BLUE, 0) >= 4)
    tests.check("red fur-trimmed robe and cap (>= 8 red parts)",
                colors.get(RED, 0) >= 8)
    tests.check("white fur trim + pom-pom (>= 8 white parts)",
                colors.get(WHITE, 0) >= 8)
    tests.check("two yellow dangling feet", colors.get(YELLOW, 0) == 2)
    tests.check("wooden mallet (>= 8 brown parts)", colors.get(BROWN, 0) >= 8)

    # The mallet must be taller than the penguin's whole body.
    brown = [p for p in build.flattened_placements if p.content.color == BROWN]
    mallet_span = max(p.bounding_box[1].z for p in brown) - min(
        p.bounding_box[0].z for p in brown)
    hem_bottom = build.named("hem").bounding_box[0].z
    pom_top = build.named("pom_pom").bounding_box[1].z
    tests.check("mallet taller than penguin body",
                mallet_span > pom_top - hem_bottom)

    # Feet are above the ground but hang over the blob's front.
    feet = [p for p in build.flattened_placements if p.content.color == YELLOW]
    tests.check("feet dangle above the ground",
                all(p.bounding_box[0].z > 1.0 for p in feet))
    tests.check("part budget", build.brick_count <= 400)
    return tests.report()
