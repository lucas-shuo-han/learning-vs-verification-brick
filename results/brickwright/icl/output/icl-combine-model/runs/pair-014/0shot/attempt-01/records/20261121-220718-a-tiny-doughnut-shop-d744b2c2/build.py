import bricklayer as bl

from brickwright import TestContext

# ---------------------------------------------------------------------------
# Palette
# ---------------------------------------------------------------------------
PINK = bl.Color.BRIGHT_PINK
DARK_PINK = bl.Color.DARK_PINK
WHITE = bl.Color.WHITE
GRAY = bl.Color.LIGHT_BLUISH_GRAY
DARK_GRAY = bl.Color.DARK_BLUISH_GRAY
AQUA = bl.Color.TRANS_LIGHT_BLUE
CLEAR = bl.Color.TRANS_CLEAR
BROWN = bl.Color.REDDISH_BROWN
BLUE = bl.Color.BLUE

P = 1.0 / 3.0  # one plate


# ---------------------------------------------------------------------------
# Small helpers
# ---------------------------------------------------------------------------
def wall_x(b, x0, x1, y, z, color, alt=False):
    """One brick course running along +x with its front edge at y."""
    w = x1 - x0
    if alt and w >= 4:
        half = w // 2
        b.add(bl.brick(half, 1, 1, color), (x0, y, z))
        b.add(bl.brick(w - half, 1, 1, color), (x0 + half, y, z))
    else:
        b.add(bl.brick(w, 1, 1, color), (x0, y, z))


def wall_y(b, x, y0, y1, z, color, alt=False):
    """One brick course running along +y with its left edge at x."""
    d = y1 - y0
    if alt and d >= 4:
        half = d // 2
        b.add(bl.brick(half, 1, 1, color), (x, y0, z), rotation=bl.Rotation.DEG_90)
        b.add(bl.brick(d - half, 1, 1, color), (x, y0 + half, z),
              rotation=bl.Rotation.DEG_90)
    else:
        b.add(bl.brick(d, 1, 1, color), (x, y0, z), rotation=bl.Rotation.DEG_90)


def window_strip(b, w, x, y, z, rotation=bl.Rotation.DEG_0):
    return b.add(
        bl.window(w, 1, 3, pane_color=AQUA, frame_color=bl.Color.DARK_TURQUOISE),
        (x, y, z), rotation=rotation)


# ---------------------------------------------------------------------------
# Giant ring doughnut (built flat, then stood up in front of the facade)
# ---------------------------------------------------------------------------
def make_doughnut():
    ring = bl.LegoBuild()
    # Flat footprint: 10 x 10 studs with a 6 x 6 stud hole, three plate layers.
    # Layer 1: full-depth side rails; middle rails bridge across the ends.
    for x in (-5, 3):
        ring.add(bl.Element("3832", BROWN), (x, 0, 0), rotation=bl.Rotation.DEG_90)
    ring.add(bl.plate(6, 2, color=BROWN), (-3, 0, 0))
    ring.add(bl.plate(6, 2, color=BROWN), (-3, 8, 0))
    # Layer 2: full-width rails top and bottom; side rails only in the middle.
    ring.add(bl.plate(10, 2, color=BROWN), (-5, 0, P))
    ring.add(bl.plate(10, 2, color=BROWN), (-5, 8, P))
    for x in (-5, 3):
        ring.add(bl.Element("3795", BROWN), (x, 2, P), rotation=bl.Rotation.DEG_90)
    # Layer 3: pink icing on the street-facing side, with rounded corners.
    for x in (-5, 3):
        ring.add(bl.Element("3795", PINK), (x, 2, 2 * P),
                 rotation=bl.Rotation.DEG_90)
    ring.add(bl.plate(6, 2, color=PINK), (-3, 0, 2 * P))
    ring.add(bl.plate(6, 2, color=PINK), (-3, 8, 2 * P))
    for x, y in ((-5, 0), (-5, 8), (3, 0), (3, 8)):
        ring.add(bl.Element("4032", PINK), (x, y, 2 * P))
    # Sprinkles.
    sprinkles = [
        (-4, 0, bl.Color.WHITE),
        (-2, 1, bl.Color.YELLOW),
        (1, 0, bl.Color.BRIGHT_GREEN),
        (4, 1, bl.Color.MEDIUM_AZURE),
        (-4, 9, bl.Color.RED),
        (0, 8, bl.Color.ORANGE),
        (2, 9, bl.Color.WHITE),
        (4, 8, bl.Color.YELLOW),
        (-4, 4, bl.Color.BRIGHT_PINK),
        (3, 5, bl.Color.MEDIUM_AZURE),
    ]
    for x, y, col in sprinkles:
        ring.add(bl.tile(1, 1, color=col), (x, y, 1.0))
    return ring


