"""A tiny underground home built into a grassy hill (Minecraft "hobbit hole").

Layout (x = width, y = depth toward the open back, z in plates):

  * A ground slab carries everything: in front of the hill it is a grassy yard
    crossed by a stone path, under the hill it is dirt rim plus a plank floor.
    Parts of the lower course cross y = 0 so the yard and the hill are one
    assembly.
  * Dirt brick walls (front + both sides) rise to plate 14.  The front wall
    carries a stone arch surround, a round green door and two round windows.
  * A one-brick dirt roof mass (plates 14..17) closes the interior with a low
    ceiling and is topped with green grass; two stepped grass tiers make the
    hill mound, with a little stone chimney on the right.
  * The back (y = 8) is left open so the red bed, the crafting table and the
    wall mounted torch inside are visible.
"""

import bricklayer as bl
from bricklayer import Color, Element, Mounting, Position, Rotation

from brickwright import TestContext

# ----------------------------------------------------------------- palette
DIRT = Color.REDDISH_BROWN
DIRT_MID = Color.REDDISH_BROWN
DIRT_DARK = Color.REDDISH_BROWN
STONE = Color.LIGHT_BLUISH_GRAY
STONE_DARK = Color.DARK_BLUISH_GRAY
GRASS = Color.BRIGHT_GREEN
GRASS_DARK = Color.GREEN
DOOR = Color.GREEN
PLANKS = Color.TAN
WOOD = Color.REDDISH_BROWN
RED = Color.RED
WHITE = Color.WHITE

# ----------------------------------------------------------------- layout
HX0, HX1 = 0, 14        # hill footprint, x
HY0, HY1 = 0, 8         # hill footprint, y  (front = 0, open back = 8)
YARD = -4               # the front yard reaches four studs forward
WALL_TOP = 14           # plates: top of the brick walls
ROOF_TOP = 17           # plates: top of the dirt roof mass
MOUNT_ROW = 5           # plates: brick course that carries the SNOT mounts
BACK = 8


def Z(plates):
    """Convert a height in plates to BrickLayer's brick-based z."""
    return bl.to_bricks(plates)


