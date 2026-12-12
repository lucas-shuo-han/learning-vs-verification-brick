import bricklayer as bl

from brickwright import TestContext


def q(n):
    """z coordinate (in bricks) of plate level n."""
    return n / 3.0


GREEN = bl.Color.GREEN
LIME = bl.Color.BRIGHT_GREEN
BLACK = bl.Color.BLACK
WHITE = bl.Color.WHITE
ORANGE = bl.Color.ORANGE
TAN = bl.Color.TAN
STONE = bl.Color.DARK_BLUISH_GRAY


def create_build():
    """Duck knight on a curved bench under an arched streetlamp."""
    b = bl.LegoBuild()

    # ---------------- ground / paving ----------------
    b.add(bl.plate(8, 8, color=STONE), (-6, -4, 0))
    b.add(bl.plate(8, 4, color=STONE), (2, -4, 0), bl.Rotation.DEG_90)
    b.add(bl.plate(2, 2, color=STONE), (1, -3, q(1)))            # seam bridge

    # ---------------- curved black bench ----------------
    for (x0, y0) in ((-4, 1), (2, 1), (-3, -1), (1, -1)):
        b.add(bl.brick(2, 1, 2, color=BLACK), (x0, y0, q(1)))
    b.add(bl.Element("22888", BLACK), (-4, -2, q(7)), name="seat")  # curved seat
    b.add(bl.plate(8, 1, color=BLACK), (-4, 1, q(8)))            # back rail base
    b.add(bl.Element("30055", BLACK), (-4, 1, q(9)))             # spindles
    b.add(bl.Element("30055", BLACK), (0, 1, q(9)))
    b.add(bl.tile(8, 1, color=BLACK), (-4, 1, q(15)))            # top rail

    # ---------------- street lamp ----------------
    b.add(bl.plate(2, 2, color=BLACK), (2, 2, q(1)))             # footing
    for (cx, cy, rot) in ((2, 2, bl.Rotation.DEG_0), (3, 2, bl.Rotation.DEG_0),
                          (2, 3, bl.Rotation.DEG_270)):
        b.add(bl.Element("54200", BLACK), (cx, cy, q(2)), rot)   # flared foot
    b.add(bl.Element("3062b", BLACK), (3, 3, q(2)))              # plinth
    column = [(5, "b"), (8, "p"), (9, "b"), (12, "b"), (15, "p"),
              (16, "b"), (19, "b"), (22, "p"), (23, "b"), (26, "p")]
    for (p, kind) in column:
        part = "6141" if kind == "p" else "3062b"
        b.add(bl.Element(part, BLACK), (3, 3, q(p)))
    b.add(bl.Element("6141", BLACK), (3, 3, q(27)))              # capital
    # stepped arch curving forward and inward over the duck
    for (p, x0, y0) in ((28, 3, 2), (29, 2, 1), (30, 1, 0), (31, 0, -1)):
        b.add(bl.plate(2, 2, color=BLACK), (x0, y0, q(p)))
    # lantern hanging under the arch tip
    b.add(bl.Element("6141", BLACK), (0, -1, q(30)))
    b.add(bl.Element("3062b", bl.Color.TRANS_YELLOW), (0, -1, q(27)))
    b.add(bl.Element("6141", BLACK), (0, -1, q(26)))

    # ---------------- duck: feet, body, wing ----------------
    b.add(bl.plate(2, 1, color=ORANGE), (-2, -2, q(8)))
    b.add(bl.plate(2, 1, color=ORANGE), (0, -2, q(8)))
    b.add(bl.brick(4, 2, 1, color=WHITE), (-2, -1, q(8)))
    b.add(bl.plate(4, 2, color=BLACK), (-2, -1, q(11)))          # belt
    mount = b.add(bl.Element("11211", WHITE), (-2, -1, q(12)),
                  bl.Rotation.DEG_270, name="shieldmount")
    b.add(bl.brick(3, 2, 1, color=WHITE), (-1, -1, q(12)))
    b.add(bl.plate(4, 2, color=WHITE), (0, -1, q(15)))           # right wing

    # ---------------- duck: head ----------------
    b.add(bl.plate(4, 2, color=ORANGE), (-2, -2, q(16)))         # broad bill
    b.add(bl.tile(4, 2, color=ORANGE), (-2, -2, q(17)))
    b.add(bl.brick(4, 2, 1, color=WHITE), (-2, 0, q(16)))        # skull
    face = b.add(bl.Element("30414", WHITE), (-2, 0, q(19)))     # eye stud row
    b.add(bl.brick(4, 1, 1, color=WHITE), (-2, 1, q(19)))        # back of head
    b.add(bl.plate(4, 2, color=WHITE), (-2, 0, q(22)))           # forehead
    browrow = b.add(bl.Element("30414", WHITE), (-2, 0, q(23)))  # brow stud row
    b.add(bl.brick(4, 1, 1, color=WHITE), (-2, 1, q(23)))
    b.add(bl.plate(4, 2, color=WHITE), (-2, 0, q(26)), name="crown")
    b.add(bl.Element("4032", WHITE), (-1, 0, q(27)))
    front = sorted([c for c in face.connectors
                    if c.type.name == "open_stud" and abs(c.axis.y + 1) < 1e-6],
                   key=lambda c: c.position.x)
    for c in (front[1], front[2]):                               # eyes
        eye = bl.Element("6141", BLACK)
        b.connect(eye, eye.find_connector("tube"), to=c)
    brows = sorted([c for c in browrow.connectors
                    if c.type.name == "open_stud" and abs(c.axis.y + 1) < 1e-6],
                   key=lambda c: c.position.x)
    for (c, left) in ((brows[0], True), (brows[3], False)):      # severe brows
        brow = bl.tile(2, 1, color=BLACK)
        ends = sorted([x for x in brow.connectors if x.type.name == "antistud"],
                      key=lambda x: x.position.x)
        b.connect(brow, ends[0] if left else ends[-1], to=c)

    # ---------------- broad round leaf shield ----------------
    stud = sorted([c for c in mount.connectors if abs(c.axis.x + 1) < 1e-6],
                  key=lambda c: c.position.y)[0]
    sp1 = bl.Element("6141", BLACK)
    p1 = b.connect(sp1, sp1.find_connector("tube"), to=stud)
    sp2 = bl.Element("6141", GREEN)
    p2 = b.connect(sp2, sp2.find_connector("tube"), to=p1.find_connector("stud"))
    dish = bl.Element("43898", GREEN)
    b.connect(dish, dish.find_connector("tube"), to=p2.find_connector("stud"),
              target_rotation=bl.rotation_about(bl.Vec3(0, 1, 0), -90), name="shield")
    face_stud = b.named("shield").find_connector("stud")
    boss = bl.Element("32607", LIME)
    b.connect(boss, boss.find_connector("tube"), to=face_stud,
              target_rotation=bl.rotation_about(bl.Vec3(0, 1, 0), -90))

    # ---------------- leek lance ----------------
    b.add(bl.plate(16, 2, color=GREEN), (2, -16, q(16)), bl.Rotation.DEG_90)
    shaft = b.add(bl.plate(16, 2, color=GREEN), (2, -20, q(17)),
                  bl.Rotation.DEG_90, name="shaft")
    b.add(bl.plate(2, 2, color=WHITE), (2, -4, q(17)))           # wing grip
    for (ystart) in (-14, -11, -8):                              # smooth shaft
        b.add(bl.tile(2, 1, color=GREEN), (2, ystart, q(18)))
    studs = [c for c in shaft.connectors if c.type.name == "stud"]
    def leaf_at(x, y, rot, colour):
        c = min(studs, key=lambda s: (s.position.x - x) ** 2 + (s.position.y - y) ** 2)
        lf = bl.Element("2682a", colour)
        b.connect(lf, lf.find_connector("tube"), to=c, target_rotation=rot)
    leaf_at(2.5, -19.5, bl.Rotation.DEG_180, LIME)
    leaf_at(2.5, -18.5, bl.Rotation.DEG_90, LIME)
    leaf_at(3.5, -18.5, bl.Rotation.DEG_270, GREEN)

    # ---------------- pale mushrooms beside the front bench leg ----------------
    for (x0, y0, cap) in ((-5, -1, TAN), (-3, -3, WHITE), (-5, -3, TAN)):
        b.add(bl.Element("3062b", WHITE), (x0, y0, q(1)))
        b.add(bl.Element("4740", cap), (x0, y0, q(4)))

    # present the knight in profile toward the default front view
    build = bl.LegoBuild()
    build.add(b, (0, 0, 0), bl.Rotation.DEG_90, name="scene")
    return build


