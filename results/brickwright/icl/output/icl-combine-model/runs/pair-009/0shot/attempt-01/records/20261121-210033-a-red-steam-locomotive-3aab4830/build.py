import bricklayer as bl

from brickwright import TestContext

RED = bl.Color.RED
BLACK = bl.Color.BLACK
METAL = bl.Color.LIGHT_BLUISH_GRAY
PALE = bl.Color.WHITE
BROWN = bl.Color.REDDISH_BROWN
RAIL = bl.Color.DARK_BLUISH_GRAY

CHASSIS_Z = 21  # plates: underside of the locomotive frame
BOILER_TOP = 37  # plates


def create_build():
    """A red steam locomotive on eight black spider legs over a short track."""
    build = bl.LegoBuild()

    def P(part, x, y, zp, rot=None, name=None):
        """Place a part with the min corner of its alignment box at (x, y, zp plates)."""
        kw = {}
        if rot is not None:
            kw["rotation"] = rot
        if name:
            kw["name"] = name
        return build.add(part, (x, y, zp / 3.0), **kw)

    # ------------------------------------------------------------------ track
    for i, y0 in enumerate((-8, -5, -1, 2, 5)):
        P(bl.plate(6, 2, color=BROWN), -3, y0, 0, name="track_sleeper%d" % i)
    for i, (x0, y0, ln) in enumerate(
        ((-2, -8, 8), (1, -8, 8), (-2, 0, 6), (1, 0, 6))
    ):
        P(
            bl.tile(ln, 1, color=RAIL),
            x0,
            y0,
            1,
            rot=bl.Rotation.DEG_90,
            name="track_rail%d" % i,
        )

    # ------------------------------------------------------------- underframe
    P(
        bl.plate(14, 6, color=BLACK),
        -3,
        -7,
        CHASSIS_Z,
        rot=bl.Rotation.DEG_90,
        name="chassis",
    )

    # ------------------------------------------------- smokedrum / front boiler
    # bottom course carries the face on three SNOT bricks (six side studs)
    mounts = []
    for x0 in (-3, -1, 1):
        mounts.append(
            P(bl.Element("11211", RED), x0, -7, 22, name="face_mount%d" % x0)
        )
    P(bl.brick(6, 2, 1, color=RED), -3, -6, 22)
    for k, zp in enumerate((25, 28, 31, 34)):
        if k % 2:
            P(bl.brick(6, 1, 1, color=RED), -3, -7, zp)
            P(bl.brick(6, 2, 1, color=RED), -3, -6, zp)
        else:
            P(bl.brick(6, 2, 1, color=RED), -3, -7, zp)
            P(bl.brick(6, 1, 1, color=RED), -3, -5, zp)
    for y0 in (-7, -6, -5):  # red smokebox top
        P(bl.brick(6, 1, 1, color=RED), -3, y0, 37)
    P(bl.plate(6, 2, color=BLACK), -3, -7, 40, name="smokebox_lid")
    P(bl.plate(6, 1, color=BLACK), -3, -5, 40)

    # ------------------------------------------------------------------ boiler
    for k, zp in enumerate((22, 25, 28)):
        if k % 2:
            P(bl.brick(4, 1, 1, color=RED), -2, -4, zp)
            P(bl.brick(4, 2, 1, color=RED), -2, -3, zp)
            P(bl.brick(4, 2, 1, color=RED), -2, -1, zp)
        else:
            P(bl.brick(4, 2, 1, color=RED), -2, -4, zp)
            P(bl.brick(4, 2, 1, color=RED), -2, -2, zp)
            P(bl.brick(4, 1, 1, color=RED), -2, 0, zp)
    # rounded barrel crown
    P(bl.brick(2, 2, 1, color=RED), -1, -4, 31)
    P(bl.brick(2, 2, 1, color=RED), -1, -2, 31)
    P(bl.brick(2, 1, 1, color=RED), -1, 0, 31)
    P(bl.brick(2, 2, 1, color=RED), -1, -4, 34)
    P(bl.brick(2, 2, 1, color=RED), -1, -2, 34)
    P(bl.brick(2, 1, 1, color=RED), -1, 0, 34)
    # running boards beside the barrel
    P(bl.plate(5, 1, color=RED), -3, -4, 22, rot=bl.Rotation.DEG_90, name="board_l")
    P(bl.plate(5, 1, color=RED), 2, -4, 22, rot=bl.Rotation.DEG_90, name="board_r")

    # --------------------------------------------------------------------- cab
    for zp in (22, 25, 28, 31, 34):
        for y0 in (1, 3, 5):
            P(bl.brick(6, 2, 1, color=RED), -3, y0, zp)
    for y0 in (1, 3, 5):  # dark window band below the roof
        P(bl.brick(6, 2, 1, color=BLACK), -3, y0, 37)
    P(bl.plate(8, 6, color=BLACK), -4, 1, 40, name="cab_roof")

    # ------------------------------------------------------- chimney and dome
    P(bl.Element("3941", BLACK), -1, -6, 41, name="chimney")
    P(bl.Element("4032", BLACK), -1, -6, 44)
    P(bl.Element("3941", RED), -1, -3, BOILER_TOP, name="dome")
    P(bl.Element("4032", BLACK), -1, -3, 40)

    # ------------------------------------------------------------------- smoke
    P(bl.Element("3941", BLACK), -1, -6, 45, name="smoke0")
    P(bl.Element("4032", BLACK), -2, -6, 48)
    P(bl.Element("3941", BLACK), -2, -6, 49, name="smoke1")
    for nm, (sx, sy) in (("a", (-2, -6)), ("b", (-1, -5))):
        P(bl.Element("4073", BLACK), sx, sy, 52, name="smokepuff_" + nm)
        P(bl.Element("3062b", BLACK), sx, sy, 53, name="smokestack_" + nm)
        P(bl.Element("4073", BLACK), sx, sy, 56, name="smokecap_" + nm)

    # -------------------------------------------------------------------- face
    face_plate = bl.plate(6, 6, color=PALE)
    face = build.connect(
        face_plate,
        face_plate.find_connector("antistud", toward=bl.Position(-5, -5, 0)),
        to=mounts[0].find_connector(
            "open_stud", toward=bl.Position(-5, -7, 22 / 3.0)
        ),
        name="face",
    )

    def face_stud(x, zp):
        return face.find_connector("stud", toward=bl.Position(x, -7.4, zp / 3.0))

    # eyes
    for x in (-1.5, 1.5):
        eye = bl.Element("4073", BLACK)
        build.connect(
            eye, eye.find_connector("antistud"), to=face_stud(x, 33.75),
            name="eye%s" % x,
        )
    # jagged grin: interlocking pale fangs on a dark mouth (two rows)
    for row, zp in enumerate((26.25, 28.75)):
        for col in range(6):
            x = -2.5 + col
            tooth = bl.plate(1, 1, color=PALE if (col + row) % 2 == 0 else BLACK)
            build.connect(
                tooth,
                tooth.find_connector("antistud"),
                to=face_stud(x, zp),
                name="mouth%d_%d" % (row, col),
            )

    # ---------------------------------------------------------------- robot arm
    P(bl.Element("3941", METAL), 1, 3, 41, name="arm_post0")
    P(bl.Element("3941", METAL), 1, 3, 44, name="arm_post1")
    P(bl.Element("4032", METAL), 1, 3, 47, name="arm_collar0")
    joint = P(
        bl.Element("3700", METAL), 2, 3, 48, rot=bl.Rotation.DEG_90, name="arm_joint"
    )
    pin = bl.Element("2780", METAL)
    build.connect(
        pin,
        pin.find_connector("pin", toward=bl.Direction.LEFT),
        to=joint.find_connector("pin_hole"),
        name="arm_pin",
    )
    P(bl.Element("4032", METAL), 1, 3, 51, name="arm_collar1")
    P(bl.Element("3941", METAL), 1, 3, 52, name="arm_post2")
    P(
        bl.plate(12, 2, color=METAL), 1, -8, 55, rot=bl.Rotation.DEG_90,
        name="arm_beam",
    )
    P(
        bl.plate(8, 2, color=METAL), 1, -5, 56, rot=bl.Rotation.DEG_90,
        name="arm_beam2",
    )
    P(bl.brick(2, 2, 1, color=METAL), 1, 1, 57, name="arm_weight")

    # -------------------------------------------------------------------- claw
    for i, zp in enumerate((52, 49, 46)):
        P(bl.brick(2, 2, 1, color=METAL), 1, -8, zp, name="claw_drop%d" % i)
    P(bl.plate(6, 2, color=METAL), -1, -9, 45, name="claw_hub")
    P(
        bl.plate(6, 1, color=METAL), -1, -13, 44, rot=bl.Rotation.DEG_90,
        name="claw_prong_l",
    )
    P(
        bl.plate(6, 1, color=METAL), 4, -13, 44, rot=bl.Rotation.DEG_90,
        name="claw_prong_r",
    )
    P(
        bl.brick(2, 1, 1, color=METAL), -1, -13, 41, rot=bl.Rotation.DEG_90,
        name="claw_tip_l",
    )
    P(
        bl.brick(2, 1, 1, color=METAL), 4, -13, 41, rot=bl.Rotation.DEG_90,
        name="claw_tip_r",
    )
    P(
        bl.brick(2, 1, 1, color=METAL), -1, -13, 38, rot=bl.Rotation.DEG_90,
        name="claw_finger_l",
    )
    P(
        bl.brick(2, 1, 1, color=METAL), 4, -13, 38, rot=bl.Rotation.DEG_90,
        name="claw_finger_r",
    )

    # ------------------------------------------------------------- spider legs

    def leg(idx, x0, y0, steps):
        cx, cy = x0, y0
        z = CHASSIS_Z
        for i, (dx, dy) in enumerate(steps):
            if dx:
                px = cx if dx > 0 else cx - 1
                P(
                    bl.plate(2, 1, color=BLACK), px, cy, z - 1,
                    name="leg%d_knee%d" % (idx, i),
                )
            else:
                py = cy if dy > 0 else cy - 1
                P(
                    bl.plate(2, 1, color=BLACK), cx, py, z - 1,
                    rot=bl.Rotation.DEG_90, name="leg%d_knee%d" % (idx, i),
                )
            z -= 1
            cx += dx
            cy += dy
            P(
                bl.brick(1, 1, 1, color=BLACK), cx, cy, z - 3,
                name="leg%d_shin%d" % (idx, i),
            )
            z -= 3
        P(bl.plate(1, 1, color=BLACK), cx, cy, 0, name="leg%d_foot" % idx)

    out_r = [(1, 0)] * 5
    out_l = [(-1, 0)] * 5
    fwd_r = [(0, -1), (1, 0), (0, -1), (1, 0), (0, -1)]
    fwd_l = [(0, -1), (-1, 0), (0, -1), (-1, 0), (0, -1)]

    leg(0, 2, -6, fwd_r)  # front pair reaching forward
    leg(1, 2, -3, out_r)
    leg(2, 2, 2, out_r)
    leg(3, 2, 5, out_r)
    leg(4, -3, -6, fwd_l)
    leg(5, -3, -3, out_l)
    leg(6, -3, 2, out_l)
    leg(7, -3, 5, out_l)

    return build


