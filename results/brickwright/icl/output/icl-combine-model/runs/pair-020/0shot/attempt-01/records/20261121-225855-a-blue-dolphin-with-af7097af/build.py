import math

import bricklayer as bl

from brickwright import TestContext

C = bl.Color

RAINBOW = [C.BLUE_VIOLET, C.BLUE, C.GREEN, C.YELLOW, C.ORANGE, C.RED]
TOP = 0.3333  # height of the water surface, one plate


def zp(plates):
    """Height in bricks of a plate index."""
    return bl.to_bricks(plates)


def add_p(build, elem, x, y, plates, name=None, rotation=bl.Rotation.DEG_0):
    """Add ``elem`` with its grid box minimum corner at ``(x, y, plates)``."""
    return build.add(elem, (x, y, zp(plates)), rotation=rotation, name=name)


def nearest_stud(placement, x, y):
    """The stud of ``placement`` closest to the world position ``(x, y)``."""
    studs = list(placement.find_connectors("stud"))
    return min(studs, key=lambda c: (c.position.x - x) ** 2 + (c.position.y - y) ** 2)


# ---------------------------------------------------------------- water


def add_water(build):
    """Turquoise sea surface with gentle swells, breakers and foam."""
    water = add_p(build, bl.plate(16, 16, C.MEDIUM_AZURE), -8, 0, 0, name="water")

    # gentle raised swells in the corners of the foreground
    add_p(build, bl.plate(4, 4, C.LIGHT_AQUA), -8, 11, 1, name="swell_left")
    add_p(build, bl.plate(4, 4, C.BRIGHT_LIGHT_BLUE), 4, 11, 1,
          name="swell_right")

    # long rolling swells to either side of the rock
    add_p(build, bl.Element("93273", C.DARK_TURQUOISE), -7, 6, 1)
    add_p(build, bl.Element("93273", C.MEDIUM_AZURE), 6, 6, 1)

    # gentle breakers in the open water
    for x, y, col in [(-1, 3, C.DARK_TURQUOISE), (0, 4, C.MEDIUM_AZURE),
                      (-1, 12, C.LIGHT_AQUA), (2, 12, C.DARK_TURQUOISE)]:
        add_p(build, bl.Element("11477", col), x, y, 1)

    # breakers on the raised swells, crowned with foam
    for x, y in [(-8, 11), (-5, 12), (4, 11), (7, 12)]:
        add_p(build, bl.Element("3040", C.DARK_TURQUOISE), x, y, 2)
    for x, y in [(-7, 12), (-6, 11), (5, 11), (6, 13)]:
        add_p(build, bl.Element("11477", C.LIGHT_AQUA), x, y, 2)
    for x, y in [(-8, 12), (-5, 13), (4, 12), (7, 13)]:
        add_p(build, bl.Element("98138", C.WHITE), x, y, 5)

    # foam drifting on the open water
    for (x, y) in [(-1, 6), (0, 7), (-2, 13), (1, 13), (3, 13), (-4, 8)]:
        add_p(build, bl.Element("98138", C.WHITE), x, y, 1)
    return water


# ---------------------------------------------------------------- coral rock


def add_coral_rock(build, x0, y0):
    """A low coral rock, 6 x 4 studs, with a sloped face towards the viewer."""
    add_p(build, bl.plate(6, 4, C.DARK_TAN), x0, y0, 1, name="rock_base")
    for i in range(6):
        col = C.REDDISH_BROWN if i % 2 else C.DARK_TAN
        add_p(build, bl.Element("3040", col), x0 + i, y0, 2)
    add_p(build, bl.brick(6, 2, 1, C.REDDISH_BROWN), x0, y0 + 2, 2, name="rock_top")
    # coral polyps and boulders at the foot of the rock
    add_p(build, bl.Element("3062b", C.CORAL), x0 + 5, y0 - 1, 1)
    add_p(build, bl.Element("3062b", C.CORAL), x0 + 5, y0 - 1, 4)
    add_p(build, bl.Element("4073", C.CORAL), x0 + 5, y0 - 1, 7)
    add_p(build, bl.Element("3062b", C.ORANGE), x0 + 6, y0, 1)
    add_p(build, bl.Element("3062b", C.DARK_TAN), x0 - 1, y0, 1)


# ---------------------------------------------------------------- anemone


# tentacles standing on the anemone disc, as (dx, dy, height in bricks)
DISC_TENTACLES = [
    (0, 0, 1), (1, 0, 2), (2, 0, 1), (3, 0, 2), (4, 0, 1), (5, 0, 2),
    (0, 3, 1), (5, 3, 1),
]
# tentacles standing on the fleshy mound, as (dx, dy, height in bricks)
MOUND_TENTACLES = [(0, 1, 1), (3, 1, 2), (4, 1, 2), (1, 2, 1), (3, 2, 1),
                   (5, 2, 1)]
