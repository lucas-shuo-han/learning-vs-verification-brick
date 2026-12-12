import bricklayer as bl
from brickwright import TestContext

C=bl.Color
P=bl.PLATE

def create_build():
    b=bl.LegoBuild()
    def add(part,c,x,y,z,r=bl.Rotation.DEG_0,name=None):
        return b.add(bl.Element(part,c),(x,y,z),rotation=r,name=name)
    def box(a,d,c):
        b.add_raw(bl.fill_box(a,d,c))
    # Two broad, low caterpillar units, tied together by the chassis.
    for x in (-3,8):
        b.add(bl.plate(12,2,C.BLACK),(x,-1,0),rotation=bl.Rotation.DEG_90)
        b.add(bl.plate(12,1,C.BLACK),(x+2,-1,0),rotation=bl.Rotation.DEG_90)
        box((x+1,2,8*P),(x+2,8,11*P),C.BLACK)
        outer=x if x<0 else x+2
        inner=x+1 if x<0 else x
        box((inner,1,P),(inner+2,9,4*P),C.BLACK)
        for yy in range(1,9):
            if yy not in (1,4,7):
                add('3005',C.BLACK,outer,yy,P)
        box((x,1,4*P),(x+3,9,7*P),C.BLACK)
        b.add_raw(bl.fill_slope((x,-1,P),(x+3,1,7*P),toward=bl.Direction.FRONT,color=C.BLACK))
        b.add_raw(bl.fill_slope((x,9,P),(x+3,11,7*P),toward=bl.Direction.BACK,color=C.BLACK))
        # Individually defined ribs across the tread crown.
        for y in range(1,9):
            b.add(bl.plate(3,1,C.BLACK),(x,y,7*P))
        # Outside rollers and steel hubs, set into the belt outline.
        for y in (1,4,7):
            # Roller sockets are built into the outer lower wall.
            mount=add('87087',C.BLACK,x+(0 if x<0 else 2),y,P,
                      bl.Rotation.DEG_270 if x<0 else bl.Rotation.DEG_90)
            wheel=bl.Element('14769',C.DARK_BLUISH_GRAY)
            b.connect(wheel,wheel.find_connector('tube'),to=mount.find_connector('stud',facing=bl.Direction.RIGHT if x<0 else bl.Direction.LEFT))
    b.add(bl.plate(12,6,C.DARK_BLUISH_GRAY),(-2,2,11*P),name='chassis')
    # Yellow cube, a darker lower belly and layered panel seams.
    box((0,2,12*P),(8,8,15*P),C.DARK_BLUISH_GRAY)
    box((0,2,15*P),(8,8,27*P),C.YELLOW)
    b.add(bl.plate(8,6,C.DARK_TAN),(0,2,27*P))
    b.add(bl.plate(8,8,C.YELLOW),(0,0,28*P),name='roof')
    b.add(bl.plate(8,1,C.YELLOW),(0,1,27*P))
    # Front service fascia, ventilation, charge lights and worn corners.
    for x in (1,3,5):
        m=add('11211',C.YELLOW,x,1,24*P)
        face=bl.Element('2412b',C.DARK_BLUISH_GRAY)
        b.connect(face,face.find_connector('antistud',toward=bl.Direction.RIGHT),to=m.find_connector('stud',facing=bl.Direction.FRONT,toward=bl.Direction.RIGHT))
    for x,c in ((1,C.DARK_TAN),(6,C.DARK_ORANGE)):
        add('3004',c,x,1,21*P)
    # Shoulder blocks and long metal forearms. The hands are load-bearing.
    for x in (-2,8):
        box((x,2,12*P),(x+2,4,23*P),C.YELLOW)
        box((x,-2,17*P),(x+2,2,18*P),C.DARK_BLUISH_GRAY)
        b.add(bl.plate(6,2,C.DARK_BLUISH_GRAY),(x,-2,23*P),rotation=bl.Rotation.DEG_90)
        box((x,-1,18*P),(x+2,0,23*P),C.DARK_BLUISH_GRAY)
        b.add(bl.plate(6,2,C.LIGHT_BLUISH_GRAY),
              (x if x<0 else x-4,-3,18*P))
    # Gently cupped fingers under the toe, and a thumb alongside.
    for x in (5,6,7):
        b.add(bl.plate(2,1,C.LIGHT_BLUISH_GRAY),(x,-4,19*P),rotation=bl.Rotation.DEG_90)
    # Boot: elongated dark sole, rounded toe, raised ankle and open soil-filled cuff.
    b.add(bl.plate(6,2,C.DARK_BROWN),(1,-3,20*P),name='boot_sole')
    box((1,-3,21*P),(5,-1,24*P),C.REDDISH_BROWN)
    b.add(bl.slope(2,2,1,C.REDDISH_BROWN),(5,-3,21*P),rotation=bl.Rotation.DEG_90)
    box((1,-3,24*P),(3,-1,27*P),C.REDDISH_BROWN)
    for x,y,c in ((1,-3,C.DARK_BROWN),(2,-3,C.REDDISH_BROWN),(1,-2,C.REDDISH_BROWN),(2,-2,C.MEDIUM_NOUGAT)):
        b.add(bl.plate(1,1,c),(x,y,27*P))
    # Scuffed leather and tan lace marks across the instep.
    for x in (3,4):
        b.add(bl.tile(1,1,C.DARK_TAN),(x,-3,24*P))
    soil=add('3024',C.DARK_BROWN,1,-2,28*P)
    plant=bl.Element('30176',C.GREEN)
    stem=b.connect(plant,plant.find_connector('tube'),to=soil.find_connector('stud',facing=bl.Direction.UP),name='seedling')
    leaf=bl.Element('32607',C.BRIGHT_GREEN)
    b.connect(leaf,leaf.find_connector('tube'),to=stem.find_connector('stud',facing=bl.Direction.UP))
    # Exposed neck and a real hinge for the downward-looking binocular head.
    box((3,4,29*P),(5,6,32*P),C.DARK_BLUISH_GRAY)
    neck=add('3937',C.DARK_BLUISH_GRAY,3,4,32*P,name='neck_hinge')
    head=bl.LegoBuild()
    hinge=head.add_raw(bl.Element('3938',C.LIGHT_BLUISH_GRAY),bl.Pose(translation=bl.Position(0,-0.5,0)),name='hinge')
    head.add_raw(bl.Element('3023',C.LIGHT_BLUISH_GRAY),bl.Pose(translation=bl.Position(0,-0.5,0)))
    head.add(bl.plate(8,2,C.DARK_BLUISH_GRAY),(-4,-1,P))
    for x in (-4,1):
        head.add(bl.brick(3,1,color=C.LIGHT_BLUISH_GRAY),(x,0,2*P))
        for dx in range(3):
            m=head.add(bl.Element('87087',C.LIGHT_BLUISH_GRAY),(x+dx,-1,2*P))
            if dx==1:
                dish=bl.Element('43898',C.LIGHT_BLUISH_GRAY)
                spacer=bl.Element('3062b',C.DARK_BLUISH_GRAY)
                nose=head.connect(spacer,spacer.find_connector('tube'),to=m.find_connector('stud',facing=bl.Direction.FRONT))
                rim=head.connect(dish,dish.find_connector('tube'),to=nose.find_connector('stud',facing=bl.Direction.FRONT))
                lens=bl.Element('14769',C.BLACK)
                head.connect(lens,lens.find_connector('tube'),to=rim.find_connector('stud',facing=bl.Direction.FRONT))
        head.add(bl.plate(3,2,C.LIGHT_BLUISH_GRAY),(x,-1,5*P))
    b.connect(head,hinge.find_connector('hinge_12_in'),to=neck.find_connector('hinge_12_on'),mounting=bl.Mounting(angle=16),name='binocular_head')
    return b


def run_tests():
    build=create_build()
    tests=TestContext(build)
    tests.check_no_floating()
    tests.check_no_collisions()
    tests.check_connected(expected_components=1)
    tests.check('At most 400 parts',build.brick_count<=400,str(build.brick_count))
    tests.check('Two binocular lenses',sum(n for e,n in build.list_elements().items() if e.ldraw_id=='14769' and e.color==C.BLACK)==2,'Two black forward-facing lenses')
    tests.check('Living green seedling',any(e.ldraw_id=='30176' and e.color==C.GREEN for e in build.list_elements()),'Green stem with leaves above the boot')
    tests.check('Wide stable track stance',build.width > 14 and build.depth >= 14,'Two broad ground-contact track soles')
    head=build.named('binocular_head')
    front_axis=head.pose.rotation @ bl.Vec3(0,-1,0)
    tests.check('Eyes gaze downward',front_axis.z < -0.2,str(front_axis))
    boot=build.named('boot_sole')
    tests.check('Boot held above tracks',boot.bounding_box[0].z > 6,'Boot is elevated on the metal hands')
    return tests.report()
