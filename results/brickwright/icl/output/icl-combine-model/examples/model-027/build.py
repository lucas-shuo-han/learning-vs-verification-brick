import bricklayer as bl
from brickwright import TestContext


def create_build():
    b = bl.LegoBuild()
    C = bl.Color
    def put(pid, color, x, y, z, rot=bl.Rotation.DEG_0, name=None):
        return b.add(bl.Element(pid, color), (x,y,z), rotation=rot, name=name)
    def box(x,y,z,w,d,h,color):
        b.add_raw(bl.fill_box((x,y,z),(x+w,y+d,z+h),color))
    # Two narrow plinth sections, locked together by longitudinal upper plates.
    put('3029', C.DARK_BLUISH_GRAY, 1,0,0,bl.Rotation.DEG_90)
    put('3029', C.DARK_BLUISH_GRAY, 1,12,0,bl.Rotation.DEG_90)
    for y in (0,8,16):
        put('3034', C.DARK_BROWN,2,y,1/3,bl.Rotation.DEG_90)
    # Fixed decorative wheels: sideways stud connections, not rolling axles.
    for vehicle, ys in [('engine',(3,7,11)),('wagon',(17,23))]:
        for y in ys:
            for x,rot,side in [(1,bl.Rotation.DEG_270,bl.Direction.RIGHT),(4,bl.Rotation.DEG_90,bl.Direction.LEFT)]:
                mount=put('87087',C.BLACK,x,y,2/3,rot)
                # Tie the wheel mounts into the central chassis supports.
                wheel=bl.Element('4032a',C.BLACK)
                wp=b.connect(wheel,wheel.find_connector('tube'),to=mount.find_connector('stud',facing=side),name=f'{vehicle}_wheel_{x}_{y}')
                cap=bl.Element('14769',C.RED if vehicle=='engine' else C.LIGHT_BLUISH_GRAY)
                b.connect(cap,cap.find_connector('antistud',toward=bl.Position(-.5,-.5,0)),to=wp.find_connector('stud',toward=wp.to_world((-.5,-.5,1/3))),target_rotation=wp.pose.rotation)
    box(2,2,2/3,2,11,1,C.BLACK)
    box(2,17,2/3,2,7,1,C.BLACK)
    put('3029',C.RED,1,2,5/3,bl.Rotation.DEG_90,name='engine_frame')
    put('3035',C.RED,1,16,5/3,bl.Rotation.DEG_90,name='wagon_frame')
    # Visible drawbar in the gap.
    put('3710',C.BLACK,2,13,4/3,bl.Rotation.DEG_90,name='drawbar')
    # Engine red running board and blue boiler.
    box(1,2,2,4,12,1/3,C.RED)
    box(1,3,7/3,4,6,1,C.BLUE)
    put('11211',C.BLUE,2,3,10/3,name='face_mount')
    box(1,4,10/3,4,5,1,C.BLUE)
    put('3005',C.BLUE,1,3,10/3)
    put('3005',C.BLUE,4,3,10/3)
    # Curved blue shoulder panels and a chimney pedestal.
    for y in (5,7):
        put('15068',C.BLUE,1,y,13/3,bl.Rotation.DEG_90)
        put('15068',C.BLUE,3,y,13/3,bl.Rotation.DEG_270)
    put('3022',C.BLUE,2,3,13/3)
    put('3941',C.BLACK,2,3,14/3,name='chimney_lower')
    put('3941',C.BLACK,2,3,17/3,name='chimney_upper')
    put('4032a',C.BLACK,2,3,20/3)
    # Round friendly face, with printed eyes and a printed smile.
    face=bl.Element('60474',C.LIGHT_BLUISH_GRAY)
    fp=b.connect(face,face.find_connector('antistud',toward=bl.Position(-.5,-.5,0)),to=b.named('face_mount').find_connector('stud',facing=bl.Direction.FRONT,toward=bl.Direction.RIGHT),target_rotation=bl.rotation_about(bl.Vec3(1,0,0),90),name='face')
    for x in (-.5,.5):
        eye=bl.Element('98138p07',C.WHITE)
        b.connect(eye,eye.find_connector('antistud'),to=fp.find_connector('stud',toward=fp.to_world((x,.5,1/3))),target_rotation=fp.pose.rotation,name=f'eye_{x}')
    smile=bl.Element('3069bp69',C.LIGHT_BLUISH_GRAY)
    b.connect(smile,smile.find_connector('antistud',toward=bl.Position(-.5,0,0)),to=fp.find_connector('stud',toward=fp.to_world((-.5,-.5,1/3))),target_rotation=fp.pose.rotation,name='smile')
    # Open cab: blue sill, four pillars, clear front windows and overhanging roof.
    box(1,9,7/3,4,5,1,C.BLUE)
    for x in (1,4):
        box(x,10,10/3,1,1,3,C.BLUE)
        box(x,13,10/3,1,1,3,C.BLUE)
    box(2,10,10/3,2,1,2,C.TRANS_LIGHT_BLUE)
    box(2,10,16/3,2,1,1,C.BLUE)
    box(1,11,10/3,1,2,1/3,C.YELLOW)
    box(4,11,10/3,1,2,1/3,C.YELLOW)
    put('3032',C.DARK_BLUE,0,10,19/3,name='cab_roof')
    for y in range(10,14):
        put('6636',C.DARK_BLUE,0,y,20/3)
    # A low open wagon, with tan deck and dark green low side rails.
    put('3035',C.TAN,1,16,2,bl.Rotation.DEG_90,name='wagon_deck')
    for x in (1,4):
        box(x,16,7/3,1,8,2/3,C.DARK_GREEN)
    box(2,16,7/3,2,1,2/3,C.DARK_GREEN)
    box(2,23,7/3,2,1,2/3,C.DARK_GREEN)
    # Bright toy blocks are all stud-fastened, including the offset stack.
    put('3003',C.YELLOW,2,17,7/3,name='yellow_block')
    put('3003',C.RED,2,19,7/3,name='red_block')
    put('3005',C.LIME,2,19,10/3,name='lime_block')
    put('3005',C.MEDIUM_AZURE,3,20,10/3,name='azure_block')
    put('3022',C.ORANGE,2,21,7/3)
    put('87580',C.ORANGE,2,21,8/3,name='bear_pedestal')
    teddy=bl.Element('98382p01',C.MEDIUM_NOUGAT)
    b.connect(teddy,teddy.find_connector('tube'),to=b.named('bear_pedestal').find_connector('stud'),target_rotation=bl.Rotation.DEG_0,name='teddy')
    return b


def run_tests():
    b=create_build()
    tests=TestContext(b)
    tests.check_no_floating()
    tests.check_no_collisions()
    tests.check_connected(expected_components=1)
    tests.check('At most 400 parts',b.brick_count<=400,f'{b.brick_count} parts')
    tests.check('Ten fixed decorative wheels',sum('_wheel_' in n for n in b.names)==10,'Six engine wheels and four wagon wheels')
    tests.check('Cheerful face and teddy',all(n in b.names for n in ('face','smile','eye_-0.5','eye_0.5','teddy')),'Round face, two eyes, smile, patterned teddy')
    tests.check('One low wagon behind the engine',b.named('wagon_frame').center.y>b.named('engine_frame').center.y and b.named('wagon_deck').center.z<b.named('cab_roof').center.z,'Straight aligned chassis and low deck')
    tests.check('Colorful secured cargo',all(n in b.names for n in ('yellow_block','red_block','lime_block','azure_block')),'Four bright stud-fastened blocks')
    return tests.report()
