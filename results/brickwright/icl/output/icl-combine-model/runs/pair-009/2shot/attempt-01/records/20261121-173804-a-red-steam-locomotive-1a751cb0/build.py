import bricklayer as bl

from brickwright import TestContext

RED = bl.Color.RED
BLACK = bl.Color.BLACK
DBG = bl.Color.DARK_BLUISH_GRAY
LBG = bl.Color.LIGHT_BLUISH_GRAY
WHITE = bl.Color.WHITE
BROWN = bl.Color.REDDISH_BROWN

P = 1.0 / 3.0


def create_build():
    b = bl.LegoBuild()

    def add(part, color, pos, rot=bl.Rotation.DEG_0, name=None):
        return b.add(bl.Element(part, color), pos, rot, name=name)

    def brick(w, d, h, color, pos, rot=bl.Rotation.DEG_0, name=None):
        return b.add(bl.brick(w, d, h, color=color), pos, rot, name=name)

    def plate(w, d, color, pos, rot=bl.Rotation.DEG_0, name=None):
        return b.add(bl.plate(w, d, color=color), pos, rot, name=name)

    # ------------------------------------------------------------------ track
    plate(8, 6, DBG, (-4, -4, 0), name="ballast_front")
    plate(8, 6, DBG, (-4, 2, 0), name="ballast_back")
    for i, y in enumerate((-3, 0, 3, 6)):
        plate(8, 1, BROWN, (-4, y, P), name="sleeper_%d" % i)
    for x in (-3, 2):
        plate(8, 1, LBG, (x, -4, 2 * P), bl.Rotation.DEG_90,
              name="rail_front_%d" % x)
        plate(4, 1, LBG, (x, 4, 2 * P), bl.Rotation.DEG_90,
              name="rail_back_%d" % x)

    # ------------------------------------------------------------ spider legs
    # Three staircase legs per side, each 8 x 1x2 bricks stepping down/outward.
    for x0, step in ((-5, -1), (3, 1)):
        for i, y in enumerate((-5, 0, 5)):
            for k in range(8):
                brick(2, 1, 1, BLACK, (x0 + step * k, y, 7 - k),
                      name="leg_%d_%d_%d" % (step, i, k))
    # Two front legs reach out ahead of the locomotive.
    for xi, x in enumerate((-3, 2)):
        for k in range(8):
            b.add(bl.brick(2, 1, 1, color=BLACK), (x, -6 - k, 7 - k),
                  bl.Rotation.DEG_90, name="front_leg_%d_%d" % (xi, k))

    # ---------------------------------------------------------------- wheels
    for side, mx, mrot in ((-1, -2, bl.Rotation.DEG_270),
                           (1, 1, bl.Rotation.DEG_90)):
        for i, y in enumerate((-2, 2, 6)):
            brick(2, 1, 1, BLACK, (mx, y, 6), mrot,
                  name="axle_post_%d_%d_a" % (side, i))
            brick(2, 1, 1, BLACK, (mx, y, 7), mrot,
                  name="axle_post_%d_%d_b" % (side, i))
            mount = b.add(bl.Element("11211", BLACK), (mx, y, 5), mrot,
                          name="axle_mount_%d_%d" % (side, i))
            facing = bl.Direction.RIGHT if side < 0 else bl.Direction.LEFT
            tgt = mount.find_connector(["stud", "open_stud"], facing=facing,
                                       toward=bl.Direction.FRONT)
            wheel = bl.Element("60474", BLACK)
            src = wheel.find_connector("antistud", toward=bl.Position(0.5, 0.5, 0))
            b.connect(wheel, src, to=tgt, name="wheel_%d_%d" % (side, i))

    # ----------------------------------------------------------------- frame
    for i, y in enumerate((-6, -4, -2, 0, 2, 4, 6, 8)):
        brick(8, 2, 1, BLACK, (-4, y, 8), name="frame_%d" % i)
    b.add(bl.plate(16, 8, color=BLACK), (-4, -6, 9), bl.Rotation.DEG_90,
          name="deck")

    # ---------------------------------------------------------------- boiler
    add("30414", DBG, (-3, -6, 28 / 3.0), name="face_mount")
    brick(2, 2, 1, BLACK, (1, -6, 28 / 3.0), name="boiler_a_front")
    for i, y in enumerate((-4, -2, 0, 2, 4)):
        brick(6, 2, 1, RED, (-3, y, 28 / 3.0), name="boiler_a_%d" % i)
    for i, y in enumerate((-6, -4, -2, 0, 2, 4)):
        color = BLACK if y == 0 else RED
        brick(6, 2, 1, color, (-3, y, 31 / 3.0), name="boiler_b_%d" % i)
    for i, y in enumerate((-6, -4, -2, 0, 2, 4)):
        b.add(bl.slope(2, 2, 1, color=RED), (-3, y, 34 / 3.0),
              bl.Rotation.DEG_270, name="boiler_sl_%d" % i)
        b.add(bl.slope(2, 2, 1, color=RED), (1, y, 34 / 3.0),
              bl.Rotation.DEG_90, name="boiler_sr_%d" % i)
        brick(2, 2, 1, RED, (-1, y, 34 / 3.0), name="boiler_top_%d" % i)

    # ------------------------------------------------------------------- cab
    for lvl in range(4):
        for i, y in enumerate((6, 8)):
            brick(8, 2, 1, RED, (-4, y, 28 / 3.0 + lvl),
                  name="cab_%d_%d" % (lvl, i))
    plate(8, 4, BLACK, (-4, 6, 40 / 3.0), name="cab_roof")

    # ------------------------------------------------- grinning pale face
    face = bl.LegoBuild()
    face.add(bl.plate(6, 4, color=WHITE), (0, 0, 0), name="face_panel")
    face.add(bl.plate(6, 2, color=BLACK), (0, 0, P), name="mouth")
    for i in (0, 2, 4):
        face.add(bl.plate(1, 1, color=WHITE), (i, 1, 2 * P),
                 name="tooth_top_%d" % i)
    for i in (1, 3, 5):
        face.add(bl.plate(1, 1, color=WHITE), (i, 0, 2 * P),
                 name="tooth_bottom_%d" % i)
    for i, x in enumerate((1, 4)):
        face.add(bl.Element("98138", BLACK), (x, 3, P), name="eye_%d" % i)

    mount = b.named("face_mount")
    side_studs = [c for c in mount.connectors
                  if c.type.name in ("stud", "open_stud") and c.axis.y < -0.5]
    tgt = min(side_studs, key=lambda c: abs(c.position.x + 0.5))
    src = face.find_connector("antistud", toward=bl.Position(2.5, 0.5, 0))
    b.connect(face, src, to=tgt,
              target_rotation=bl.rotation_about(bl.Vec3(1, 0, 0), 90),
              name="grinning_face")

    # ------------------------------------------------------ chimney and smoke
    add("3941", BLACK, (-1, -4, 37 / 3.0), name="chimney_0")
    add("3941", BLACK, (-1, -4, 40 / 3.0), name="chimney_1")
    plate(2, 2, BLACK, (-1, -4, 43 / 3.0), name="chimney_rim")
    add("3941", BLACK, (-1, -4, 44 / 3.0), name="smoke_0")
    add("3941", BLACK, (-1, -3, 47 / 3.0), name="smoke_1")
    add("3941", BLACK, (-1, -2, 50 / 3.0), name="smoke_2")
    add("6222", BLACK, (-2, -3, 53 / 3.0), name="smoke_3")
    add("3941", BLACK, (-1, -2, 56 / 3.0), name="smoke_4")
    add("6222", BLACK, (-2, -1, 59 / 3.0), name="smoke_5")
    add("3941", BLACK, (-1, 1, 62 / 3.0), name="smoke_6")
    plate(2, 2, BLACK, (-1, 2, 65 / 3.0), name="smoke_7")
    add("3941", DBG, (-1, 2, 37 / 3.0), name="dome_0")
    plate(2, 2, DBG, (-1, 2, 40 / 3.0), name="dome_1")

    # ------------------------------------------------------- jointed metal arm
    plate(4, 4, DBG, (-4, 6, 41 / 3.0), name="arm_base")
    brick(2, 2, 1, DBG, (-4, 7, 42 / 3.0), name="arm_riser_0")
    brick(2, 2, 1, DBG, (-4, 7, 45 / 3.0), name="arm_riser_1")
    brick(2, 2, 1, DBG, (-4, 7, 48 / 3.0), name="arm_riser_2")
    plate(4, 4, DBG, (-5, 5, 51 / 3.0), name="arm_shoulder")
    plate(2, 2, DBG, (-3, 5, 52 / 3.0), name="elbow_disc")
    for i, y in enumerate((5, 3, 1, -1, -3, -5, -7)):
        brick(2, 2, 1, LBG, (-5, y, 52 / 3.0), name="arm_beam_%d" % i)
    plate(16, 2, LBG, (-5, -9, 55 / 3.0), bl.Rotation.DEG_90, name="arm_top")
    # open two-pronged claw reaching over the front
    plate(10, 2, LBG, (-5, -10, 56 / 3.0), name="claw_crosshead")
    plate(2, 2, DBG, (-3, -10, 57 / 3.0), name="wrist_disc")
    for i, x in enumerate((-5, 3)):
        brick(2, 1, 3, LBG, (x, -10, 47 / 3.0), name="claw_prong_%d" % i)
        hook_x = x + 1 if x < 0 else x - 1
        brick(2, 1, 1, LBG, (hook_x, -10, 44 / 3.0), name="claw_hook_%d" % i)

    return bl.translate_to_ground(b)


