import bricklayer as bl
from brickwright import TestContext

Y = bl.Color.YELLOW
R = bl.Color.RED
DG = bl.Color.DARK_BLUISH_GRAY
LG = bl.Color.LIGHT_BLUISH_GRAY
BK = bl.Color.BLACK
TBL = bl.Color.TRANS_LIGHT_BLUE

D0 = bl.Rotation.DEG_0
D90 = bl.Rotation.DEG_90
D180 = bl.Rotation.DEG_180
D270 = bl.Rotation.DEG_270


def create_build():
    b = bl.LegoBuild()

    def put(pid, color, pos, rot=D0, name=None):
        return b.add(bl.Element(pid, color), pos, rotation=rot, name=name)

    def periscope(x, y, h, back=False):
        for i in range(h):
            put('3062b', Y, (x, y, 5 + i))
        elbow = put('87087', Y, (x, y, 5 + h), D180 if back else D0,
                    name='periscope_%d_%d' % (x, y))
        put('98138', Y, (x, y, 6 + h))
        face = bl.Direction.BACK if back else bl.Direction.FRONT
        tip = b.connect(bl.Element('3062b', Y), 'tube',
                        to=elbow.find_connector('stud', facing=face))
        b.connect(bl.Element('98138', BK), 'tube',
                  to=tip.find_connector('stud', facing=face))

    # ------------------------------------------------------------------
    # short solid gray cradle under the belly
    # ------------------------------------------------------------------
    b.add(bl.plate(8, 6, LG), (4, 1, 0), name='cradle_base')
    b.add(bl.brick(8, 2, 1, LG), (4, 2, 1 / 3), name='cradle_block')
    b.add(bl.brick(8, 2, 1, LG), (4, 4, 1 / 3))

    # ------------------------------------------------------------------
    # rounded submarine hull: beveled belly
    # ------------------------------------------------------------------
    for x in range(0, 16, 2):
        b.add(bl.inverted_slope(2, 3, 1, Y), (x, 0, 4 / 3), rotation=D180)
        b.add(bl.inverted_slope(2, 3, 1, Y), (x, 5, 4 / 3))
    b.add(bl.brick(8, 2, 1, Y), (0, 3, 4 / 3))
    b.add(bl.brick(8, 2, 1, Y), (8, 3, 4 / 3))

    # lower hull band
    b.add(bl.brick(16, 1, 1, Y), (0, 0, 7 / 3), name='hull')
    b.add(bl.brick(8, 2, 1, Y), (0, 1, 7 / 3))
    b.add(bl.brick(8, 2, 1, Y), (8, 1, 7 / 3))
    b.add(bl.brick(6, 2, 1, Y), (2, 3, 7 / 3))
    b.add(bl.brick(6, 2, 1, Y), (8, 3, 7 / 3))
    b.add(bl.brick(1, 1, 1, Y), (14, 3, 7 / 3))
    b.add(bl.brick(2, 1, 1, Y), (14, 4, 7 / 3))
    b.add(bl.brick(1, 1, 1, Y), (0, 3, 7 / 3))
    nose = b.add(bl.Element('87087', Y), (0, 4, 7 / 3), rotation=D270, name='nose_mount')
    b.add(bl.Element('87087', Y), (15, 3, 7 / 3), rotation=D90, name='engine_mount')
    b.add(bl.brick(8, 2, 1, Y), (0, 5, 7 / 3))
    b.add(bl.brick(8, 2, 1, Y), (8, 5, 7 / 3))
    b.add(bl.brick(16, 1, 1, Y), (0, 7, 7 / 3))

    # ------------------------------------------------------------------
    # upper hull band carrying the porthole bricks and the engine mount
    # ------------------------------------------------------------------
    seg = [(0, 1), (2, 2), (5, 2), (8, 2), (11, 3), (14, 2)]
    ports = [1, 4, 7, 10]
    for (x, w) in seg:
        b.add(bl.brick(w, 1, 1, Y), (x, 0, 10 / 3))
        b.add(bl.brick(w, 1, 1, Y), (x, 7, 10 / 3))
    for x in ports:
        put('87087', Y, (x, 0, 10 / 3), D0, name='port_f_%d' % x)
        put('87087', Y, (x, 7, 10 / 3), D180, name='port_b_%d' % x)
    b.add(bl.brick(8, 2, 1, Y), (0, 1, 10 / 3))
    b.add(bl.brick(8, 2, 1, Y), (8, 1, 10 / 3))
    b.add(bl.brick(8, 2, 1, Y), (0, 3, 10 / 3))
    b.add(bl.brick(6, 2, 1, Y), (8, 3, 10 / 3))
    b.add(bl.brick(1, 1, 1, Y), (14, 3, 10 / 3))
    b.add(bl.brick(1, 1, 1, Y), (15, 3, 10 / 3))
    b.add(bl.brick(2, 1, 1, Y), (14, 4, 10 / 3))
    b.add(bl.brick(8, 2, 1, Y), (0, 5, 10 / 3))
    b.add(bl.brick(8, 2, 1, Y), (8, 5, 10 / 3))

    # ------------------------------------------------------------------
    # rounded shoulders and deck
    # ------------------------------------------------------------------
    for x in range(0, 12, 2):
        put('15068', Y, (x, 0, 13 / 3), D180)
        put('15068', Y, (x, 6, 13 / 3), D0)
    for x0 in (0, 6):
        b.add(bl.plate(6, 4, Y), (x0, 2, 13 / 3))
        b.add(bl.plate(6, 4, Y), (x0, 2, 14 / 3))
    # flat tail deck that carries the three fins
    for z in (13 / 3, 14 / 3):
        b.add(bl.plate(4, 4, Y), (12, 0, z))
        b.add(bl.plate(4, 4, Y), (12, 4, z),
              name='tail_deck' if z > 14 / 3 - 0.01 else None)

    # ------------------------------------------------------------------
    # red-rimmed circular portholes
    # ------------------------------------------------------------------
    for side, yy, face in (('f', 0, bl.Direction.FRONT), ('b', 7, bl.Direction.BACK)):
        for x in ports:
            mount = b.named('port_%s_%d' % (side, x))
            stud = mount.find_connector('stud', facing=face)
            spacer = b.connect(bl.plate(1, 1, Y), 'antistud', to=stud)
            rim = b.connect(bl.Element('43898', R), 'tube',
                            to=spacer.find_connector('stud', facing=face))
            b.connect(bl.Element('4073', TBL), 'tube',
                      to=rim.find_connector('stud', facing=face),
                      name='glass_%s_%d' % (side, x))

    # ------------------------------------------------------------------
    # rounded nose
    # ------------------------------------------------------------------
    dome = b.connect(bl.Element('3960', Y), 'tube',
                     to=nose.find_connector('stud', facing=bl.Direction.RIGHT),
                     name='nose_dome')
    tip = b.connect(bl.Element('18674', Y), 'tube', to=dome.find_connector('stud'),
                    name='nose_cap')
    b.connect(bl.Element('4073', R), 'tube', to=tip.find_connector('stud'))

    # ------------------------------------------------------------------
    # rear engine, three red tail fins and the big propeller
    # ------------------------------------------------------------------
    eng_stud = b.named('engine_mount').find_connector('stud', facing=bl.Direction.LEFT)
    shaft = b.connect(bl.Element('3062b', DG), 'tube', to=eng_stud, name='engine_shaft')
    hub = bl.Element('18674', DG)
    hub_pl = b.connect(hub, hub.find_connector('tube'), to=shaft.find_connector('stud'),
                       name='engine_hub')
    prop = bl.Element('87751', R)
    b.connect(prop, prop.find_connector('antistud', toward=bl.Position(0, -1, 0)),
              to=hub_pl.find_connector('stud'), name='propeller')

    # dorsal fin
    b.add(bl.brick(4, 1, 1, R), (12, 3, 5), name='fin_dorsal')
    b.add(bl.brick(3, 1, 1, R), (12, 3, 6))
    b.add(bl.brick(2, 1, 1, R), (12, 3, 7))
    # two more red fins flanking the engine
    b.add(bl.brick(3, 1, 1, R), (13, 0, 5), name='fin_right')
    b.add(bl.brick(2, 1, 1, R), (13, 0, 6))
    b.add(bl.brick(3, 1, 1, R), (13, 7, 5), name='fin_left')
    b.add(bl.brick(2, 1, 1, R), (13, 7, 6))

    # ------------------------------------------------------------------
    # open hatch with the long haired pilot peering out
    # ------------------------------------------------------------------
    b.add(bl.brick(4, 1, 1, Y), (4, 2, 5))
    b.add(bl.brick(4, 1, 1, Y), (4, 2, 6))
    b.add(bl.brick(4, 1, 1, Y), (4, 5, 5))
    b.add(bl.brick(4, 1, 1, Y), (4, 5, 6))
    b.add(bl.brick(2, 1, 1, Y), (4, 3, 5), rotation=D90)
    b.add(bl.brick(2, 1, 1, Y), (4, 3, 6), rotation=D90)
    b.add(bl.brick(2, 1, 1, Y), (7, 3, 5), rotation=D90)
    b.add(bl.brick(2, 1, 1, Y), (7, 3, 6), rotation=D90)
    # red rim of the hatch
    b.add(bl.plate(4, 1, R), (4, 2, 7))
    b.add(bl.plate(4, 1, R), (4, 5, 7))
    b.add(bl.plate(2, 1, R), (4, 3, 7), rotation=D90)
    b.add(bl.plate(2, 1, R), (7, 3, 7), rotation=D90)

    b.add(bl.plate(2, 2, Y), (5, 3, 5))
    crew = bl.minifig(torso_color=bl.Color.WHITE, leg_color=bl.Color.DARK_BLUE,
                      headwear_id='85974', headwear_color=bl.Color.REDDISH_BROWN,
                      pose=bl.MinifigPose(left_arm=70, right_arm=70))
    b.add(crew, (5, 3, 5 + 1 / 3), name='long_haired_pilot')

    # hinged lid standing open behind the coaming
    hinge = b.add(bl.Element('3937', Y), (5, 5, 7 + 1 / 3), rotation=D180, name='hatch_hinge')
    top = b.connect(bl.Element('3938', Y), 'hinge_12_in',
                    to=hinge.find_connector('hinge_12_on'),
                    mounting=bl.Mounting(angle=90), name='hatch_hinge_top')
    spring = top.find_connector('stud', toward=bl.Direction.LEFT)
    b.connect(bl.plate(1, 1, R), 'antistud', to=spring, name='hatch_knuckle')
    lid = b.connect(bl.Element('18674', R), 'tube',
                    to=b.named('hatch_knuckle').find_connector('stud'), name='hatch_lid')
    b.connect(bl.Element('4073', Y), 'antistud',
              to=lid.find_connector('open_stud'))

    # ------------------------------------------------------------------
    # cluster of bent periscopes
    # ------------------------------------------------------------------
    periscope(9, 2, 3, back=False)
    periscope(10, 4, 4, back=True)
    periscope(9, 5, 2, back=False)

    return b


