import bricklayer as bl

from brickwright import TestContext


def create_build():
    """A compressed office with a spy suspended from its open ceiling hatch."""
    b = bl.LegoBuild()
    C = bl.Color

    def add(el, pos, name=None, rot=bl.Rotation.DEG_0):
        return b.add(el, pos, rotation=rot, name=name)

    # ------------------------------------------------------------------ floor
    add(bl.Element("91405", C.DARK_BLUISH_GRAY), (0, 0, 0), "foundation")

    # Alternate white 4x4 tiles (open floor) and studded plates (furniture).
    tile_cells = {
        (0, 0), (4, 0), (8, 0), (12, 0),
        (4, 4), (8, 4), (4, 8), (8, 8),
    }
    for x in range(0, 16, 4):
        for y in range(0, 16, 4):
            if (x, y) in tile_cells:
                add(bl.tile(4, 4, color=C.WHITE), (x, y, 1 / 3))
            else:
                add(bl.plate(4, 4, color=C.WHITE), (x, y, 1 / 3))

    # --------------------------------------------------------------- rear wall
    # Three brick courses, with a four-stud doorway at x=10..14.
    for z in (2 / 3, 5 / 3, 8 / 3):
        add(bl.brick(4, 1, color=C.WHITE), (0, 15, z))
        add(bl.brick(4, 1, color=C.WHITE), (4, 15, z))
        add(bl.brick(2, 1, color=C.WHITE), (8, 15, z))
        add(bl.brick(2, 1, color=C.WHITE), (14, 15, z))
    # Top plate acts as the low lintel over the doorway and the wall cap.
    add(bl.plate(8, 1, color=C.WHITE), (0, 15, 11 / 3))
    add(bl.plate(8, 1, color=C.WHITE), (8, 15, 11 / 3))

    # -------------------------------------------------------- ceiling supports
    for px in (0, 14):
        for z in (2 / 3, 5 / 3, 8 / 3):
            add(bl.brick(2, 1, color=C.WHITE), (px, 4, z))
            add(bl.brick(2, 1, color=C.WHITE), (px, 5, z))
        add(bl.plate(2, 2, color=C.WHITE), (px, 4, 11 / 3))

    # ---------------------------------------------------------------- ceiling
    # 4x4 bottom plates around a 4x4 open hatch at x=8..12, y=8..12.
    ceiling_cells = [
        (0, 4), (4, 4), (8, 4), (12, 4),
        (0, 8), (4, 8), (12, 8),
        (0, 12), (4, 12), (8, 12), (12, 12),
    ]
    for x, y in ceiling_cells:
        add(bl.plate(4, 4, color=C.WHITE), (x, y, 4), "ceiling_%d_%d" % (x, y))

    # Staggered top plates stitch the ceiling cells together.
    for x, y in ((3, 5), (3, 13), (7, 5), (7, 13), (11, 5), (11, 13)):
        add(bl.plate(2, 1, color=C.WHITE), (x, y, 13 / 3))
    for x, y in ((1, 7), (5, 7), (13, 7), (1, 11), (5, 11), (13, 11)):
        add(bl.plate(2, 1, color=C.WHITE), (x, y, 13 / 3),
            rot=bl.Rotation.DEG_90)

    # Cable clamp bridge across the hatch; the spy's cable hangs from it.
    add(bl.plate(6, 1, color=C.DARK_BLUISH_GRAY), (7, 8, 13 / 3), "cable_clamp")

    # Open hatch lid, slid back on top of the ceiling.
    add(bl.plate(4, 4, color=C.WHITE), (12, 12, 14 / 3), "hatch_lid")
    add(bl.tile(2, 2, color=C.LIGHT_BLUISH_GRAY), (13, 13, 5), "hatch_handle")

    # --------------------------------------------------------- hanging lamp
    add(bl.Element("3062b", C.BLACK), (5, 7, 3), "lamp_stem")
    add(bl.Element("4740", C.TRANS_YELLOW), (5, 7, 8 / 3), "lamp_shade")

    # ---------------------------------------------------------------- the spy
    # Body lies face-down along +y, head toward the terminal, arms out sideways.
    add(bl.plate(4, 2, color=C.BLACK), (7, 7, 4 / 3), "spy_torso",
        rot=bl.Rotation.DEG_90)
    add(bl.plate(4, 1, color=C.BLACK), (6, 6, 4 / 3), "spy_hips")
    add(bl.plate(2, 2, color=C.BLACK), (7, 6, 5 / 3), "spy_waist")
    add(bl.plate(8, 1, color=C.BLACK), (4, 8, 5 / 3), "outstretched_arms")
    add(bl.plate(2, 2, color=C.LIGHT_NOUGAT), (7, 9, 1), "spy_face")
    add(bl.Element("15068", C.BLACK), (7, 9, 5 / 3), "spy_hood",
        rot=bl.Rotation.DEG_180)
    add(bl.plate(2, 2, color=C.BLACK), (7, 7, 2), "spy_harness")

    for lx in (6, 9):
        add(bl.plate(4, 1, color=C.BLACK), (lx, 3, 1), "spy_leg_%d" % lx,
            rot=bl.Rotation.DEG_90)
        add(bl.tile(3, 1, color=C.BLACK), (lx, 3, 4 / 3),
            rot=bl.Rotation.DEG_90)
    add(bl.tile(2, 1, color=C.BLACK), (4, 8, 2), "left_glove")
    add(bl.tile(2, 1, color=C.BLACK), (10, 8, 2), "right_glove")

    # Thin cable: a round plate/eye, a round brick, and two round plates.
    add(bl.Element("85861", C.LIGHT_BLUISH_GRAY), (8, 8, 7 / 3), "cable_eye")
    add(bl.Element("3062b", C.LIGHT_BLUISH_GRAY), (8, 8, 8 / 3), "cable_brick")
    add(bl.Element("4073", C.LIGHT_BLUISH_GRAY), (8, 8, 11 / 3), "cable_plate_1")
    add(bl.Element("4073", C.LIGHT_BLUISH_GRAY), (8, 8, 4), "cable_plate_2")

    # ------------------------------------------------------- computer terminal
    add(bl.brick(2, 2, color=C.LIGHT_BLUISH_GRAY), (7, 12, 2 / 3),
        "terminal_pedestal")
    add(bl.plate(4, 2, color=C.DARK_BLUISH_GRAY), (6, 12, 5 / 3),
        "terminal_desktop")
    add(bl.Element("3069b", C.DARK_BLUISH_GRAY), (6, 13, 2), "keyboard")
    mount = add(bl.Element("11211", C.BLACK), (8, 13, 2), "monitor_mount")
    screen = bl.Element("3068bp7d", C.DARK_BLUISH_GRAY)
    b.connect(
        screen,
        screen.find_connector("antistud", toward=bl.Position(1, -1, 0)),
        to=mount.find_connector("stud", facing=bl.Direction.FRONT,
                                toward=bl.Direction.LEFT),
        name="monitor",
    )

    # ------------------------------------------------------------- cabinets
    for cx in (12, 14):
        for level in range(3):
            z = 2 / 3 + level
            drawer = add(bl.Element("11211", C.LIGHT_BLUISH_GRAY),
                         (cx, 8, z), "drawer_%d_%d" % (cx, level))
            add(bl.Element("3004", C.LIGHT_BLUISH_GRAY), (cx, 9, z))
            handle = bl.Element("3069b", C.DARK_BLUISH_GRAY)
            b.connect(
                handle,
                handle.find_connector("antistud", toward=bl.Direction.RIGHT),
                to=drawer.find_connector("stud", facing=bl.Direction.FRONT,
                                         toward=bl.Direction.RIGHT),
                name="handle_%d_%d" % (cx, level),
            )
        add(bl.tile(2, 2, color=C.LIGHT_BLUISH_GRAY), (cx, 8, 11 / 3),
            "cabinet_top_%d" % cx)

    # ----------------------------------------------------------------- desk
    for x in (0, 3):
        for y in (6, 7):
            add(bl.plate(1, 1, color=C.DARK_BROWN), (x, y, 2 / 3))
            add(bl.plate(1, 1, color=C.DARK_BROWN), (x, y, 1))
    add(bl.plate(4, 2, color=C.REDDISH_BROWN), (0, 6, 4 / 3), "desktop")
    add(bl.tile(2, 1, color=C.WHITE), (1, 6, 5 / 3), "paperwork")
    add(bl.Element("3062b", C.DARK_BLUE), (3, 6, 5 / 3), "pen_cup")

    # ------------------------------------------------------------- workers
    def worker(name, x, y, torso, legs, hair=None, hair_color=C.DARK_BROWN,
               bend=75, arm=-15):
        fig = bl.minifig(
            torso_color=torso,
            leg_color=legs,
            headwear_id=hair,
            headwear_color=hair_color,
            pose=bl.MinifigPose(left_leg=bend, right_leg=bend,
                                left_arm=arm, right_arm=arm),
        )
        sole = fig.flattened_placements[1].find_connector(
            "antistud", toward=bl.Direction.FRONT
        )
        target = b.find_connector("stud", toward=(x + 0.5, y + 0.5, 2 / 3),
                                  facing=bl.Direction.UP)
        b.connect(fig, sole, to=target, name=name)

    # The man stoops almost double in the low rear doorway.
    worker("stooping_man", 11, 15, C.DARK_BLUE, C.DARK_BLUISH_GRAY,
           bend=85, arm=0)
    # The woman hunches low behind her desk on the left.
    worker("hunched_woman", 1, 11, C.DARK_PINK, C.BLACK,
           hair="87990", hair_color=C.DARK_BROWN, bend=75, arm=-15)

    # Turn the open front toward the standard viewing direction.
    presented = bl.LegoBuild()
    turn = bl.Pose(bl.Rotation.DEG_180.matrix)
    for p in b.placements:
        presented.add_raw(p.content, turn.compose(p.pose), name=b.name_of(p))
    return presented


