import bricklayer as bl

from brickwright import TestContext

C = bl.Color


def create_build():
    b = bl.LegoBuild()

    def put(pid, color, pos, rot=bl.Rotation.DEG_0, name=None):
        return b.add(bl.Element(pid, color), pos, rotation=rot, name=name)

    def plt(w, d, color, pos, rot=bl.Rotation.DEG_0, name=None):
        return b.add(bl.plate(w, d, color=color), pos, rotation=rot, name=name)

    def brk(w, d, color, pos, rot=bl.Rotation.DEG_0, name=None):
        return b.add(bl.brick(w, d, color=color), pos, rotation=rot, name=name)

    # ----- stone plinth: 16 x 12 studs, top at z = 2/3 -----
    for x in (0, 8):
        for y in (0, 6):
            plt(8, 6, C.DARK_BLUISH_GRAY, (x, y, 0))
    for x in (0, 4, 8, 12):
        for y in (0, 4, 8):
            plt(4, 4, C.LIGHT_BLUISH_GRAY, (x, y, 1 / 3))

    # ----- curved black bench: legs, slatted seat, arched back -----
    for x in (4, 12):
        for y in (4, 8):
            put("3062b", C.BLACK, (x, y, 2 / 3))
            put("3062b", C.BLACK, (x, y, 5 / 3))
    plt(12, 6, C.BLACK, (3, 3, 8 / 3), name="seat")
    put("6183", C.BLACK, (3, 8, 3), name="bench_back_l")
    put("6183", C.BLACK, (9, 8, 3), name="bench_back_r")

    # ----- small duck: feet, body, neck (head added later) -----
    plt(2, 1, C.ORANGE, (5, 3, 3), rot=bl.Rotation.DEG_90, name="foot_l")
    plt(2, 1, C.ORANGE, (7, 3, 3), rot=bl.Rotation.DEG_90, name="foot_r")
    brk(4, 2, C.WHITE, (5, 3, 10 / 3))
    brk(4, 1, C.WHITE, (5, 5, 10 / 3))
    brk(4, 1, C.WHITE, (5, 3, 13 / 3))
    brk(4, 2, C.WHITE, (5, 4, 13 / 3), name="body_top")

    # ----- neck, broad orange bill, blocky head -----
    brk(2, 1, C.WHITE, (6, 5, 16 / 3), name="neck")
    plt(3, 3, C.ORANGE, (6, 2, 17 / 3))
    plt(3, 3, C.ORANGE, (6, 2, 6), name="bill")
    for z, tag in ((19 / 3, "eye"), (22 / 3, "brow")):
        put("87087", C.WHITE, (6, 4, z), name=tag + "_mount_l")
        brk(1, 1, C.WHITE, (7, 4, z))
        put("87087", C.WHITE, (8, 4, z), name=tag + "_mount_r")
        brk(3, 1, C.WHITE, (6, 5, z))
    b.add(bl.tile(3, 2, color=C.WHITE), (6, 4, 25 / 3), name="crown")

    # ----- fierce face: beady eyes under heavy slanted black brows -----
    for side in ("l", "r"):
        stud = b.named("eye_mount_" + side).find_connector(
            "stud", facing=bl.Direction.FRONT
        )
        b.connect(bl.Element("98138", C.BLACK), "tube", to=stud, name="eye_" + side)
    for side, ang in (("l", 28), ("r", -28)):
        stud = b.named("brow_mount_" + side).find_connector(
            "stud", facing=bl.Direction.FRONT
        )
        tile = bl.Element("3070b", C.BLACK)
        outward = bl.Position(0, 0, 0)
        b.connect(
            tile,
            tile.find_connector("antistud", toward=outward),
            to=stud,
            mounting=bl.Mounting(angle=ang),
            name="brow_" + side,
        )

    # ----- right wing reaches forward and grips the leek lance -----
    plt(6, 2, C.WHITE, (4, -1, 16 / 3), rot=bl.Rotation.DEG_90, name="lance_wing")
    put("3005", C.WHITE, (4, -1, 13 / 3), name="fist")

    leek = bl.LegoBuild()
    leek.add(bl.Element("4032a", C.WHITE), (0, 0, -1 / 3), name="cut_end")
    for i in range(15):
        if i < 6:
            col = C.WHITE
        elif i < 8:
            col = C.LIME
        elif i < 12:
            col = C.GREEN
        else:
            col = C.DARK_GREEN
        if i == 14:
            leek.add(bl.Element("11211", col), (0, 0, i))
            leek.add(bl.Element("3004", col), (0, 1, i))
        else:
            leek.add(bl.Element("3941", col), (0, 0, i))

    grip = leek.find_connector("open_stud", toward=bl.Position(0.5, 0, 14.583))
    wing_stud = b.named("fist").find_connector(
        "antistud", toward=bl.Position(4.5, -0.5, 13 / 3)
    )
    lance = b.connect(
        leek,
        grip,
        to=wing_stud,
        target_rotation=bl.rotation_about(bl.Vec3(1, 0, 0), -90),
        name="lance",
    )

    # ----- left wing holds the broad round leaf shield -----
    plt(4, 2, C.WHITE, (8, 3, 16 / 3), name="shield_arm")
    post = put("87087", C.WHITE, (11, 3, 13 / 3), name="shield_post")
    dish = bl.Element("3960", C.GREEN)
    shield = b.connect(
        dish,
        "tube",
        to=post.find_connector("stud", facing=bl.Direction.FRONT),
        target_rotation=bl.rotation_about(bl.Vec3(1, 0, 0), 90),
        name="shield",
    )
    b.connect(
        bl.Element("98138", C.DARK_GREEN),
        "tube",
        to=shield.find_connector("stud"),
        name="leaf_heart",
    )

    # ----- ornate arched streetlamp: column, twin arches, hanging lantern -----
    plt(2, 2, C.BLACK, (0, 4, 2 / 3), name="lamp_base")
    for z in range(1, 10):
        put("3941", C.BLACK, (0, 4, z))
    put("6183", C.BLACK, (0, 4, 10), name="lamp_arch_l")
    put("6183", C.BLACK, (0, 5, 10), name="lamp_arch_r")
    plt(8, 1, C.BLACK, (1, 4, 12))
    plt(8, 1, C.BLACK, (1, 5, 12), name="lamp_arm")
    put("3062b", C.BLACK, (7, 4, 11))
    put("3062b", C.TRANS_YELLOW, (7, 4, 10), name="lamp_glass")
    put("6141", C.BLACK, (7, 4, 9 + 2 / 3))
    put("59900", C.BLACK, (8, 4, 12 + 1 / 3), name="lamp_finial")

    # ----- pale mushrooms beside the bench's front right leg -----
    for x, y, h in ((10, 1, 1), (12, 1, 2), (14, 2, 1)):
        stem = None
        for k in range(h):
            stem = put("3062b", C.TAN, (x, y, 2 / 3 + k))
        top = stem.find_connector("stud", facing=bl.Direction.UP)
        b.connect(bl.Element("4740", C.WHITE), "tube", to=top)

    # ----- leafy top of the leek, fanning out behind the grip -----
    rear = lance.find_connectors("stud", facing=bl.Direction.BACK)
    rear.sort(key=lambda c: (round(c.position.z, 2), c.position.x))
    leaf = bl.Element("2682a", C.GREEN)
    b.connect(
        leaf,
        leaf.find_connector("tube"),
        to=rear[2],
        mounting=bl.Mounting(angle=270),
        name="leek_leaf",
    )

    return b