def create_build():
    build = bl.LegoBuild()

    # ------------------------------------------------------------- helpers
    def add(el, x, y, z, rot=Rotation.DEG_0, name=None):
        return build.add(el, Position(x, y, Z(z)), rot, name=name)

    def brick(w, d, h, color, x, y, z, rot=Rotation.DEG_0):
        return add(bl.brick(w, d, h, color), x, y, z, rot)

    def plate(w, d, color, x, y, z, rot=Rotation.DEG_0):
        return add(bl.plate(w, d, color), x, y, z, rot)

    def tile(w, d, color, x, y, z, rot=Rotation.DEG_0):
        return add(bl.tile(w, d, color), x, y, z, rot)

    def box(a, c, color):
        """Fill an axis aligned box, corners in (studs, studs, plates)."""
        # add_raw keeps the sub-model's own frame (add would re-anchor it)
        build.add_raw(
            bl.fill_box((a[0], a[1], Z(a[2])), (c[0], c[1], Z(c[2])), color),
            bl.Pose(),
        )

    # Minecraft dirt: uniform reddish brown, the brick seams give it texture.
    def dirt(x, y, z):
        return DIRT

    # ------------------------------------------------------------ ground
    # lower plate course: shared by yard and hill, several parts cross y = 0
    plate(8, 6, DIRT, 0, -3, 0)
    plate(6, 6, DIRT, 8, -3, 0)
    plate(8, 1, GRASS, 0, -4, 0)
    plate(6, 1, GRASS, 8, -4, 0)
    plate(8, 4, DIRT, 0, 3, 0)
    plate(6, 4, DIRT, 8, 3, 0)
    plate(8, 1, DIRT, 0, 7, 0)
    plate(6, 1, DIRT, 8, 7, 0)

    # upper plate course: grassy yard with a stone path, plus the hill floor
    plate(6, 2, GRASS, 0, -4, 1)
    plate(2, 2, STONE, 6, -4, 1)
    plate(6, 2, GRASS, 8, -4, 1)
    plate(6, 1, GRASS, 0, -2, 1)
    plate(2, 1, STONE, 6, -2, 1)
    plate(6, 1, GRASS, 8, -2, 1)
    # row of plates straddling y = 0 -- ties the yard to the hill
    plate(4, 2, DIRT_MID, 0, -1, 1)
    plate(6, 2, STONE, 4, -1, 1)
    plate(4, 2, DIRT_MID, 10, -1, 1)
    # dirt rim + plank floor of the room
    plate(4, 1, DIRT_MID, 0, 1, 1, Rotation.DEG_90)
    plate(3, 1, DIRT_MID, 0, 5, 1, Rotation.DEG_90)
    plate(4, 1, DIRT_MID, 13, 1, 1, Rotation.DEG_90)
    plate(3, 1, DIRT_MID, 13, 5, 1, Rotation.DEG_90)
    plate(6, 6, PLANKS, 1, 1, 1)
    plate(6, 6, PLANKS, 7, 1, 1)
    plate(6, 1, PLANKS, 1, 7, 1)
    plate(6, 1, PLANKS, 7, 7, 1)

    # ------------------------------------------------------------- walls
    # Circular stone arch surround: a dark inner ring hugging the round door
    # and a lighter stone ring of brickwork around it.
    def front_color(x, z, h=3):
        dx = (x + 0.5) - 7.0
        dz = ((z + h / 2.0) - 8.0) * 0.4
        r = (dx * dx + dz * dz) ** 0.5
        if r <= 2.65:
            return STONE_DARK
        if r <= 3.7:
            return STONE
        return dirt(x, -1, z)

    def side_color(y, z):
        return dirt(-1, y, z)

    def fill_row_x(x0, x1, y, z, h, color_of, holes=(), pattern=(4, 3, 2, 1)):
        x = x0
        while x < x1:
            if any(a <= x < c for a, c in holes):
                x += 1
                continue
            col = color_of(x, z)
            x2 = x + 1
            while (
                x2 < x1
                and color_of(x2, z) == col
                and not any(a <= x2 < c for a, c in holes)
            ):
                x2 += 1
            n, i = x2 - x, 0
            while n > 0:
                length = next(s for s in pattern if s <= n)
                if h == 3:
                    brick(length, 1, 1, col, x + i, y, z)
                else:
                    plate(length, 1, col, x + i, y, z)
                n -= length
                i += length
            x = x2

    def fill_row_y(y0, y1, x, z, h, color_of, holes=(), pattern=(4, 3, 2, 1)):
        y = y0
        while y < y1:
            if any(a <= y < c for a, c in holes):
                y += 1
                continue
            col = color_of(y, z)
            y2 = y + 1
            while (
                y2 < y1
                and color_of(y2, z) == col
                and not any(a <= y2 < c for a, c in holes)
            ):
                y2 += 1
            n, i = y2 - y, 0
            while n > 0:
                length = next(s for s in pattern if s <= n)
                if h == 3:
                    brick(length, 1, 1, col, x, y + i, z, Rotation.DEG_90)
                else:
                    plate(length, 1, col, x, y + i, z, Rotation.DEG_90)
                n -= length
                i += length
            y = y2

    # Front wall (y = 0). The mount course keeps holes for door and windows.
    door_holes = ((2, 3), (6, 7), (11, 12))
    for z, pattern in (
        (2, (4, 3, 2, 1)),
        (5, (2, 4, 3, 1)),
        (8, (4, 2, 3, 1)),
    ):
        fill_row_x(
            0, HX1, 0, z, 3, lambda xx, zz: front_color(xx, zz, 3),
            door_holes if z == MOUNT_ROW else (), pattern,
        )
    for z in (11, 12, 13, 14, 15, 16):
        fill_row_x(0, HX1, 0, z, 1, lambda xx, zz: front_color(xx, zz, 1))

    # Side walls (x = 0 and x = 13); the right one keeps the torch mount hole.
    for z, pattern in (
        (2, (4, 3, 2, 1)),
        (5, (3, 4, 2, 1)),
        (8, (4, 2, 3, 1)),
        (11, (2, 4, 3, 1)),
    ):
        fill_row_y(1, BACK, 0, z, 3, side_color, (), pattern)
        fill_row_y(
            1, BACK, 13, z, 3, side_color,
            ((5, 6),) if z == 5 else (), pattern,
        )

    # -------------------------------------------------- roof mass + grass
    box((0, 1, WALL_TOP), (HX1, BACK, ROOF_TOP), DIRT)       # low ceiling slab
    box((0, 0, ROOF_TOP), (HX1, BACK, ROOF_TOP + 1), GRASS)  # grassy top

    # grass tiers of the hill mound, with grassy slopes on the sunny sides
    box((2, 3, 18), (12, 7, 21), DIRT)
    box((2, 3, 21), (12, 7, 22), GRASS)
    add(bl.slope(4, 2, 1, GRASS), 2, 1, 18)
    add(bl.slope(4, 2, 1, GRASS), 6, 1, 18)
    add(bl.slope(2, 2, 1, GRASS), 10, 1, 18)
    add(bl.slope(2, 2, 1, GRASS), 0, 3, 18, Rotation.DEG_270)
    add(bl.slope(2, 2, 1, GRASS), 0, 5, 18, Rotation.DEG_270)
    add(bl.slope(2, 2, 1, GRASS), 12, 3, 18, Rotation.DEG_90)
    add(bl.slope(2, 2, 1, GRASS), 12, 5, 18, Rotation.DEG_90)

    box((4, 4, 22), (10, 6, 25), DIRT)
    box((4, 4, 25), (10, 6, 26), GRASS)
    add(bl.slope(4, 2, 1, GRASS), 4, 2, 22)
    add(bl.slope(2, 2, 1, GRASS), 8, 2, 22)

    box((2, 3, 22), (4, 5, 23), GRASS_DARK)
    box((10, 3, 22), (12, 5, 23), GRASS_DARK)
    for gx, gy, gz in ((2, 5, 22), (3, 6, 22), (5, 4, 26), (8, 5, 26)):
        add(Element("6141", GRASS_DARK), gx, gy, gz)

    # ---------------------------------------------------------- chimney
    brick(2, 2, 1, STONE, 10, 5, 22)
    brick(2, 2, 1, STONE_DARK, 10, 5, 25)
    add(Element("4032a", STONE_DARK), 10, 5, 28)

    # ------------------------------------------------- round green door
    door_mount = add(Element("87087", DIRT_DARK), 6, 0, MOUNT_ROW)
    door_stud = door_mount.find_connector("open_stud")
    door_face = Element("60474", DOOR)
    door_src = [
        c
        for c in door_face.connectors
        if c.type.name == "antistud"
        and abs(c.position.x + 0.5) < 1e-6
        and abs(c.position.y + 0.5) < 1e-6
    ][0]
    door = build.connect(door_face, door_src, to=door_stud, name="door")
    # door knob on the right hand side of the door
    knob_stud = sorted(
        (c for c in door.find_connectors("stud") if abs(c.position.x - 8.5) < 1e-6),
        key=lambda c: abs(c.position.z - Z(8)),
    )[0]
    build.connect(Element("6141", Color.YELLOW), "tube", to=knob_stud, name="doorknob")

    # ----------------------------------------------------- round windows
    for mount_x, dx in ((2, -0.5), (11, 0.5)):
        mount = add(Element("87087", DIRT_DARK), mount_x, 0, MOUNT_ROW)
        stud = mount.find_connector("open_stud")
        frame = Element("18674", STONE_DARK)
        src = [
            c
            for c in frame.connectors
            if c.type.name == "antistud"
            and abs(c.position.x - dx) < 1e-6
            and abs(c.position.y + 0.5) < 1e-6
        ][0]
        ring = build.connect(frame, src, to=stud)
        build.connect(
            Element("6141", Color.TRANS_LIGHT_BLUE), "tube",
            to=ring.find_connector("open_stud"),
        )

    # ------------------------------------------------------- interior
    # red bed in the left corner
    plate(4, 2, DIRT_DARK, 1, 1, 2, Rotation.DEG_90)
    plate(4, 2, RED, 1, 1, 3, Rotation.DEG_90)
    tile(2, 2, RED, 1, 3, 4)
    tile(2, 1, WHITE, 1, 1, 4)

    # crafting table on the right
    brick(2, 2, 1, WOOD, 10, 2, 2)
    plate(2, 2, Color.TAN, 10, 2, 5)
    plate(1, 1, RED, 10, 2, 6)
    plate(1, 1, STONE_DARK, 11, 3, 6)

    # wall mounted torch (bracket + flame) on the right hand wall
    torch_mount = add(Element("87087", DIRT_DARK), 13, 5, 5, Rotation.DEG_270)
    wall_stud = torch_mount.find_connector("open_stud")
    bracket_part = Element("99206", STONE)
    bracket_src = [
        c
        for c in bracket_part.connectors
        if c.type.name == "antistud"
        and abs(c.position.x + 0.5) < 1e-6
        and abs(c.position.y + 0.5) < 1e-6
    ][0]
    bracket = build.connect(
        bracket_part, bracket_src, to=wall_stud, mounting=Mounting(angle=180)
    )
    up_studs = sorted(
        (c for c in bracket.find_connectors("stud") if c.axis.z > 0.9),
        key=lambda c: (c.position.y, c.position.x),
    )
    holder = build.connect(Element("6141", DIRT_DARK), "tube", to=up_studs[0])
    build.connect(
        Element("4589", Color.TRANS_ORANGE), "tube",
        to=holder.find_connector("stud"),
    )

    # ------------------------------------------------------ path & flowers
    plate(2, 2, STONE_DARK, 6, -3, 2)      # raised stepping stone

    flowers = (
        (5, -2, Color.BRIGHT_PINK),
        (5, -3, Color.YELLOW),
        (9, -2, Color.RED),
        (9, -3, Color.WHITE),
        (2, -3, Color.RED),
        (11, -2, Color.BRIGHT_PINK),
        (4, -4, Color.YELLOW),
        (10, -4, Color.WHITE),
    )
    for fx, fy, col in flowers:
        stem = add(Element("3062b", GRASS_DARK), fx, fy, 2)
        build.stack(Element("6141", col), on=stem)

    for gx, gy in ((0, -1), (12, -3)):
        add(Element("32607", GRASS), gx, gy, 2)

    return build


