import bricklayer as bl

from brickwright import TestContext

# --- palette -----------------------------------------------------------------
STONE = bl.Color.LIGHT_BLUISH_GRAY
STEEL = bl.Color.PEARL_SILVER          # sword blades
IRON = bl.Color.DARK_BLUISH_GRAY       # dark metal
IRON_DARK = bl.Color.BLACK             # throne core / clips
BLUE = bl.Color.BLUE                   # knight's bright-blue armour
HELM = bl.Color.LIGHT_BLUISH_GRAY      # knight's helmet (horns stay ivory)

P = 1.0 / 3.0             # one plate
DAIS_TOP = 5 * P          # 1.667 - four plates of dais on the base plate
SEAT_TOP = 4.0 + P        # 4.333 - the seat plate's top face


def _blade(kind):
    return bl.Element(kind, STEEL)


def create_build():
    """A squat horned knight in blue armour seated on a throne built of swords."""
    b = bl.LegoBuild()

    # ---------------------------------------------------------------- stone base
    # a single continuous ground layer under dais and steps keeps them joined
    b.add(bl.plate(8, 4, color=STONE), (-4, -3, 0))
    b.add(bl.plate(8, 4, color=STONE), (-4, 1, 0))
    b.add(bl.plate(8, 2, color=STONE), (-4, 5, 0))
    b.add(bl.plate(8, 1, color=STONE), (-4, 7, 0))

    # three shallow stone steps (surfaces at 1, 2 and 3 plates)
    b.add(bl.tile(6, 1, color=STONE), (-3, -2, P))
    b.add(bl.plate(6, 1, color=STONE), (-3, -1, P))
    b.add(bl.tile(6, 1, color=STONE), (-3, -1, 2 * P))

    # low stone dais (top at DAIS_TOP)
    for y0 in (0, 2, 4, 6):
        b.add(bl.brick(8, 2, color=STONE), (-4, y0, P))
    b.add(bl.plate(8, 4, color=STONE), (-4, 0, 4 * P))
    b.add(bl.plate(8, 4, color=STONE), (-4, 4, 4 * P))
    b.add(bl.tile(8, 1, color=STONE), (-4, 0, DAIS_TOP))

    # ------------------------------------------------------------- throne support
    # slim dark column hidden between the sword legs
    b.add(bl.brick(2, 2, color=IRON), (-1, 4, DAIS_TOP))
    b.add(bl.brick(2, 2, color=IRON), (-1, 4, DAIS_TOP + 1.0))
    b.add(bl.plate(2, 2, color=IRON), (-1, 4, DAIS_TOP + 2.0))

    # --------------------------------------------------------------- throne seat
    b.add(bl.plate(6, 4, color=IRON), (-3, 4, 4.0))

    # ------------------------------------------------------- legs made of swords
    # four shortswords hang point-down at the seat corners, tips planted on pads
    grip = _blade("3847").find_connector("bar", toward=bl.Direction.DOWN)
    leg_spots = [(-3, 4, bl.Rotation.DEG_270), (2, 4, bl.Rotation.DEG_90),
                 (-3, 7, bl.Rotation.DEG_270), (2, 7, bl.Rotation.DEG_90)]
    for x, y, rot in leg_spots:
        b.add(bl.plate(1, 1, color=IRON_DARK), (x, y, SEAT_TOP))
        b.add(bl.plate(1, 1, color=IRON_DARK), (x, y, SEAT_TOP + P))
        cp = b.add(bl.Element("4085c", IRON_DARK), (x, y, SEAT_TOP + 2 * P), rotation=rot)
        b.connect(_blade("3847"), grip, to=cp.find_connector("clip"),
                  mounting=bl.Mounting(flip=True, angle=90))
    for x, y in ((-4, 4), (3, 4), (-4, 7), (3, 7)):
        b.add(bl.plate(1, 1, color=STONE), (x, y, DAIS_TOP))
        b.add(bl.tile(1, 1, color=STONE), (x, y, DAIS_TOP + P))

    # ------------------------------------------------------- tall back of swords
    # dark rail behind the knight; a fan of blades rises out of it
    b.add(bl.brick(4, 1, color=IRON), (-2, 5, SEAT_TOP))
    b.add(bl.brick(4, 1, color=IRON), (-2, 7, SEAT_TOP))

    back_specs = [(-2, 5, "18031", False, 90), (-1, 5, "59", True, 0),
                  (0, 5, "59", True, 0), (1, 5, "18031", False, 90),
                  (-2, 7, "59", True, 0), (1, 7, "59", True, 0)]
    for x, y, kind, flip, ang in back_specs:
        cp = b.add(bl.Element("4085c", IRON_DARK), (x, y, SEAT_TOP + 1.0),
                   rotation=bl.Rotation.DEG_180)
        b.connect(_blade(kind), "bar", to=cp.find_connector("clip"),
                  mounting=bl.Mounting(flip=flip, angle=ang))

    # ------------------------------------------------------------------- armrests
    # block post at each side, a curved sword laid flat on top of it
    for px in (-3, 2):
        b.add(bl.brick(1, 1, color=IRON_DARK), (px, 5, SEAT_TOP))
    cpr = b.add(bl.Element("44861", IRON_DARK), (-4, 5, SEAT_TOP + 1.0),
                rotation=bl.Rotation.DEG_180)
    cpl = b.add(bl.Element("44861", IRON_DARK), (2, 5, SEAT_TOP + 1.0))
    b.connect(_blade("2530"), "bar", to=cpr.find_connector("clip"),
              mounting=bl.Mounting(flip=True, angle=90))
    b.connect(_blade("2530"), "bar", to=cpl.find_connector("clip"),
              mounting=bl.Mounting(angle=90))

    # ------------------------------------------------------------------ the shovel
    # broad shovel planted blade-down at the right arm rest
    b.add(bl.brick(1, 1, color=IRON), (-4, 1, DAIS_TOP))
    b.add(bl.brick(1, 1, color=IRON), (-4, 1, DAIS_TOP + 1.0))
    b.add(bl.plate(1, 1, color=IRON), (-4, 1, DAIS_TOP + 2.0))
    b.add(bl.plate(2, 1, color=IRON_DARK), (-4, 1, DAIS_TOP + 2.0 + P),
          rotation=bl.Rotation.DEG_90)
    scp = b.add(bl.Element("4085c", IRON_DARK), (-4, 2, DAIS_TOP + 2.0 + 2 * P),
                rotation=bl.Rotation.DEG_180)
    b.connect(bl.Element("3837", bl.Color.REDDISH_BROWN), "bar",
              to=scp.find_connector("clip"),
              mounting=bl.Mounting(flip=True, angle=180))

    # ----------------------------------------------------------------- the knight
    knight = bl.minifig(
        torso_color=BLUE,
        arm_color=BLUE,
        hand_color=BLUE,
        leg_color=BLUE,
        hips_color=BLUE,
        headwear_id="53450c01",
        headwear_color=HELM,
        pose=bl.MinifigPose(left_leg=90, right_leg=90, left_arm=12, right_arm=12),
    )
    # seat him by mating a hip antistud to a stud on the seat
    target = bl.Position(0.5, 4.5, SEAT_TOP)  # front edge, legs over the dais
    best = None
    for pl in b.placements:
        for c in pl.connectors:
            if c.type.name != "stud" or abs(c.position.z - SEAT_TOP) > 0.01:
                continue
            d = (c.position - target).norm()
            if best is None or d < best[0]:
                best = (d, c)
    mount = knight.find_connector("antistud", toward=bl.Position(0.5, 0.16, 0.0))
    b.connect(knight, mount, to=best[1], target_rotation=bl.Rotation.DEG_0)

    return b


def run_tests():
    """Create the build and return a report of which checks passed."""
    build = create_build()
    tests = TestContext(build)
    tests.check_no_floating()
    tests.check_no_collisions()
    tests.check_connected(expected_components=1)

    ids = {p.content.ldraw_id for p in build.flattened_placements}
    colors = {(p.content.ldraw_id, p.content.color) for p in build.flattened_placements}
    tests.check("uses at most 400 parts", build.brick_count <= 400,
                f"{build.brick_count} parts")
    tests.check("horned viking helmet", "53450c01" in ids)
    tests.check("bright blue knight",
                ("973", BLUE) in colors and ("3817c", BLUE) in colors,
                "blue torso and legs")
    tests.check("broad shovel present", "3837" in ids)
    tests.check("many sword blades in the throne",
                sum(1 for p in build.flattened_placements
                    if p.content.ldraw_id in {"3847", "59", "18031", "2530"}) >= 9,
                "blade parts")
    bb = build.bounding_box
    tests.check("tall throne back", bb[1].z >= 8.5, f"height {bb[1].z:.2f}")
    return tests.report()
