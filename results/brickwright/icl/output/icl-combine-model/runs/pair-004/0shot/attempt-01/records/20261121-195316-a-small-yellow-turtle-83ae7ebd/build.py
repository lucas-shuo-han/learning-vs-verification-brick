"""A yellow turtle wizard astride a wooden broom, beside a crystal ball.

The scene is a small diorama on a stone plate: the wizard sits on a brown
broomstick whose broad straw tail sweeps out behind him (held up by a discreet
transparent support), while his left hand aims a golden wand with a red gem at
a large crystal ball on an ornate gold-and-stone stand.
"""

import bricklayer as bl

from brickwright import TestContext

BLUE = bl.Color.BLUE
MEDIUM_BLUE = bl.Color.MEDIUM_BLUE
YELLOW = bl.Color.YELLOW
TAN = bl.Color.TAN
WARM_TAN = bl.Color.WARM_TAN
BROWN = bl.Color.REDDISH_BROWN
GOLD = bl.Color.PEARL_GOLD
GREEN = bl.Color.GREEN
DARK_GREEN = bl.Color.DARK_GREEN
BLACK = bl.Color.BLACK
TRANS = bl.Color.TRANS_CLEAR
RED = bl.Color.TRANS_RED
STONE = bl.Color.LIGHT_BLUISH_GRAY
DARK_STONE = bl.Color.DARK_BLUISH_GRAY


def create_build():
    """Return the finished :class:`bricklayer.LegoBuild`."""
    scene = _build_scene()
    build = bl.LegoBuild()
    # Present the diorama facing the default camera (front = +y).
    build.add(scene, (0, 0, 0), rotation=bl.Rotation.DEG_180, name="scene")
    return build