def run_tests():
    build = create_build()
    tests = TestContext(build)
    tests.check_no_floating()
    tests.check_no_collisions()
    tests.check_connected(expected_components=1)
    tests.check("under 400 parts", build.brick_count <= 400)
    bbox = build.bounding_box
    crown_top = build.named(["scene", "crown"]).bounding_box[1].z
    duck_h = (crown_top - q(8)) * 1.2                       # duck height in studs
    lance_len = bbox[1].x - bbox[0].x - 4.0                 # leek length in studs
    tests.check("leek lance about three times duck height",
                2.4 <= lance_len / duck_h <= 3.8,
                f"duck {duck_h:.1f} studs tall, lance {lance_len:.1f} studs")
    counts = build.list_elements()
    white = sum(n for e, n in counts.items() if e.color == WHITE)
    brows = [p for p in build.flattened_placements
             if p.content.color == BLACK and "Tile" in p.content.spec.name
             and p.bounding_box[0].z > 7.0]
    greens = sum(n for e, n in counts.items()
                 if e.color in (bl.Color.GREEN, bl.Color.BRIGHT_GREEN))
    tests.check("green leek and leaf shield", greens >= 8, f"{greens} green parts")
    tests.check("white duck", white >= 10, f"{white} white parts")
    tests.check("severe black eyebrows over the face", len(brows) >= 2,
                f"{len(brows)} black brow tiles at head height")
    return tests.report()