def make_mascot():
    # Smiling boy in blue overalls, both arms raised to hold the ring.
    return bl.minifig(
        head_id="3626bp01",
        torso_id="973p7w",
        torso_color=WHITE,
        leg_color=BLUE,
        arm_color=WHITE,
        hand_color=bl.Color.YELLOW,
        headwear_id="40233",
        headwear_color=bl.Color.DARK_BROWN,
        pose=bl.MinifigPose(left_arm=120, right_arm=120),
    )


# ---------------------------------------------------------------------------
# Build
# ---------------------------------------------------------------------------
def create_build():
    build = bl.LegoBuild()

    # ----- tiny doughnut shop: ground floor (z 0..6) -----------------------
    # Broad serving windows and an open central entrance.
    build.add(bl.brick(3, 1, 1, DARK_PINK), (-4, 0, 0))
    build.add(bl.brick(3, 1, 1, DARK_PINK), (1, 0, 0))
    build.add(bl.window(3, 1, 3, pane_color=CLEAR, frame_color=WHITE), (-4, 0, 1))
    build.add(bl.window(3, 1, 3, pane_color=CLEAR, frame_color=WHITE), (1, 0, 1))
    for z in (4, 5):
        wall_x(build, -4, 4, 0, z, DARK_PINK, alt=(z % 2 == 1))
    for z in range(6):
        wall_y(build, -4, 1, 5, z, WHITE, alt=(z % 2 == 1))
        wall_y(build, 3, 1, 5, z, WHITE, alt=(z % 2 == 1))
        wall_x(build, -4, 4, 5, z, WHITE, alt=(z % 2 == 1))

    # ----- balcony above the shop, with the doughnut-sign frame ------------
    build.add(bl.plate(4, 4, color=DARK_PINK), (-4, -3, 6))
    build.add(bl.plate(4, 4, color=DARK_PINK), (0, -3, 6))
    for z in (6 + P, 6 + 2 * P):
        build.add(bl.plate(8, 1, color=WHITE), (-4, 0, z))

    # Two sign posts flanking the mascot, rising from the balcony.
    for x0 in (-4, 2):
        for z in (6 + P, 7 + P, 8 + P):
            build.add(bl.brick(2, 1, 1, WHITE), (x0, -1, z))
        build.add(bl.plate(2, 1, color=WHITE), (x0, -1, 9 + P))
        build.add(bl.plate(2, 1, color=WHITE), (x0, -1, 9 + 2 * P))
        build.add(bl.Element("11211", WHITE), (x0, -1, 10))

    # ----- tower body ------------------------------------------------------
    # z 6..7 side/back courses; the front is behind the balcony.
    wall_y(build, -4, 1, 5, 6, PINK)
    wall_y(build, 3, 1, 5, 6, PINK)
    wall_x(build, -4, 4, 5, 6, PINK, alt=True)
    # z 7..8 pink band all round.
    wall_x(build, -4, 4, 0, 7, PINK, alt=True)
    wall_y(build, -4, 1, 5, 7, PINK, alt=True)
    wall_y(build, 3, 1, 5, 7, PINK, alt=True)
    wall_x(build, -4, 4, 5, 7, PINK, alt=True)

    # Four glazed floors, each 3 bricks of window strips + 1 brick band.
    for f in range(4):
        base = 8 + 4 * f
        window_strip(build, 2, -3, 0, base)
        window_strip(build, 2, 1, 0, base)
        window_strip(build, 2, -4, 2, base, rotation=bl.Rotation.DEG_90)
        window_strip(build, 2, 3, 2, base, rotation=bl.Rotation.DEG_90)
        for z in (base, base + 1, base + 2):
            build.add(bl.brick(2, 1, 1, PINK), (-1, 0, z))
            build.add(bl.brick(1, 1, 1, PINK), (-4, 0, z))
            build.add(bl.brick(1, 1, 1, PINK), (3, 0, z))
            for x in (-4, 3):
                build.add(bl.brick(1, 1, 1, PINK), (x, 1, z))
                build.add(bl.brick(1, 1, 1, PINK), (x, 4, z))
            wall_x(build, -4, 4, 5, z, PINK, alt=(z % 2 == 1))
        wall_x(build, -4, 4, 0, base + 3, PINK, alt=True)
        wall_y(build, -4, 1, 5, base + 3, PINK, alt=True)
        wall_y(build, 3, 1, 5, base + 3, PINK, alt=True)
        wall_x(build, -4, 4, 5, base + 3, PINK, alt=True)

    # ----- oversized angular laboratory at the top -------------------------
    # Overhanging floor slab.
    build.add(bl.plate(8, 8, color=GRAY), (-4, -1, 24))
    for x in (-5, 4):
        build.add(bl.Element("4477", GRAY), (x, -1, 24),
                  rotation=bl.Rotation.DEG_90)
    z0 = 24 + P

    # Two jaw prongs flanking an open 4-wide, 4-deep notch.
    for x0 in (-5, 2):
        x1 = x0 + 3
        build.add(bl.brick(3, 2, 1, GRAY), (x0, -1, z0))
        build.add(bl.brick(3, 2, 1, GRAY), (x0, 1, z0))
        for z in (z0 + 1, z0 + 2, z0 + 3):
            build.add(bl.brick(1, 1, 1, GRAY), (x0, -1, z))
            build.add(bl.brick(2, 2, 1, GRAY),
                      (x0 + 1 if x0 < 0 else x0, 0, z))
            build.add(bl.brick(3, 1, 1, GRAY), (x0, 2, z))
        # broad front and outer side glazing
        window_strip(build, 2, x0 + 1, -1, z0 + 1)
        window_strip(build, 2, x0 if x0 < 0 else x1 - 1, 0, z0 + 1,
                     rotation=bl.Rotation.DEG_90)
        # angular shed cap sloping down toward the outer edge
        if x0 < 0:
            build.add(bl.slope(4, 2, 1, DARK_GRAY), (x0, -1, z0 + 4),
                      rotation=bl.Rotation.DEG_270)
            build.add(bl.Element("3010", DARK_GRAY), (x0 + 2, -1, z0 + 4),
                      rotation=bl.Rotation.DEG_90)
        else:
            build.add(bl.slope(4, 2, 1, DARK_GRAY), (x0 + 1, -1, z0 + 4),
                      rotation=bl.Rotation.DEG_90)
            build.add(bl.Element("3010", DARK_GRAY), (x0, -1, z0 + 4),
                      rotation=bl.Rotation.DEG_90)

    # Rear bridge joining the two jaws (the closed side of the wrench head).
    for z in (z0, z0 + 1, z0 + 2, z0 + 3):
        build.add(bl.brick(10, 2, 1, GRAY), (-5, 3, z))
        build.add(bl.brick(10, 2, 1, GRAY), (-5, 5, z))
    # Glazed roof / lab skylight and small technical details.
    build.add(bl.plate(4, 4, color=AQUA), (-2, 3, z0 + 4))
    build.add(bl.plate(2, 2, color=DARK_GRAY), (2, 3, z0 + 4))
    build.add(bl.brick(1, 1, 3, DARK_GRAY), (-4, 6, z0 + 4))
    build.add(bl.tile(1, 1, color=bl.Color.RED), (-4, 6, z0 + 7))

    # ----- mascot standing on the balcony ---------------------------------
    mascot = make_mascot()
    foot_stud = [
        c for c in build.connectors
        if c.type.name == "stud"
        and abs(c.position.x - 0.5) < 0.01
        and abs(c.position.y + 1.5) < 0.01
        and abs(c.position.z - (6 + P)) < 0.01
    ][0]
    foot = mascot.find_connector("antistud", toward=(0.5, 0, 0))
    build.connect(mascot, foot, to=foot_stud, name="mascot")

    # ----- giant ring doughnut held up above the entrance ------------------
    ring = make_doughnut()
    R = bl.rotation_about(bl.Vec3(1, 0, 0), 90)
    front_studs = []
    for mount in [p for p in build.placements
                  if getattr(p.content, "ldraw_id", None) == "11211"]:
        side_studs = sorted(
            [c for c in mount.connectors
             if c.type.name == "open_stud" and c.axis.y < -0.9],
            key=lambda c: c.position.x,
        )
        arm = bl.Element("3004", WHITE)
        arm_anti = sorted([c for c in arm.connectors
                           if c.type.name == "antistud"],
                          key=lambda c: c.position.x)
        arm_p = build.connect(arm, arm_anti[0], to=side_studs[0],
                              target_rotation=R)
        arm_studs = sorted(
            [c for c in arm_p.connectors
             if c.type.name == "stud" and c.axis.y < -0.9],
            key=lambda c: c.position.x,
        )
        cap = bl.Element("3023", WHITE)
        cap_anti = sorted([c for c in cap.connectors
                           if c.type.name == "antistud"],
                          key=lambda c: c.position.x)
        cap_p = build.connect(cap, cap_anti[0], to=arm_studs[0],
                              target_rotation=R)
        front_studs.extend(
            c for c in cap_p.connectors
            if c.type.name == "stud" and c.axis.y < -0.9
        )

    ring_antistud = min(
        [c for c in ring.connectors if c.type.name == "antistud"],
        key=lambda c: abs(c.position.x + 3.5) + abs(c.position.y - 0.5)
        + abs(c.position.z),
    )
    build.connect(ring, ring_antistud,
                  to=min(front_studs, key=lambda c: c.position.x),
                  target_rotation=R, name="doughnut")

    # Small printed shop sign on the balcony rail.
    build.add(bl.Element("3068bp8a", WHITE), (1, -3, 6 + P))

    return build