def run_tests():
    b = create_build()
    t = TestContext(b)
    t.check_no_floating()
    t.check_no_collisions()
    t.check_connected(expected_components=1)

    t.check("at most 400 parts", b.brick_count <= 400, str(b.brick_count))
    t.check("one computer terminal",
            sum(n for e, n in b.list_elements().items()
                if e.ldraw_id == "3068bp7d") == 1)
    t.check("spy and workers present",
            all(n in b.names for n in
                ("spy_torso", "stooping_man", "hunched_woman")))

    torso = b.named("spy_torso")
    t.check("spy stretched horizontally",
            torso.width > torso.height * 2)
    t.check("spy just above the floor",
            2 / 3 < torso.bounding_box[0].z < 5 / 3,
            str(torso.bounding_box[0].z))

    cable = b.named("cable_plate_2")
    ceiling = b.named("ceiling_12_8")
    t.check("cable rises into ceiling hatch",
            cable.bounding_box[1].z >= ceiling.bounding_box[0].z - 1 / 3
            and ceiling.bounding_box[0].z - ceiling.bounding_box[1].z < 0)

    cabinet_top = b.named("cabinet_top_12")
    t.check("cabinet nearly touches ceiling",
            0 <= ceiling.bounding_box[0].z - cabinet_top.bounding_box[1].z
            <= 1 / 3)

    desktop = b.named("terminal_desktop")
    t.check("terminal beyond spy's head",
            desktop.center.y < torso.center.y)

    t.check("tiled floor",
            sum(n for e, n in b.list_elements().items()
                if e.ldraw_id == "1751") >= 6)
    floor = b.named("foundation")
    ceiling_max = max(p.bounding_box[1].y for p in b.flattened_placements
                      if p.content.ldraw_id == "3031" and p.bounding_box[0].z >= 3.9)
    t.check("open front reveals the room",
            floor.bounding_box[1].y - ceiling_max >= 3.5)
    return t.report()
