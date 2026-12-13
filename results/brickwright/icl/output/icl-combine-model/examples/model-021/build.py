import bricklayer as bl
from brickwright import TestContext

C=bl.Color

def create_build():
    b=bl.LegoBuild()
    def add(pid,c,x,y,z,r=bl.Rotation.DEG_0,name=None):
        return b.add(bl.Element(pid,c),(x,y,z),r,name=name)
    # Studded diorama foundation; overlapping sleepers and rock plates lock the quarters.
    for x in (-16,0):
        for y in (-8,8):
            b.add(bl.plate(16,16,C.DARK_BLUISH_GRAY),(x,y,0))
    for y in range(-6,23,4):
        b.add(bl.plate(8,2,C.REDDISH_BROWN),(-4,y,1/3))
    for x in (-3,2):
        for y in (-6,2,10,18):
            b.add(bl.tile(8,1,C.LIGHT_BLUISH_GRAY),(x,y,2/3),bl.Rotation.DEG_90)
    for x in (-12,8):
        b.add(bl.plate(4,4,C.DARK_BLUISH_GRAY),(x,6,1/3))
    # Six splayed, rigidly laminated walking legs. Each overlapping stair is a full stud joint.
    for side in (-1,1):
        for k,y in enumerate((5,11,17)):
            for j in range(8):
                x=12-j if side==1 else -14+j
                add('3003',C.BLACK,x,y,1/3+j,name=f'leg_{side}_{k}_{j}')
            x=2 if side==1 else -8
            b.add(bl.plate(6,2,C.BLACK),(x,y,25/3),name=f'hip_{side}_{k}')
            # Broad pointed toe and sculpted shin surfaces.
            x=13 if side==1 else -14
            b.add(bl.slope(1,2,1,C.BLACK),(x,y,4/3))
    # The front pair reach well ahead of the locomotive.
    for x in (-6,4):
        for j in range(8):
            add('3003',C.BLACK,x,-6+j,1/3+j,name=f'front_leg_{x}_{j}')
        b.add(bl.plate(4,2,C.BLACK),(x,1,25/3),bl.Rotation.DEG_90)
    # Red underframe and a black perimeter running board.
    for y in (2,10):
        b.add(bl.plate(8,8,C.BLACK),(-4,y,26/3))
    for y in (2,6,10,14):
        b.add(bl.plate(8,4,C.RED),(-4,y,9))
    # Deep transverse bearers unite the two deck sections.
    for x in (-3,1):
        b.add(bl.brick(8,2,1,C.RED),(x,6,28/3),bl.Rotation.DEG_90)
    # Wheel mounting bricks face outward from the deck, with suspended round driving wheels.
    for side in (-1,1):
        for y in (6,10,14):
            x=3 if side==1 else -4
            mount=add('11211',C.BLACK,x,y,17/3,bl.Rotation.DEG_90 if side==1 else bl.Rotation.DEG_270)
            b.add(bl.brick(2,1,1,C.BLACK),(x,y,20/3),bl.Rotation.DEG_90)
            for z in (23/3,8):
                b.add(bl.plate(2,1,C.BLACK),(x,y,z),bl.Rotation.DEG_90)
            if y==14:
                b.add(bl.plate(2,1,C.BLACK),(x,y,25/3),bl.Rotation.DEG_90)
            wheel=bl.Element('60474',C.RED)
            target=mount.find_connector('stud',facing=bl.Direction.LEFT if side==1 else bl.Direction.RIGHT,toward=bl.Direction.FRONT)
            source=wheel.find_connector('antistud',toward=bl.Position(-0.5,-0.5,0))
            w=b.connect(wheel,source,to=target,name=f'wheel_{side}_{y}')

    # Full upper floor ties all boiler sections and the cab to the bearers.
    for y in (2,4,14,16):
        b.add(bl.brick(8,2,1,C.RED),(-4,y,28/3))
    for y in (2,10):
        b.add(bl.plate(8,8,C.RED),(-4,y,31/3))
    # Boiler: red barrel flanks, black bands, curved shoulder slopes.
    for y in (2,4,6,8,10):
        col=C.BLACK if y in (2,10) else C.RED
        b.add(bl.brick(6,2,1,col),(-3,y,32/3))
        if y==2:
            b.add(bl.brick(6,1,1,col),(-3,3,35/3))
            for x in (-3,2):
                b.add(bl.brick(1,1,1,col),(x,2,35/3))
        else:
            b.add(bl.brick(6,2,1,col),(-3,y,35/3))
        for x,rot in ((-3,bl.Rotation.DEG_270),(1,bl.Rotation.DEG_90)):
            b.add(bl.slope(2,2,1,col),(x,y,38/3),rot)
        b.add(bl.brick(2,2,1,col),(-1,y,38/3))
        b.add(bl.plate(2,2,col),(-1,y,41/3))
    # Tall red cab, open black window apertures, and overhanging roof.
    for x in (-4,3):
        b.add(bl.brick(6,1,1,C.RED),(x,12,32/3),bl.Rotation.DEG_90)
        for y in (12,17):
            b.add(bl.brick(1,1,3,C.RED),(x,y,35/3))
        b.add(bl.brick(6,1,1,C.RED),(x,12,44/3),bl.Rotation.DEG_90)
    for z in (32/3,35/3,38/3,41/3):
        b.add(bl.brick(6,1,1,C.RED),(-3,17,z))
    for y in (11,15):
        b.add(bl.plate(8,4,C.BLACK),(-4,y,47/3))
    b.add(bl.plate(6,4,C.BLACK),(-3,13,16))
    # Smokestack and irregular connected billows of black smoke.
    add('3941',C.BLACK,-1,4,14)
    add('3941',C.BLACK,-1,4,15)
    add('4032a',C.BLACK,-1,4,16)
    add('3941',C.BLACK,-1,4,49/3)
    add('3941',C.BLACK,-1,4,52/3)
    add('6222',C.BLACK,-2,3,55/3)
    add('6222',C.BLACK,-1,4,58/3)
    add('6222',C.BLACK,0,5,61/3)
    add('3941',C.BLACK,1,6,64/3)
    add('4032a',C.BLACK,1,6,67/3)
    # Brass steam dome behind the stack.
    add('3941',C.PEARL_GOLD,-1,8,14)
    add('98100',C.PEARL_GOLD,-1,8,15)
    # Front SNOT mount for the pale mask.
    mount=add('30414',C.BLACK,-2,2,35/3)
    face=bl.LegoBuild()
    face.add(bl.plate(8,8,C.LIGHT_BLUISH_GRAY),(-4,-4,0))
    face.add(bl.plate(6,6,C.WHITE),(-3,-3,1/3))
    for x in (-4,3):
        face.add(bl.tile(4,1,C.WHITE),(x,-2,1/3),bl.Rotation.DEG_90)
    for y in (-4,3):
        face.add(bl.tile(4,1,C.WHITE),(-2,y,1/3))
    for x in (-3,1):
        face.add(bl.plate(2,2,C.BLACK),(x,1,2/3))
        face.add(bl.Element('3024',C.RED),(x,2,1))
    face.add(bl.tile(6,2,C.BLACK),(-3,-2,2/3))
    face.add(bl.plate(6,1,C.BLACK),(-3,0,2/3))
    face.add(bl.plate(6,1,C.BLACK),(-3,-3,2/3))
    for x in range(-3,3):
        face.add(bl.Element('49668',C.WHITE),(x,0,1))
        face.add(bl.Element('49668',C.WHITE),(x,-3,1),bl.Rotation.DEG_180)
    face.add(bl.slope(2,2,1,C.LIGHT_BLUISH_GRAY),(-1,1,2/3))
    source=face.find_connector('antistud',toward=bl.Position(0.5,0.5,0))
    b.connect(face,source,to=mount.find_connector('stud',facing=bl.Direction.FRONT,toward=bl.Position(0.5,1,12)),target_rotation=bl.rotation_about(bl.Vec3(1,0,0),90),name='grinning_face')
    return b


def run_tests():
    b=create_build()
    tests=TestContext(b)
    tests.check_no_floating()
    tests.check_no_collisions()
    tests.check_connected(expected_components=1)
    tests.check('part limit',b.brick_count<=400,str(b.brick_count))
    tests.check('eight legs',sum(n.startswith('leg_') and n.endswith('_0') for n in b.names)+sum(n.startswith('front_leg_') and n.endswith('_0') for n in b.names)==8)
    wheels=[p for n,p in b.names.items() if n.startswith('wheel_')]
    tests.check('six suspended wheels',len(wheels)==6 and all(p.bounding_box[0].z>2 for p in wheels),'All six wheels clear the rails by over one brick.')
    feet=[p for n,p in b.names.items() if (n.startswith('leg_') or n.startswith('front_leg_')) and n.endswith('_0')]
    tests.check('wide stable eight-foot stance',len(feet)==8 and all(abs(p.bounding_box[0].z-1/3)<0.01 for p in feet) and min(p.center.x for p in feet)<-10 and max(p.center.x for p in feet)>10)
    tests.check('two forward reaching legs',all(b.named(f'front_leg_{x}_0').center.y < b.named(f'front_leg_{x}_7').center.y-6 for x in (-6,4)))
    return tests.report()
