import bricklayer as bl

from brickwright import TestContext

# ----------------------------------------------------------------------------
# palette
# ----------------------------------------------------------------------------
WHITE = bl.Color.WHITE
RED = bl.Color.RED
BLACK = bl.Color.BLACK
DGRAY = bl.Color.DARK_BLUISH_GRAY
ORANGE = bl.Color.BRIGHT_LIGHT_ORANGE
GREEN = bl.Color.BRIGHT_GREEN
CLEAR = bl.Color.TRANS_CLEAR

BASE_TOP = 1 / 3          # top of the flat base plate
PAD_TOP = 2 / 3           # top of the smooth tile the wheel rests on
HUB_X, HUB_Y = 4.5, 4.0   # wheel centre in plan view

FR = bl.Anchor.FRONT_RIGHT


# ----------------------------------------------------------------------------
# main build
# ----------------------------------------------------------------------------


def create_build():
    build = bl.LegoBuild()

    # ---------------- base ----------------
    base = build.add(bl.plate(8, 8, color=DGRAY), (0, 0, 0), name="base")
    build.add(bl.tile(4, 4, color=DGRAY), (2, 2, BASE_TOP), name="pad")

    # ---------------- wheel ----------------
    wheel_el = bl.Element("56904c01", BLACK)
    hub_local = wheel_el.find_connector("axle_hole").position
    rot = bl.Rotation.DEG_90
    hub_z = PAD_TOP - wheel_el.bounding_box[0].z
    hub = bl.Position(HUB_X, HUB_Y, hub_z)
    wheel = build.add_raw(
        wheel_el,
        bl.Pose(rotation=rot.matrix, translation=hub - rot.rotate(hub_local)),
        name="wheel",
    )

    # ---------------- axle ----------------
    axle = build.connect(
        bl.Element("3705", BLACK), "axle",
        to=wheel.find_connector("axle_hole"), name="axle",
    )
    axle_conn = axle.find_connector("axle")

    # ---------------- fork prongs (also carry the pedals) ----------------
    prong_l = build.connect(
        bl.Element("3700", RED), "pin_hole", to=axle_conn,
        mounting=bl.Mounting(offset=HUB_X - 2.5), name="prong_l",
    )
    prong_r = build.connect(
        bl.Element("3700", RED), "pin_hole", to=axle_conn,
        mounting=bl.Mounting(offset=HUB_X - 5.5), name="prong_r",
    )

    # pedals: 1x2 plate cantilevered forward from each prong's front stud
    build.add(bl.plate(2, 1, color=BLACK), (0, -1, 1), bl.Rotation.DEG_90,
              relative_to=prong_l, anchor=FR, target_anchor=FR, name="pedal_l")
    build.add(bl.plate(2, 1, color=BLACK), (0, -1, 1), bl.Rotation.DEG_90,
              relative_to=prong_r, anchor=FR, target_anchor=FR, name="pedal_r")

    # fork legs above the rear stud of each prong
    leg_l = build.add(bl.brick(1, 1, color=RED), (0, 1, 1), relative_to=prong_l,
                      anchor=FR, target_anchor=FR, name="leg_l")
    leg_l2 = build.stack(bl.brick(1, 1, color=RED), on=leg_l, name="leg_l2")
    leg_r = build.add(bl.brick(1, 1, color=RED), (0, 1, 1), relative_to=prong_r,
                      anchor=FR, target_anchor=FR, name="leg_r")
    build.stack(bl.brick(1, 1, color=RED), on=leg_r, name="leg_r2")

    # crown plate bridging the two legs
    crown = build.add(bl.plate(6, 2, color=RED), (-1, -1, 1), relative_to=leg_l2,
                      anchor=FR, target_anchor=FR, name="crown")
    # seat post + saddle
    post = build.stack(bl.brick(2, 2, color=RED), on=crown, offset=(2, 0, 0), name="post")
    seat = build.stack(bl.plate(4, 2, color=BLACK), on=post, offset=(-1, 0, 0), name="seat")

    # ---------------- clear brace (a slim transparent strut base -> frame) --------
    foot = build.add(bl.Element("4032", CLEAR), (0, 2, BASE_TOP), name="brace_foot")
    head_el = bl.Element("3941", CLEAR)
    head = build.connect(
        head_el, head_el.find_connector("stud", toward=bl.Position(0.5, 0.5, 1.0)),
        to=crown.find_connector("antistud", toward=bl.Position(1.5, 3.5, 0.0)),
        name="brace_head",
    )
    build.connect(bl.Element("3706", CLEAR), "axle",
                  to=foot.find_connector("axle_hole"),
                  mounting=bl.Mounting(offset=-2.685), name="brace_shaft")

    # ---------------- frog ----------------
    build.add(bl.Element("33320", GREEN), (6, 1, BASE_TOP), bl.Rotation.DEG_270, name="frog")

    # ---------------- pelican ----------------
    body_bot = build.stack(bl.plate(6, 4, color=WHITE), on=seat, offset=(0, -2, 0),
                           rotation=bl.Rotation.DEG_90, name="body_bot")
    lower_f = build.stack(bl.brick(4, 2, color=WHITE), on=body_bot, name="low_f")
    lower_m = build.stack(bl.brick(4, 2, color=WHITE), on=body_bot, offset=(0, 2, 0),
                          name="low_m")
    lower_b = build.stack(bl.brick(4, 2, color=WHITE), on=body_bot, offset=(0, 4, 0),
                          name="low_b")
    # wings: an inner shoulder plate plus a swept wing plate stepped up one plate
    build.add(bl.plate(4, 2, color=WHITE), (-2, 0, 1), relative_to=lower_m,
              anchor=FR, target_anchor=FR, name="shoulder_l")
    build.add(bl.plate(4, 2, color=WHITE), (2, 0, 1), relative_to=lower_m,
              anchor=FR, target_anchor=FR, name="shoulder_r")
    build.add(bl.Element("78443", WHITE), (-4, 0, 4 / 3), bl.Rotation.DEG_90,
              relative_to=lower_m, anchor=FR, target_anchor=FR, name="wing_l")
    build.add(bl.Element("78444", WHITE), (2, 0, 4 / 3), bl.Rotation.DEG_90,
              relative_to=lower_m, anchor=FR, target_anchor=FR, name="wing_r")
    # dark primary feathers at the wing tips
    build.add(bl.plate(2, 1, color=BLACK), (-4, 1, 5 / 3), relative_to=lower_m,
              anchor=FR, target_anchor=FR, name="tip_l")
    build.add(bl.plate(2, 1, color=BLACK), (6, 1, 5 / 3), relative_to=lower_m,
              anchor=FR, target_anchor=FR, name="tip_r")
    # tapering tail at the back of the body
    build.add(bl.slope(4, 2, 1, color=WHITE), (0, 0, 1), bl.Rotation.DEG_180,
              relative_to=lower_b, anchor=FR, target_anchor=FR, name="tail")

    # neck rising at the front of the body
    neck = build.add(bl.brick(2, 2, color=WHITE), (1, 0, 1), relative_to=lower_f,
                     anchor=FR, target_anchor=FR, name="neck")
    # long flat beak: plate reaching forward over the neck
    beak = build.add(bl.plate(6, 2, color=ORANGE), (0, -4, 1), bl.Rotation.DEG_90,
                     relative_to=neck, anchor=FR, target_anchor=FR, name="beak")
    # pouch under the beak
    build.add(bl.slope(2, 3, 1, color=ORANGE), (0, 1, -1), relative_to=beak,
              anchor=FR, target_anchor=FR, name="pouch")
    # head: side-mounted round eyes so the pelican reads from every angle
    head_l = build.add(bl.Element("4070", WHITE), (0, 2, 1 / 3), bl.Rotation.DEG_270,
                       relative_to=beak, anchor=FR, target_anchor=FR, name="head_l")
    head_r = build.add(bl.Element("4070", WHITE), (1, 2, 1 / 3), bl.Rotation.DEG_90,
                       relative_to=beak, anchor=FR, target_anchor=FR, name="head_r")
    build.add(bl.brick(1, 1, color=WHITE), (0, 3, 1 / 3), relative_to=beak,
              anchor=FR, target_anchor=FR, name="head_bl")
    build.add(bl.brick(1, 1, color=WHITE), (1, 3, 1 / 3), relative_to=beak,
              anchor=FR, target_anchor=FR, name="head_br")
    # eyes
    for head, face in ((head_l, bl.Direction.RIGHT), (head_r, bl.Direction.LEFT)):
        stud = head.find_connector("open_stud", facing=face)
        build.connect(bl.Element("4073", BLACK), "tube", to=stud)

    # ---------------- legs + feet ----------------
    for dx in (0, 3):
        foot = build.add(bl.plate(2, 1, color=ORANGE), (dx, 0, -10 / 3),
                         bl.Rotation.DEG_90, relative_to=body_bot,
                         anchor=FR, target_anchor=FR, name=f"foot{dx}")
        leg = build.stack(bl.brick(1, 1, color=ORANGE), on=foot, name=f"leg{dx}_1")
        leg = build.stack(bl.brick(1, 1, color=ORANGE), on=leg)
        build.stack(bl.brick(1, 1, color=ORANGE), on=leg)

    return build


