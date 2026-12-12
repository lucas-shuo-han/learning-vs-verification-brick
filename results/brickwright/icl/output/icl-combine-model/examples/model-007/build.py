import bricklayer as bl
from brickwright import TestContext

C=bl.Color

def create_build():
    b=bl.LegoBuild()
    def part(pid,c,x,y,z,name=None,rot=bl.Rotation.DEG_0):
        return b.add(bl.Element(pid,c),(x,y,z),rotation=rot,name=name)
    def box(x,y,z,w,d,h,c,name=None):
        return b.add(bl.fill_box((0,0,0),(w,d,h),c),(x,y,z),name=name)
    # Wide, rigid snowy display plinth; seams bridged by the upper plates.
    part('91405',C.DARK_BLUE,-8,0,0)
    part('91405',C.DARK_BLUE,8,0,0)
    for x in (-8,0,8,16):
        for y in (0,8): part('41539',C.WHITE,x,y,1/3)
    part('3036',C.WHITE,6,10,2/3,name='base_seam_bridge')
    # Huge wooden mallet, its weight resting directly on the plinth.
    # Longitudinal golden-brown staves and two heavy dark wooden hoops.
    for z in range(7):
        for y in (4,6,8,10):
            if y == 4:
                for x,c in [(-6,C.MEDIUM_NOUGAT),(-4,C.DARK_BROWN),(-2,C.MEDIUM_NOUGAT),(0,C.MEDIUM_NOUGAT),(2,C.DARK_BROWN),(4,C.MEDIUM_NOUGAT)]:
                    part('3003',c,x,y,2/3+z)
            else:
                part('2456',C.REDDISH_BROWN,-6,y,2/3+z)
                part('2456',C.REDDISH_BROWN,0,y,2/3+z)
    # A crossed-grain cap locks the four staves together.
    for y in (4,8): part('3032',C.DARK_TAN,-6,y,23/3);part('3032',C.DARK_TAN,0,y,23/3)
    part('3031',C.REDDISH_BROWN,-2,6,8,name='mallet_crown')
    # Shaft is larger than the whole penguin, with a wrapped gripping area.
    for z in range(8,22):
        if z == 9:
            part('3022',C.DARK_TAN,0,7,29/3,name='shaft_9a')
            part('3022',C.DARK_TAN,0,7,10,name='shaft_9b')
        else:
            part('3003',C.TAN if z not in (9,10,11) else C.DARK_TAN,0,7,z+1/3,name='shaft_'+str(z))
    part('14769',C.DARK_BROWN,0,7,67/3,name='handle_end')
    # Tiny throne, toppled onto its ornamental back. Its seat now stands vertically.
    part('3032',C.PEARL_GOLD,14,1,2/3,name='fallen_throne_back')
    part('3022',C.DARK_PURPLE,16,2,1,name='throne_back_cushion')
    for x in (14,16,18):
        part('3005',C.PEARL_GOLD,x,1,1)
        part('4073',C.PEARL_GOLD,x,1,2)
    box(14,5,1,6,1,2,C.PEARL_GOLD,'throne_vertical_seat')
    box(15,4,1,4,1,2,C.DARK_PURPLE)
    # Two pairs of chair legs project horizontally from the overturned seat.
    for x in (14,19):
        part('3710',C.PEARL_GOLD,x,5,2/3,rot=bl.Rotation.DEG_90)
        part('3710',C.PEARL_GOLD,x,5,3,rot=bl.Rotation.DEG_90)
        part('3023',C.PEARL_GOLD,x,4,10/3,rot=bl.Rotation.DEG_90)
        part('3023',C.PEARL_GOLD,x,4,11/3,rot=bl.Rotation.DEG_90)
    part('3032',C.PEARL_GOLD,14,4,4,name='throne_underside')
    # Broad yellow feet, one firmly on the toppled chair.
    box(10,2,2/3,4,6,1,C.YELLOW,'grounded_foot')
    part('3031',C.YELLOW,10,2,5/3)
    box(11,5,2,3,3,8/3,C.YELLOW,'left_ankle')
    part('3032',C.YELLOW,14,2,13/3,name='raised_foot')
    part('41539',C.RED,10,4,14/3,name='body_foundation')
    # Rounded body built as narrowing horizontal sections. Robe wraps sides and back.
    # Each row is split into coat, blue feathers and the warm ivory belly.
    sections=[(5,10,18,4,11),(6,10,18,4,12),(7,10,18,4,12),(8,10,18,4,11),(9,10,18,4,11),(10,11,17,5,10)]
    for z,x0,x1,y0,y1 in sections:
        w=x1-x0
        if z<=8:
            # The robe opens to a cream oval, with white ermine lapels.
            for x in range(x0,x1):
                col=C.WHITE if x in (x0,x1-1) else (C.BLUE if x in (11,16) else C.TAN)
                if z==7 and x==14:
                    part('87087',C.TAN,x,y0,z,name='clasp_mount')
                elif z==8 and 12<=x<16:
                    box(x,y0,25/3,1,1,2/3,col)
                elif x in (x0,x1-1):
                    fur=part('87087',C.WHITE,x,y0,z)
                    puff=bl.Element('4073',C.WHITE)
                    b.connect(puff,'antistud',to=fur.find_connector('stud',facing=bl.Direction.FRONT))
                else: part('3005',col,x,y0,z)
            if z==8:
                box(x0,y0+1,z,2,1,1,C.RED)
                box(16,y0+1,z,2,1,1,C.RED)
                box(12,y0+1,25/3,4,1,2/3,C.RED)
                box(x0,y0+2,z,w,y1-y0-2,1,C.RED)
            elif z==7:
                box(x0,5,z,w,2,1,C.RED)
                box(x0,7,z,6,2,1,C.RED)
                box(16,7,22/3,2,2,2/3,C.RED)
                box(x0,9,z,w,y1-9,1,C.RED)
            else: box(x0,y0+1,z,w,y1-y0-1,1,C.RED)
        elif z == 9:
            for x in range(10,18,2): part('11211',C.BLUE,x,4,9,name='face_mount_'+str(x))
            box(x0,5,z,w,y1-5,1,C.BLUE)
        else:
            b.add(bl.fill_slope((0,0,0),(6,2,1),color=C.BLUE),(11,4,z))
            box(11,6,z,6,3,1,C.BLUE)
            b.add(bl.fill_slope((0,0,0),(6,2,1),toward=bl.Direction.BACK,color=C.BLUE),(11,9,z))
    # Rounded lower coat hem at the back and sides.
    for x in range(10,18,2): part('4032a',C.WHITE,x,10,13/3)
    # Face: protruding orange-yellow beak, white eye patches and black pupils.
    for x in (10,16):
        # Replace the front blue block with surface-attached eye construction using SNOT.
        mount=b.named('face_mount_'+str(x))
        eye=bl.Element('3022',C.WHITE)
        ep=b.connect(eye,eye.find_connector('antistud',toward=bl.Direction.RIGHT),to=mount.find_connector('stud',facing=bl.Direction.FRONT,toward=bl.Direction.RIGHT),name='eye_white_'+str(x))
        pupil=bl.Element('98138',C.BLACK)
        b.connect(pupil,'antistud',to=ep.find_connector('stud',toward=bl.Direction.UP),name='pupil_'+str(x))
    part('3031',C.YELLOW,12,2,8,name='beak_lower')
    for x in (12,14): part('3039',C.YELLOW,x,2,25/3)
    # Thick white fur brim and a jaunty stepped red cap.
    part('3036',C.WHITE,10,4,11,name='cap_brim')
    box(11,5,34/3,6,4,1,C.RED,'cap')
    box(12,5,37/3,4,4,1,C.RED)
    box(14,6,40/3,3,2,1,C.RED)
    part('30367c',C.WHITE,16,6,43/3,name='pom_pom')
    # Outstretched royal sleeve overlaps the body and grips the grounded mallet shaft.
    part('3034',C.RED,2,7,8,name='outstretched_arm_under')
    box(4,7,25/3,6,2,1,C.RED)
    box(3,7,25/3,1,2,1,C.WHITE,'fur_cuff')
    box(2,7,25/3,1,2,1,C.YELLOW,'hammer_hand')
    part('3020',C.YELLOW,0,7,28/3,name='grip_bridge')
    # Other flipper, hanging out from the robe.
    part('3795',C.RED,16,7,7)
    box(18,7,22/3,3,2,1,C.RED)
    box(19,7,25/3,2,2,1/3,C.WHITE)
    part('15068',C.YELLOW,19,7,26/3,name='free_hand')
    # Gold robe clasp, mounted on the front of the coat.
    clasp=b.named('clasp_mount')
    e=bl.Element('98138',C.PEARL_GOLD)
    b.connect(e,'antistud',to=clasp.find_connector('stud',facing=bl.Direction.FRONT),name='royal_clasp')
    return b

def run_tests():
    b=create_build()
    tests=TestContext(b)
    tests.check_no_floating()
    tests.check_no_collisions()
    tests.check_connected(expected_components=1)
    tests.check('At most 400 parts',b.brick_count<=400,str(b.brick_count))
    tests.check('Hammer taller than penguin',b.named('handle_end').center.z>b.named('pom_pom').center.z+4,'Oversized mallet with a tall wooden handle')
    tests.check('One foot elevated on throne',b.named('raised_foot').center.z>b.named('grounded_foot').center.z+2,'Foot rests on overturned throne')
    foot_bottom=b.named('raised_foot').alignment_box[0].z
    throne_top=b.named('throne_underside').alignment_box[1].z
    tests.check('Throne supports the raised foot',abs(foot_bottom-throne_top)<1e-6,'Raised foot is seated directly on the overturned throne')
    colors={p.content.color for p in b.flattened_placements}
    tests.check('Royal penguin palette',all(c in colors for c in (C.BLUE,C.RED,C.WHITE,C.YELLOW,C.PEARL_GOLD)), 'Blue plumage, red robe and cap, white fur, yellow feet and gold throne')
    return tests.report()