def run_tests():
    """Create the build and return a report of which checks passed."""
    build = create_build()
    tests = TestContext(build)
    tests.check_no_floating()
    tests.check_no_collisions()
    tests.check_connected(expected_components=2)  # locomotive + separate track
    tests.check(
        "at most 400 parts", build.brick_count <= 400, "%d parts" % build.brick_count
    )

    leg_names = [n for n in build.names if n.startswith("leg")]
    hips = sorted({n.split("_")[0] for n in leg_names})
    tests.check("eight spider legs", len(hips) == 8, "%d legs" % len(hips))

    face = build.named("face")
    fb = face.bounding_box
    tests.check(
        "pale face on the front",
        "white" in str(face.content.color).lower() and fb[0].y < -6.5,
        "face bbox y=%.2f..%.2f, z=%.2f..%.2f"
        % (fb[0].y, fb[1].y, fb[0].z, fb[1].z),
    )

    claw = build.named("claw_prong_l").bounding_box
    tests.check(
        "two-pronged claw reaches over the front",
        claw[0].y < -11.0
        and claw[0].z > 12.0
        and build.named("claw_prong_r").bounding_box[0].x > claw[1].x,
        "claw front y=%.2f z=%.2f" % (claw[0].y, claw[0].z),
    )

    track = [p for n, p in build.names.items() if n.startswith("track_")]
    track_top = max(p.bounding_box[1].z for p in track)
    body_bottom = build.named("chassis").bounding_box[0].z
    tests.check(
        "locomotive stands above the track",
        body_bottom > track_top + 1.0,
        "body bottom %.2f vs track top %.2f" % (body_bottom, track_top),
    )

    smoke_top = build.named("smoke1").bounding_box[1].z
    chimney_top = build.named("chimney").bounding_box[1].z
    tests.check(
        "smoke rises from the chimney",
        smoke_top > chimney_top + 1.0,
        "smoke %.2f above chimney %.2f" % (smoke_top, chimney_top),
    )
    return tests.report()
