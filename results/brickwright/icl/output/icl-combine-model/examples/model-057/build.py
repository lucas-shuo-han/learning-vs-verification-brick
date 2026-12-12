import bricklayer as bl
from brickwright import TestContext


def create_build():
    b = bl.LegoBuild()
    C = bl.Color
    def put(part, color, x,y,z, name=None, rot=bl.Rotation.DEG_0):
        return b.add(bl.Element(part,color),(x,y,z),rotation=rot,name=name)
    # The entire diorama is tied together by a rigid 16-stud foundation.
    put('91405',C.DARK_BLUISH_GRAY,0,0,0,'foundation')
    # Tiled sterile white floor. Reserved studs carry the wall and terminal.
    for x in range(0,16,2):
        for y in range(0,14,2):
            if (x in (6,8) and y==12) or (x in (2,12) and y==6):
                continue
            put('3068b',C.WHITE,x,y,1/3)
    # Staggered two-stud-thick rear wall, with a dark equipment plinth.
    for level in range(7):
        z=1/3+level
        for x in (0,8):
            b.add(bl.brick(8,2,color=C.WHITE),(x,14,z))
    # Bond the rear wall seams, and cap it.
    for x in (0,6,12):
        width=6 if x<12 else 4
        b.add(bl.plate(width,2,color=C.WHITE),(x,14,22/3))
    # Slender front piers prevent the ceiling frame from relying on a cantilever.
    for x in (2,12):
        for level in range(7):
            b.add(bl.brick(2,2,color=C.WHITE),(x,6,1/3+level))
        b.add(bl.plate(2,2,color=C.WHITE),(x,6,22/3))
    # Two rear-projecting ceiling beams and the open hatch frame.
    # The front and sides remain open so the suspended pose is visible.
    for x in (2,12):
        b.add(bl.brick(10,2,color=C.WHITE),(x,5,23/3),rotation=bl.Rotation.DEG_90)
    b.add(bl.plate(12,2,color=C.WHITE),(2,5,26/3),name='hatch_front')
    b.add(bl.plate(12,2,color=C.WHITE),(2,13,26/3),name='hatch_rear')
    for x in (2,12):
        b.add(bl.plate(6,2,color=C.WHITE),(x,7,26/3),rotation=bl.Rotation.DEG_90)
    # A smaller dark lining gives the aperture an unmistakable hatch edge.
    for x in (3,12):
        b.add(bl.tile(6,1,color=C.DARK_BLUISH_GRAY),(x,7,9),rotation=bl.Rotation.DEG_90)
    # Hatch lid is stored slid back, leaving the central opening exposed.
    b.add(bl.plate(6,4,color=C.WHITE),(5,12,9),name='open_hatch_lid')
    b.add(bl.tile(4,2,color=C.LIGHT_BLUISH_GRAY),(6,13,28/3))
    # Ceiling-side cable clamp: a structural outrigger attaches behind the cable.
    b.add(bl.plate(12,1,color=C.WHITE),(2,8,22/3),name='clamp_beam')
    put('60475b',C.DARK_BLUISH_GRAY,7,8,23/3,'cable_clamp')
    # Black silhouette, belly down, with low clearance over the tiled floor.
    # Continuous shoulder plate locks both extended arms to the torso.
    b.add(bl.plate(2,2,color=C.BLACK),(7,7,4/3),name='spy_torso')
    b.add(bl.plate(4,1,color=C.BLACK),(6,6,4/3),name='spy_hips')
    b.add(bl.plate(8,1,color=C.BLACK),(4,8,5/3),name='outstretched_arms')
    b.add(bl.plate(2,2,color=C.BLACK),(7,6,5/3))
    b.add(bl.plate(2,2,color=C.BLACK),(7,7,2),name='harness')
    # Separated slim trouser legs and raised boot heels.
    for x in (6,9):
        b.add(bl.plate(4,1,color=C.BLACK),(x,3,1),rotation=bl.Rotation.DEG_90,name='leg_'+str(x))
        b.add(bl.tile(3,1,color=C.BLACK),(x,3,4/3),rotation=bl.Rotation.DEG_90)
    for x in (4,10):
        b.add(bl.tile(2,1,color=C.BLACK),(x,8,2))
    for x in (3,12):
        b.add(bl.plate(2,1,color=C.BLACK),(x if x==3 else 11,8,4/3),name='glove_'+str(x))
    # Head: the flesh-colored underside faces the floor; black curved hood above.
    b.add(bl.plate(2,2,color=C.LIGHT_NOUGAT),(7,8,1),name='downturned_face')
    b.add(bl.plate(2,2,color=C.BLACK),(7,9,4/3),name='head_neck_bridge')
    put('15068',C.BLACK,7,9,5/3,'hood',bl.Rotation.DEG_180)
    # A thin rigid black rod represents the taut cable and carries the spy.
    put('85861',C.BLACK,7,7,7/3,'harness_eye')
    put('30374',C.BLACK,7,7,8/3,'lower_cable')
    # Single wall terminal: solid pedestal, keyboard desk and vertical screen.
    b.add(bl.brick(2,2,color=C.LIGHT_BLUISH_GRAY),(7,12,1/3),name='terminal_pedestal')
    b.add(bl.brick(2,2,color=C.LIGHT_BLUISH_GRAY),(7,12,4/3))
    b.add(bl.plate(4,2,color=C.DARK_BLUISH_GRAY),(6,12,7/3),name='terminal_desktop')
    # Sleeve and continuation carry the cable up through the open ceiling.
    b.add_raw(bl.Element('85861',C.BLACK),bl.Pose(translation=bl.Position(7.5,7.5,17/3)),name='cable_sleeve')
    b.add_raw(bl.Element('4095',C.BLACK),bl.Pose(translation=bl.Position(7.5,7.5,6)),name='suspension_cable')
    put('3069bp25',C.LIGHT_BLUISH_GRAY,7,12,8/3,'keyboard')
    b.add(bl.plate(2,1,color=C.BLACK),(7,13,8/3))
    mount=put('11211',C.BLACK,7,13,3,'monitor_mount')
    screen=bl.Element('3068bp7d',C.BLACK)
    b.connect(screen,screen.find_connector('antistud',toward=bl.Position(1,-1,0)),to=mount.find_connector('stud',facing=bl.Direction.FRONT,toward=bl.Direction.LEFT),name='monitor')
    # Small wall vents, not additional computers.
    for x in (0,14):
        mount=put('11211',C.WHITE,x,14,23/3)
        grille=bl.Element('2412b',C.LIGHT_BLUISH_GRAY)
        b.connect(grille,grille.find_connector('antistud',toward=bl.Direction.LEFT),to=mount.find_connector('stud',facing=bl.Direction.FRONT,toward=bl.Direction.LEFT))
    return b


