import bricklayer as bl
from brickwright import TestContext

from fractions import Fraction

C = bl.Color
P = lambda n: Fraction(n, 3)


def money_bag():
    """A little yellow sack: round belly, taper, tied neck and a hanging top."""
    bag = bl.LegoBuild()
    bag.add(bl.Element("4032", C.YELLOW), (0, 0, 0))
    belly = bag.add(bl.Element("98100", C.YELLOW), (0, 0, P(1)))
    tie = bag.connect(
        bl.Element("4073", C.REDDISH_BROWN), "tube",
        to=belly.find_connector("open_stud"),
    )
    bag.connect(bl.Element("4073", C.YELLOW), "tube", to=tie.find_connector("stud"))
    return bag


def create_build():
    build = bl.LegoBuild()

    def add(part_id, color, x, y, z, rotation=bl.Rotation.DEG_0, name=None):
        return build.add(
            bl.Element(part_id, color), (x, y, z), rotation=rotation, name=name
        )

    # ------------------------------------------------------- shared toy plinth
    # 24 x 8 studs, two plate layers; the top layer straddles the lower seam.
    add("92438", C.GREEN, 0, 0, 0, name="plinth_base_l")
    add("41539", C.GREEN, 16, 0, 0, name="plinth_base_r")
    for i, (x, y) in enumerate([(12, 0), (12, 4), (0, 0), (0, 4)]):
        add("3035", C.GREEN, x, y, P(1), name="plinth_deck_%d" % i)
    for i, (x, y) in enumerate([(8, 0), (8, 2), (8, 4), (8, 6),
                                (20, 0), (20, 2), (20, 4), (20, 6)]):
        add("3020", C.GREEN, x, y, P(1), name="plinth_edge_%d" % i)

    def mount_wheel(knob, facing, tag, hub_color):
        """Bolt a chunky black wheel onto one side stud of a SNOT brick."""
        stud = knob.find_connector("stud", facing=facing)
        wheel = build.connect(
            bl.Element("18674", C.BLACK), "tube", to=stud, name="wheel_%s" % tag
        )
        build.connect(
            bl.Element("98138", hub_color), "tube",
            to=wheel.find_connector("open_stud"), name="hub_%s" % tag,
        )

    # --------------------------------------------------------- toy locomotive
    LX = 2          # locomotive spans x 2..12
    deck = P(7)     # top of the vehicle base
    body = P(4)     # course holding the SNOT wheel mounts

    for lvl, z in enumerate((P(2), P(3))):
        add("3035", C.RED, LX, 1, z, name="loco_base_%d" % lvl)
        for i, (x, y) in enumerate([(LX, 5), (LX + 4, 5)]):
            add("3020", C.RED, x, y, z, name="loco_base_b_%d_%d" % (lvl, i))
    for lvl, z in enumerate((P(2), P(3))):
        for i, y in enumerate((1, 3, 5)):
            add("3022", C.RED, LX + 8, y, z, name="loco_base_tail_%d_%d" % (lvl, i))

    knobs = []
    for side, y, rot in (("f", 1, bl.Rotation.DEG_0), ("b", 6, bl.Rotation.DEG_180)):
        row = [
            add("87087", C.RED, LX, y, body, rot, "loco_knob_%s0" % side),
            add("3004", C.RED, LX + 1, y, body, rot, "loco_wall_%s0" % side),
            add("3005", C.RED, LX + 3, y, body, rot, "loco_wall_%s1" % side),
            add("87087", C.RED, LX + 4, y, body, rot, "loco_knob_%s1" % side),
            add("3004", C.RED, LX + 5, y, body, rot, "loco_wall_%s2" % side),
            add("3005", C.RED, LX + 7, y, body, rot, "loco_wall_%s3" % side),
            add("87087", C.RED, LX + 8, y, body, rot, "loco_knob_%s2" % side),
            add("3005", C.RED, LX + 9, y, body, rot, "loco_wall_%s4" % side),
        ]
        knobs.append((row[0], row[3], row[6], side))

    for i, (x, y) in enumerate([(LX, 2), (LX + 4, 2), (LX, 4), (LX + 4, 4)]):
        add("3001", C.RED, x, y, body, name="loco_core_%d" % i)
    for i, y in enumerate((2, 4)):
        add("3003", C.RED, LX + 8, y, body, name="loco_core_tail_%d" % i)

    for x_knob, tag, facing in [(knobs[0][:3], "front", bl.Direction.FRONT),
                                (knobs[1][:3], "back", bl.Direction.BACK)]:
        for i, knob in enumerate(x_knob):
            mount_wheel(knob, facing, "loco_%s%d" % (tag, i), C.YELLOW)

    # rounded stacked boiler, yellow band, stacked chimney with a wide cap
    add("6222", C.RED, LX, 2, deck, name="boiler_lower")
    add("6222", C.RED, LX, 2, P(10), name="boiler_upper")
    add("60474", C.YELLOW, LX, 2, P(13), name="boiler_band")
    add("3941", C.BLUE, LX + 1, 3, P(14), name="chimney_lower")
    add("3941", C.BLUE, LX + 1, 3, P(17), name="chimney_upper")
    add("4032", C.BLACK, LX + 1, 3, P(20), name="chimney_cap")
    add("4150", C.YELLOW, LX + 1, 3, P(21), name="chimney_top")

    # green firebox block carrying a blue steam dome
    add("3003", C.GREEN, LX + 4, 2, deck, name="firebox_0")
    add("3003", C.GREEN, LX + 4, 4, deck, name="firebox_1")
    add("30367c", C.BLUE, LX + 4, 3, P(10), name="steam_dome")

    # square blue cab with yellow window blocks and a broad red roof
    for k, z in enumerate((deck, P(10))):
        add("3001", C.BLUE, LX + 6, 2, z, name="cab_low_%d" % k)
        add("3001", C.BLUE, LX + 6, 4, z, name="cab_low_b_%d" % k)
    add("3005", C.BLUE, LX + 6, 2, P(13), name="cab_win_fa")
    add("3004", C.YELLOW, LX + 7, 2, P(13), name="cab_win_front")
    add("3005", C.BLUE, LX + 9, 2, P(13), name="cab_win_fb")
    add("3005", C.BLUE, LX + 6, 5, P(13), name="cab_win_ba")
    add("3004", C.YELLOW, LX + 7, 5, P(13), name="cab_win_back")
    add("3005", C.BLUE, LX + 9, 5, P(13), name="cab_win_bb")
    add("3003", C.BLUE, LX + 6, 3, P(13), name="cab_core_a")
    add("3003", C.BLUE, LX + 8, 3, P(13), name="cab_core_b")
    add("3958", C.RED, LX + 5, 1, P(16), name="cab_roof")

    # -------------------------------------------------------------- low wagon
    WX = 14         # wagon spans x 14..22
    for lvl, z in enumerate((P(2), P(3))):
        add("3035", C.YELLOW, WX, 1, z, name="wagon_base_%d" % lvl)
        add("3020", C.YELLOW, WX, 5, z, name="wagon_base_f_%d" % lvl)
        add("3020", C.YELLOW, WX + 4, 5, z, name="wagon_base_b_%d" % lvl)

    wagon_knobs = []
    for side, y, rot in (("f", 1, bl.Rotation.DEG_0), ("b", 6, bl.Rotation.DEG_180)):
        row = [
            add("87087", C.YELLOW, WX, y, body, rot, "wagon_knob_%s0" % side),
            add("3004", C.YELLOW, WX + 1, y, body, rot, "wagon_wall_%s0" % side),
            add("3004", C.YELLOW, WX + 3, y, body, rot, "wagon_wall_%s1" % side),
            add("87087", C.YELLOW, WX + 5, y, body, rot, "wagon_knob_%s1" % side),
            add("3004", C.YELLOW, WX + 6, y, body, rot, "wagon_wall_%s2" % side),
        ]
        wagon_knobs.append((row[0], row[3], side))

    for i, (x, y) in enumerate([(WX, 2), (WX + 4, 2), (WX, 4), (WX + 4, 4)]):
        add("3001", C.YELLOW, x, y, body, name="wagon_bed_%d" % i)

    for pair, tag, facing in [(wagon_knobs[0][:2], "front", bl.Direction.FRONT),
                              (wagon_knobs[1][:2], "back", bl.Direction.BACK)]:
        for i, knob in enumerate(pair):
            mount_wheel(knob, facing, "wagon_%s%d" % (tag, i), C.RED)

    # ------------------------------------- little tree planted on the wagon bed
    TX, TY = 17, 3  # 2x2 trunk footprint, tree centre (18, 4)
    add("3022", C.REDDISH_BROWN, TX, TY, deck, name="soil")
    add("3941", C.REDDISH_BROWN, TX, TY, P(8), name="trunk_0")
    add("3941", C.REDDISH_BROWN, TX, TY, P(11), name="trunk_1")
    add("3022", C.REDDISH_BROWN, TX, TY, P(14), name="branch_joint_0")
    br_a = add("3020", C.REDDISH_BROWN, TX - 2, TY, P(15), name="branch_a")
    add("3022", C.REDDISH_BROWN, TX, TY, P(16), name="branch_joint_1")
    br_b = add("3020", C.REDDISH_BROWN, TX, TY - 2, P(17),
               bl.Rotation.DEG_90, "branch_b")
    add("3022", C.REDDISH_BROWN, TX, TY, P(18), name="branch_joint_2")
    br_c = add("3020", C.REDDISH_BROWN, TX, TY, P(19), name="branch_c")

    canopy = add("11213", C.GREEN, TX - 2, TY - 2, P(20), name="canopy_low")
    for i, ((hx, hy), rot, color) in enumerate([
        ((TX + 0.5, TY - 1.5), bl.Rotation.DEG_0, C.DARK_GREEN),
        ((TX + 1.5, TY + 3.5), bl.Rotation.DEG_180, C.GREEN),
        ((TX - 1.5, TY + 1.5), bl.Rotation.DEG_270, C.GREEN),
        ((TX + 3.5, TY + 0.5), bl.Rotation.DEG_90, C.DARK_GREEN),
    ]):
        build.connect(
            bl.Element("32607", color), "tube",
            to=canopy.find_connector("stud", toward=bl.Position(hx, hy, P(21))),
            target_rotation=rot, name="leaf_%d" % i,
        )
    add("60474", C.BRIGHT_GREEN, TX - 1, TY - 1, P(21), name="canopy_mid")
    add("30367c", C.GREEN, TX, TY, P(22), name="canopy_top")

    sack = money_bag()
    for branch, (hx, hy), label in [
        (br_a, (TX - 1.5, TY + 0.5), "money_bag_left"),
        (br_b, (TX + 0.5, TY - 1.5), "money_bag_front"),
        (br_c, (TX + 3.5, TY + 0.5), "money_bag_right"),
    ]:
        target = branch.find_connector("antistud", toward=bl.Position(hx, hy, 0))
        build.connect(sack, sack.find_connector("stud"), to=target, name=label)

    # --------------------------------------- little shovel resting on the wagon
    clip = add("15712", C.DARK_TAN, WX + 6, 4, deck, name="shovel_clip")
    build.connect(
        bl.Element("3837", C.LIGHT_BLUISH_GRAY), "bar",
        to=clip.find_connector("clip"), name="shovel",
    )

    return build