# tentacles whose rounded tip curls over, mapping (dx, dy) -> rotation
CURLLED = {(0, 3): bl.Rotation.DEG_90, (5, 3): bl.Rotation.DEG_270}


def tentacle(build, x, y, plates, h, color, cap=True):
    post = None
    for i in range(h):
        e = bl.Element("3062b", color)
        post = (add_p(build, e, x, y, plates) if i == 0
                else build.stack(e, on=post))
    if cap:
        add_p(build, bl.Element("98138", color), x, y, plates + 3 * h)
    return post


def add_anemone(build, x0, y0):
    """Fleshy purple anemone with rounded pink tentacles, 6 x 4 studs."""
    add_p(build, bl.plate(6, 4, C.DARK_PINK), x0, y0, 5, name="anemone_disc")
    add_p(build, bl.brick(6, 2, 1, C.MEDIUM_LAVENDER), x0, y0 + 1, 6,
          name="anemone_mound")

    posts = {}
    for k, (dx, dy, h) in enumerate(DISC_TENTACLES):
        col = C.BRIGHT_PINK if k % 3 else C.MEDIUM_LAVENDER
        posts[(dx, dy)] = tentacle(build, x0 + dx, y0 + dy, 6, h, col,
                                   cap=(dx, dy) not in CURLLED)
    for k, (dx, dy, h) in enumerate(MOUND_TENTACLES):
        col = C.MEDIUM_LAVENDER if k % 3 == 0 else C.BRIGHT_PINK
        tentacle(build, x0 + dx, y0 + dy, 9, h, col)

    # short rounded nubs filling out the fleshy mound
    for k, (x, y) in enumerate([(1, 1), (2, 1), (5, 1), (0, 2), (2, 2),
                                (4, 2)]):
        col = C.BRIGHT_PINK if k % 2 else C.MEDIUM_LAVENDER
        add_p(build, bl.Element("4073", col), x0 + x, y0 + y, 9)
        add_p(build, bl.Element("98138", col), x0 + x, y0 + y, 10)

    # rounded tentacle tips curling over the clownfish
    for (dx, dy), rot in CURLLED.items():
        tip = bl.Element("11477", C.BRIGHT_PINK)
        mount = tip.find_connector("antistud", toward=bl.Direction.FRONT)
        build.connect(tip, mount, to=posts[(dx, dy)].find_connector("open_stud"),
                      target_rotation=rot)


def add_clownfish(build, x0, y0):
    """Small orange clownfish with white bands in front of the tentacles."""
    add_p(build, bl.plate(1, 1, C.ORANGE), x0 - 1, y0, 6, name="fish_tail")
    for i, col in enumerate((C.ORANGE, C.WHITE, C.ORANGE)):
        add_p(build, bl.brick(1, 1, 1, col), x0 + i, y0, 6, name="fish_%d" % i)
    add_p(build, bl.plate(1, 1, C.ORANGE), x0, y0, 9, name="fish_fin")


# ---------------------------------------------------------------- spray


def add_spray(build, cell_x, cell_y):
    """A little burst of white spray that holds the dolphin up."""
    add_p(build, bl.Element("3941", C.WHITE), cell_x, cell_y, 1, name="spray_base")
    column = add_p(build, bl.Element("3062b", C.WHITE), cell_x, cell_y, 4,
                   name="spray_low")
    column = build.stack(bl.Element("3062b", C.WHITE), on=column, name="spray_col")
    cap = add_p(build, bl.Element("4032", C.WHITE), cell_x, cell_y, 10,
                name="spray_cap")
    # froth around the splash
    for (x, y) in [(cell_x - 1, cell_y - 1), (cell_x - 1, cell_y + 1),
                   (cell_x + 1, cell_y + 3), (cell_x + 2, cell_y - 2)]:
        add_p(build, bl.Element("98138", C.WHITE), x, y, 1)
    add_p(build, bl.Element("11477", C.WHITE), cell_x - 1, cell_y - 2, 1)
    return cap


# ---------------------------------------------------------------- dolphin


def add_dolphin(build, cap, x, y):
    dolphin = bl.Element("13392p02", C.MEDIUM_BLUE)
    low = [c for c in dolphin.find_connectors("antistud")
           if abs(c.position.z) < 0.01]
    src = sorted(low, key=lambda c: c.position.x)[0]
    target = nearest_stud(cap, x, y)
    return build.connect(dolphin, src, to=target,
                         target_rotation=bl.Rotation.DEG_90, name="dolphin")


# ---------------------------------------------------------------- clouds


def add_cloud(build, x0, y0, name="cloud"):
    """A soft white cloud from cloud-shaped plates and rounded puffs."""
    add_p(build, bl.Element("35470", C.WHITE), x0, y0, 1, name=name)
    add_p(build, bl.Element("35470", C.WHITE), x0 + 1, y0, 2)
    add_p(build, bl.Element("35470", C.WHITE), x0 + 1, y0 + 1, 3)
    add_p(build, bl.Element("35470", C.WHITE), x0 + 2, y0 + 1, 4)
    add_p(build, bl.Element("3941", C.WHITE), x0 + 3, y0 + 2, 5)
    add_p(build, bl.Element("3062b", C.WHITE), x0 + 5, y0 + 2, 5)
    add_p(build, bl.Element("98138", C.WHITE), x0 + 3, y0 + 2, 8)
    add_p(build, bl.Element("98138", C.WHITE), x0 + 5, y0 + 2, 8)


