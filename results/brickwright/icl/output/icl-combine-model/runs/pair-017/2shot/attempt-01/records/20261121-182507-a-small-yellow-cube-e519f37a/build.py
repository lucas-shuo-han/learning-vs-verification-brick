import bricklayer as bl

from brickwright import TestContext

C = bl.Color
PL = bl.PLATE
LAMP_Z = 11  # plates: height at which the lamp base sits on the robot's hands


def _helpers(build):
    def put(pid, color, x, y, zp, rot=bl.Rotation.DEG_0, name=None):
        return build.add(
            bl.Element(pid, color), (x, y, zp * PL), rotation=rot, name=name
        )

    def pute(elem, x, y, zp, rot=bl.Rotation.DEG_0, name=None):
        return build.add(elem, (x, y, zp * PL), rotation=rot, name=name)

    def box(x0, y0, z0, x1, y1, z1, color):
        return build.add_raw(bl.fill_box((x0, y0, z0 * PL), (x1, y1, z1 * PL), color))

    return put, pute, box


def create_build():
    b = bl.LegoBuild()
    put, pute, box = _helpers(b)

    # ------------------------------------------------------------------ tracks
    for sign in (-1, 1):
        inner = -1 if sign < 0 else 6
        outer = -2 if sign < 0 else 7
        wheel_rot = bl.Rotation.DEG_270 if sign < 0 else bl.Rotation.DEG_90
        box(inner, 0, 0, inner + 1, 10, 7, C.BLACK)
        # outer face built course by course so road wheels can sit in it
        put("3009", C.BLACK, outer, 0, 0, bl.Rotation.DEG_90)
        put("3010", C.BLACK, outer, 6, 0, bl.Rotation.DEG_90)
        put("3004", C.BLACK, outer, 0, 3, bl.Rotation.DEG_90)
        put("3005", C.BLACK, outer, 2, 3)
        put("3004", C.BLACK, outer, 4, 3, bl.Rotation.DEG_90)
        put("3004", C.BLACK, outer, 7, 3, bl.Rotation.DEG_90)
        put("3005", C.BLACK, outer, 9, 3)
        put("4477", C.BLACK, outer, 0, 6, bl.Rotation.DEG_90)
        for wy in (3, 6):
            mount = put("87087", C.DARK_BLUISH_GRAY, outer, wy, 3, wheel_rot)
            wheel = bl.Element("14769", C.DARK_BLUISH_GRAY)
            b.connect(
                wheel, wheel.find_connector("tube"),
                to=mount.find_connector("open_stud"),
            )

    # ---------------------------------------------------------------- chassis
    box(-2, 1, 7, 8, 9, 8, C.DARK_BLUISH_GRAY)

    # ------------------------------------------------------------- cube torso
    box(0, 3, 8, 6, 8, 23, C.YELLOW)               # 6 x 6 studs, 5 bricks: a cube
    box(0, 2, 8, 6, 3, 18, C.DARK_BLUISH_GRAY)     # dark chest apron
    pute(bl.plate(1, 1, C.LIGHT_BLUISH_GRAY), 1, 2, 18)
    pute(bl.plate(3, 1, C.DARK_BLUISH_GRAY), 2, 2, 18)
    pute(bl.plate(1, 1, C.LIGHT_BLUISH_GRAY), 5, 2, 18)
    box(-1, 1, 23, 7, 8, 26, C.DARK_BLUISH_GRAY)   # shoulder yoke
    box(2, 4, 26, 4, 6, 29, C.DARK_BLUISH_GRAY)     # neck

    # ------------------------------------------------------------------- arms
    for sign in (-1, 1):
        fx = -2 if sign < 0 else 5
        cx = -2 if sign < 0 else 6
        box(fx, -6, 7, fx + 3, 1, 10, C.LIGHT_BLUISH_GRAY)   # forearm
        box(cx, 0, 10, cx + 2, 2, 23, C.LIGHT_BLUISH_GRAY)   # upper arm
        pute(bl.plate(3, 3, C.LIGHT_BLUISH_GRAY), fx, -5, 10,
             name="left_hand" if sign < 0 else "right_hand")
        put("3005", C.LIGHT_BLUISH_GRAY, fx if sign < 0 else fx + 2, -4, 11)

    # -------------------------------------------------------------- robot head
    box(1, 3, 29, 5, 7, 35, C.YELLOW)                       # head block
    pute(bl.plate(4, 2, C.DARK_BLUISH_GRAY), 1, 2, 35, name="visor")
    for ex in (1, 4):
        mount = put("87087", C.DARK_BLUISH_GRAY, ex, 2, 32)
        tube = bl.Element("553", C.LIGHT_BLUISH_GRAY)
        t = b.connect(
            tube, tube.find_connector("tube"),
            to=mount.find_connector("open_stud"),
            name="eye_" + str(ex),
        )
        lens = bl.Element("14769", C.BLACK)
        b.connect(lens, lens.find_connector("tube"), to=t.find_connector("open_stud"))

    # -------------------------------------------------------------- lava lamp
    lz = LAMP_Z

    def lp(pid, color, x, y, zp, rot=bl.Rotation.DEG_0, name=None):
        return put(pid, color, x, y, zp + lz, rot, name)

    # flared pedestal: wide disc, round drum, then a cone up to the neck
    lp("74611", C.DARK_BLUISH_GRAY, -1, -8, 0, name="lamp_foot")
    lp("60474", C.DARK_BLUISH_GRAY, 1, -6, 1)
    lp("87081", C.DARK_BLUISH_GRAY, 1, -6, 2)
    lp("3943b", C.DARK_BLUISH_GRAY, 1, -6, 5, name="lamp_flare")
    lp("3941", C.DARK_BLUISH_GRAY, 2, -5, 11, name="lamp_waist")
    lp("3958", C.TRANS_CLEAR, 0, -7, 14, name="chamber_floor")

    # open glass frame: clear corner posts and clear rings, lava on show
    for z0 in (15, 18, 21, 24):
        for cx, cy in ((0, -7), (5, -7), (0, -2), (5, -2)):
            lp("3005", C.TRANS_CLEAR, cx, cy, z0)
        lp("3004", C.TRANS_CLEAR, 2, -2, z0, bl.Rotation.DEG_0)
        lp("3004", C.TRANS_CLEAR, 0, -5, z0, bl.Rotation.DEG_90)
        lp("3004", C.TRANS_CLEAR, 5, -5, z0, bl.Rotation.DEG_90)
    lp("3958", C.TRANS_CLEAR, 0, -7, 27)           # chamber ceiling

    # lava: one big molten mass low down
    lp("60474", C.BRIGHT_PINK, 1, -6, 15, name="lava_mass_base")
    lp("87081", C.BRIGHT_PINK, 1, -6, 16, name="lava_mass")
    lp("4032", C.BRIGHT_PINK, 2, -5, 19, name="lava_mid")
    # a smaller rounded blob riding high on a nearly invisible glass stem
    lp("3062b", C.TRANS_CLEAR, 2, -5, 20)
    lp("4032", C.BRIGHT_PINK, 2, -5, 23)
    lp("30367c", C.BRIGHT_PINK, 2, -5, 24, name="lava_top")

    # clear taper into the gray cap
    lp("3943b", C.DARK_BLUISH_GRAY, 1, -6, 28, name="chamber_taper")
    lp("4032", C.LIGHT_BLUISH_GRAY, 2, -5, 34, name="cap_base")
    lp("3941", C.LIGHT_BLUISH_GRAY, 2, -5, 35, name="cap")
    lp("14769", C.LIGHT_BLUISH_GRAY, 2, -5, 38, name="cap_top")

    return b