def run_tests():
    build = create_build()
    tests = TestContext(build)
    tests.check_no_floating()
    tests.check_no_collisions()
    tests.check_connected(expected_components=1)
    tests.check("under 400 parts", build.brick_count <= 400)

    named = build.named
    base = named("base")
    pad = named("pad")
    wheel = named("wheel")
    crown = named("crown")
    frog = named("frog")

    base_top = base.alignment_box[1].z
    pad_top = pad.alignment_box[1].z

    # --- exactly one black wheel, resting on the base ---
    wheels = [p for p in build.flattened_placements
              if p.content.ldraw_id == "56904c01"]
    tests.check("single black wheel", len(wheels) == 1
                and wheels[0].content.color == BLACK)
    tests.check("wheel touches the base",
                abs(wheel.bounding_box[0].z - pad_top) < 0.02,
                f"wheel bottom {wheel.bounding_box[0].z:.3f} vs pad top {pad_top:.3f}")

    # --- discreet clear brace from the base up to the frame ---
    clear_parts = [p for p in build.flattened_placements
                   if p.content.color == CLEAR]
    shaft = named("brace_shaft")
    tests.check("clear brace ties base to frame",
                len(clear_parts) >= 2
                and shaft.bounding_box[0].z - base_top < 0.25
                and crown.alignment_box[0].z - shaft.bounding_box[1].z < 0.35,
                f"{len(clear_parts)} clear parts, shaft {shaft.bounding_box[0].z:.2f}"
                f"-{shaft.bounding_box[1].z:.2f}")

    # --- frog stands on the same base, in bright green ---
    tests.check("bright green frog on the base",
                frog.content.ldraw_id == "33320"
                and frog.content.color == GREEN
                and abs(frog.bounding_box[0].z - base_top) < 0.02,
                f"frog bottom {frog.bounding_box[0].z:.3f}")

    # --- feet on opposite pedals (one pedal either side of the wheel) ---
    pedal_l, pedal_r = named("pedal_l"), named("pedal_r")
    foot_l, foot_r = named("foot0"), named("foot3")
    tests.check("pedals straddle the wheel",
                pedal_l.bounding_box[1].x <= wheel.bounding_box[0].x
                and pedal_r.bounding_box[0].x >= wheel.bounding_box[1].x,
                f"pedals {pedal_l.bounding_box[0].x:.1f}/{pedal_r.bounding_box[0].x:.1f}")
    tests.check("feet rest on the pedals",
                abs(foot_l.bounding_box[0].z - pedal_l.alignment_box[1].z) < 0.02
                and abs(foot_r.bounding_box[0].z - pedal_r.alignment_box[1].z) < 0.02,
                f"foot {foot_l.bounding_box[0].z:.3f} pedal top"
                f" {pedal_l.alignment_box[1].z:.3f}")

    # --- wings extended well beyond the body ---
    body = named("body_bot")
    wing_l, wing_r = named("wing_l"), named("wing_r")
    span = wing_r.bounding_box[1].x - wing_l.bounding_box[0].x
    tests.check("wings extended for balance",
                span > body.bounding_box[1].x - body.bounding_box[0].x + 5,
                f"wing span {span:.1f} studs")

    # --- long pelican beak projecting in front of the head ---
    beak = named("beak")
    tests.check("long orange beak",
                beak.content.color == ORANGE
                and beak.bounding_box[0].y < body.bounding_box[0].y - 2,
                f"beak front y={beak.bounding_box[0].y:.2f}")

    return tests.report()