def run_tests():
    build = create_build()
    tests = TestContext(build)
    tests.check_no_floating()
    tests.check_no_collisions()
    tests.check_connected(expected_components=1)
    tests.check('At most 400 parts', build.brick_count <= 400, str(build.brick_count))
    parts = build.flattened_placements
    rims = [p for p in parts if p.content.ldraw_id == '43898']
    tests.check('Eight red-rimmed circular portholes',
                len(rims) == 8 and all(p.content.color == R for p in rims))
    tests.check('Portholes have blue glass centres',
                sum(p.content.ldraw_id == '4073' and p.content.color == TBL for p in parts) == 8)
    peri = [n for n in build.names if n.startswith('periscope')]
    tests.check('Cluster of bent periscopes', len(peri) == 3)
    tests.check('Periscopes have dark optics',
                sum(p.content.ldraw_id == '98138' and p.content.color == BK for p in parts) >= 3)
    fins = ['fin_dorsal', 'fin_left', 'fin_right']
    tests.check('Three red tail fins',
                all(n in build.names and build.named(n).content.color == R for n in fins))
    prop = build.named('propeller')
    diameter = max(prop.width, prop.depth, prop.height)
    tests.check('Large propeller projects from the rear',
                prop.content.color == R and diameter > 4.5
                and prop.center.x > build.named('hull').bounding_box[1].x)
    tests.check('Long haired pilot peers from the open hatch',
                build.named('long_haired_pilot').bounding_box[1].z > build.named('hatch_hinge').center.z
                and any(p.content.ldraw_id == '85974' for p in parts))
    lid = build.named('hatch_lid')
    tests.check('Hatch lid stands open',
                lid.bounding_box[1].z - lid.bounding_box[0].z > 1.5
                and lid.bounding_box[1].z > build.named('hatch_hinge').center.z + 0.2)
    cradle = [p for p in parts if p.content.color == LG]
    tests.check('Short solid gray cradle supports the belly',
                len(cradle) >= 3 and max(p.bounding_box[1].z for p in cradle) <= 1.6
                and min(p.bounding_box[0].z for p in cradle) <= 0.01)
    tests.check('Rounded yellow hull',
                sum(p.content.color == Y for p in parts) > 0.7 * len(parts)
                and sum('Inverted' in p.content.spec.name for p in parts) >= 16)
    return tests.report()