def _build_scene():
    """Assemble the diorama in its own (wizard faces -y) frame."""
    build = bl.LegoBuild()

    # ------------------------------------------------------------------ ground
    build.add(bl.plate(16, 16, STONE), (0, -2, 0), name="ground")

    # ------------------------------------------------- crystal ball and stand
    # Ornate pedestal: stone foot, gold collars, satin stone column.
    build.add(bl.plate(2, 2, DARK_STONE), (11, 3, 1 / 3), name="ped_foot")
    build.add(bl.Element("18674", GOLD), (11, 3, 2 / 3), name="ped_gold1")
    build.add(bl.Element("3941", DARK_STONE), (11, 3, 1.0), name="ped_column")
    build.add(bl.Element("18674", GOLD), (11, 3, 2.0), name="ped_gold2")
    for i, (x, y) in enumerate([(10, 3), (13, 3), (10, 5), (13, 5)]):
        build.add(bl.Element("6141", GOLD), (x, y, 1 / 3), name=f"ped_finial{i}")

    build.connect(
        bl.Element("20953", TRANS),
        "tube",
        to=build.named("ped_gold2").find_connector("open_stud"),
        name="crystal_ball",
    )

    # ------------------------------------------------------------------ broom
    # Wooden shaft running front-to-back beneath the wizard.
    build.add(
        bl.brick(10, 1, 1, color=BROWN),
        (5, 3, 5 / 3),
        rotation=bl.Rotation.DEG_90,
        name="broom_shaft",
    )
    build.add(bl.Element("6141", GOLD), (5, 3, 5 / 3 + 1.0), name="broom_knob")

    # Discreet transparent support beneath the tail end of the broom.
    build.add(bl.Element("6141", TRANS), (5, 9, 1 / 3), name="support_foot")
    build.add(bl.brick(1, 1, 1, color=TRANS), (5, 9, 2 / 3), name="support_post")

    # Broad straw tail: a stepped fan of straw that broadens toward the back.
    build.add(bl.plate(2, 2, TAN), (5, 7, 5 / 3 + 1.0), name="tail_neck")
    build.add(bl.plate(4, 2, TAN), (4, 9, 5 / 3 + 1.0), name="tail_fan")
    build.add(bl.plate(4, 2, WARM_TAN), (4, 11, 5 / 3 + 1.0), name="tail_tuft")
    for i, x in enumerate((4, 5, 6, 7)):
        build.add(
            bl.Element("6141", WARM_TAN if i % 2 else TAN),
            (x, 12, 5 / 3 + 4 / 3),
            name=f"straw_tip{i}",
        )

    # A few quiet props around the edge of the stone plate.
    build.add(bl.plate(2, 1, bl.Color.DARK_RED), (1, 2, 1 / 3), name="book_cover")
    build.add(bl.tile(2, 1, TAN), (1, 2, 2 / 3), name="book_pages")
    build.add(bl.brick(1, 1, 1, color=bl.Color.WHITE), (1, 0, 1 / 3), name="candle")
    build.add(bl.Element("6141", bl.Color.TRANS_YELLOW), (1, 0, 4 / 3), name="flame")
    build.add(bl.Element("6141", DARK_STONE), (3, 0, 1 / 3), name="pebble0")
    build.add(bl.Element("6141", STONE), (4, 1, 1 / 3), name="pebble1")

    # --------------------------------------------------------------- wizard
    # Robe hem resting on the broom, then the body: blue robe in front and a
    # green turtle shell across the back.
    build.add(bl.plate(4, 2, BLUE), (4, 4, 5 / 3 + 1.0), name="hem")
    build.add(bl.plate(3, 1, BLUE), (4, 4, 3.0), name="lap")
    build.add(bl.plate(4, 1, GREEN), (4, 6, 5 / 3 + 1.0), name="shell_base")
    for layer in range(2):
        z = 3.0 + layer
        build.add(
            bl.brick(4, 1, 1, color=MEDIUM_BLUE if layer else BLUE),
            (4, 5, z),
            name=f"robe_{layer}",
        )
        build.add(bl.brick(4, 1, 1, color=GREEN), (4, 6, z), name=f"shell_{layer}")

    # Domed shell on the back.
    build.add(bl.plate(4, 2, GREEN), (4, 6, 5.0), name="shell_shelf")
    build.add(bl.Element("18674", DARK_GREEN), (4, 6, 5 + 1 / 3), name="shell_cap")

    # Head poking forward: jaw row with a small beak, and an eye row above.
    build.add(bl.Element("11211", YELLOW), (5, 4, 5.0), name="head_jaw")
    build.add(bl.brick(2, 1, 1, color=YELLOW), (5, 5, 5.0), name="head_jaw_back")
    build.add(bl.Element("87087", YELLOW), (5, 4, 6.0), name="head_eye_r")
    build.add(bl.Element("87087", YELLOW), (6, 4, 6.0), name="head_eye_l")
    build.add(bl.brick(2, 1, 1, color=YELLOW), (5, 5, 6.0), name="head_back")

    jaw_studs = build.named("head_jaw").find_connectors("open_stud")
    build.connect(
        bl.plate(2, 1, color=YELLOW),
        bl.Element("3004", YELLOW).find_connector("antistud", toward=bl.Direction.RIGHT),
        to=min(jaw_studs, key=lambda c: c.position.x),
        name="beak",
    )

    for name in ("eye_r", "eye_l"):
        build.connect(
            bl.Element("11010", BLACK),
            bl.Element("11010", BLACK).find_connector("antistud", toward=bl.Direction.DOWN),
            to=build.named(f"head_{name}").find_connector("open_stud"),
            target_rotation=bl.rotation_about(bl.Direction.LEFT.value, 90),
            name=f"glasses_{name}",
        )

    # Pointed blue hat: wide round brim, cone body and a whip-thin tip.
    build.add(bl.Element("60474", BLUE), (4, 3, 7.0), name="hat_brim")
    build.add(bl.Element("3942c", BLUE), (5, 4, 7 + 1 / 3), name="hat_cone")
    build.connect(
        bl.Element("59900", BLUE),
        "tube",
        to=build.named("hat_cone").find_connector("open_stud"),
        name="hat_tip",
    )

    # Legs dangling either side of the shaft, feet pointing forward.
    build.add(bl.brick(1, 1, 1, color=YELLOW), (4, 4, 5 / 3), name="leg_r")
    build.add(bl.brick(1, 1, 1, color=YELLOW), (6, 4, 5 / 3), name="leg_l")
    build.add(
        bl.plate(2, 1, color=YELLOW), (4, 3, 4 / 3), rotation=bl.Rotation.DEG_90, name="foot_r"
    )
    build.add(
        bl.plate(2, 1, color=YELLOW), (6, 3, 4 / 3), rotation=bl.Rotation.DEG_90, name="foot_l"
    )

    # Right arm reaching forward to grip the handle, left arm holding the wand.
    build.add(
        bl.brick(2, 1, 1, color=YELLOW),
        (5, 2, 3.0),
        rotation=bl.Rotation.DEG_90,
        name="arm_r",
    )
    build.add(
        bl.plate(2, 1, BLUE),
        (5, 2, 4.0),
        rotation=bl.Rotation.DEG_90,
        name="sleeve_r",
    )
    build.add(bl.Element("6141", YELLOW), (5, 3, 5 / 3 + 1.0), name="hand_r")
    build.add(
        bl.Element("15712", YELLOW),
        (7, 4, 3.0),
        rotation=bl.Rotation.DEG_270,
        name="hand_l",
    )

    # Golden wand with a red gem, aimed at the crystal ball.
    wand = bl.Element("78258", GOLD)
    wand_grip = max(wand.find_connectors("bar"), key=lambda c: c.position.z)
    build.connect(
        wand,
        wand_grip,
        to=build.named("hand_l").find_connector("clip"),
        name="wand",
    )
    wand_tip = max(build.named("wand").find_connectors("post"), key=lambda c: c.position.x)
    build.connect(
        bl.Element("11127", RED),
        "open_stud",
        to=wand_tip,
        name="wand_gem",
    )

    return build


def run_tests():
    """Create the build and return a report of which checks passed."""
    build = create_build()
    tests = TestContext(build)
    tests.check_no_floating()
    tests.check_no_collisions()
    tests.check_connected(expected_components=1)
    tests.check("within part budget", build.brick_count <= 400, f"{build.brick_count} parts")
    leaves = build.flattened_placements
    ids = [p.content.ldraw_id for p in leaves]
    tests.check("crystal ball present", "20953" in ids)
    tests.check("golden wand present", "78258" in ids)
    tests.check("red gem present", "11127" in ids)
    tests.check("thick round glasses", ids.count("11010") == 2)
    tests.check("pointed hat present", "3942c" in ids and "59900" in ids)
    tests.check("turtle shell", ids.count("18674") >= 3 and ids.count("4740") == 0)
    tests.check("broad straw tail", ids.count("6141") >= 4)
    return tests.report()