def run_tests():
    build = create_build()
    tests = TestContext(build)
    tests.check_no_floating()
    tests.check_no_collisions()
    tests.check_connected(expected_components=1)

    tests.check("at most 400 parts", build.brick_count <= 400, str(build.brick_count))

    # the knight himself: white plumage, black brows and eyes
    tests.check(
        "black brows",
        all(build.named("brow_" + s).content.color == C.BLACK for s in ("l", "r")),
    )
    tests.check(
        "black eyes",
        all(build.named("eye_" + s).content.color == C.BLACK for s in ("l", "r")),
    )
    tests.check("crown is white", build.named("crown").content.color == C.WHITE)

    # bill juts out past the face
    bill = build.named("bill").bounding_box
    tests.check("bill protrudes forward", bill[0].y <= 2.0, str(bill))

    # the leek lance is about three duck heights long
    duck_h = (
        build.named("crown").bounding_box[1].z - build.named("foot_l").bounding_box[0].z
    ) * 1.2
    lo = min(build.named("lance").bounding_box[0].y, build.named("leek_leaf").bounding_box[0].y)
    hi = max(build.named("lance").bounding_box[1].y, build.named("leek_leaf").bounding_box[1].y)
    ratio = (hi - lo) / duck_h
    tests.check("leek is three duck heights", 2.7 <= ratio <= 3.3, "%.2f" % ratio)

    # the pale cut end of the leek is the forward-most part of the weapon
    leek = [
        p
        for p in build.flattened_placements
        if p.content.color in (C.WHITE, C.LIME, C.GREEN, C.DARK_GREEN)
        and p.bounding_box[0].y < -5
    ]
    front = min(leek, key=lambda p: p.bounding_box[0].y)
    tests.check(
        "white cut end points forward",
        front.content.color == C.WHITE and front.bounding_box[0].y < -17,
        "%.2f" % front.bounding_box[0].y,
    )

    # broad round leaf shield, held out on the far wing
    shield = build.named("shield")
    tests.check(
        "round green leaf shield",
        shield.content.ldraw_id == "3960" and shield.content.color == C.GREEN,
        shield.content.ldraw_id,
    )
    tests.check(
        "shield is a broad disc",
        shield.width >= 4 and shield.height >= 3,
        "%.1f x %.1f" % (shield.width, shield.height),
    )

    # duck stands on the black bench, under the arched streetlamp
    seat = build.named("seat")
    tests.check(
        "duck stands on the black bench",
        abs(build.named("foot_l").bounding_box[0].z - seat.alignment_box[1].z) < 0.01
        and seat.content.color == C.BLACK,
    )
    tests.check(
        "curved black bench back",
        all(
            build.named(n).content.ldraw_id == "6183"
            and build.named(n).content.color == C.BLACK
            for n in ("bench_back_l", "bench_back_r")
        ),
    )
    glass = build.named("lamp_glass")
    tests.check(
        "lantern arches above the duck",
        glass.center.z > build.named("crown").bounding_box[1].z
        and glass.content.color == C.TRANS_YELLOW,
        "%.2f" % glass.center.z,
    )
    tests.check(
        "pale mushrooms beside a bench leg",
        build.list_elements()[bl.Element("4740", C.WHITE)] == 3,
    )
    return tests.report()
