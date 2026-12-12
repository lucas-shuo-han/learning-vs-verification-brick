import bricklayer as bl
from brickwright import TestContext

C = bl.Color
R = bl.Rotation
# Clocking that keeps a disc upright when it is mounted on a side or front stud.
UPRIGHT = bl.rotation_about(bl.Vec3(1, 0, 0), 90)

TILE_TOP = 2 / 3         # smooth deck surface
CHASSIS = 1.0            # underside of both vehicles' running boards
MOUNT_Z = 4 / 3          # side-stud bricks that carry the wheels
DECK_Z = 7 / 3           # first body course

# Which under-stud of a disc mates the side stud so its rim lands exactly on the deck.
ROUND_PICK = {"L": (0.5, 0.5), "R": (-0.5, 0.5)}
SQUARE_PICK = {"L": (0.5, -0.5), "R": (-0.5, -0.5)}


def wheel(build, part_id, x, y, pick, side, name, colour=C.BLACK):
    """Stud-mount a disc wheel on the outboard face of a 1x1 side-stud brick."""
    rot = R.DEG_270 if side == "L" else R.DEG_90
    hub = build.add(bl.Element("87087", C.BLACK), (x, y, MOUNT_Z), rotation=rot,
                    name=name + "_hub")
    stud = [c for c in hub.connectors if c.type.name == "open_stud"][0]
    disc = bl.Element(part_id, colour)
    src = disc.find_connector("antistud", toward=bl.Position(pick[0], pick[1], 0))
    return build.connect(disc, src, to=stud, target_rotation=UPRIGHT, name=name)


