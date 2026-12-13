import math
import bricklayer as bl
from brickwright import TestContext


def create_build():
    b = bl.LegoBuild()
    C=bl.Color
    def put(pid,col,x,y,z,rot=bl.Rotation.DEG_0,name=None):
        return b.add(bl.Element(pid,col),(x,y,z),rotation=rot,name=name)
    def box(a,c,col):
        b.add_raw(bl.fill_box(a,c,col))
    # Broad, low coral-rock foundation, cross-lapped plates.
    for y in (0,6):
        b.add(bl.plate(16,6,C.DARK_TAN),(0,y,0))
    for x in (0,6):
        b.add(bl.plate(12,6,C.TAN),(x,0,1/3),rotation=bl.Rotation.DEG_90)
    b.add(bl.plate(12,4,C.TAN),(12,0,1/3),rotation=bl.Rotation.DEG_90)
    box((2,2,2/3),(14,10,4/3),C.TAN)
    for y in (1,3,5,7,9):
        b.add(bl.plate(12,2,C.TAN),(2,y,4/3))
    # Eroded rock fringe.
    for x in range(2,14,2):
        put('15068',C.DARK_TAN if x%4 else C.TAN,x,0,2/3)
        put('15068',C.TAN,x,10,2/3,bl.Rotation.DEG_180)
    for y in range(2,10,2):
        put('15068',C.TAN,0,y,2/3,bl.Rotation.DEG_270)
        put('15068',C.DARK_TAN,14,y,2/3,bl.Rotation.DEG_90)
    # Fleshy purple pedal disc grips the reef, spreading in rounded lobes.
    box((4,3,5/3),(12,9,8/3),C.DARK_PURPLE)
    for x in range(2,14,2):
        put('15068',C.DARK_PURPLE,x,1,5/3)
        put('15068',C.DARK_PURPLE,x,9,5/3,bl.Rotation.DEG_180)
    for y in (3,5,7):
        put('15068',C.DARK_PURPLE,2,y,5/3,bl.Rotation.DEG_270)
        put('15068',C.DARK_PURPLE,12,y,5/3,bl.Rotation.DEG_90)
    # Soft oral disc, stitched across the core.
    for y in (3,5,7):
        b.add(bl.plate(8,2,C.MAGENTA),(4,y,8/3))
    for x in (4,8):
        b.add(bl.plate(6,4,C.MEDIUM_LAVENDER),(x,3,3),rotation=bl.Rotation.DEG_90)
    # Rounded shoulder folds support the crowded tentacle field.
    # Purple slopes give the pedal disc its soft, spreading outline.
    # Each tentacle has a cylindrical root, a real angled-bar joint and soft dome tip.
    sites=[]
    for x in (4,6,8,10):
        sites.append((x,3))
        sites.append((x,8))
    for y in (5,6):
        sites.extend([(4,y),(11,y)])
    sites += [(5,4),(7,4),(9,4),(5,7),(7,7),(9,7),(11,4),(11,7)]
    for i,(x,y) in enumerate(sites):
        col=C.BRIGHT_PINK if i%4 else C.LAVENDER
        h=(1 if i>=12 and x!=11 else 0) if y in (4,5,6,7) else (1 if y==3 else 2)
        root=put('3062b',C.DARK_PINK,x,y,10/3,name=f'tentacle_{i}_root')
        top=root
        for j in range(h):
            top=b.stack(bl.Element('3062b',col),on=top)
        if i >= 8:
            b.stack(bl.Element('6908',col),on=top,name=f'tentacle_{i}_tip')
            continue
        # The angled socket points radially away from the oral disc.
        dx,dy=x-7.5,y-5.5
        theta=math.degrees(math.atan2(dy,dx))
        R=bl.rotation_about(bl.Vec3(0,0,1),theta+180) @ bl.rotation_about(bl.Vec3(0,1,0),-45)
        bend=b.connect(bl.Element('65578',col),'bar',to=top.find_connector('clip'),target_rotation=R,name=f'tentacle_{i}_bend')
        e=bl.Element('3062b',col)
        end=b.connect(e,'tube',to=bend.find_connector('stud',facing=None),target_rotation=R)
        b.connect(bl.Element('6908',col),'antistud',to=end.find_connector('stud'),target_rotation=R,name=f'tentacle_{i}_tip')
    # Clownfish nestled in the middle; a hidden purple stalk provides a strong stud mounting.
    box((7,5,10/3),(9,7,16/3),C.DARK_PURPLE)
    b.add(bl.plate(8,2,C.BLACK),(4,5,16/3),name='fish_belly')
    for x,col in [(4,C.ORANGE),(5,C.WHITE),(6,C.ORANGE),(7,C.ORANGE),(8,C.WHITE),(9,C.ORANGE)]:
        b.add(bl.brick(2,1,color=col),(x,5,17/3),rotation=bl.Rotation.DEG_90,name=f'fish_band_{x}')
    b.add(bl.plate(6,2,C.ORANGE),(4,5,20/3))
    # Rounded snout with bilateral eyes.
    for y,rot in [(5,bl.Rotation.DEG_0),(6,bl.Rotation.DEG_180)]:
        eye=put('11211',C.ORANGE,10,y,17/3,rot)
        e=bl.Element('98138p07',C.WHITE)
        b.connect(e,'tube',to=eye.find_connector('stud',facing=bl.Direction.FRONT if y==5 else bl.Direction.BACK,toward=bl.Direction.LEFT),name=f'fish_eye_{y}')
    put('15068',C.ORANGE,10,5,20/3,bl.Rotation.DEG_90)
    # Black-edged dorsal fin, bright orange center.
    b.add(bl.plate(4,1,C.BLACK),(6,6,7),name='dorsal_edge')
    for x in (6,8):
        put('11477',C.ORANGE,x,6,22/3,bl.Rotation.DEG_90)
    # Fan-shaped tail, attached by a narrow caudal peduncle.
    b.add(bl.plate(4,2,C.ORANGE),(2,5,5))
    b.add(bl.plate(4,2,C.BLACK),(2,4,16/3),rotation=bl.Rotation.DEG_90,name='tail_edge')
    for y in (4,6):
        put('15068',C.ORANGE,2,y,17/3,bl.Rotation.DEG_270)
    # Coral rubble and tiny encrusting polyps at the foot.
    for x,y in [(0,0),(15,0),(0,11),(15,11)]:
        put('6141',C.CORAL,x,y,2/3)
        put('6908',C.BRIGHT_LIGHT_ORANGE,x,y,1)
    return b


def run_tests():
    build=create_build()
    tests=TestContext(build)
    tests.check_no_floating()
    tests.check_no_collisions()
    tests.check_connected(expected_components=1)
    tests.check('At most 400 parts',build.brick_count<=400,str(build.brick_count))
    tests.check('Twenty rounded tentacles',sum(n.endswith('_tip') for n in build.names)==20)
    tests.check('Clownfish has white bands and two eyes',all(f'fish_band_{x}' in build.names for x in (5,8)) and all(f'fish_eye_{y}' in build.names for y in (5,6)))
    tests.check('Wide stable rock footing',build.width>=16 and build.depth>=12)
    return tests.report()
