import bricklayer as bl
from brickwright import TestContext


def create_build():
    b = bl.LegoBuild()
    C = bl.Color
    def add(p,c,x,y,z,rot=bl.Rotation.DEG_0,name=None):
        return b.add(bl.Element(p,c),(x,y,z),rotation=rot,name=name)
    def brick(w,d,c,x,y,z,rot=bl.Rotation.DEG_0):
        return b.add(bl.brick(w,d,color=c),(x,y,z),rotation=rot)
    def plate(w,d,c,x,y,z,rot=bl.Rotation.DEG_0):
        return b.add(bl.plate(w,d,color=c),(x,y,z),rotation=rot)
    # Broad frames; the side-mounted wheel disks bear the train's weight.
    plate(16,6,C.RED,0,0,2,bl.Rotation.DEG_90)
    plate(10,6,C.DARK_RED,0,20,2,bl.Rotation.DEG_90)
    for wagon, ys in [('engine',[3,8,13]),('caboose',[22,28])]:
        for cy in ys:
            for side in [-1,1]:
                mount=add('11211',C.BLACK,0 if side==-1 else 5,cy-1,1,
                          bl.Rotation.DEG_270 if side==-1 else bl.Rotation.DEG_90)
                normal=bl.Direction.RIGHT if side==-1 else bl.Direction.LEFT
                target=mount.find_connector('stud',facing=normal,toward=bl.Direction.FRONT)
                wheel=bl.LegoBuild()
                wheel.add(bl.Element('60474' if wagon=='engine' else '3031',C.BLACK),(-2,-2,0))
                wheel.add(bl.Element('18674',C.RED if wagon=='engine' else C.BRIGHT_LIGHT_ORANGE),(-1,-1,1/3))
                wheel.add_raw(bl.Element('98138',C.PEARL_GOLD),bl.Pose(translation=bl.Position(0,0,2/3)))
                # Local y remains vertical: square wheels sit on an entire edge.
                rot=bl.Mat3(((0,0,side),(side,0,0),(0,1,0)))
                src=wheel.find_connector('antistud',toward=bl.Position(-0.5*side,-0.5,0))
                b.connect(wheel,src,to=target,target_rotation=rot,name=f'{wagon}_wheel_{cy}_{side}')
    plate(8,2,C.BLACK,2,14,5/3,bl.Rotation.DEG_90)
    # Blue boiler, raised above the red running board.
    for y in [2,4,6,8]:
        brick(2,2,C.DARK_BLUE,2,y,7/3)
        brick(4,2,C.BLUE,1,y,10/3)
    # Studded front anchor for the round expressive smokebox face.
    front=add('30414',C.BLUE,1,2,13/3)
    for y in range(3,10):
        brick(4,1,C.BLUE,1,y,13/3)
    # Rounded/sloped shoulders, leaving a two-stud crown for fittings.
    for y in [2,4,6,8]:
        b.add(bl.slope(2,2,color=C.BLUE),(1,y,16/3),rotation=bl.Rotation.DEG_270)
        b.add(bl.slope(2,2,color=C.BLUE),(3,y,16/3),rotation=bl.Rotation.DEG_90)
    face=bl.LegoBuild()
    face.add(bl.Element('60474',C.LIGHT_BLUISH_GRAY),(-2,-2,0))
    # Eyes and tiny black eyebrows; the lower black-and-white strip is a grin.
    for x in [-1.5,0.5]:
        face.add_raw(bl.Element('98138p07',C.WHITE),bl.Pose(translation=bl.Position(x,0.5,1/3)))
    face.add(bl.tile(2,1,C.BLACK),(-1,-2,1/3))
    face.add(bl.plate(1,1,C.LIGHT_BLUISH_GRAY),(-1,-1,1/3))
    # Place the face centered on the four-wide boiler.
    src=face.find_connector('antistud',toward=bl.Position(-0.5,-0.5,0))
    target=front.find_connector('stud',facing=bl.Direction.FRONT,toward=bl.Position(2.5,2,5))
    b.connect(face,src,to=target,target_rotation=bl.rotation_about(bl.Vec3(1,0,0),90),name='face')
    # Tall stack with a visibly splayed trumpet rim.
    add('3941',C.BLACK,2,3,19/3,name='chimney_stem')
    add('3941',C.BLACK,2,3,22/3)
    for x,rot in [(1,bl.Rotation.DEG_270),(3,bl.Rotation.DEG_90)]:
        b.add(bl.inverted_slope(2,2,color=C.BLACK),(x,3,25/3),rotation=rot)
    plate(4,2,C.BLACK,1,3,28/3)
    b.add(bl.tile(2,2,C.DARK_BLUISH_GRAY),(2,3,29/3))
    add('3941',C.PEARL_GOLD,2,7,19/3)
    add('14769',C.PEARL_GOLD,2,7,22/3)
    # Cab: open side windows, cream window trim, blue corner pillars.
    for y in [10,12,14]:
        brick(6,2,C.BLUE,0,y,7/3)
    for x in [0,5]:
        for y in [10,15]:
            for z in [13/3,16/3,19/3]:
                brick(1,1,C.BLUE,x,y,z)
        brick(6,1,C.BRIGHT_LIGHT_YELLOW,x,10,10/3,bl.Rotation.DEG_90)
        brick(6,1,C.BRIGHT_LIGHT_YELLOW,x,10,22/3,bl.Rotation.DEG_90)
    for z in [10/3,13/3]:
        brick(4,1,C.BLUE,1,15,z)
    plate(8,6,C.BLACK,-1,10,25/3)
    plate(8,6,C.BLACK,-1,10,26/3)
    # Front buffer beam and two gold lamps.
    brick(6,1,C.RED,0,0,7/3)
    for x in [0,5]:
        add('3062b',C.PEARL_GOLD,x,0,10/3)
        add('98138',C.TRANS_YELLOW,x,0,13/3)
    # Small caboose, with open porch ends and a raised lookout cupola.
    for y in [22,24,26]:
        brick(6,2,C.DARK_RED,0,y,7/3)
    for x in [0,5]:
        for y in [22,27]:
            for z in [10/3,13/3]:
                brick(1,1,C.DARK_RED,x,y,z)
        for y in [23,25]:
            b.add(bl.window(2,1,2,pane_color=C.TRANS_LIGHT_BLUE,frame_color=C.TAN),
                  (x,y,10/3),rotation=bl.Rotation.DEG_90)
        brick(6,1,C.DARK_RED,x,22,16/3,bl.Rotation.DEG_90)
    for y in [22,27]:
        for z in [10/3,13/3,16/3]:
            brick(4,1,C.DARK_RED,1,y,z)
    plate(8,6,C.BLACK,-1,22,19/3)
    plate(8,6,C.BLACK,-1,22,20/3)
    for x in [1,4]:
        for y in [24,25]:
            brick(1,1,C.DARK_RED,x,y,7)
    for y in [24,25]:
        brick(2,1,C.TRANS_LIGHT_BLUE,2,y,7)
    plate(6,4,C.BLACK,0,23,8)
    for y in [20,29]:
        for x in [0,5]:
            brick(1,1,C.TAN,x,y,7/3)
        plate(6,1,C.TAN,0,y,10/3)
    return bl.translate_to_ground(b)


def run_tests():
    build=create_build()
    tests=TestContext(build)
    tests.check_no_floating()
    tests.check_no_collisions()
    tests.check_connected(expected_components=1)
    tests.check('At most 400 parts',build.brick_count<=400,str(build.brick_count))
    elems=build.list_elements()
    tests.check('Four square caboose wheels',sum(n for e,n in elems.items() if e.ldraw_id=='3031' and e.color==bl.Color.BLACK)==4)
    tests.check('Six round locomotive wheels',sum(n for e,n in elems.items() if e.ldraw_id=='60474' and e.color==bl.Color.BLACK)==6)
    tests.check('Two eyes',sum(n for e,n in elems.items() if e.ldraw_id=='98138p07')==2)
    squares=[p for n,p in build.names.items() if n.startswith('caboose_wheel')]
    tests.check('Square wheels rest flat on the ground',len(squares)==4 and all(abs(p.bounding_box[0].z)<0.001 and abs(p.depth-4)<0.001 and abs(p.height-10/3)<0.001 for p in squares))
    tests.check('Tall chimney above boiler',build.named('chimney_stem').bounding_box[0].z>5 and build.height>9)
    return tests.report()
