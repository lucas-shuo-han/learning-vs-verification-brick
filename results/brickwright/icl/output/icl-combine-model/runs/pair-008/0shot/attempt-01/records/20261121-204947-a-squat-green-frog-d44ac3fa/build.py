import bricklayer as bl

from brickwright import TestContext

# ---------------------------------------------------------------- palette ----
GREEN = bl.Color.GREEN
BRIGHT_GREEN = bl.Color.BRIGHT_GREEN
DARK_GREEN = bl.Color.DARK_GREEN
LIME = bl.Color.LIME
DARKGRAY = bl.Color.DARK_BLUISH_GRAY
GRAY = bl.Color.LIGHT_BLUISH_GRAY
BLACK = bl.Color.BLACK
RED = bl.Color.RED
WHITE = bl.Color.WHITE

R0 = bl.Rotation.DEG_0
R90 = bl.Rotation.DEG_90


def create_build():
    """A squat green frog mech: six crab legs, mouth cockpit, two claws."""
    b = bl.LegoBuild()

    def put(el, x, y, z, rot=R0):
        return b.add(el, bl.Position(x, y, z * bl.PLATE), rot)

    def brick(x, y, z, w, d, color, rot=R0):
        return put(bl.brick(w, d, color=color), x, y, z, rot)

    def plate(x, y, z, w, d, color, rot=R0):
        return put(bl.plate(w, d, color=color), x, y, z, rot)

    def elem(pid, color, x, y, z, rot=R0):
        return put(bl.Element(pid, color), x, y, z, rot)

    # ------------------------------------------------------------- legs ----
    # (side, min y cell, how far the hip pad reaches past the hull, foot shift)
    leg_specs = [
        (-1, -3, 2, -1), (-1, -1, 1, 0), (-1, 1, 2, 1),
        (1, -3, 1, -1), (1, -1, 2, 0), (1, 1, 1, 1),
    ]
    for side, y0, splay, foot_dy in leg_specs:
        if side < 0:
            hip_x, knee_x, col_x = -4 - splay, -5 - splay, -5 - splay
        else:
            hip_x, knee_x, col_x = 2, 3 + splay, 4 + splay

        plate(hip_x, y0, 8, 2 + splay, 2, DARKGRAY)        # hip pad
        plate(knee_x, y0, 7, 2, 2, GRAY)                   # mechanical knee
        brick(col_x, y0, 1, 2, 1, GRAY, R90)               # shin
        brick(col_x, y0, 4, 2, 1, DARKGRAY, R90)           # thigh
        fy = y0 + foot_dy
        plate(col_x - 1, fy, 0, 3, 2, GREEN)               # broad webbed foot
        for i in (-1, 1):                                  # webbed toes
            elem("6141", LIME, col_x + i, fy, 1)

    # ------------------------------------------------------- lower jaw -----
    brick(-5, -4, 9, 10, 2, BRIGHT_GREEN)       # wide frog chin
    for y in (-2, 0, 2):
        brick(-5, y, 9, 10, 2, GREEN)
    plate(-5, -4, 12, 10, 1, DARK_GREEN)        # lip trim
    for x in (-4, -1, 2):                       # warts
        elem("6141", LIME, x, -4, 13)

    # bright mouth interior
    plate(-3, -2, 12, 6, 4, RED)

    # lower lip wall with a white tooth band on top
    brick(-3, -3, 12, 6, 1, BRIGHT_GREEN)
    plate(-3, -3, 15, 6, 1, GREEN)
    plate(-3, -3, 16, 6, 1, WHITE)

    # ---------------------------------------------------- cavity walls -----
    for z in (12, 15, 18):
        brick(-4, -3, z, 6, 1, GREEN, R90)      # right cheek
        brick(3, -3, z, 6, 1, GREEN, R90)       # left cheek
        brick(-3, 2, z, 6, 1, bl.Color.DARK_RED)   # throat / back wall
    plate(-3, 2, 21, 6, 1, LIME)                # spine trim
    for x in (-3, 0, 2):
        elem("6141", LIME, x, 2, 22)

    # ----------------------------------------------------------- pilot -----
    # a little frog pilot sitting on the tongue of the mouth cockpit
    plate(-3, -2, 13, 6, 2, BRIGHT_GREEN)               # seat / folded legs
    brick(-2, -2, 14, 4, 2, BRIGHT_GREEN)               # torso
    brick(-3, -2, 14, 1, 1, GREEN)                      # left hand
    brick(2, -2, 14, 1, 1, GREEN)                       # right hand
    brick(-1, -2, 17, 2, 2, BRIGHT_GREEN)               # head
    for x in (-1, 0):                                   # bulging eyes
        elem("3062b", WHITE, x, -2, 20)
        elem("98138", BLACK, x, -2, 23)

    # --------------------------------------------------- shoulders/brow ----
    plate(-6, -4, 21, 4, 4, GREEN)                      # shoulder armour
    plate(2, -4, 21, 4, 4, GREEN)
    plate(-6, -4, 22, 12, 2, DARK_GREEN)                 # brow / upper lip
    for x in (-2, 1):                                   # upper fangs
        elem("3062b", WHITE, x, -4, 19)
    elem("98138", BLACK, -2, -4, 23)                    # nostrils
    elem("98138", BLACK, 1, -4, 23)

    # ------------------------------------------------------------- eyes ----
    for pad_x, ball_x in ((-6, -5), (4, 4)):
        plate(pad_x, -4, 23, 2, 2, GREEN)               # eye pad
        elem("20953", GREEN, ball_x, -4, 24)            # bulbous eyeball
        elem("98138", BLACK, ball_x, -4, 29)            # pupil

    # --------------------------------------------------------- arms --------
    brick(-6, -6, 18, 4, 2, GREEN, R90)                 # right upper arm
    brick(4, -6, 18, 4, 2, GREEN, R90)                  # left upper arm

    # ------------------------------------------- right arm: huge claw -----
    plate(-8, -8, 17, 4, 4, RED)                        # upper jaw
    put(bl.slope(4, 2, color=RED), -8, -8, 18)          # tapered upper tip
    brick(-8, -6, 14, 4, 2, RED)                        # palm
    plate(-8, -8, 13, 4, 4, RED)                        # lower jaw
    put(bl.inverted_slope(2, 2, color=RED), -8, -8, 10)         # tapered lower tip
    put(bl.inverted_slope(2, 2, color=RED), -6, -8, 10)
    elem("6141", DARKGRAY, -7, -5, 18)                  # knuckle bolt

    # ------------------------------------- left arm: small claw + rock ----
    brick(4, -6, 15, 2, 2, GREEN)                       # forearm
    brick(4, -6, 12, 2, 2, GREEN)
    plate(4, -8, 11, 4, 2, RED, R90)                    # lower jaw
    elem("20953", GRAY, 5, -8, 12)                      # grey boulder
    plate(4, -9, 17, 2, 2, RED)                         # upper jaw over rock

    return b