def run_tests():
    """Create the build and return a report of which checks passed."""
    build = create_build()
    tests = TestContext(build)

    tests.check_no_floating()
    tests.check_no_collisions()
    tests.check_connected(expected_components=1)

    tests.check("at most 400 parts", build.brick_count <= 400,
                f"{build.brick_count} parts")

    elements = [p.content for p in build.flattened_placements]

    def has(part_id, color=None):
        return any(
            e.ldraw_id == part_id and (color is None or e.color == color)
            for e in elements
        )

    tests.check("round green door", has("60474", DOOR))
    tests.check("two round windows",
                sum(1 for e in elements if e.ldraw_id == "18674") >= 2)
    tests.check("grass covered roof",
                sum(1 for e in elements if e.color in (GRASS, GRASS_DARK)) > 20)
    tests.check("dirt walls",
                sum(1 for e in elements if e.color in (DIRT, DIRT_MID, DIRT_DARK)) > 60)
    tests.check("red bed", has("3020", RED))
    tests.check("crafting table", any(e.color == Color.TAN for e in elements))
    tests.check("torch flame", has("4589", Color.TRANS_ORANGE))
    tests.check("flowers in the yard",
                sum(1 for e in elements
                    if e.ldraw_id == "3062b" and e.color == GRASS_DARK) >= 6)

    # the back of the room must stay open so the interior can be seen
    loso = build.bounding_box[0]
    hi = build.bounding_box[1]
    open_back = not any(
        p.bounding_box[0].y >= 7.5
        and 0.7 < p.bounding_box[1].z < 4.5
        and p.bounding_box[0].x > 0.5
        and p.bounding_box[1].x < 13.5
        for p in build.flattened_placements
    )
    tests.check("open back reveals the interior", open_back)
    tests.check("hill is wider than it is deep", hi.x - loso.x >= hi.y - loso.y)
    tests.check("little chimney above the roof",
                any(p.content.color in (STONE, STONE_DARK)
                    and p.bounding_box[0].z > 7.0
                    for p in build.flattened_placements))

    return tests.report()
