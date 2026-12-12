import bricklayer as bl

from brickwright import TestContext

C = bl.Color
GREEN = C.GREEN
DGREEN = C.DARK_GREEN
LIME = C.LIME
MECH = C.DARK_BLUISH_GRAY
RED = C.RED
DRED = C.DARK_RED
GRAY = C.LIGHT_BLUISH_GRAY
WHITE = C.WHITE
BLACK = C.BLACK
GLASS = C.TRANS_LIGHT_BLUE
P3 = 1.0 / 3.0


def create_build():
    """Squat green frog mech: six crab legs, giant red claw, small claw with a rock."""
    b = bl.LegoBuild()

    def P(w, d, x, y, z, c=GREEN, name=None, rot=bl.Rotation.DEG_0):
        return b.add(bl.plate(w, d, color=c), (x, y, z), rotation=rot, name=name)

    def B(w, d, x, y, z, c=GREEN, name=None, rot=bl.Rotation.DEG_0):
        return b.add(bl.brick(w, d, color=c), (x, y, z), rotation=rot, name=name)

    def S(w, d, x, y, z, c=GREEN, name=None, rot=bl.Rotation.DEG_0):
        return b.add(bl.slope(w, d, color=c), (x, y, z), rotation=rot, name=name)

    # ---------------- six short crab legs, broad webbed feet ---------------
    for h in (0, 4, 8):
        for side in (1, -1):
            if side == 1:
                tx, sx, fx, ox = 10, 14, 14, 16
            else:
                tx, sx, fx, ox = -3, -3, -5, -5
            tag = f"{'L' if side == 1 else 'R'}{h}"
            P(6, 2, tx, h, 5 * P3, GREEN, f"thigh_{tag}")
            P(2, 2, sx, h, 2, DGREEN, f"knee_{tag}")
            B(2, 2, sx, h, P3, GREEN, f"shin_{tag}")
            P(2, 2, sx, h, 4 * P3, MECH, f"ankle_{tag}")
            P(4, 4, fx, h - 1, 0, DGREEN, f"foot_{tag}")
            for i in range(4):
                P(2, 1, ox, h - 1 + i, P3, LIME, f"toe_{tag}_{i}")

    # ---------------- squat frog body: belly, jaw, cheeks, brow ------------
    P(12, 4, 0, -2, 2, DGREEN, "belly_front")
    P(12, 6, 0, 2, 2, DGREEN, "belly_mid")
    P(12, 2, 0, 8, 2, DGREEN, "belly_back")
    B(6, 2, 0, -2, 7 * P3, DGREEN, "jaw_right")
    B(6, 2, 6, -2, 7 * P3, DGREEN, "jaw_left")
    for x0 in (0, 10):
        B(6, 2, x0, 0, 7 * P3, GREEN, None, bl.Rotation.DEG_90)
        B(4, 2, x0, 6, 7 * P3, GREEN, None, bl.Rotation.DEG_90)
        B(4, 2, x0, 0, 10 * P3, GREEN, None, bl.Rotation.DEG_90)
        B(6, 2, x0, 4, 10 * P3, GREEN, None, bl.Rotation.DEG_90)
        B(6, 2, x0, 0, 13 * P3, GREEN, None, bl.Rotation.DEG_90)
        B(4, 2, x0, 6, 13 * P3, GREEN, None, bl.Rotation.DEG_90)
        B(4, 2, x0, 0, 16 * P3, GREEN, None, bl.Rotation.DEG_90)
        B(6, 2, x0, 4, 16 * P3, GREEN, None, bl.Rotation.DEG_90)
    B(8, 2, 2, 8, 7 * P3, GREEN, "back_wall")
    B(4, 2, 2, 8, 10 * P3, MECH)
    B(4, 2, 6, 8, 10 * P3, MECH)
    B(8, 2, 2, 8, 13 * P3, DGREEN, "back_wall_mid")
    B(4, 2, 2, 8, 16 * P3, GREEN)
    B(4, 2, 6, 8, 16 * P3, GREEN)

    # the wide mouth is the cockpit: dark lining, teeth, brow over the opening
    B(4, 2, 4, 1, 7 * P3, DRED, "pedestal_a")
    B(4, 2, 4, 3, 7 * P3, DRED, "pedestal_b")
    P(6, 4, 3, 1, 10 * P3, DRED, "cockpit_floor")
    P(2, 2, 5, 1, 11 * P3, DGREEN, "seat")
    P(2, 2, 5, 1, 12 * P3, DGREEN, "seat_top")
    B(2, 1, 5, 4, 11 * P3, MECH, "backrest")
    for i, tx in enumerate((3, 5, 7, 9)):
        P(1, 1, tx, -1, 18 * P3, WHITE, f"tooth_up_{i}")
    for i, tx in enumerate((4, 7)):
        P(1, 1, tx, -2, 10 * P3, WHITE, f"tooth_low_{i}")
    P(12, 4, 0, -2, 19 * P3, GREEN, "brow")
    P(12, 4, 0, 2, 19 * P3, GREEN, "roof")
    P(12, 4, 0, 6, 19 * P3, DGREEN, "roof_tail")
    B(8, 2, 2, 4, 20 * P3, GREEN, "hump")
    B(8, 2, 2, 6, 20 * P3, DGREEN, "hump2")
    S(4, 2, 2, 4, 23 * P3, GREEN, "humproop_f", bl.Rotation.DEG_0)
    S(4, 2, 6, 4, 23 * P3, GREEN, "humproop_f2", bl.Rotation.DEG_0)
    S(4, 2, 2, 6, 23 * P3, DGREEN, "humproop_b", bl.Rotation.DEG_180)
    S(4, 2, 6, 6, 23 * P3, DGREEN, "humproop_b2", bl.Rotation.DEG_180)
    P(2, 2, 5, -1, 20 * P3, DGREEN, "spot_forehead")
    P(2, 2, 2, 1, 20 * P3, DGREEN, "spot_l")
    P(2, 2, 8, 1, 20 * P3, DGREEN, "spot_r")
    S(4, 2, 2, 8, 20 * P3, DGREEN, "tail_slope", bl.Rotation.DEG_180)
    S(4, 2, 6, 8, 20 * P3, DGREEN, "tail_slope2", bl.Rotation.DEG_180)

    # ---------------- two bulbous eyes on short stalks --------------------
    for ex, tag in ((2, "R"), (9, "L")):
        P(1, 1, ex, 0, 20 * P3, DGREEN, f"stalk_{tag}")
        P(1, 1, ex, 0, 21 * P3, GREEN, f"stalk2_{tag}")
        sock = b.add(
            bl.Element("87087", GREEN), (ex, 0, 22 * P3), name=f"eye_socket_{tag}"
        )
        dish = b.connect(
            bl.Element("4740", WHITE),
            "tube",
            to=sock.find_connector("open_stud"),
            name=f"eye_{tag}",
        )
        b.connect(
            bl.Element("30057", BLACK),
            "tube",
            to=dish.find_connector("open_stud"),
            name=f"pupil_{tag}",
        )

    # ---------------- the little frog pilot at the controls ---------------
    b.add(bl.Element("33320", LIME), (6, 1, 13 * P3), name="pilot")
    P(1, 1, 3, 1, 11 * P3, GLASS, "console")
    P(1, 1, 8, 1, 11 * P3, GLASS, "console2")

    # ---------------- enormous red crab claw (left arm) -------------------
    P(6, 2, 10, -2, 10 * P3, GREEN, "arm_L1")
    P(4, 4, 12, -4, 11 * P3, GREEN, "arm_L2")
    P(6, 4, 12, -7, 4, RED, "giant_claw_base")
    B(6, 2, 12, -7, 13 * P3, RED, "giant_claw_knuckle")
    B(6, 2, 12, -5, 13 * P3, RED, "giant_claw_knuckle2")
    P(6, 4, 12, -7, 16 * P3, RED, "giant_claw_top")
    P(6, 4, 12, -11, 11 * P3, RED, "giant_claw_lowjaw", bl.Rotation.DEG_90)
    P(6, 4, 12, -11, 17 * P3, RED, "giant_claw_upjaw", bl.Rotation.DEG_90)
    S(2, 2, 13, -11, 18 * P3, RED, "giant_claw_uptip", bl.Rotation.DEG_0)
    S(2, 2, 15, -11, 18 * P3, RED, "giant_claw_uptip2", bl.Rotation.DEG_0)
    S(2, 2, 13, -11, 12 * P3, RED, "giant_claw_lowtip", bl.Rotation.DEG_180)
    S(2, 2, 15, -11, 12 * P3, RED, "giant_claw_lowtip2", bl.Rotation.DEG_180)

    # ---------------- smaller claw gripping a grey rock (right arm) -------
    P(6, 2, -4, -2, 10 * P3, GREEN, "arm_R1")
    P(6, 4, -5, -4, 11 * P3, GREEN, "arm_R2")
    P(4, 2, -5, -5, 4, GREEN, "arm_R3")
    P(4, 4, -7, -7, 13 * P3, RED, "small_claw_base")
    B(2, 2, -7, -6, 14 * P3, GRAY, "rock")
    P(4, 2, -8, -6, 17 * P3, RED, "small_claw_cap")
    for j, dy in enumerate((-7, -4)):
        P(4, 1, -8, dy, 14 * P3, RED, f"finger_{j}")
        P(4, 1, -8, dy, 15 * P3, RED, f"finger_top_{j}")

    return b


