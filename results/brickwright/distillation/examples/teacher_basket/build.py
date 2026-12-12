import bricklayer as bl

from brickwright import TestContext

# A rectangular basket: 8 x 6 studs outside, 1 stud thick walls, open top.
# Coordinates: x to the left, y to the back, z up (bricks). Footprint x 0..8, y 0..6.

OUTER_W = 8  # studs along x
OUTER_D = 6  # studs along y
WALL_LEVELS = 3  # brick courses in the wall

BODY = bl.Color.MEDIUM_NOUGAT
BAND = bl.Color.DARK_TAN
BASE = bl.Color.TAN
RIM = bl.Color.REDDISH_BROWN


def create_build():
    """Return a rectangular basket with raised sides and an open top."""
    build = bl.LegoBuild()

    # Solid floor of the basket.
    floor = build.add(bl.plate(OUTER_W, OUTER_D, color=BASE), (0, 0, 0), name="floor")

    def wall_course(z_plates, color):
        """One brick course of the four walls at the given plate height."""
        z = bl.to_bricks(z_plates)
        # Front and back courses span the full width.
        build.add(bl.brick(OUTER_W, 1, color=color), (0, 0, z))
        build.add(bl.brick(OUTER_W, 1, color=color), (0, OUTER_D - 1, z))
        # Side courses run front-to-back, rotated so they are 1 wide x 4 deep.
        build.add(
            bl.brick(4, 1, color=color),
            (0, 1, z),
            bl.Rotation.DEG_90,
        )
        build.add(
            bl.brick(4, 1, color=color),
            (OUTER_W - 1, 1, z),
            bl.Rotation.DEG_90,
        )

    for level in range(WALL_LEVELS):
        # A woven-look band through the middle of the wall.
        wall_course(1 + 3 * level, BAND if level == 1 else BODY)

    # Finished rim of plates along the top of every wall.
    rim_z = bl.to_bricks(1 + 3 * WALL_LEVELS)
    build.add(bl.plate(OUTER_W, 1, color=RIM), (0, 0, rim_z))
    build.add(bl.plate(OUTER_W, 1, color=RIM), (0, OUTER_D - 1, rim_z))
    build.add(bl.plate(4, 1, color=RIM), (0, 1, rim_z), bl.Rotation.DEG_90)
    build.add(bl.plate(4, 1, color=RIM), (OUTER_W - 1, 1, rim_z), bl.Rotation.DEG_90)

    return build


def _interior_clear(build):
    """True when nothing sits inside the basket cavity above the floor."""
    for placement in build.flattened_placements:
        lo, hi = placement.bounding_box
        inside_x = lo.x >= 1 - 1e-6 and hi.x <= OUTER_W - 1 + 1e-6
        inside_y = lo.y >= 1 - 1e-6 and hi.y <= OUTER_D - 1 + 1e-6
        if inside_x and inside_y and lo.z > 0.5:
            return False
    return True


def _wall_height(build):
    """Height of the walls above the floor, in bricks."""
    _, floor_hi = build.named("floor").bounding_box
    _, hi = build.bounding_box
    return hi.z - floor_hi.z


def run_tests():
    """Create the build and return a report of which checks passed."""
    build = create_build()
    tests = TestContext(build)
    tests.check_no_floating()
    tests.check_no_collisions()
    tests.check_connected(expected_components=1)

    tests.check("basket floor is 8x6 studs", build.named("floor").alignment_box[1].x
                - build.named("floor").alignment_box[0].x == OUTER_W,
                "floor width should be 8 studs")
    lo, hi = build.bounding_box
    tests.check("outer footprint is 8x6 studs",
                abs((hi.x - lo.x) - OUTER_W) < 1e-6 and abs((hi.y - lo.y) - OUTER_D) < 1e-6,
                f"footprint {hi.x - lo.x} x {hi.y - lo.y}")
    tests.check("sides are raised at least 3 bricks", _wall_height(build) >= 3 - 1e-6,
                f"wall height {_wall_height(build):.2f} bricks")
    tests.check("top is open (hollow cavity)", _interior_clear(build),
                "found a part inside the basket cavity")
    tests.check("has a reasonable part count", build.brick_count >= 15,
                f"{build.brick_count} parts")
    return tests.report()
