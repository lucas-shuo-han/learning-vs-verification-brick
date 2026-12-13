import bricklayer as bl
from brickwright import TestContext
C=bl.Color

def create_build():
    b=bl.LegoBuild()
    def add(pid,c,x,y,z,name=None,rot=bl.Rotation.DEG_0):
        return b.add(bl.Element(pid,c),(x,y,z),rotation=rot,name=name)
    def box(a,d,c):
        b.add_raw(bl.fill_box(a,d,c))
    def slope(a,d,c,toward):
        b.add_raw(bl.fill_slope(a,d,toward= toward,color=c))
    # Broad interlocked turf foundation, twenty-four by sixteen studs.
    for x in (0,8,16):
        b.add(bl.plate(16,8,C.DARK_GREEN),(x,0,0),rotation=bl.Rotation.DEG_90)
    for x in (0,6,12,18):
        b.add(bl.plate(12,6,C.GREEN),(x,4,1/3),rotation=bl.Rotation.DEG_90)
    # Small recessed dwelling. Rear and side walls support the turf roof.
    box((4,7,2/3),(20,8,5+2/3),C.TAN)
    box((4,8,2/3),(6,14,5+2/3),C.DARK_TAN)
    box((18,8,2/3),(20,14,5+2/3),C.DARK_TAN)
    box((6,13,2/3),(18,14,5+2/3),C.DARK_TAN)
    # The front mounts are separate from the recessed wall.
    box((11,6,2/3),(13,7,1+2/3),C.TAN)
    jumper=add('15573',C.TAN,11,6,1+2/3)
    mount=bl.Element('87087',C.TAN)
    door_mount=b.connect(mount,mount.find_connector('antistud'),to=jumper.find_connector('stud'))
    door=bl.Element('3960',C.DARK_GREEN)
    dp=b.connect(door,'tube',to=door_mount.find_connector('stud',facing=bl.Direction.FRONT),name='round_green_door')
    knob=bl.Element('98138',C.PEARL_GOLD)
    b.connect(knob,'antistud',to=dp.find_connector('stud'),name='door_knob')
    # Brick jambs and the curved lintel surround the circular entrance.
    for x in (9,14):
        for z in (2/3,1+2/3):
            add('3005',C.REDDISH_BROWN,x,5,z)
    add('15254',C.REDDISH_BROWN,9,5,2+2/3,name='arched_surround')
    b.add(bl.tile(4,1,C.DARK_TAN),(10,4,2/3),name='threshold')
    # Two circular, amber-glazed windows set in dark timber rims.
    for x in (6,17):
        box((x,6,2/3),(x+1,7,2+2/3),C.TAN)
        mp=add('87087',C.TAN,x,6,2+2/3)
        rim=bl.Element('4740',C.REDDISH_BROWN)
        rp=b.connect(rim,'tube',to=mp.find_connector('stud',facing=bl.Direction.FRONT),name='window_rim_'+str(x))
        glass=bl.Element('14769',C.TRANS_YELLOW)
        b.connect(glass,'tube',to=rp.find_connector('stud'),name='round_window_'+str(x))
        box((x-1,5,2/3),(x+2,6,1+2/3),C.TAN)
        b.add(bl.tile(3,1,C.REDDISH_BROWN),(x-1,5,1+2/3))
    # Rolling banks climb around the home, not a separate conventional roof.
    slope((0,4,2/3),(4,14,4+2/3),C.GREEN,bl.Direction.RIGHT)
    slope((20,4,2/3),(24,14,4+2/3),C.GREEN,bl.Direction.LEFT)
    slope((4,14,2/3),(20,16,5+2/3),C.GREEN,bl.Direction.BACK)
    # Roof deck bridges all walls and forms the central grassy plateau.
    for x in (4,12):
        b.add(bl.plate(8,8,C.GREEN),(x,6,5+2/3))
    slope((4,5,4+2/3),(20,7,5+2/3),C.GREEN,bl.Direction.FRONT)
    for x in (4,8,12,16):
        b.add(bl.slope(4,2,1,C.GREEN),(x,7,6))
        b.add(bl.slope(4,2,1,C.GREEN),(x,12,6),rotation=bl.Rotation.DEG_180)
    box((4,9,6),(20,12,7),C.GREEN)
    slope((2,6,4+2/3),(4,14,5+2/3),C.GREEN,bl.Direction.RIGHT)
    slope((20,6,4+2/3),(22,14,5+2/3),C.GREEN,bl.Direction.LEFT)
    # Small patches of low turf break up the studded hilltop.
    for x,y in [(5,9),(8,10),(11,9),(18,10)]:
        b.add(bl.tile(2,2,C.GREEN),(x,y,7))
    # A squat brick chimney rises straight through the turf.
    for z in (7,8):
        for y in (10,11):
            add('98283',C.DARK_RED,15,y,z)
    b.add(bl.plate(4,4,C.DARK_BLUISH_GRAY),(14,9,9),name='chimney_cap')
    for x,y,w,d in [(14,9,4,1),(14,12,4,1),(14,10,1,2),(17,10,1,2)]:
        el=bl.tile(w,d,C.DARK_BLUISH_GRAY) if w!=1 else bl.tile(2,1,C.DARK_BLUISH_GRAY)
        b.add(el,(x,y,9+1/3),rotation=bl.Rotation.DEG_90 if w==1 else bl.Rotation.DEG_0)
    b.add(bl.tile(2,2,C.BLACK),(15,10,9+1/3),name='chimney_dark_flue')
    # A winding flagstone path and flower borders.
    for x,y in [(10,0),(12,0),(11,2),(13,2)]:
        b.add(bl.tile(2,2,C.DARK_TAN),(x,y,1/3))
    for i,(x,y) in enumerate([(8,0),(15,0),(8,2),(16,2),(7,4),(17,4)]):
        z=1/3 if y<4 else 2/3
        p=add('24866',C.DARK_GREEN,x,y,z)
        f=bl.Element('24866',[C.YELLOW,C.WHITE,C.BRIGHT_PINK,C.LAVENDER,C.RED,C.YELLOW][i])
        b.stack(f,on=p,name='flower_'+str(i))
    return b

def run_tests():
    b=create_build()
    tests=TestContext(b)
    tests.check_no_floating()
    tests.check_no_collisions()
    tests.check_connected(expected_components=1)
    tests.check('At most 400 parts',b.brick_count<=400,str(b.brick_count))
    tests.check('Round green entry',b.named('round_green_door').content.color==C.DARK_GREEN)
    tests.check('Two round windows',sum(n.startswith('round_window_') for n in b.names)==2)
    tests.check('Six flowers border the path',sum(n.startswith('flower_') for n in b.names)==6)
    tests.check('Chimney above grass roof',b.named('chimney_cap').center.z>9)
    return tests.report()