def create_build():
    b = bl.LegoBuild()

    # ------------------------------------------------------------------ deck
    # Shared, rail-free display base: a smooth tiled apron on two plates.
    b.add(bl.plate(16, 8, color=C.DARK_BLUISH_GRAY), (0, 0, 0),
          rotation=R.DEG_90, name="deck_main")
    b.add(bl.plate(8, 4, color=C.DARK_BLUISH_GRAY), (0, 16, 0), name="deck_tail")
    pads = [(2, 2), (2, 12)]
    deck_tiles = [(0, 0), (2, 0), (4, 0), (6, 0),
                  (0, 2), (4, 2), (6, 2),
                  (0, 4), (2, 4), (4, 4), (6, 4),
                  (0, 6), (2, 6), (4, 6), (6, 6),
                  (0, 8), (2, 8), (4, 8), (6, 8),
                  (0, 10), (2, 10), (4, 10), (6, 10),
                  (0, 12), (4, 12), (6, 12),
                  (2, 14), (4, 14), (6, 14),
                  (2, 16), (4, 16), (6, 16),
                  (0, 18), (2, 18), (4, 18), (6, 18),
                  (0, 15)]                          # last one bridges the deck seam
    for (x, y) in deck_tiles:
        b.add(bl.tile(2, 2, color=C.LIGHT_BLUISH_GRAY), (x, y, 1 / 3))
    for (x, y) in [(0, 14), (0, 17)]:               # 1 x 2 fillers round the bridge tile
        b.add(bl.tile(2, 1, color=C.LIGHT_BLUISH_GRAY), (x, y, 1 / 3))
    for (x, y) in pads:           # two-plate plinths: the stud contact to the deck
        b.add(bl.plate(2, 2, color=C.DARK_BLUISH_GRAY), (x, y, 1 / 3))
        b.add(bl.plate(2, 2, color=C.DARK_BLUISH_GRAY), (x, y, 2 / 3))

    # ------------------------------------------------------------ locomotive
    b.add(bl.plate(8, 6, color=C.BLACK), (1, 1, CHASSIS),
          rotation=R.DEG_90, name="loco_frame")
    for (x, y, side, nm) in [(1, 2, "L", "loco_whl_fl"), (1, 7, "L", "loco_whl_rl"),
                             (6, 2, "R", "loco_whl_fr"), (6, 7, "R", "loco_whl_rr")]:
        wheel(b, "4032a", x, y, ROUND_PICK[side], side, nm)

    for y0 in (1, 3, 5, 7):                       # running-board core, 2 studs wide
        b.add(bl.brick(4, 2, color=C.RED), (2, y0, MOUNT_Z))
    b.add(bl.plate(4, 4, color=C.BLACK), (2, 8, TILE_TOP), name="drawbar")

    # two-course boiler with a forward-facing smokebox course for the round face
    b.add(bl.brick(4, 1, color=C.RED), (2, 1, DECK_Z))
    b.add(bl.brick(4, 2, color=C.RED), (2, 2, DECK_Z))
    b.add(bl.brick(4, 1, color=C.RED), (2, 4, DECK_Z))
    b.add(bl.Element("30414", C.RED), (2, 1, 10 / 3), name="boiler_front")
    b.add(bl.brick(4, 2, color=C.RED), (2, 2, 10 / 3))
    b.add(bl.brick(4, 1, color=C.RED), (2, 4, 10 / 3))
    # open cab: thin side sheets, back sheet, no roof
    for z0 in (DECK_Z, 10 / 3):
        b.add(bl.brick(3, 1, color=C.RED), (1, 5, z0), rotation=R.DEG_90)
        b.add(bl.brick(3, 1, color=C.RED), (6, 5, z0), rotation=R.DEG_90)
        b.add(bl.brick(6, 1, color=C.RED), (1, 8, z0))

    # green circular smokebox door with a built-up face
    front = b.named("boiler_front")
    anchor = [c for c in front.connectors
              if c.type.name == "open_stud" and abs(c.position.x - 4.5) < 1e-6][0]
    disc = bl.Element("60474", C.GREEN)
    face = b.connect(disc, disc.find_connector("antistud", toward=bl.Position(0.5, 0.5, 0)),
                     to=anchor, target_rotation=UPRIGHT, name="face")
    studs = [c for c in face.connectors if c.type.name == "stud"]

    def nearest(px, pz):
        return min(studs, key=lambda c: (c.position.x - px) ** 2 + (c.position.z - pz) ** 2)

    for i, px in enumerate((3.5, 4.5)):
        b.connect(bl.Element("98138p07", C.WHITE), "antistud", to=nearest(px, 3.917),
                  target_rotation=UPRIGHT, name=f"eye_{i}")
    grin = bl.tile(2, 1, color=C.BLACK)
    b.connect(grin, grin.find_connector("antistud", toward=bl.Position(0.5, 0, 0)),
              to=nearest(3.5, 2.25), target_rotation=UPRIGHT, name="grin")

    # tall, flared blue chimney: round stack, yellow band, wide flared mouth
    b.add(bl.Element("3941", C.BLUE), (3, 3, 13 / 3), name="funnel_stack")
    b.add(bl.Element("3941", C.BLUE), (3, 3, 16 / 3), name="funnel_stack_top")
    b.add(bl.Element("4032a", C.YELLOW), (3, 3, 19 / 3), name="funnel_band")
    b.add(bl.Element("60474", C.BLUE), (2, 2, 20 / 3), name="funnel_mouth")
    b.add(bl.Element("4032a", C.YELLOW), (3, 1, 13 / 3), name="steam_dome")

    # pink pig in a purple cap, seated in the open cab
    b.add(bl.brick(2, 2, color=C.RED), (3, 6, DECK_Z), name="cab_seat")
    seat = b.add(bl.Element("3794", C.RED), (3, 6, 10 / 3), name="cab_seat_top")
    seat_stud = [c for c in seat.connectors if c.type.name == "open_stud"][0]
    head = b.connect(bl.Element("67887p01", C.BRIGHT_PINK), "antistud",
                     to=seat_stud, name="pig")
    cap_stud = [c for c in head.connectors if c.type.name == "open_stud"][0]
    b.connect(bl.Element("4485b", C.DARK_PURPLE), "tube", to=cap_stud, name="pig_cap")

    # ---------------------------------------------------------------- caboose
    b.add(bl.plate(8, 6, color=C.BLACK), (1, 10, CHASSIS),
          rotation=R.DEG_90, name="cab_frame")
    b.add(bl.plate(6, 1, color=C.BLACK), (1, 18, CHASSIS), name="cab_frame_tail")
    for (x, y, side, nm) in [(1, 11, "L", "cab_whl_fl"), (1, 16, "L", "cab_whl_rl"),
                             (6, 11, "R", "cab_whl_fr"), (6, 16, "R", "cab_whl_rr")]:
        disc = wheel(b, "3031", x, y, SQUARE_PICK[side], side, nm)
        # round hub plate on the square wheel's outboard face
        bb = disc.bounding_box
        cy, cz = (bb[0].y + bb[1].y) / 2, (bb[0].z + bb[1].z) / 2
        dy = -0.5 if side == "L" else 0.5
        studs = [c for c in disc.connectors
                 if c.type.name == "stud" and abs(abs(c.axis.x) - 1) < 1e-6]
        target = min(studs, key=lambda c: (c.position.y - (cy + dy)) ** 2
                                       + (c.position.z - (cz + 0.417)) ** 2)
        hub = bl.Element("4032a", C.DARK_BLUISH_GRAY)
        b.connect(hub, hub.find_connector("antistud", toward=bl.Position(0.5, 0.5, 0)),
                  to=target, target_rotation=UPRIGHT, name=nm + "_cap")

    # core staggered across the chassis seam so the rear course stays connected
    for y0 in (10, 12, 14):
        b.add(bl.brick(4, 2, color=C.DARK_RED), (2, y0, MOUNT_Z))
    b.add(bl.brick(4, 1, color=C.DARK_RED), (2, 16, MOUNT_Z))
    b.add(bl.brick(4, 2, color=C.DARK_RED), (2, 17, MOUNT_Z))

    for z0 in (DECK_Z, 10 / 3):
        for y0 in (10, 12, 14, 16):
            b.add(bl.brick(4, 2, color=C.DARK_RED), (2, y0, z0))
        b.add(bl.brick(4, 1, color=C.DARK_RED), (2, 18, z0))

    # roof and lookout cupola
    b.add(bl.plate(6, 4, color=C.BLACK), (1, 10, 13 / 3))
    b.add(bl.plate(6, 4, color=C.BLACK), (1, 14, 13 / 3))
    b.add(bl.plate(6, 1, color=C.BLACK), (1, 18, 13 / 3))
    b.add(bl.brick(2, 2, color=C.DARK_RED), (2, 13, 14 / 3))
    b.add(bl.brick(2, 2, color=C.TRANS_LIGHT_BLUE), (4, 13, 14 / 3))
    b.add(bl.plate(4, 2, color=C.BLACK), (2, 13, 17 / 3))
    b.add(bl.tile(2, 2, color=C.BLACK), (3, 16, 14 / 3), name="cab_vent")

    return b