def run_tests():
    b=create_build()
    tests=TestContext(b)
    tests.check_no_floating()
    tests.check_no_collisions()
    tests.check_connected(expected_components=1)
    tests.check('at most 400 parts', b.brick_count<=400, str(b.brick_count))
    tests.check('one computer terminal',sum(e.ldraw_id=='3068bp7d' for e in b.list_elements())==1)
    tests.check('thin vertical suspension cable',b.named('suspension_cable').height>5 and b.named('suspension_cable').width<1)
    tests.check('spy close above floor', b.named('spy_torso').bounding_box[0].z>2/3 and b.named('spy_torso').bounding_box[0].z<2)
    tests.check('wide horizontal arms',b.named('outstretched_arms').width==8)
    cable=b.named('suspension_cable')
    tests.check('cable passes through open hatch', cable.bounding_box[0].z<26/3<cable.bounding_box[1].z and 4<cable.center.x<12 and 7<cable.center.y<13)
    tests.check('separate horizontal legs',b.named('leg_6').depth==4 and b.named('leg_9').center.x-b.named('leg_6').center.x==3)
    tests.check('terminal beyond hands',b.named('terminal_desktop').center.y>b.named('outstretched_arms').center.y)
    tests.check('white tiled floor',sum(n for e,n in b.list_elements().items() if e.ldraw_id=='3068b' and e.color==bl.Color.WHITE)>=50)
    return tests.report()