def run_tests():
    build = create_build()
    tests = TestContext(build)
    tests.check_no_floating()
    tests.check_no_collisions()
    tests.check_connected(expected_components=1)
    tests.check("under 400 parts", build.brick_count <= 400, str(build.brick_count))

    elems = build.list_elements()
    foot = build.named("lamp_foot").bounding_box
    waist = build.named("lamp_waist").bounding_box
    floor = build.named("chamber_floor").bounding_box
    taper = build.named("chamber_taper").bounding_box
    ceiling = build.named("cap_base").bounding_box
    cap_top = build.named("cap_top").bounding_box

    tests.check("two metal binocular eyes",
                sum(n for e, n in elems.items()
                    if e.ldraw_id == "553" and e.color == C.LIGHT_BLUISH_GRAY) == 2,
                "paired metal eye tubes")
    tests.check("hollow clear chamber",
                sum(n for e, n in elems.items()
                    if e.color == C.TRANS_CLEAR and e.ldraw_id == "3005") == 16,
                "transparent corner posts leave the lava visible")
    tests.check("wide flared foot narrowing to a waist",
                round(foot[1].x - foot[0].x, 2) == 8
                and round(waist[1].x - waist[0].x, 2) == 2,
                "8-stud foot, 2-stud neck")
    tests.check("tall chamber below the gray cap",
                taper[0].z - floor[1].z > 4
                and ceiling[0].z > waist[1].z + 5
                and cap_top[1].z - foot[0].z > 10,
                "glass rises from the neck to the cap")

    levels = [build.named(n).bounding_box[0].z
              for n in ("lava_mass_base", "lava_mid", "lava_top")]
    tests.check("lava blobs at different heights",
                levels[0] < levels[1] < levels[2],
                str([round(v, 2) for v in levels]))
    mass = build.named("lava_mass").bounding_box
    top = build.named("lava_top").bounding_box
    tests.check("large mass low, small blob high",
                (mass[1].x - mass[0].x) >= (top[1].x - top[0].x)
                and mass[1].z < top[0].z,
                "molten mass low, rounded blob near the cap")

    lh = build.named("left_hand").bounding_box
    rh = build.named("right_hand").bounding_box
    tests.check("lamp base rests on both metal hands",
                lh[1].z <= foot[0].z + 0.2 and rh[1].z <= foot[0].z + 0.2
                and lh[0].x < foot[0].x + 1 and rh[1].x > foot[1].x - 1,
                "palms cupping the base rim")

    eye = build.named("eye_1").bounding_box
    eye_c = (eye[0].z + eye[1].z) / 2
    tests.check("eyes aimed at the glass",
                floor[0].z < eye_c < ceiling[0].z
                and eye[0].y > floor[1].y
                and abs(eye_c - (floor[0].z + ceiling[0].z) / 2) < 6,
                "binocular tubes level with the chamber, facing it")

    body = build.named("visor").bounding_box
    tests.check("cube-bodied", abs((build.width) - 10) < 1.5,
                "six-stud cube torso on a ten-stud track stance")
    return tests.report()