def run_tests():
    """Create the build and return a report of which checks passed."""
    build = create_build()
    tests = TestContext(build)
    tests.check_no_floating()
    tests.check_no_collisions()
    tests.check_connected(expected_components=1)

    counts = {}
    for p in build.flattened_placements:
        key = (p.content.ldraw_id, p.content.color)
        counts[key] = counts.get(key, 0) + 1

    lo, hi = build.bounding_box
    tests.check("under 400 parts", build.brick_count <= 400,
                f"{build.brick_count} parts")
    tests.check("six webbed feet", counts.get(("3021", GREEN), 0) == 6,
                f"{counts.get(('3021', GREEN), 0)} webbed feet")
    tests.check("two bulbous mech eyes", counts.get(("20953", GREEN), 0) == 2,
                f"{counts.get(('20953', GREEN), 0)} eyeballs")
    tests.check("grey rock in a claw", counts.get(("20953", GRAY), 0) == 1,
                f"{counts.get(('20953', GRAY), 0)} grey rocks")
    reds = sum(n for (pid, col), n in counts.items() if col == RED)
    tests.check("big red crab claw", reds >= 8, f"{reds} red claw parts")
    tests.check("pilot in the cockpit", counts.get(("3062b", WHITE), 0) >= 4,
                f"{counts.get(('3062b', WHITE), 0)} bumper parts")
    width = hi.x - lo.x
    height = hi.z - lo.z
    tests.check("squat and wide", height / width < 0.9,
                f"height {height:.2f} vs width {width:.2f}")
    return tests.report()
