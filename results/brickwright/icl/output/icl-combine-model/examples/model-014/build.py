import bricklayer as bl
from brickwright import TestContext


def create_build():
    b=bl.LegoBuild()
    C=bl.Color
    def add(pid,col,x,y,z,rot=bl.Rotation.DEG_0,name=None):
        return b.add(bl.Element(pid,col),(x,y,z),rotation=rot,name=name)
    def box(x,y,z,w,d,h,col):
        b.add_raw(bl.fill_box((x,y,z),(x+w,y+d,z+h),col))
    # Broad, flat keel and tapered red hull: a stable display footprint.
    for y in range(0,18,2):
        x,w=(2,4) if y==0 else ((1,6) if y in (2,16) else (0,8))
        add({4:'3020',6:'3795',8:'3034'}[w],C.RED,x,y,0)
    # Longitudinal plates tie every transverse hull section together.
    for x in (2,4):
        for y in (0,6,12):
            add('3795',C.TAN,x,y,1/3,bl.Rotation.DEG_90)
    for x in (0,6):
        for y in (4,10):
            add('3795',C.RED,x,y,1/3,bl.Rotation.DEG_90)
    for y in (2,16):
        for x in (1,6): add('3023',C.RED,x,y,1/3,bl.Rotation.DEG_90)
    # Raised gunwales, sheer line and stern transom.
    for x in (0,7):
        for y in (4,8,12):
            add('3010',C.RED,x,y,2/3,bl.Rotation.DEG_90)
            add('3010',C.RED,x,y,5/3,bl.Rotation.DEG_90)
            add('2431',C.DARK_RED,x,y,8/3,bl.Rotation.DEG_90)
    for x in (1,6):
        for y in (2,16):
            add('3004',C.RED,x,y,2/3,bl.Rotation.DEG_90)
            add('3069b',C.DARK_RED,x,y,5/3,bl.Rotation.DEG_90)
    box(2,17,2/3,4,1,2,C.RED)
    add('2431',C.DARK_RED,2,17,8/3)
    b.add_raw(bl.fill_slope((2,-2,2/3),(6,1,8/3),bl.Direction.FRONT,C.RED))
    box(2,1,2/3,4,2,2,C.RED)
    # Bow neck, with a white breast and the characteristic red lion face.
    box(2,1,8/3,4,3,2,C.RED)
    # A transverse plate locks the mane and face to the neck.
    add('3034',C.WHITE,0,2,14/3,name='white_bib')
    add('3034',C.WHITE,0,0,14/3)
    box(2,1,5,4,2,2,C.RED)
    box(2,2,7,4,1,1,C.RED)
    # Thick white halo with a crenellated, curling silhouette.
    box(0,3,5,8,1,3,C.WHITE)
    for x in (0,6):
        box(x,2,5,2,1,3,C.WHITE)
        for z in (5,6,7):
            b.add(bl.slope(2,2,1,C.WHITE),(x,0,z),name=f'mane_curl_{x}_{z}')
    add('3795',C.WHITE,1,2,8)
    add('3020',C.WHITE,2,2,25/3)
    # Rounded projecting muzzle and lower jaw; the black line is the mouth.
    add('3020',C.RED,2,-1,5,name='lower_jaw')
    add('3020',C.BLACK,2,-1,16/3,name='mouth')
    for x in (2,4): b.add(bl.slope(2,2,1,C.RED),(x,-1,17/3))
    # Studded rear of the sloping muzzle carries the nose.
    add('3069b',C.BLACK,3,0,20/3,name='nose')
    # Forward-facing eyes mounted on genuine side studs.
    for x in (2,5):
        p=add('87087',C.RED,x,1,7,name=f'eye_mount_{x}')
        e=bl.Element('98138p07',C.WHITE)
        b.connect(e,e.find_connector('antistud'),to=p.find_connector('stud',facing=bl.Direction.FRONT),name=f'eye_{x}')
    # Two swept yellow horns above the mane, on hollow studs.
    for x in (1,6):
        root=add('85861',C.YELLOW,x,3,25/3,name=f'horn_root_{x}')
        horn=bl.Element('13564',C.YELLOW)
        b.connect(horn,'bar',to=root.find_connector('clip'),mounting=bl.Mounting(angle=180 if x==6 else 0),name=f'horn_{x}')
    # Stern bench and compact rudder-like tail.
    for x in (2,5): add('3005',C.REDDISH_BROWN,x,15,2/3)
    add('3010',C.TAN,2,15,5/3)
    add('2431',C.TAN,2,15,8/3)
    # Timber mast, well braced into the deck.
    box(3,11,2/3,2,2,1,C.REDDISH_BROWN)
    for i in range(16):
        add('3941',C.REDDISH_BROWN,3,11,5/3+i,name=f'mast_{i}')
    # Brick-built white sail with a tapered, wind-filled outline.
    # Each row overlaps the previous row and is tied to the mast.
    rows=[(-2,12),(-2,12),(-1,11),(-1,10),(0,9),(0,8),(1,7),(2,5),(3,3)]
    for i,(x,w) in enumerate(rows):
        box(x,10,26/3+i,w,1,1,C.WHITE)
    # Lower boom joins sail and mast, while a top crosspiece locks its peak.
    add('3460',C.REDDISH_BROWN,0,10,25/3,name='boom_front')

    add('3021',C.WHITE,3,10,53/3,name='sail_peak_bridge')
    # Hero in a pointed green cap, standing beneath the sail.
    fig=bl.minifig(headwear_id='4506',headwear_color=C.GREEN,
        torso_color=C.GREEN,arm_color=C.GREEN,leg_color=C.TAN,
        pose=bl.MinifigPose(left_arm=-65))
    p=b.add(fig,(3,7,2/3),name='boy')
    hand=p.find_connector('clip',toward=bl.Position(6,5,3))
    baton=bl.Element('87994',C.WHITE)
    b.connect(baton,'bar',to=hand,name='conductors_baton')
    return b


def run_tests():
    build=create_build()
    tests=TestContext(build)
    tests.check_no_floating()
    tests.check_no_collisions()
    tests.check_connected(expected_components=1)
    tests.check('At most 400 parts',build.brick_count<=400,str(build.brick_count))
    tests.check('Two yellow horns',all(build.named(f'horn_{x}').content.color==bl.Color.YELLOW for x in (1,6)))
    tests.check('White sail above the boy',build.named('sail_peak_bridge').center.z>build.named('boy').bounding_box[1].z)
    tests.check('Conductor carries a baton','conductors_baton' in build.names)
    tests.check('Broad stable hull',build.named('mast_0').center.x>=2 and build.depth>=18)
    return tests.report()
