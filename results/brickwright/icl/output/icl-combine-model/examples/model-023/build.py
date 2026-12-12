import bricklayer as bl
from brickwright import TestContext

C=bl.Color

def create_build():
    b=bl.LegoBuild()
    def part(pid,col,x,y,z,name=None,rot=bl.Rotation.DEG_0):
        return b.add(bl.Element(pid,col),(x,y,z),rotation=rot,name=name)
    # One broad, low green runner makes the toddler toy a stable single assembly.
    part('3027',C.GREEN,0,0,0,'base_long')
    part('3036',C.GREEN,16,0,0,'base_short')
    for x in (0,14):
        part('3036',C.GREEN,x,0,1/3)
    b.add(bl.plate(6,6,C.GREEN),(8,0,1/3))
    b.add(bl.plate(6,2,C.GREEN),(22,0,1/3),rotation=bl.Rotation.DEG_90)
    # Red vehicle chassis, with a visible gap over the continuous green runner.
    for x,w in ((0,14),(17,6)):
        b.add(bl.fill_box((0,0,0),(w,4,1),C.RED),(x,1,2/3),name='engine_chassis' if x==0 else 'wagon_chassis')
    # Black decorative wheels are stud-mounted, not rolling axles.
    for i,x in enumerate((2,7,12,18,22)):
        for side,y,rot,facing in (('near',0,bl.Rotation.DEG_0,bl.Direction.FRONT),('far',5,bl.Rotation.DEG_180,bl.Direction.BACK)):
            mount=part('11211',C.RED,x-1,y,2/3,rot=rot)
            stud=mount.find_connector('stud',facing=facing,toward=(x,y,1))
            spacer=bl.Element('3024',C.RED)
            s=b.connect(spacer,spacer.find_connector('antistud'),to=stud)
            wheel=bl.Element('43898',C.BLACK)
            p=b.connect(wheel,wheel.find_connector('antistud'),to=s.find_connector('stud'),name=f'wheel_{side}_{i}')
            hub=bl.Element('98138',C.YELLOW)
            b.connect(hub,hub.find_connector('antistud'),to=p.find_connector('stud'),name=f'hub_{side}_{i}')
    # Rounded stacked boiler blocks evoke turned wooden cylinders.
    for x in (2,6):
        for k in range(3):
            part('6222',C.RED,x,1,5/3+k,name=f'boiler_{x}_{k}')
    # A broad collar and a tall two-stud smokestack.
    part('4032a',C.YELLOW,3,2,14/3,'chimney_collar')
    for k in range(2):
        part('3941',C.YELLOW,3,2,5+k,name=f'chimney_{k}')
    part('4150',C.BLACK,3,2,7,'chimney_cap')
    part('4032a',C.BLUE,7,2,14/3,'steam_dome')
    part('4150',C.BLUE,7,2,5)
    # Square blue cab, with deliberately simple square yellow window blocks.
    for k in range(4):
        if k<2:
            for y in (1,3):
                part('3001',C.BLUE,10,y,5/3+k)
        else:
            part('3001',C.BLUE,10,2,5/3+k)
            for y in (1,4):
                b.add(bl.brick(1,1,color=C.BLUE),(10,y,5/3+k))
                b.add(bl.brick(2,1,color=C.YELLOW),(11,y,5/3+k),name=f'window_{y}_{k}')
                b.add(bl.brick(1,1,color=C.BLUE),(13,y,5/3+k))
    # Low, oversized red roof overhang.
    part('3958',C.RED,9,0,17/3,'cab_roof')
    # Little wagon: a yellow block body and chunky colored cargo.
    for k in range(2):
        for y in (1,3):
            part('2456',C.YELLOW,17,y,5/3+k)
    for y in (1,3):
        part('3795',C.RED,17,y,11/3)
    part('3003',C.BLUE,18,2,4,'cargo_blue')
    part('3003',C.GREEN,20,2,4,'cargo_green')
    return b


def run_tests():
    b=create_build()
    tests=TestContext(b)
    tests.check_no_floating()
    tests.check_no_collisions()
    tests.check_connected(expected_components=1)
    tests.check('At most 400 parts',b.brick_count<=400,str(b.brick_count))
    tests.check('Ten decorative wheels',sum(n.startswith('wheel_') for n in b.names)==10)
    tests.check('Two vehicles on shared low base',all(n in b.names for n in ('engine_chassis','wagon_chassis','base_long','base_short')))
    tests.check('Stacked boiler and chimney',all(n in b.names for n in ('boiler_2_0','boiler_6_2','chimney_0','chimney_1','cab_roof')))
    tests.check('Four bold toy colors',all(any(e.color==c for e in b.list_elements()) for c in (C.RED,C.YELLOW,C.BLUE,C.GREEN)))
    return tests.report()
