import bricklayer as bl
from brickwright import TestContext

PINK = bl.Color.BRIGHT_PINK
TRIM = bl.Color.DARK_PINK
GLASS = bl.Color.TRANS_LIGHT_BLUE
TEAL = bl.Color.DARK_TURQUOISE

def create_build():
    b = bl.LegoBuild()
    def add(pid, color, x, y, z, rot=bl.Rotation.DEG_0, name=None):
        return b.add(bl.Element(pid, color), (x,y,z), rotation=rot, name=name)
    def box(x,y,z,w,d,h,c,name=None):
        return b.add_raw(bl.fill_box((x,y,z),(x+w,y+d,z+h),c),name=name)
    # Broad low pedestal; the tower is firmly keyed into its centre.
    add('91405', bl.Color.DARK_BLUISH_GRAY,-5,-5,0,name='foundation')
    add('41539',TRIM,-1,-1,1/3)
    add('3958',PINK,0,0,2/3)
    # Five tall bays, tied together by full-width diaphragm plates.
    for level in range(5):
        z=1+level*16/3
        for y in (0,5):
            for x in (0,2,3,5):
                add('2453b',PINK,x,y,z)
            for x in (1,4):
                add('2453b',GLASS,x,y,z,name=f'window_{level}_{x}_{y}')
        for x in (0,5):
            add('2453b',PINK,x,1,z)
            add('2453b',PINK,x,4,z)
            add('2454b',GLASS,x,2,z,bl.Rotation.DEG_90)
        # Inner spine carries the cantilever loads as well as the facade.
        for dz in range(5):
            box(2,2,z+dz,2,2,1,TRIM)
        add('3958',PINK,0,0,z+5,name=f'tie_floor_{level}')
    crown=83/3
    # Long underside tie plates overlap both wing-to-spine seams.
    for y in (6,8):
        add('4282',TRIM,-5,y,crown-1/3,name=f'cantilever_tie_{y}')
    # Two massive jaws and the unbroken rear of the laboratory.
    for x in (-8,6):
        add('41539',TRIM,x,-6,crown)
        add('41539',TRIM,x,2,crown)
    add('3036',TRIM,0,2,crown,bl.Rotation.DEG_90)
    # Bond the deck across both its longitudinal and transverse joints.
    for x in (-8,6):
        add('3036',PINK,x,-6,crown+1/3)
        add('3036',PINK,x,0,crown+1/3)
        add('3035',PINK,x,6,crown+1/3)
    add('3036',PINK,0,2,crown+1/3,bl.Rotation.DEG_90)
    z=crown+2/3
    # Continuous low sill, panoramic blue-green lab glazing, pink lintel.
    for zz,h,c in [(z,1,PINK),(z+1,1,GLASS),(z+2,1,PINK)]:
        # Rear wall spans deck joints. Side and notch walls leave a genuine void.
        box(-8,9,zz,22,1,h,c)
        for x in (-8,13):
            box(x,-6,zz,1,15,h,c)
        for x in (-1,6):
            box(x,-6,zz,1,8,h,c)
        box(0,2,zz,6,1,h,c)
        for x in (-7,7):
            box(x,-6,zz,6,1,h,c)
    # Pink roof diaphragms over each wing; the slot remains open to the sky.
    roof=z+3
    for x in (-8,6):
        add('41539',PINK,x,-6,roof)
        add('41539',PINK,x,2,roof)
    add('3036',PINK,0,2,roof,bl.Rotation.DEG_90)
    # Angular raised roof edges slope up from the jaw tips.
    for x in (-8,6):
        b.add_raw(bl.fill_slope((x,-6,roof+1/3),(x+8,-3,roof+4/3),color=PINK))
        box(x,-3,roof+1/3,8,11,1,PINK)
        b.add_raw(bl.fill_slope((x,8,roof+1/3),(x+8,10,roof+4/3),toward=bl.Direction.BACK,color=PINK))
    box(0,2,roof+1/3,6,6,1,PINK)
    b.add_raw(bl.fill_slope((0,8,roof+1/3),(6,10,roof+4/3),toward=bl.Direction.BACK,color=PINK))
    # Smooth roof panels and paired exhaust grilles identify the laboratory.
    cap=roof+4/3
    for x in (-7,7):
        add('10202',PINK,x,-2,cap)
        for y in (4,6):
            add('69729',PINK,x,y,cap)
        for dx in (1,3):
            add('2412b',bl.Color.DARK_BLUISH_GRAY,x+dx,-3,cap)
    add('10202',PINK,0,2,cap)
    return b

def run_tests():
    b=create_build()
    tests=TestContext(b)
    tests.check_no_floating()
    tests.check_no_collisions()
    tests.check_connected(expected_components=1)
    tests.check('At most 400 parts',b.brick_count<=400,f'{b.brick_count} parts')
    tests.check('Slender tall shaft',b.named('tie_floor_4').center.z>26,'Five tall window bays below the laboratory')
    tests.check('Enormous laboratory overhang',b.width>=22,'22-stud crown above a 6-stud shaft')
    notch_clear=all(not (p.bounding_box[0].x<5.99 and p.bounding_box[1].x>0.01 and p.bounding_box[0].y<1.99 and p.bounding_box[1].y>-5.99 and p.bounding_box[1].z>28) for p in b.flattened_placements)
    tests.check('Deep open wrench-jaw notch',notch_clear,'6 studs wide by 8 studs deep, open through crown')
    tests.check('Wide anchored pedestal',b.named('foundation').width>=16,'16 x 16 foundation and internally braced shaft')
    tests.check('Tall blue-green window strips',sum(p.content.color==GLASS for p in b.flattened_placements)>=30,'Glazing on all four tower faces and laboratory')
    return tests.report()