def run_tests():
    build = create_build()
    tests = TestContext(build)
    tests.check_no_floating()
    tests.check_no_collisions()
    tests.check_connected(expected_components=1)

    tests.check("at most 400 parts", build.brick_count <= 400, str(build.brick_count))
    names = build.names
    sack_names = ("money_bag_left", "money_bag_front", "money_bag_right")
    tests.check("three tied-neck money bags", all(n in names for n in sack_names))
    tests.check("little shovel rests on the wagon", "shovel" in names)
    tests.check(
        "rounded green canopy",
        all(k in names for k in ("canopy_low", "canopy_mid", "canopy_top")),
    )
    tests.check(
        "three separate branches",
        all(k in names for k in ("branch_a", "branch_b", "branch_c")),
    )

    counts = build.list_elements()
    black_wheels = sum(n for e, n in counts.items() if e.ldraw_id == "18674")
    tests.check("ten decorative black wheels", black_wheels == 10, str(black_wheels))
    used = {e.color for e in counts}
    tests.check(
        "bold red, yellow, blue and green blocks",
        all(c in used for c in (C.RED, C.YELLOW, C.BLUE, C.GREEN)),
    )

    deck_top = max(build.named("wagon_bed_%d" % i).bounding_box[1].z for i in range(4))
    sacks = [build.named(n) for n in sack_names]
    tests.check(
        "bags hang above the wagon bed",
        all(p.bounding_box[0].z > deck_top for p in sacks),
        "deck top %.2f, lowest bag %.2f" % (deck_top, min(p.bounding_box[0].z for p in sacks)),
    )
    branch_bottoms = [
        build.named("branch_%s" % s).bounding_box[0].z for s in ("a", "b", "c")
    ]
    tops = [p.bounding_box[1].z for p in sacks]
    tests.check(
        "each bag hangs from its own branch",
        len({round(t, 2) for t in tops}) == 3
        and all(min(abs(t - bt) for bt in branch_bottoms) < 0.2 for t in tops),
        "bag tops %s vs branch undersides %s"
        % ([round(t, 2) for t in tops], [round(bt, 2) for bt in branch_bottoms]),
    )
    tests.check(
        "bags hang clear of each other",
        len({(round(p.center.x, 1), round(p.center.y, 1)) for p in sacks}) == 3,
    )
    tests.check(
        "shared low base under both vehicles",
        build.width >= 24 and build.named("plinth_base_l").bounding_box[1].z < 1.0,
        "base %.1f x %.1f studs, low deck" % (build.width, build.depth),
    )
    return tests.report()