# ---------------------------------------------------------------- rainbow


def add_rainbow(build, y, base_plates, outer=8.0, inner=2.0, stretch=1.25):
    """A six-banded rainbow arch standing in the x/z plane at depth ``y``."""
    rows = int(round(outer * stretch / 0.4)) + 1
    for j in range(rows):
        zc = 0.4 * (j + 0.5)
        cells = {}
        for x in range(-int(outer) - 1, int(outer) + 1):
            r = math.hypot(x + 0.5, zc / stretch)
            if inner <= r <= outer:
                cells[x] = min(5, max(0, int(r - inner)))
        if not cells:
            continue
        xs = sorted(cells)
        runs = []
        start = prev_x = xs[0]
        prev = cells[xs[0]]
        for x in xs[1:]:
            if cells[x] != prev or x != prev_x + 1:
                runs.append((start, prev_x - start + 1, prev))
                start = x
                prev = cells[x]
            prev_x = x
        runs.append((start, prev_x - start + 1, prev))
        for sx, w, idx in runs:
            while w > 0:
                seg = min(w, 6)
                add_p(build, bl.plate(seg, 1, RAINBOW[idx]), sx, y,
                      base_plates + j)
                sx += seg
                w -= seg


# ---------------------------------------------------------------- assembly


def create_build():
    """Return the finished :class:`bricklayer.LegoBuild`."""
    build = bl.LegoBuild()
    add_water(build)

    # low coral rock with the anemone and its clownfish
    add_coral_rock(build, -2, 8)
    add_anemone(build, -2, 8)
    add_clownfish(build, 0, 11)

    # white spray holding the dolphin up
    cap = add_spray(build, -5, 9)
    add_dolphin(build, cap, -4.5, 9.5)

    # soft clouds at the feet of the rainbow
    add_cloud(build, -8, 2, name="cloud_left")
    add_cloud(build, 1, 2, name="cloud_right")

    # rainbow arch behind everything
    add_rainbow(build, 1, 1)
    return build


def run_tests():
    """Create the build and return a report of which checks passed."""
    build = create_build()
    tests = TestContext(build)

    tests.check_no_floating()
    tests.check_no_collisions()
    tests.check_connected(expected_components=1)

    places = build.flattened_placements
    elems = [p.content for p in places]
    ids = [e.ldraw_id for e in elems]

    tests.check("dolphin present", ids.count("13392p02") == 1,
                "one blue dolphin leaps above the anemone")
    tests.check("dolphin is blue",
                all(e.color == bl.Color.MEDIUM_BLUE for e in elems
                    if e.ldraw_id == "13392p02"))

    rainbow_colors = set()
    for p in places:
        mn, mx = p.bounding_box
        if mx.y <= 2.01:
            rainbow_colors.add(p.content.color)
    tests.check("rainbow has six colours",
                len(rainbow_colors & set(RAINBOW)) >= 6,
                str(sorted(c.name for c in rainbow_colors)))

    pinks = {bl.Color.BRIGHT_PINK, bl.Color.MEDIUM_LAVENDER, bl.Color.DARK_PINK}
    tentacles = [p for p in places
                 if p.content.ldraw_id in ("3062b", "98138", "11477")
                 and p.content.color in pinks
                 and p.bounding_box[0].z > 1.9]
    tests.check("rounded pink tentacles", len(tentacles) >= 18,
                "%d tentacle pieces" % len(tentacles))

    fish = [p for p in places
            if p.content.color in (bl.Color.ORANGE, bl.Color.WHITE)
            and 10.5 <= p.bounding_box[0].y <= 12.0
            and 1.9 <= p.bounding_box[0].z <= 3.1]
    tests.check("orange clownfish in the anemone", len(fish) >= 4,
                "%d fish pieces" % len(fish))

    dolphin = build.named("dolphin")
    dmn, dmx = dolphin.bounding_box
    tests.check("dolphin leaps above the anemone",
                dmn.z > 3.2 and dmn.x < 1.0 and dmx.y > 11.0,
                "dolphin z %.2f" % dmn.z)

    white_below = [p for p in places if p.content.color == bl.Color.WHITE
                   and p.bounding_box[1].z <= dmn.z + 0.01
                   and p.bounding_box[0].x < dmn.x + 6]
    tests.check("white spray supports the dolphin", len(white_below) >= 3,
                "%d white splash pieces under the dolphin" % len(white_below))

    tests.check("white clouds", ids.count("35470") >= 6)
    tests.check("part budget", build.brick_count <= 400, str(build.brick_count))
    return tests.report()
