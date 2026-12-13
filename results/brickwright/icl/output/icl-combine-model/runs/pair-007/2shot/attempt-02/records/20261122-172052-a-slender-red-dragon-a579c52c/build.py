import bricklayer as bl

from brickwright import TestContext


def create_build():
    """A red sailboat whose lion-head bow faces a red dragon and a golden gong."""
    build = bl.LegoBuild()
    C = bl.Color

    def elem(part_id, color, x, y, z, rotation=bl.Rotation.DEG_0, name=None):
        return build.add(
            bl.Element(part_id, color), (x, y, z), rotation=rotation, name=name
        )

    def brick(width, depth, color, x, y, z, rotation=bl.Rotation.DEG_0, name=None):
        return build.add(
            bl.brick(width, depth, color=color), (x, y, z), rotation=rotation, name=name
        )

    def plate(width, depth, color, x, y, z, rotation=bl.Rotation.DEG_0, name=None):
        return build.add(
            bl.plate(width, depth, color=color), (x, y, z), rotation=rotation, name=name
        )

    # ------------------------------------------------------------------ hull
    # A broad red hull with a tan deck.  The thick side walls carry every deck
    # plate, so the whole boat is one load path.
    build.add_raw(bl.fill_box((0, 0, 0), (16, 28, 1 / 3), C.RED))
    for z in (1 / 3, 4 / 3, 7 / 3):
        for x in (0, 15):
            for y, length in ((0, 12), (12, 12), (24, 4)):
                brick(
                    length, 1, C.RED, x, y, z,
                    rotation=bl.Rotation.DEG_90,
                )
        for y in (0, 27):
            brick(12, 1, C.RED, 1, y, z)
            brick(2, 1, C.RED, 13, y, z)

    for y in (0, 6, 12, 18):
        plate(16, 6, C.TAN, 0, y, 10 / 3)
    for y in (24, 26):
        plate(16, 2, C.TAN, 0, y, 10 / 3)

    # Low stern rail gives the little boat a clear bow-to-stern direction.
    brick(12, 1, C.DARK_RED, 1, 27, 11 / 3)
    brick(2, 1, C.DARK_RED, 13, 27, 11 / 3)

    # raised bow deck under the lion head
    plate(8, 4, C.RED, 4, 0, 11 / 3, name="bow_deck")

    # -------------------------------------------------------------- sail/mast
    for i in range(8):
        elem("3062b", C.REDDISH_BROWN, 8, 23, 11 / 3 + i, name=f"mast_{i}")

    sail_rows = (
        (2, 12), (2, 12), (3, 10), (3, 10),
        (4, 8), (4, 8), (5, 6), (6, 4),
    )
    for i, (x, width) in enumerate(sail_rows):
        brick(width, 1, C.WHITE, x, 21, 11 / 3 + i, name=f"sail_{i}")
    plate(
        3, 2, C.WHITE, 7, 21, 35 / 3,
        rotation=bl.Rotation.DEG_90, name="sail_peak",
    )

    # ------------------------------------------------------------- lion head
    # White mane base, back wall and side curls.
    plate(10, 2, C.WHITE, 3, 4, 11 / 3, name="mane_base")
    for z in (4, 5):
        brick(6, 2, C.RED, 5, 1, z)
        brick(6, 1, C.RED, 5, 3, z)
    for z in (4, 5, 6, 7, 8):
        brick(10, 1, C.WHITE, 3, 4, z, name=f"mane_back_{z}")
    for x in (3, 11):
        for z in (4, 5, 6, 7, 8):
            brick(2, 2, C.WHITE, x, 2, z, name=f"mane_side_{x}_{z}")
    plate(2, 2, C.WHITE, 3, 3, 9)
    plate(2, 2, C.WHITE, 11, 3, 9)

    # The face is split around two side-stud eye mounts and a nose mount.
    for z in (6, 7, 8, 9):
        brick(6, 2, C.RED, 5, 2, z)
        if z == 8:
            brick(1, 1, C.RED, 5, 1, z)
            elem("4070", C.RED, 6, 1, z, name="lion_eye_l_mount")
            brick(2, 1, C.RED, 7, 1, z)
            elem("4070", C.RED, 9, 1, z, name="lion_eye_r_mount")
            brick(1, 1, C.RED, 10, 1, z)
        elif z == 6:
            brick(3, 1, C.RED, 5, 1, z)
            elem("4070", C.RED, 8, 1, z, name="lion_nose_mount")
            brick(2, 1, C.RED, 9, 1, z)
        else:
            brick(6, 1, C.RED, 5, 1, z)

    for mount_name, name in (
        ("lion_eye_l_mount", "lion_eye_l"),
        ("lion_eye_r_mount", "lion_eye_r"),
    ):
        mount = build.named(mount_name)
        eye = bl.Element("98138p07", C.WHITE)
        build.connect(
            eye,
            eye.find_connector("tube", toward=bl.Position(0, 0, 0)),
            to=mount.find_connector("open_stud", facing=bl.Direction.FRONT),
            name=name,
        )
    nose_mount = build.named("lion_nose_mount")
    nose = bl.Element("3070b", C.BLACK)
    build.connect(
        nose,
        nose.find_connector("antistud", toward=bl.Position(0, 0, 0)),
        to=nose_mount.find_connector("open_stud", facing=bl.Direction.FRONT),
        name="lion_nose",
    )

    # Two curved yellow horns.
    for x, side in ((6, "l"), (10, "r")):
        root = elem("85861", C.YELLOW, x, 3, 10, name=f"lion_horn_root_{side}")
        horn = bl.Element("13564", C.YELLOW)
        build.connect(
            horn,
            horn.find_connector("bar", toward=bl.Position(0, 0, 0)),
            to=root.find_connector("clip"),
            mounting=bl.Mounting(angle=180 if side == "r" else 0),
            name=f"lion_horn_{side}",
        )

    # ---------------------------------------------------------- dragon: tail
    # Four curved bricks make a coiled ring on the deck.
    for x, y, turn in ((2, 12, 270), (6, 12, 0), (6, 16, 90), (2, 16, 180)):
        elem(
            "48092", C.RED, x, y, 11 / 3,
            rotation=bl.Rotation(turn // 90), name=f"tail_{turn}",
        )

    # Feet, short legs and hips.  The dragon is deliberately slender.
    plate(2, 1, C.RED, 5, 14, 11 / 3, rotation=bl.Rotation.DEG_90)
    plate(2, 1, C.RED, 6, 14, 11 / 3, rotation=bl.Rotation.DEG_90)
    for x in (5, 6):
        for z in (4, 5):
            brick(1, 1, C.RED, x, 15, z)
    plate(2, 2, C.RED, 5, 14, 6, name="dragon_hips")

    # Torso: a red back row and a front row with side studs for the pale belly
    # and for the arms.  Four layers keep the figure in scale with the sail.
    for i in range(4):
        z = 19 / 3 + i
        brick(2, 1, C.RED, 5, 14, z, rotation=bl.Rotation.DEG_90)
        front = elem(
            "11211", C.RED, 6, 14, z,
            rotation=bl.Rotation.DEG_90, name=f"dragon_body_{i}",
        )
        if i in (1, 3):
            belly = bl.tile(2, 1, color=C.TAN)
            build.connect(
                belly,
                belly.find_connector("antistud", toward=bl.Position(0.5, 0, 0)),
                to=front.find_connector(
                    "stud",
                    facing=bl.Direction.LEFT,
                    toward=bl.Position(7, 14.5, 0),
                ),
                name=f"dragon_belly_{i}",
            )

    # Head base, broad red skull and forward snout.
    plate(6, 2, C.RED, 5, 13, 31 / 3)
    plate(6, 1, C.RED, 5, 15, 31 / 3)
    for z in (32 / 3, 35 / 3, 38 / 3):
        brick(4, 2, C.RED, 5, 13, z)
        brick(4, 1, C.RED, 5, 15, z)
    for z in (32 / 3, 35 / 3):
        brick(2, 2, C.RED, 9, 14, z, name=f"dragon_snout_{z}")

    # Eyes are side-stud bricks on the top of the snout.  Their crown studs
    # also anchor the two long curled whiskers.
    eye_mounts = {}
    for y, name in ((14, "dragon_eye_l"), (15, "dragon_eye_r")):
        mount = elem("87087", C.RED, 9, y, 38 / 3, rotation=bl.Rotation.DEG_90)
        eye_mounts[y] = mount
        eye = bl.Element("98138p07", C.WHITE)
        build.connect(
            eye,
            eye.find_connector("tube", toward=bl.Position(0, 0, 0)),
            to=mount.find_connector("open_stud", facing=bl.Direction.LEFT),
            name=name,
        )

    plate(2, 2, C.TAN, 9, 14, 41 / 3, name="whisker_base")
    for y, name, angle in ((14, "whisker_l", 0), (15, "whisker_r", 0)):
        whisker_root = elem(
            "85861", C.TAN, 10, y, 42 / 3, name=f"{name}_root"
        )
        whip = bl.Element("88704", C.TAN)
        build.connect(
            whip,
            whip.find_connector("post", toward=bl.Direction.DOWN),
            to=whisker_root.find_connector("open_stud"),
            mounting=bl.Mounting(angle=angle),
            name=name,
        )

    # Little antlers above the head.
    for x, name in ((6, "antler_l"), (8, "antler_r")):
        root = elem("85861", C.TAN, x, 14, 41 / 3)
        antler = bl.Element("1613", C.TAN)
        build.connect(
            antler,
            antler.find_connector("post"),
            to=root.find_connector("open_stud"),
            name=name,
        )

    # ------------------------------------------------------------- gong stand
    # A compact dark-red column behind the gong.  The short clip-bar leaves
    # the whole face of the gong clear for the mallet.
    for i in range(5):
        brick(
            2, 1, C.DARK_RED, 14, 12, 11 / 3 + i,
            rotation=bl.Rotation.DEG_90,
        )
    plate(2, 1, C.DARK_RED, 14, 12, 26 / 3, rotation=bl.Rotation.DEG_90)
    plate(2, 1, C.DARK_RED, 14, 12, 27 / 3, rotation=bl.Rotation.DEG_90)
    support = elem(
        "87087", C.DARK_RED, 14, 12, 28 / 3,
        rotation=bl.Rotation.DEG_270, name="gong_support",
    )
    support_stud = support.find_connector("open_stud", facing=bl.Direction.RIGHT)
    short_bar = bl.Element("3484", C.RED)
    bar_placement = build.connect(
        short_bar,
        short_bar.find_connector("post", toward=bl.Position(0, 0, 1)),
        to=support_stud,
        name="gong_bar",
    )
    gong_connector = [
        c for c in bar_placement.connectors if c.type.name == "bar"
    ][0]
    gong = bl.Element("44375b", C.PEARL_GOLD)
    build.connect(
        gong,
        gong.find_connector("clip", toward=bl.Position(0, 0, 0)),
        to=gong_connector,
        name="gong",
    )

    # --------------------------------------------------------------- dragon arms
    # Lower arm: the hand grips the bottom rim of the gong.
    lower_front = build.named("dragon_body_0")
    lower_stud = lower_front.find_connector(
        "stud", facing=bl.Direction.LEFT, toward=bl.Position(7, 14.5, 0)
    )
    rim_arm = bl.Element("30374", C.RED)
    rim_arm_placement = build.connect(
        rim_arm,
        rim_arm.find_connector("post", toward=bl.Position(0, 0, 1)),
        to=lower_stud,
        name="rim_arm",
    )
    rim_bar = rim_arm_placement.find_connector(
        "bar", toward=bl.Position(10, 14.5, 8)
    )
    rim_hand = bl.Element("60475b", C.RED)
    build.connect(
        rim_hand,
        rim_hand.find_connector("clip", toward=bl.Position(0, -1, 0.5)),
        to=rim_bar,
        mounting=bl.Mounting(offset=-2),
        name="rim_hand",
    )

    # Upper arm: the hand holds a small mallet raised toward the gong.
    upper_front = build.named("dragon_body_2")
    upper_stud = upper_front.find_connector(
        "stud", facing=bl.Direction.LEFT, toward=bl.Position(7, 13.5, 0)
    )
    mallet_arm = bl.Element("87994", C.RED)
    mallet_arm_placement = build.connect(
        mallet_arm,
        mallet_arm.find_connector("post", toward=bl.Position(0, 0, 1)),
        to=upper_stud,
        name="mallet_arm",
    )
    mallet_end = mallet_arm_placement.find_connector(
        "post", toward=bl.Position(10, 13.5, 10)
    )
    mallet_hand = bl.Element("60475b", C.RED)
    hand_placement = build.connect(
        mallet_hand,
        mallet_hand.find_connector("open_stud"),
        to=mallet_end,
        name="mallet_hand",
    )
    mallet_clip = hand_placement.find_connector(
        "clip", toward=bl.Position(10.6, 14.5, 10.4)
    )
    handle = bl.Element("78258", C.REDDISH_BROWN)
    handle_placement = build.connect(
        handle,
        handle.find_connector("bar", toward=bl.Position(0, 0, 0)),
        to=mallet_clip,
        name="mallet_handle",
    )
    head_post = max(
        (c for c in handle_placement.connectors if c.type.name == "post"),
        key=lambda c: c.position.x,
    )
    mallet_head = bl.Element("3062b", C.DARK_TAN)
    build.connect(
        mallet_head,
        mallet_head.find_connector("open_stud"),
        to=head_post,
        name="mallet_head",
    )

    return build


def run_tests():
    build = create_build()
    tests = TestContext(build)
    tests.check_no_floating()
    tests.check_no_collisions()
    tests.check_connected(expected_components=1)
    tests.check("At most 400 parts", build.brick_count <= 400, str(build.brick_count))
    tests.check(
        "Round golden gong",
        build.named("gong").content.ldraw_id == "44375b"
        and build.named("gong").content.color == bl.Color.PEARL_GOLD,
    )
    tests.check(
        "Lion has two yellow horns",
        all(
            build.named(f"lion_horn_{side}").content.color == bl.Color.YELLOW
            for side in ("l", "r")
        ),
    )
    tests.check(
        "White sail rises beside the dragon",
        build.named("sail_7").bounding_box[1].z > build.named("dragon_body_3").bounding_box[1].z,
    )
    tests.check(
        "Dragon has two antlers and two whiskers",
        all(name in build.names for name in (
            "antler_l", "antler_r", "whisker_l", "whisker_r"
        )),
    )
    tests.check(
        "Tail coils around the feet",
        sum(1 for name in build.names if name.startswith("tail_")) == 4,
    )
    tests.check(
        "Mallet is raised toward the gong",
        build.named("mallet_head").center.z > build.named("dragon_hips").center.z,
    )
    return tests.report()
