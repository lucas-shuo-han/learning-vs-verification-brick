import bricklayer as bl
from brickwright import TestContext

C=bl.Color
R=bl.Rotation

def create_build():
    b=bl.LegoBuild()
    def part(pid,c,x,y,z,rot=R.DEG_0,name=None):
        return b.add(bl.Element(pid,c),(x,y,z),rotation=rot,name=name)
    def brick(w,d,c,x,y,z,rot=R.DEG_0,name=None):
        return b.add(bl.brick(w,d,color=c),(x,y,z),rotation=rot,name=name)
    def plate(w,d,c,x,y,z,rot=R.DEG_0,name=None):
        return b.add(bl.plate(w,d,color=c),(x,y,z),rotation=rot,name=name)
    # Compact weighted display plinth, with a smooth wheel landing.
    for x in (0,6): part('3036',C.DARK_BLUISH_GRAY,x,0,0,R.DEG_90)
    for y in (0,2,4,6):
        plate(12,2,C.DARK_TAN,0,y,1/3)
    # Wheel rests on this tiled landing at z=1.
    for x in (4,6): part('3068b',C.DARK_TAN,x,3,2/3)
    # Clear two-brick brace behind the wheel, positively studded to the plinth.
    for z in (2/3,5/3,8/3): brick(2,2,C.TRANS_CLEAR,3,6,z,name='brace_'+str(z))
    # Rigid red fork straddles the single wheel.
    for x in (4,7):
        part('3700',C.RED,x,3,8/3,R.DEG_90,name='fork_bearing_'+str(x))
        for z in (11/3,14/3): brick(6 if x==4 and z==11/3 else 2,1,C.RED,x,3,z,R.DEG_90)
    plate(4,2,C.RED,4,3,17/3,name='fork_crown')
    brick(2,1,C.RED,5,4,6,name='seatpost')
    plate(4,2,C.BLACK,4,3,7,name='saddle')
    # True tyre/rim assembly on an axle, oriented along x.
    wheel_pose=bl.Pose(R.DEG_90.matrix,bl.Position(5.5,4,13/4))
    rim=b.add_raw(bl.Element('2695',C.LIGHT_BLUISH_GRAY),wheel_pose,name='wheel_rim')
    b.add_raw(bl.Element('2696',C.BLACK),wheel_pose,name='single_black_tyre')
    b.add_raw(bl.Element('3707',C.DARK_BLUISH_GRAY),bl.Pose(translation=bl.Position(5.5,4,13/4)),name='axle')
    # Opposite pedals and long green feet.
    for x in (2,9):
        part('32064',C.RED,x,3,8/3,R.DEG_90,name='pedal_crank_'+str(x))
        plate(3,2,C.BLACK,x-1,3,11/3,name='pedal_'+str(x))
        plate(4,2,C.BRIGHT_GREEN,x-1,1,4,R.DEG_90,name='long_foot_'+str(x))
        part('15068',C.BRIGHT_GREEN,x-1,1,13/3)
        brick(2,2,C.BRIGHT_GREEN,x-1,3,13/3)
        brick(2,2,C.BRIGHT_GREEN,x-1,3,16/3)
    # Folded knees angle inward into the haunches and seated body.
    for x in (2,7): plate(3,2,C.BRIGHT_GREEN,x,3,19/3)
    plate(4,2,C.BRIGHT_GREEN,4,3,22/3)
    for x in (2,8): brick(2,2,C.BRIGHT_GREEN,x,3,20/3)
    plate(6,4,C.BRIGHT_GREEN,3,2,23/3,name='hips')
    brick(4,2,C.BRIGHT_GREEN,4,3,8)
    brick(4,2,C.BRIGHT_GREEN,4,1,8)
    for x in (2,8):
        for z in (8,25/3): plate(2,2,C.BRIGHT_GREEN,x,3,z)
    plate(8,2,C.BRIGHT_GREEN,2,3,10)
    brick(4,2,C.BRIGHT_GREEN,4,3,9)
    plate(4,2,C.LIME,4,1,9,name='belly')
    brick(4,2,C.BRIGHT_GREEN,4,1,28/3)
    # Broad lower lip, thin dark smile and rounded upper muzzle.
    plate(8,4,C.BRIGHT_GREEN,2,1,31/3,name='lower_lip')
    plate(6,2,C.BLACK,3,1,32/3,name='smile')
    plate(8,2,C.BRIGHT_GREEN,2,3,32/3)
    for x in (2,9): plate(2,1,C.BRIGHT_GREEN,x,1,32/3,R.DEG_90)
    plate(8,2,C.BRIGHT_GREEN,2,3,11,name='upper_muzzle')
    plate(6,2,C.BRIGHT_GREEN,3,1,11)
    for x in (2,9):
        plate(1,1,C.BLACK,x,1,11,name='upturned_smile_'+str(x))
        plate(1,1,C.BRIGHT_GREEN,x,2,11)
    for x in (2,4,6,8): part('15068',C.BRIGHT_GREEN,x,1,34/3)
    for x in (2,4,6,8): brick(2,2,C.BRIGHT_GREEN,x,3,34/3)
    # Raised round eyes, white discs and black pupils facing forward.
    for x in (2,8):
        mount=part('11211',C.BRIGHT_GREEN,x,3,37/3,name='eye_mount_'+str(x))
        disc=bl.Element('18674',C.WHITE)
        eye=b.connect(disc,disc.find_connector('antistud',toward=bl.Position(-1,-1,0)),to=mount.find_connector('stud',facing=bl.Direction.FRONT,toward=bl.Direction.RIGHT),target_rotation=bl.rotation_about(bl.Vec3(1,0,0),90),name='eye_white_'+str(x))
        pupil=bl.Element('98138',C.BLACK)
        b.connect(pupil,'antistud',to=eye.find_connector('stud',toward=bl.Direction.UP),name='pupil_'+str(x))
        part('15068',C.BRIGHT_GREEN,x,3,40/3)
    # Bent arms: shoulders, dropped elbows and forearms projecting forwards.
    for x in (2,8):
        brick(2,2,C.BRIGHT_GREEN,x,3,9,name='shoulder_'+str(x))
        plate(4,2,C.BRIGHT_GREEN,x,0,26/3,R.DEG_90,name='reaching_arm_'+str(x))
        part('15068',C.BRIGHT_GREEN,x,0,9,name='hand_'+str(x))
    return b

def run_tests():
    b=create_build()
    tests=TestContext(b)
    tests.check_no_floating()
    tests.check_no_collisions()
    tests.check_connected(expected_components=1)
    tests.check('part budget',b.brick_count<=400,str(b.brick_count))
    tests.check('one black tyre',sum(n for e,n in b.list_elements().items() if e.ldraw_id=='2696')==1)
    tests.check('two long feet',all('long_foot_'+str(x) in b.names for x in (2,9)))
    tests.check('transparent support',sum(n for e,n in b.list_elements().items() if e.color==C.TRANS_CLEAR)>=2)
    tyre=b.named('single_black_tyre')
    tests.check('wheel touches base landing',abs(float(tyre.bounding_box[0].z)-1)<0.01)
    tests.check('opposite pedals',b.named('pedal_2').center.x < tyre.center.x < b.named('pedal_9').center.x)
    tests.check('raised paired eyes',all(b.named('eye_white_'+str(x)).center.z > b.named('smile').center.z for x in (2,8)))
    tests.check('long feet on pedals',all(abs(float(b.named('long_foot_'+str(x)).alignment_box[0].z-b.named('pedal_'+str(x)).alignment_box[1].z))<0.01 for x in (2,9)))
    return tests.report()