# ---------------------------------------------------------------------------
# Tests
# ---------------------------------------------------------------------------
def run_tests():
    build = create_build()
    tests = TestContext(build)
    tests.check_no_floating()
    tests.check_no_collisions()
    tests.check_connected(expected_components=1)

    tests.check("at most 400 parts", build.brick_count <= 400,
               f"{build.brick_count} parts")
    parts = [p.content for p in build.flattened_placements]
    aqua = sum(1 for e in parts
               if e.color == AQUA and "Window" in e.spec.name)
    tests.check("blue-green window strips", aqua >= 12, f"{aqua} glazed strips")
    clear = sum(1 for e in parts
                if e.color == CLEAR and "Glass" in e.spec.name)
    tests.check("broad serving windows", clear >= 2, f"{clear} shop panes")
    tests.check("smiling boy mascot",
                any(e.ldraw_id == "3626bp01" for e in parts),
                "classic smile head used")
    tests.check("blue overalls",
                any(e.ldraw_id == "973p7w" for e in parts),
                "overalls torso used")
    ring = build.named("doughnut").content
    tests.check("giant doughnut sign", ring.brick_count >= 18,
                f"{ring.brick_count} parts in the ring")
    # the wrench-jaw notch must be open
    notch_clear = True
    for p in build.flattened_placements:
        lo, hi = p.bounding_box
        if (lo.x < 1.9 and hi.x > -1.9 and lo.y < 2.9 and hi.y > -0.9
                and lo.z < 28.2 and hi.z > 24.6):
            notch_clear = False
            break
    tests.check("open wrench-jaw notch", notch_clear,
                "notch volume x[-2,2] y[-1,3] is clear")
    return tests.report()
