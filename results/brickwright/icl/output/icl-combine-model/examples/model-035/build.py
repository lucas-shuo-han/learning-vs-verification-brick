import bricklayer as bl
from brickwright import TestContext


def create_build():
    b = bl.LegoBuild()
    C = bl.Color
    def put(id, color, x,y,z, rot=bl.Rotation.DEG_0, name=None):
        return b.add(bl.Element(id,color),(x,y,z),rot,name=name)
    def box(x,y,z,w,d,h,c):
        b.add_raw(bl.fill_box((x,y,z),(x+w,y+d,z+h),c))
    # A wide interlocked dais keeps the seated sculpture and pedestal together.
    b.add(bl.plate(16,16,C.BLACK),(0,0,0),name='foundation')
    for x in (0,8):
        b.add(bl.plate(8,8,C.DARK_BLUISH_GRAY),(x,0,1/3))
        b.add(bl.plate(8,8,C.DARK_BLUISH_GRAY),(x,8,1/3))
    for x in range(0,16,2):
        b.add(bl.tile(2,1,C.PEARL_GOLD),(x,0,2/3))
        b.add(bl.tile(2,1,C.PEARL_GOLD),(x,15,2/3))
    for y in range(1,15,2):
        b.add(bl.tile(2,1,C.DARK_BLUE),(0,y,2/3),bl.Rotation.DEG_90)
        b.add(bl.tile(2,1,C.DARK_BLUE),(15,y,2/3),bl.Rotation.DEG_90)
    # Ornate four-footed scrying pedestal.
    b.add(bl.plate(6,6,C.DARK_BLUE),(5,1,2/3),name='stand_foot')
    for x in (5,10):
        for y in (1,6):
            put('4589',C.PEARL_GOLD,x,y,1)
            put('98138',C.TRANS_LIGHT_BLUE,x,y,2)
    b.add(bl.plate(4,4,C.PEARL_GOLD),(6,2,1))
    put('3943b',C.PEARL_GOLD,6,2,4/3)
    put('3941',C.DARK_BLUE,7,3,10/3)
    # Crystal sphere: two faceted hemispheres held by internal clips on a bar.
    b.add_raw(bl.Element('30374',C.TRANS_CLEAR),bl.Pose(translation=bl.Position(8,4,4.5)),name='orb_axle')
    b.add_raw(bl.Element('24130',C.TRANS_LIGHT_BLUE),bl.Pose(translation=bl.Position(8,4,13/3)),name='orb_lower')
    b.add_raw(bl.Element('24130',C.TRANS_LIGHT_BLUE),bl.Pose(bl.rotation_about(bl.Vec3(1,0,0),180),bl.Position(8,4,8)),name='orb_upper')
    # Low seat concealed inside the pooled robe.
    box(4,9,2/3,8,5,2,C.DARK_BLUE)
    box(5,10,8/3,6,4,2,C.DARK_BLUE)
    # Bent knees, with the heavy cloth falling down to the dais.
    for x in (4,8):
        box(x,7,2/3,4,2,3,C.DARK_BLUE)
        b.add(bl.slope(4,3,1,C.DARK_BLUE),(x,6,11/3))
    # Vertical pleats down the skirt front.
    for x in (4,11):
        b.add(bl.slope(1,2,3,C.SAND_BLUE if x in (6,9) else C.DARK_BLUE),(x,5,2/3))
    box(4,9,14/3,8,5,1,C.DARK_BLUE)
    box(6,9,17/3,4,4,3,C.DARK_BLUE)
    # Rounded rear and broad, hunched shoulders.
    for x in (4,10):
        box(x,10,17/3,2,3,2,C.DARK_BLUE)
        b.add(bl.slope(2,3,1,C.DARK_BLUE),(x,10,23/3),bl.Rotation.DEG_180)
    box(5,9,26/3,5,3,1,C.DARK_BLUE)
    # Hood opening surrounds a recessed elderly face.
    box(5,10,29/3,5,2,3,C.DARK_BLUE)
    for x in (4,10):
        box(x,8,29/3,1,4,3,C.DARK_BLUE)
    box(5,8,29/3,5,2,1,C.LIGHT_NOUGAT)
    # Eyes mounted on the front of two SNOT face bricks.
    for x in (5,8):
        p=put('11211',C.LIGHT_NOUGAT,x,8,11)
        eye=bl.Element('98138',C.BLACK)
        b.connect(eye,eye.find_connector('antistud'),to=p.find_connector('stud',facing=bl.Direction.FRONT,toward=bl.Direction.RIGHT if x==5 else bl.Direction.LEFT),name='eye_'+str(x))
    box(7,8,11,1,2,1,C.LIGHT_NOUGAT)
    box(5,9,11,2,1,1,C.LIGHT_NOUGAT)
    box(8,9,11,2,1,1,C.LIGHT_NOUGAT)
    # Heavy white brow and projecting nose.
    box(5,8,12,5,2,1/3,C.WHITE)
    put('3040b',C.LIGHT_NOUGAT,7,6,11)
    # Hood crown slopes forward, deepening the shadow around the face.
    box(4,8,38/3,7,4,1/3,C.DARK_BLUE)
    for x in (4,6,8):
        b.add(bl.slope(2,3,1,C.DARK_BLUE),(x,8,13))
    b.add(bl.slope(1,3,1,C.DARK_BLUE),(10,8,13))
    box(4,11,13,7,1,1,C.DARK_BLUE)
    # Long white beard cascades in tapered locks toward the crystal.
    box(5,8,26/3,5,1,1,C.WHITE)
    for x in range(5,10):
        put('3040b',C.WHITE,x,6,29/3)
    box(6,8,23/3,3,1,1,C.WHITE)
    for x in range(6,9):
        put('3040b',C.WHITE,x,6,26/3)
    box(7,7,20/3,1,2,1,C.WHITE)
    put('3040b',C.WHITE,7,6,23/3)
    for x in range(5,10):
        b.add(bl.plate(2,1,C.WHITE),(x,7,32/3),bl.Rotation.DEG_90)
    # One sleeve rests on the knee; the other reaches out over the orb.
    box(3,7,14/3,2,2,2,C.DARK_BLUE)
    b.add(bl.plate(2,2,C.PEARL_GOLD),(3,6,20/3))
    b.add(bl.plate(2,2,C.LIGHT_NOUGAT),(3,5,7),name='resting_hand')
    box(10,7,20/3,2,3,2,C.DARK_BLUE)
    box(10,5,26/3,2,5,1/3,C.DARK_BLUE)
    box(10,7,17/3,2,3,1,C.DARK_BLUE)
    b.add(bl.plate(4,2,C.PEARL_GOLD),(10,5,9),bl.Rotation.DEG_90)
    b.add(bl.plate(3,2,C.LIGHT_NOUGAT),(9,4,28/3),name='reaching_hand')
    # Three sculpted fingers hover above the luminous surface.
    for x in range(9,12):
        put('11477',C.LIGHT_NOUGAT,x,4,29/3)
    return b


def run_tests():
    b=create_build()
    tests=TestContext(b)
    tests.check_no_floating()
    tests.check_no_collisions()
    tests.check_connected(expected_components=1)
    tests.check('part budget',b.brick_count<=400,str(b.brick_count))
    tests.check('two hemispheres make the crystal', all(n in b.names for n in ('orb_lower','orb_upper')))
    tests.check('hand above crystal',b.named('reaching_hand').bounding_box[0].z>b.named('orb_upper').bounding_box[1].z)
    tests.check('wide stable foundation',b.named('foundation').width>=16 and b.height<16)
    return tests.report()