def run_tests():
    build = create_build()
    tests = TestContext(build)
    tests.check_no_floating()
    tests.check_no_collisions()
    tests.check_connected(expected_components=1)
    tests.check("Part budget", build.brick_count <= 400, str(build.brick_count))

    elems = build.list_elements()
    count = lambda pid: sum(n for e, n in elems.items() if e.ldraw_id == pid)
    tests.check("Four round loco wheels",
                sum(1 for n in build.names if n.startswith("loco_whl") and "_hub" not in n) == 4)
    square_names = [n for n in build.names
                    if n.startswith("cab_whl") and "_hub" not in n and "_cap" not in n]
    tests.check("Four square caboose wheels", len(square_names) == 4 and count("3031") >= 4)
    tests.check("Vehicles coupled by a drawbar", "drawbar" in build.names and
                abs(build.named("drawbar").bounding_box[0].z - TILE_TOP) < 1e-6)
    tests.check("Tall flared chimney", build.height > 5.5, f"height {build.height:.2f}")

    squares = [build.named(n) for n in square_names]
    tests.check("Square wheels rest flat on the deck",
                len(squares) == 4 and all(abs(p.bounding_box[0].z - TILE_TOP) < 1e-6
                                          and abs((p.bounding_box[1].y - p.bounding_box[0].y) - 4) < 1e-6
                                          for p in squares))
    rounds = [build.named(n) for n in build.names
              if n.startswith("loco_whl") and "_hub" not in n]
    tests.check("Round wheels touch the deck",
                len(rounds) == 4 and all(abs(p.bounding_box[0].z - TILE_TOP) < 1e-6
                                         for p in rounds))
    tests.check("Vehicles share one rail-free deck", build.depth >= 18 and count("2926") == 0)
    tests.check("Pig in purple cap", "pig" in build.names and "pig_cap" in build.names
                and build.named("pig_cap").content.color == C.DARK_PURPLE)
    tests.check("Green face on the boiler", build.named("face").content.color == C.GREEN
                and "eye_0" in build.names and "grin" in build.names)
    tests.check("Blue chimney and yellow details",
                build.named("funnel_stack").content.color == C.BLUE
                and build.named("funnel_mouth").content.color == C.BLUE
                and build.named("funnel_band").content.color == C.YELLOW
                and build.named("steam_dome").content.color == C.YELLOW)
    return tests.report()