def run_tests():
    build = create_build()
    tests = TestContext(build)
    tests.check_no_floating()
    tests.check_no_collisions()
    # The rails are a separate piece of scenery: the locomotive is lifted
    # clear of them on its spider legs, so the model is two assemblies.
    tests.check_connected(expected_components=2)
    tests.check("at most 400 parts", build.brick_count <= 400,
               "%d parts" % build.brick_count)

    names = build.names
    feet_names = [n for n in names
                  if (n.startswith("leg_") or n.startswith("front_leg_"))
                  and n.endswith("_7")]
    tests.check("eight spider legs", len(feet_names) == 8, str(len(feet_names)))

    feet = [names[n] for n in feet_names]
    low = [p for p in feet if abs(p.bounding_box[0].z) < 0.01]
    tests.check("every leg reaches the ground", len(low) == 8,
               "%d of 8 feet on the ground" % len(low))

    wheels = [p for n, p in names.items() if n.startswith("wheel_")]
    wheel_count = sum(c for e, c in build.list_elements().items()
                      if e.ldraw_id == "60474")
    tests.check("six black wheels", len(wheels) == 6 and wheel_count == 6,
               "%d wheels" % len(wheels))
    tests.check("wheels suspended above the rails",
               all(p.bounding_box[0].z > 1.0 for p in wheels),
               "lowest wheel bottom %.2f vs rail top 1.0"
               % min(p.bounding_box[0].z for p in wheels))

    track_low = build.named("rail_front_-3").bounding_box
    tests.check("short track under the wheels",
               0 < track_low[1].z <= 1.2 and track_low[1].y - track_low[0].y >= 7)

    face = build.named("grinning_face").bounding_box
    tests.check("pale grinning face at the front",
               face[0].y < -6.0 and face[1].z - face[0].z > 2.5,
               "face span z %.2f..%.2f" % (face[0].z, face[1].z))
    tooth_count = sum(c for e, c in build.list_elements().items()
                      if e.ldraw_id == "3024" and e.color == WHITE)
    tests.check("sharp teeth", tooth_count >= 6, "%d teeth" % tooth_count)

    left_prong = build.named("claw_prong_0").bounding_box
    right_prong = build.named("claw_prong_1").bounding_box
    gap = right_prong[0].x - left_prong[1].x
    tests.check("claw open wide above the front",
               gap >= 4.0 and left_prong[0].y < face[0].y
               and left_prong[0].z > face[1].z,
               "prong gap %.2f studs" % gap)

    base = build.named("arm_base").bounding_box
    tests.check("arm rises from the roof", abs(base[0].z - (41 / 3.0)) < 0.05)
    tests.check("arm reaches over the front",
               left_prong[0].y < -8.0 and left_prong[1].z > base[1].z)

    chimney = build.named("chimney_1").bounding_box
    smoke = build.named("smoke_3").bounding_box
    tests.check("black smoke above the chimney",
               smoke[0].z > chimney[1].z - 0.5 and smoke[0].x > -3.0,
               "smoke from z%.2f" % smoke[0].z)

    return tests.report()
