import bricklayer as bl
from brickwright import TestContext

C=bl.Color

def create_build():
    b=bl.LegoBuild()
    def p(id,color,x,y,z,rot=bl.Rotation.DEG_0,name=None):
        return b.add(bl.Element(id,color),(x,y,z),rotation=rot,name=name)
    def box(a,d,c):
        return b.add_raw(bl.fill_box(a,d,c))
    # Broad, scalloped webbed feet, the two ground contacts.
    for x,side in [(-4,'right'),(12,'left')]:
        p('3032',C.DARK_GREEN,x,1,0,name=side+'_web')
        for dx in (0,2,4):
            yy=-1 if dx==2 else 0
            p('3020',C.GREEN,x+dx,yy,1/3,bl.Rotation.DEG_90)
            p('3039',C.LIME,x+dx,yy,2/3)
        p('3031',C.DARK_GREEN,x+1,5,0)
        p('3032',C.GREEN,x,4,1/3)
        # Heel and folded shin: low horizontal dark mechanical linkage.
        box((x+1,5,2/3),(x+5,7,5/3),C.DARK_BLUISH_GRAY)
        p('3032',C.DARK_BLUISH_GRAY,x+1,5,5/3,bl.Rotation.DEG_90)
        box((x+1,8,2),(x+5,11,3),C.DARK_BLUISH_GRAY)
        # Thick upper thigh folded forward over the shin, green armor.
        box((x+1,6,3),(x+5,11,4),C.GREEN)
        for dx in (1,3):
            knee=p('11211',C.GREEN,x+dx,5,3)
            cap=bl.Element('4032a',C.PEARL_SILVER)
            spacer=bl.Element('3023',C.DARK_BLUISH_GRAY)
            mount=b.connect(spacer,spacer.find_connector('antistud',toward=bl.Direction.LEFT),to=knee.find_connector('stud',facing=bl.Direction.FRONT,toward=bl.Direction.LEFT))
            b.connect(cap,cap.find_connector('antistud',toward=bl.Direction.LEFT),to=mount.find_connector('stud',toward=bl.Direction.LEFT))
        # The shared pelvis below caps both thighs.
        for dx in (1,3):
            p('3039',C.LIME,x+dx,5,13/3)
            p('3039',C.GREEN,x+dx,9,13/3,bl.Rotation.DEG_180)
            box((x+dx,7,13/3),(x+dx+2,9,16/3),C.GREEN)

    # Structural pelvis bridges both folded thighs.
    p('3033',C.DARK_GREEN,-3,5,4, name='pelvis')
    p('3033',C.DARK_GREEN,7,5,4)
    p('3028',C.GREEN,1,4,13/3,name='cockpit_floor')
    p('3795',C.DARK_GREEN,4,2,13/3)
    # Jaw/chin, a wide lime lower lip and dark red mouth lining.
    for x in (1,5,9):
        p('3010',C.LIME,x,2,14/3)
        p('3710',C.LIME,x,2,17/3)
        p('2431',C.LIME,x,2,6)
    p('3032',C.DARK_RED,4,3,14/3)
    # Cheeks frame a deep, open cockpit. Rear shell is fully connected.
    box((1,3,14/3),(3,10,23/3),C.GREEN)
    box((11,3,14/3),(13,10,23/3),C.GREEN)
    box((3,9,14/3),(11,11,23/3),C.DARK_GREEN)
    # Side shoulder armor and rear ventilation.
    for x in (1,11):
        for y in (8,):
            p('3039',C.LIME,x,y,23/3,bl.Rotation.DEG_90 if x==1 else bl.Rotation.DEG_270)
    # Upper lip leaves a wide opening below the brow.
    p('3028',C.GREEN,1,3,26/3,name='brow')
    # Rear roof pillars up to brow.
    box((3,9,23/3),(11,11,26/3),C.GREEN)
    for x in (1,5,9):
        p('3010',C.GREEN,x,3,9)
        p('2431',C.LIME,x,3,10)
    for x in (3,5,7,9):
        p('3039',C.GREEN,x,7,9,bl.Rotation.DEG_180)
    for x in (4,6):
        p('2412b',C.DARK_BLUISH_GRAY,x,7,10)
    # Two large, bulging eyes: white dishes, black circular pupils.
    for x in (3,10):
        p('3003',C.GREEN,x-1,4,9)
        p('3003',C.GREEN,x-1,4,10)
        p('3003',C.GREEN,x-1,4,11)
        m=p('87087',C.GREEN,x,4,12,name='eye_mount_'+str(x))
        dish=bl.Element('3960',C.WHITE)
        eye=b.connect(dish,'tube',to=m.find_connector('stud',facing=bl.Direction.FRONT),name='eye_'+str(x))
        pupil=bl.Element('4032a',C.BLACK)
        pu=b.connect(pupil,'tube',to=eye.find_connector('stud'))
        glint=bl.Element('98138',C.WHITE)
        b.connect(glint,'antistud',to=pu.find_connector('stud',toward=bl.Direction.LEFT))
        p('3039',C.GREEN,x-1,6,10,bl.Rotation.DEG_180)
    # Pilot chair and unmistakable tiny frog at the controls.
    p('3003',C.DARK_BLUISH_GRAY,6,6,5)
    p('3022',C.ORANGE,6,6,6)
    box((6,8,14/3),(8,9,7),C.ORANGE)
    p('33320',C.BRIGHT_GREEN,6,6,19/3,name='frog_pilot')
    # Two illuminated control consoles flank the frog's seat.
    for x in (4,9):
        p('3005',C.DARK_BLUISH_GRAY,x,5,5)
        p('3039',C.BLACK,x if x==4 else 8,4,6)
        p('98138',C.TRANS_LIGHT_BLUE,x,5,7)
    # Small asymmetric forearms: one reaching forward, one out to the side.
    for x,y,z,side in [(-1,4,23/3,'right'),(11,6,23/3,'left')]:
        p('3020',C.DARK_BLUISH_GRAY,x,y,z,name=side+'_shoulder')
        p('3039',C.GREEN,x if side=='right' else x+2,y,z+2/3)
    p('3020',C.DARK_BLUISH_GRAY,-2,1,8,bl.Rotation.DEG_90,name='right_forearm')
    p('3020',C.GREEN,-2,0,25/3)
    p('3020',C.DARK_BLUISH_GRAY,14,6,8,name='left_forearm')
    p('3022',C.GREEN,17,6,25/3)
    for x,y,z in [(-2,-1,26/3),(0,-1,26/3),(17,5,26/3),(18,7,26/3)]:
        p('3023',C.LIME,x,y,z,bl.Rotation.DEG_90)
    return b


def run_tests():
    b=create_build()
    tests=TestContext(b)
    tests.check_no_floating()
    tests.check_no_collisions()
    tests.check_connected(expected_components=1)
    tests.check('At most 400 parts',b.brick_count<=400,str(b.brick_count))
    tests.check('Two bulbous eyes',all('eye_'+str(x) in b.names for x in (3,10)))
    tests.check('Frog pilot in the mouth',b.named('frog_pilot').content.ldraw_id=='33320')
    tests.check('Broad stance',b.width>b.height*1.5)
    tests.check('Asymmetric arms',b.named('right_forearm').center.y!=b.named('left_forearm').center.y)
    feet=[b.named(s+'_web') for s in ('right','left')]
    tests.check('Two broad grounded feet',all(abs(f.bounding_box[0].z)<0.001 and f.width>=6 and f.depth>=4 for f in feet))
    tests.check('Wide open cockpit',b.named('brow').bounding_box[0].z-b.named('cockpit_floor').bounding_box[1].z>3)
    tests.check('Low crouched load path',b.named('pelvis').bounding_box[0].z==4)
    return tests.report()
