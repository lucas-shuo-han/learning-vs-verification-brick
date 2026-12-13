import bricklayer as bl
from brickwright import TestContext
C=bl.Color

def create_build():
    b=bl.LegoBuild()
    def put(id,c,x,y,z,rot=bl.Rotation.DEG_0,name=None):
        return b.add(bl.Element(id,c),(x,y,z),rotation=rot,name=name)
    def box(x,y,z,w,d,h,c):
        b.add_raw(bl.fill_box((x,y,z),(x+w,y+d,z+h),c))
    # Broad, low roadside kiosk and its bonded foundation.
    for x in (0,10):
        b.add(bl.plate(10, 6,C.DARK_BLUISH_GRAY),(x,0,0))
        b.add(bl.plate(10, 6,C.DARK_BLUISH_GRAY),(x,6,0))
    for x in (0,8,16):
        b.add(bl.plate(4 if x==16 else 8, 4,C.LIGHT_BLUISH_GRAY),(x,0,1/3))
    for y in (4,8):
        for x in (0,8,16):
            b.add(bl.plate(4 if x==16 else 8,4,C.LIGHT_BLUISH_GRAY),(x,y,1/3))
    box(2,2,2/3,16,9,1,C.DARK_TURQUOISE)
    # Rear wall, return walls and three narrow front piers leave two serving bays open.
    box(2,10,5/3,16,1,4,C.TAN)
    box(2,3,5/3,1,7,4,C.TAN)
    box(17,3,5/3,1,7,4,C.TAN)
    for x in (2,9,17):
        box(x,2,5/3,1,1,1/3,C.TAN)
        box(x,2,7/3,1,1,10/3,C.TAN)
    for x,w in ((3,6),(10,7)):
        box(x,2,5/3,w,1,1/3,C.WHITE)
    # Counters project toward the customers.
    for x in (2,10):
        b.add(bl.plate(8,2,C.DARK_RED),(x,1,2))
        for xx in range(x,x+8,2):
            b.add(bl.tile(2,1,C.WHITE),(xx,1,7/3))
    # A back shelf and pastries visible through the open windows.
    for x in (4,10):
        b.add(bl.plate(6,2,C.REDDISH_BROWN),(x,8,8/3))
        box(x,9,5/3,1,1,1,C.TAN)
        for xx in (x+1,x+3):
            put('98138',C.DARK_ORANGE,xx,8,3)
    box(2,2,17/3,16,9,2/3,C.DARK_TURQUOISE)
    # The roof bridges all walls; alternating awning panels face the street.
    for y in (1,7):
        b.add(bl.plate(16,6,C.WHITE),(2,y,19/3))
    for x in range(2,18,2):
        b.add(bl.slope(2,2,1,C.RED if x%4==2 else C.WHITE),(x,0,20/3))
    b.add(bl.plate(8,6,C.DARK_TURQUOISE),(5,4,20/3))
    # Oversized boy: planted boots, separated trouser legs, blue overall body.
    for x in (6,10):
        box(x,4,7,2,4,1,C.BLACK)
        box(x,5,8,2,3,4,C.BLUE)
    b.add(bl.plate(6,4,C.BLUE),(6,4,12))
    box(6,5,12+1/3,6,3,8/3,C.BLUE)
    box(7,4,12+1/3,4,1,5/3,C.BLUE)
    for x in (6,11): box(x,4,12+1/3,1,1,8/3,C.BLUE)
    box(6,5,15,6,3,3,C.WHITE)
    # Overall bib and straps are built into the front of the torso.
    box(7,4,14,4,1,3,C.BLUE)
    for x in (6,11):
        box(x,4,15,1,1,3,C.BLUE)
    for x in (7,9):
        p=put('11211',C.BLUE,x,4,17)
        e=bl.Element('98138',C.PEARL_GOLD)
        b.connect(e,'antistud',to=p.find_connector('stud',facing=bl.Direction.FRONT,toward=bl.Direction.RIGHT))
    # Relaxed left arm and a tall raised right arm, solidly bonded at the shoulder.
    box(4,5,15,2,3,3,C.WHITE)
    b.add(bl.plate(3,2,C.LIGHT_NOUGAT),(4,4,12),rotation=bl.Rotation.DEG_90)
    box(4,5,12+1/3,2,2,8/3,C.LIGHT_NOUGAT)
    box(4,4,12+1/3,2,1,2/3,C.LIGHT_NOUGAT)
    box(12,5,17,2,3,1,C.WHITE)
    b.add(bl.plate(2,1,C.WHITE),(12,5,18))
    box(12,5,18+1/3,2,3,5/3,C.WHITE)
    box(12,5,20,2,2,5,C.LIGHT_NOUGAT)
    # Shoulder crosspieces tie the arms to the torso.
    b.add(bl.plate(10,2,C.WHITE),(4,6,18))
    # Neck and sculpted head, with a studded front for the expression.
    box(8,5,18+1/3,2,2,2/3,C.LIGHT_NOUGAT)
    box(6,5,19,6,3,5,C.LIGHT_NOUGAT)
    faces={}
    for z in range(19,24):
        for x in (6,8,10):
            faces[x,z]=put('11211',C.LIGHT_NOUGAT,x,4,z)
    # Ears and projecting nose.

    def facial(x,z,id,c):
        p=faces[(x//2)*2,z]
        target=p.find_connector('stud',facing=bl.Direction.FRONT,toward=(x+.5,3,z+.58))
        e=bl.Element(id,c)
        return b.connect(e,e.find_connector('antistud',toward=bl.Direction.RIGHT),to=target)
    for x in (7,10):
        facial(x,22,'98138',C.BLACK)
    facial(8,21,'3023',C.LIGHT_NOUGAT)
    # Upturned mouth corners and a bright toothy center.
    for x in (7,10): facial(x,20,'98138',C.BLACK)
    facial(8,20,'3069b',C.WHITE)
    facial(8,19,'3069b',C.BLACK)
    occupied={(7,22),(10,22),(8,21),(9,21),(7,20),(10,20),(8,20),(9,20),(8,19),(9,19)}
    for z in range(19,24):
        for x in range(6,12):
            if (x,z) not in occupied:
                facial(x,z,'3070b',C.DARK_BROWN if z==23 and x<10 else C.LIGHT_NOUGAT)
    # Swept dark-brown quiff, built in overlapping curved locks.
    box(6,4,24,6,4,1/3,C.DARK_BROWN)
    for x in (6,8,10):
        put('15068',C.DARK_BROWN,x,4,24+1/3)
    box(6,6,24+1/3,4,2,2/3,C.DARK_BROWN)
    put('15068',C.DARK_BROWN,10,6,24+1/3)
    put('15068',C.DARK_BROWN,6,6,25,bl.Rotation.DEG_90)
    put('15068',C.DARK_BROWN,8,6,25,bl.Rotation.DEG_90)
    # The doughnut is a bonded, three-dimensional annulus, mounted vertically
    # on two front-facing hand studs. Its hole is genuinely open.
    hand=put('11211',C.LIGHT_NOUGAT,12,5,25,name='raised_hand')
    ring=bl.LegoBuild()
    rows=[(4,8),(2,10),(1,11),(1,11),(0,12),(0,12),(0,12),(0,12),(1,11),(1,11),(2,10),(4,8)]
    cells=set()
    for y,(a,z) in enumerate(rows):
        for x in range(a,z):
            if not (3<=y<=8 and 4<=x<=7) and not (4<=y<=7 and x in (3,8)):
                cells.add((x,y))
    def pave(cells,z,c,vertical,brick):
        left=set(cells)
        while left:
            x,y=min(left,key=lambda p:(p[1],p[0]))
            n=1
            while n<8 and ((x,y+n) if vertical else (x+n,y)) in left: n+=1
            length=max(k for k in (1,2,3,4,6,8) if k<=n)
            e=bl.brick(length,1,color=c) if brick else bl.plate(length,1,c)
            ring.add(e,(x,y,z),rotation=bl.Rotation.DEG_90 if vertical else bl.Rotation.DEG_0)
            for k in range(length):left.remove((x,y+k) if vertical else (x+k,y))
    pave(cells,0,C.DARK_ORANGE,False,True)
    pave(cells,1,C.BRIGHT_PINK,True,False)
    for i,(x,y) in enumerate([(4,0),(7,1),(2,2),(9,2),(1,4),(10,4),(0,6),(11,6),(2,8),(9,9),(4,10),(7,11)]):
        ring.add(bl.Element('98138',[C.WHITE,C.YELLOW,C.MEDIUM_AZURE][i%3]),(x,y,4/3))
    # Rotation maps the annulus's studded icing face toward the street.
    b.add_raw(ring,bl.Pose(bl.rotation_about(bl.Vec3(1,0,0),90),bl.Position(6,5,25+1/6)),name='giant_doughnut')
    return b

def run_tests():
    b=create_build()
    tests=TestContext(b)
    tests.check_no_floating()
    tests.check_no_collisions()
    tests.check_connected(expected_components=1)
    tests.check('at most 400 parts',b.brick_count<=400,str(b.brick_count))
    tests.check('mascot towers over kiosk',b.height>30,str(b.height))
    leaves=b.flattened_placements
    def clear(x,y,z):
        return not any(p.bounding_box[0].x<x<p.bounding_box[1].x and p.bounding_box[0].y<y<p.bounding_box[1].y and p.bounding_box[0].z<z<p.bounding_box[1].z for p in leaves)
    tests.check('two broad open serving windows',all(clear(x,2.5,4) for x in (3.5,5.5,8.5,10.5,13.5,16.5)),'Both street-facing serving bays are unobstructed')
    tests.check('raised hand above head',b.named('raised_hand').center.z>25,'Hand carries the overhead doughnut')
    tests.check('large open ring',b.named('giant_doughnut').width>=12,'12-stud ring with open center')
    return tests.report()