def run_tests():
    build = create_build()
    tests = TestContext(build)
    tests.check_no_floating()
    tests.check_no_collisions()
    tests.check_connected(expected_components=1)
    tests.check("at most 400 parts", build.brick_count <= 400, f"{build.brick_count} parts")

    feet = [p for n, p in build.names.items() if n.startswith("foot_")]
    tests.check(
        "six broad webbed feet on the ground",
        len(feet) == 6 and all(abs(p.bounding_box[0].z) < 0.01 and p.width >= 4 for p in feet),
        f"{len(feet)} feet",
    )
    eyes = [build.named("eye_R"), build.named("eye_L")]
    brow = build.named("brow")
    tests.check(
        "two bulbous eyes above the mouth",
        all(p.center.z > brow.alignment_box[1].z and p.width >= 1.8 for p in eyes),
        "eyes clear the brow",
    )
    pilot = build.named("pilot")
    mouth_lo = build.named("jaw_right").alignment_box[1].z
    tests.check(
        "frog pilot sits inside the mouth",
        mouth_lo <= pilot.alignment_box[0].z <= brow.alignment_box[0].z
        and 2 < pilot.center.x < 10
        and -1 < pilot.center.y < 6,
        f"pilot at {pilot.center}",
    )

    def claw_box(names):
        boxes = [build.named(n).bounding_box for n in names]
        lo = bl.Position(
            min(b[0].x for b in boxes), min(b[0].y for b in boxes), min(b[0].z for b in boxes)
        )
        hi = bl.Position(
            max(b[1].x for b in boxes), max(b[1].y for b in boxes), max(b[1].z for b in boxes)
        )
        return lo, hi

    g_lo, g_hi = claw_box(
        [
            "giant_claw_base",
            "giant_claw_knuckle",
            "giant_claw_top",
            "giant_claw_lowjaw",
            "giant_claw_upjaw",
            "giant_claw_lowtip",
            "giant_claw_uptip",
            "giant_claw_lowtip2",
            "giant_claw_uptip2",
        ]
    )
    s_lo, s_hi = claw_box(["small_claw_base", "small_claw_cap", "rock"])
    tests.check(
        "one enormous claw, one small claw",
        (g_hi.y - g_lo.y) > 1.7 * (s_hi.y - s_lo.y)
        and (g_hi.z - g_lo.z) > 1.7 * (s_hi.z - s_lo.z)
        and (g_hi.x - g_lo.x) >= (s_hi.x - s_lo.x),
        f"giant {(g_hi.y - g_lo.y):.0f} deep x {(g_hi.z - g_lo.z):.1f} tall vs "
        f"small {(s_hi.y - s_lo.y):.0f} x {(s_hi.z - s_lo.z):.1f}",
    )
    rock = build.named("rock")
    cap = build.named("small_claw_cap")
    tests.check(
        "small claw holds the grey rock",
        str(rock.content.color) == str(GRAY)
        and abs(cap.alignment_box[0].z - rock.alignment_box[1].z) < 0.02,
        "rock clamped in the small claw",
    )
    tests.check(
        "squat proportions",
        build.width > build.height * 2.0,
        f"{build.width:.0f} wide, {build.height:.1f} tall",
    )
    return tests.report()
