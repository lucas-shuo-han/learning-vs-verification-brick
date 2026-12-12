import bricklayer as bl

from brickwright import TestContext

C = bl.Color
R90 = bl.Rotation.DEG_90
R180 = bl.Rotation.DEG_180


def create_build():
    b = bl.LegoBuild()

    def br(x, y, z, w, d, c, rot=bl.Rotation.DEG_0, name=None):
        return b.add(bl.brick(w, d, color=c), (x, y, z), rotation=rot, name=name)

    def pl(x, y, z, w, d, c, rot=bl.Rotation.DEG_0, name=None):
        return b.add(bl.plate(w, d, color=c), (x, y, z), rotation=rot, name=name)

    def tl(x, y, z, w, d, c, rot=bl.Rotation.DEG_0, name=None):
        return b.add(bl.tile(w, d, color=c), (x, y, z), rotation=rot, name=name)

    def el(pid, c, x, y, z, rot=bl.Rotation.DEG_0, name=None):
        return b.add(bl.Element(pid, c), (x, y, z), rotation=rot, name=name)

    # ==================================================================
    # stone display plinth   (x 0..16, y 0..16, one brick tall)
    # ==================================================================
    pl(0, 0, 0, 16, 16, C.DARK_BLUISH_GRAY, name='plinth')
    for X in (0, 8):
        for Y in (0, 8):
            pl(X, Y, 1 / 3, 8, 8, C.DARK_BLUISH_GRAY)
            pl(X, Y, 2 / 3, 8, 8, C.DARK_BLUISH_GRAY)
    for i in range(8):
        x = 2 * i
        tl(x, 0, 1, 2, 1, C.DARK_BLUE, name='rim_front_%d' % i)
        tl(x, 15, 1, 2, 1, C.PEARL_GOLD, name='rim_back_%d' % i)
    for j in range(1, 15, 2):
        tl(0, j, 1, 2, 1, C.PEARL_GOLD, rot=R90, name='rim_left_%d' % j)
        tl(15, j, 1, 2, 1, C.DARK_BLUE, rot=R90, name='rim_right_%d' % j)

    # ==================================================================
    # wooden broom: shaft along +y with slim supports underneath
    # ==================================================================
    br(2, 0, 2, 6, 2, C.REDDISH_BROWN, rot=R90, name='shaft_front')
    br(2, 6, 2, 6, 2, C.DARK_BROWN, rot=R90, name='shaft_back')
    br(2, 12, 2, 3, 2, C.REDDISH_BROWN, rot=R90, name='shaft_tip')
    for (sx, sy) in ((2, 2), (3, 2), (2, 12), (3, 12)):
        el('3062b', C.DARK_BLUISH_GRAY, sx, sy, 1, name='broom_support_%d_%d' % (sx, sy))

    # broad straw tail bristling out behind the rider
    pl(0, 11, 3, 8, 8, C.TAN, name='straw_core')
    straw_rows = [(11, C.BRIGHT_LIGHT_YELLOW), (12, C.TAN), (13, C.BRIGHT_LIGHT_YELLOW),
                  (14, C.DARK_TAN), (15, C.BRIGHT_LIGHT_YELLOW)]
    for i, (yy, cc) in enumerate(straw_rows):
        if i % 2 == 0:
            pl(0, yy, 10 / 3, 8, 1, cc, name='straw_row_%d' % i)
        else:
            tl(0, yy, 10 / 3, 8, 1, cc, name='straw_row_%d' % i)
    pl(0, 11, 11 / 3, 8, 1, C.DARK_BROWN, name='straw_binding')
    pl(0, 15, 11 / 3, 8, 1, C.DARK_BROWN, name='straw_binding_back')
    for i, x in enumerate((0, 2, 4, 6)):
        el('3039', C.TAN if i % 2 else C.BRIGHT_LIGHT_YELLOW, x, 16, 10 / 3, rot=R180,
           name='straw_tip_%d' % i)
    # discreet stone posts holding up the tail of the broom
    for px in (1, 6):
        for pz in (1, 2):
            el('3062b', C.DARK_BLUISH_GRAY, px, 14, pz, name='straw_post_%d_%d' % (px, pz))

    # ==================================================================
    # crystal ball on an ornate stand   (orb spans x 7..11, y 2..6)
    # ==================================================================
    pl(6, 1, 1, 6, 6, C.DARK_BLUE, name='stand_foot')
    for (cx, cy) in ((6, 1), (11, 1), (6, 6), (11, 6)):
        el('4589', C.PEARL_GOLD, cx, cy, 4 / 3, name='stand_finial_%d_%d' % (cx, cy))
        el('98138', C.TRANS_LIGHT_BLUE, cx, cy, 7 / 3, name='stand_spark_%d_%d' % (cx, cy))
    pl(7, 2, 4 / 3, 4, 4, C.PEARL_GOLD, name='stand_table')
    el('4032a', C.PEARL_GOLD, 8, 3, 5 / 3, name='stand_neck')
    el('3943b', C.PEARL_GOLD, 7, 2, 2, name='stand_cup')

    # the orb itself: two faceted hemispheres threaded on a clear bar
    orb_low = el('24130', C.TRANS_LIGHT_BLUE, 8, 3, 4, name='orb_lower')
    bar = bl.Element('30374', C.TRANS_CLEAR)
    bar_place = b.connect(bar, bar.find_connector('post', toward=bl.Direction.DOWN),
                          to=orb_low.find_connector('open_stud'), name='orb_bar')
    orb_top = bl.Element('24130', C.TRANS_LIGHT_BLUE)
    b.connect(orb_top, orb_top.find_connector('open_stud'),
              to=bar_place.find_connector('post', toward=bl.Direction.UP), name='orb_upper')

    # ==================================================================
    # the turtle wizard, seated astride the shaft
    # ==================================================================
    # robes falling on either side of the broomstick
    br(1, 5, 1, 3, 1, C.SAND_BLUE, rot=R90, name='robe_right_low')
    br(1, 5, 2, 3, 1, C.DARK_BLUE, rot=R90, name='robe_right_up')
    br(4, 5, 1, 3, 1, C.SAND_BLUE, rot=R90, name='robe_left_low')
    br(4, 5, 2, 3, 1, C.DARK_BLUE, rot=R90, name='robe_left_up')

    # lap and torso
    pl(1, 5, 3, 4, 2, C.DARK_BLUE, name='lap')
    pl(1, 7, 3, 4, 1, C.DARK_BLUE)
    br(1, 5, 10 / 3, 4, 1, C.DARK_BLUE, name='torso_front_low')
    br(1, 6, 10 / 3, 4, 1, C.BLUE, name='torso_low')
    br(1, 7, 10 / 3, 4, 1, C.BLUE)
    br(1, 5, 13 / 3, 4, 1, C.SAND_BLUE, name='robe_opening')
    br(1, 6, 13 / 3, 4, 1, C.BLUE, name='torso_up')
    el('11211', C.BLUE, 1, 7, 13 / 3, rot=R180, name='back_snot_l')
    el('11211', C.BLUE, 3, 7, 13 / 3, rot=R180, name='back_snot_r')

    # heavy mantle across the shoulders
    br(0, 5, 16 / 3, 4, 2, C.BLUE, name='mantle_l')
    br(4, 5, 16 / 3, 3, 2, C.BLUE, name='mantle_r')
    br(1, 7, 16 / 3, 4, 1, C.BLUE, name='mantle_back')

    # domed green carapace on his back
    hemi = bl.Element('24130', C.DARK_GREEN)
    b.connect(hemi, hemi.find_connector('antistud', toward=bl.Position(-0.5, -0.5, 0)),
              to=b.named('back_snot_r').find_connector('open_stud', facing=bl.Direction.BACK,
                                                      toward=bl.Position(2.5, 8.6, 3.9)),
              name='shell')

    # right arm reaching down over the shaft, fist closed around it
    pl(1, 3, 3, 4, 2, C.DARK_BLUE, name='robe_thigh')
    br(2, 3, 10 / 3, 2, 2, C.BLUE, name='right_sleeve')
    pl(2, 2, 3, 2, 1, C.YELLOW, name='gripping_hand')
    br(1, 4, 1, 1, 1, C.YELLOW, name='foot_r')
    br(4, 4, 1, 1, 1, C.YELLOW, name='foot_l')

    # left arm raised at the shoulder, hand lifted with the wand
    br(6, 5, 13 / 3, 1, 1, C.BLUE, name='left_sleeve')
    br(6, 5, 19 / 3, 1, 1, C.YELLOW, name='wand_hand')

    # ==================================================================
    # turtle head with thick round spectacles
    # ==================================================================
    el('87087', C.YELLOW, 0, 5, 19 / 3, name='eye_mount_0')
    br(1, 5, 19 / 3, 1, 1, C.YELLOW, name='face_fill_1')
    el('11211', C.YELLOW, 2, 5, 19 / 3, name='bridge_mount')
    br(4, 5, 19 / 3, 1, 1, C.YELLOW, name='face_fill_4')
    el('87087', C.YELLOW, 5, 5, 19 / 3, name='eye_mount_5')
    br(0, 6, 19 / 3, 6, 1, C.YELLOW, name='head_back_low')
    br(0, 5, 22 / 3, 6, 2, C.YELLOW, name='head_top')
    pl(0, 5, 25 / 3, 6, 2, C.YELLOW, name='head_crown')

    bridge = bl.plate(2, 1, color=C.BLACK)
    b.connect(bridge, bridge.find_connector('antistud', toward=bl.Direction.RIGHT),
              to=b.named('bridge_mount').find_connector(
                  'stud', facing=bl.Direction.FRONT, toward=bl.Direction.RIGHT),
              name='spectacle_bridge')
    for i, mname in enumerate(('eye_mount_0', 'eye_mount_5')):
        dish = bl.Element('4740', C.BLACK)
        d = b.connect(dish, dish.find_connector('tube'),
                      to=b.named(mname).find_connector('stud', facing=bl.Direction.FRONT),
                      name='lens_glass_%d' % i)
        eye = bl.Element('98138p07', C.WHITE)
        b.connect(eye, eye.find_connector('tube'), to=d.find_connector('open_stud'),
                  name='eye_%d' % i)

    # ==================================================================
    # pointed blue hat
    # ==================================================================
    pl(0, 3, 26 / 3, 6, 6, C.BLUE, name='hat_brim')
    pl(1, 4, 27 / 3, 4, 4, C.PEARL_GOLD, name='hat_band')
    el('3943b', C.BLUE, 1, 4, 28 / 3, name='hat_cone_low')
    el('3942c', C.BLUE, 2, 5, 34 / 3, name='hat_cone_high')

    # golden wand with a red gem, lifted beside the orb
    for i in range(2):
        el('3062b', C.PEARL_GOLD, 6, 5, 22 / 3 + i, name='wand_%d' % i)
    gem = bl.Element('30153', C.TRANS_RED)
    b.connect(gem, gem.find_connector('bar'),
              to=b.named('wand_1').find_connector('clip'), name='red_gem')

    # a wizard's grimoire lying on the flagstones
    pl(12, 10, 1, 3, 2, C.DARK_RED, name='book_lower')
    pl(13, 11, 4 / 3, 3, 2, C.REDDISH_BROWN, name='book_upper')
    tl(13, 11, 5 / 3, 3, 1, C.PEARL_GOLD, name='book_clasp')
    el('3062b', C.WHITE, 14, 14, 1, name='candle')
    el('98138', C.TRANS_ORANGE, 14, 14, 2, name='candle_flame')
    return b


def run_tests():
    build = create_build()
    tests = TestContext(build)
    tests.check_no_floating()
    tests.check_no_collisions()
    tests.check_connected(expected_components=1)
    tests.check('part budget', build.brick_count <= 400, str(build.brick_count))
    tests.check('round spectacles', sum(n.startswith('lens_glass_') for n in build.names) == 2)
    tests.check('crystal orb halves', all(n in build.names for n in ('orb_lower', 'orb_upper')))
    tests.check('red gem on wand', 'red_gem' in build.names)
    tests.check('turtle shell', 'shell' in build.names)
    tests.check('broom gripped', 'gripping_hand' in build.names)
    tests.check('broad straw tail', 'straw_core' in build.names and
                build.named('straw_core').width >= 8)
    gem_bb = build.named('red_gem').bounding_box
    orb_bb = build.named('orb_upper').bounding_box
    gap = (max(0.0, orb_bb[0].x - gem_bb[1].x, gem_bb[0].x - orb_bb[1].x)
           + max(0.0, orb_bb[0].z - gem_bb[1].z, gem_bb[0].z - orb_bb[1].z))
    tests.check('gem raised beside the orb', gap < 2.5, 'gap %.2f' % gap)
    return tests.report()
