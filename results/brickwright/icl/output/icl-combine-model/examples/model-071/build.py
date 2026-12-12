import bricklayer as bl
from brickwright import TestContext


def create_build():
    b = bl.LegoBuild()
    C = bl.Color
    def add(pid, color, x,y,z, name=None, rotation=bl.Rotation.DEG_0):
        return b.add(bl.Element(pid,color),(x,y,z),rotation,name=name)
    def box(x,y,z,w,d,h,color,name=None):
        return b.add_raw(bl.fill_box((x,y,z),(x+w,y+d,z+h),color), name=name)
    # Broad, interlocked display plinth prevents the tall rider from tipping.
    for x in (0,16):
        add('91405',C.DARK_BLUISH_GRAY,x,0,0)
    for x in (0,8,16,24):
        b.add(bl.plate(8,6,C.SAND_BLUE),(x,0,1/3))
        b.add(bl.plate(8,6,C.SAND_BLUE),(x,6,1/3))
    b.add(bl.plate(8,4,C.SAND_BLUE),(12,12,1/3))
    b.add(bl.plate(12,4,C.SAND_BLUE),(0,12,1/3))
    b.add(bl.plate(12,4,C.SAND_BLUE),(20,12,1/3))
    # Wheel tracks are tiled; discreet transparent supports carry the frame.
    for x in range(0,32,4):
        for y in (4,6):
            b.add(bl.tile(4,2,C.LIGHT_BLUISH_GRAY),(x,y,2/3))
    # Spoked wheels, real through-axles, and paired fork bearings.
    for x in (7,23):
        for y in (3,8):
            box(x-1,y,2/3,2,1,4,C.TRANS_CLEAR)
            add('3700',C.DARK_TURQUOISE,x-1,y,14/3,name=f'bearing_{x}_{y}')
        b.add_raw(bl.Element('3706',C.LIGHT_BLUISH_GRAY),bl.Pose(bl.Rotation.DEG_90.matrix,bl.Position(x,6,5.25)),name=f'axle_{x}')
        b.add_raw(bl.Element('2903c01',C.LIGHT_BLUISH_GRAY),bl.Pose(translation=bl.Position(x,6,5.25)),name=f'wheel_{x}')
    # Thin bicycle tubing on each side of the wheels.
    for y in (3,8):
        b.add(bl.plate(8,1,C.DARK_TURQUOISE),(7,y,17/3))
        b.add(bl.plate(8,1,C.DARK_TURQUOISE),(15,y,17/3))
        box(12,y,6,1,1,3,C.DARK_TURQUOISE)
        box(12,y,28/3,1,1,2/3,C.DARK_TURQUOISE)
        box(22,y,6,1,1,5,C.DARK_TURQUOISE)
        b.add(bl.plate(10,1,C.DARK_TURQUOISE),(12,y,9))
    # Cross members: crank, saddle and handlebar. They also brace the two sides.
    b.add(bl.plate(6,2,C.DARK_TURQUOISE),(13,3,6),bl.Rotation.DEG_90)
    b.add(bl.plate(8,2,C.BLACK),(12,2,10),bl.Rotation.DEG_90,name='saddle')
    b.add(bl.plate(6,1,C.LIGHT_BLUISH_GRAY),(22,3,11),bl.Rotation.DEG_90,name='handlebar')
    # Slender diagonal frame tubes establish the bicycle's diamond silhouette.
    for y, facing in ((3,bl.Direction.FRONT),(8,bl.Direction.BACK)):
        for x,angle in ((18,43),):
            mount=add('87087',C.DARK_TURQUOISE,x,y,6,
                      rotation=bl.Rotation.DEG_0 if y==3 else bl.Rotation.DEG_180)
            tube=bl.tile(6,1,C.DARK_TURQUOISE)
            orientation=bl.rotation_about(bl.Vec3(0,1,0),-angle) @ bl.rotation_about(bl.Vec3(1,0,0),90 if y==3 else -90)
            b.connect(tube,tube.find_connector('antistud',toward=bl.Direction.RIGHT),
                      to=mount.find_connector('stud',facing=facing),target_rotation=orientation)
    for y in (3,8):
        b.add(bl.tile(2,1,C.BLACK),(22,y,34/3))
    # Orange webbed feet on opposite pedals and bent legs.
    for y in (2,9):
        b.add(bl.plate(3,2,C.BLACK),(14,y,19/3))
        b.add(bl.plate(3,2,C.BRIGHT_LIGHT_ORANGE),(14,y,20/3),name=f'foot_{y}')
        box(14,y,7,1,1,2,C.ORANGE)
        b.add(bl.plate(3,1,C.ORANGE),(12,y,9))
        box(12,y,28/3,1,1,2/3,C.ORANGE)
    # Pelican pear-shaped body seated on the saddle.
    b.add(bl.plate(6,6,C.WHITE),(9,3,31/3),name='belly')
    box(9,3,32/3,6,6,2,C.WHITE)
    b.add(bl.plate(6,6,C.WHITE),(10,3,38/3))
    b.add(bl.plate(1,1,C.WHITE),(9,3,38/3))
    b.add(bl.plate(1,1,C.WHITE),(9,8,38/3))
    box(9,4,13,6,4,2,C.WHITE)
    # Curved shoulders and two layered wings.
    for y,rot in ((2,bl.Rotation.DEG_0),(8,bl.Rotation.DEG_180)):
        for x in (9,11,13):
            b.add(bl.slope(2,2,1,C.WHITE),(x,y,13),rot)
    for x in (9,11,13):
        b.add(bl.slope(2,2,1,C.WHITE),(x,4,15))
        b.add(bl.slope(2,2,1,C.WHITE),(x,6,15),bl.Rotation.DEG_180)
    # A fan of dark-tipped tail feathers projects behind the rider.
    for y in (4,5,6,7):
        b.add(bl.plate(4,1,C.WHITE),(6,y,38/3))
        b.add(bl.tile(2,1,C.BLACK),(6,y,13))
    # Long rising neck with a forward crook, distinctive to a pelican.
    box(15,4,13,2,4,1,C.WHITE)
    box(15,4,15,2,4,1,C.WHITE)
    box(15,5,14,2,2,1,C.WHITE)
    for y,facing in ((4,bl.Direction.FRONT),(7,bl.Direction.BACK)):
        box(15,y,14,1,1,1,C.WHITE)
        shoulder=add('87087',C.WHITE,16,y,14,rotation=bl.Rotation.DEG_0 if y==4 else bl.Rotation.DEG_180)
        wing=bl.tile(6,2,C.WHITE)
        orient=bl.rotation_about(bl.Vec3(0,1,0),30) @ bl.rotation_about(bl.Vec3(1,0,0),90 if y==4 else -90)
        b.connect(wing,wing.find_connector('antistud',toward=bl.Direction.RIGHT),
                  to=shoulder.find_connector('stud',facing=facing),target_rotation=orient,name=f'steering_wing_{y}')
    box(15,4,16,2,4,3,C.WHITE)
    b.add(bl.plate(4,4,C.WHITE),(14,4,19))
    box(15,4,58/3,3,4,1,C.WHITE)
    # Large head with side-mounted round eyes.
    for y in (4,7):
        p=add('87087',C.WHITE,17,y,61/3,rotation=bl.Rotation.DEG_0 if y==4 else bl.Rotation.DEG_180)
        eye=bl.Element('98138',C.BLACK)
        b.connect(eye,eye.find_connector('antistud'),to=p.find_connector('stud',facing=bl.Direction.FRONT if y==4 else bl.Direction.BACK),name=f'eye_{y}')
    box(15,5,61/3,2,2,1,C.WHITE)
    box(15,4,61/3,2,1,1,C.WHITE)
    box(15,7,61/3,2,1,1,C.WHITE)
    b.add(bl.plate(4,4,C.WHITE),(14,4,64/3))
    # Oversized long bill and deep golden throat pouch.
    b.add(bl.plate(10,2,C.BRIGHT_LIGHT_ORANGE),(17,5,61/3),name='long_bill')
    b.add(bl.plate(8,2,C.ORANGE),(18,5,20))
    box(18,5,18,3,2,2,C.BRIGHT_LIGHT_ORANGE,name='throat_pouch')
    b.add(bl.slope(2,3,1,C.BRIGHT_LIGHT_ORANGE),(21,5,19),bl.Rotation.DEG_270)
    b.add(bl.tile(6,2,C.YELLOW),(19,5,62/3))
    b.add(bl.tile(2,2,C.BRIGHT_LIGHT_ORANGE),(25,5,62/3))
    return b


def run_tests():
    build=create_build()
    tests=TestContext(build)
    tests.check_no_floating()
    tests.check_no_collisions()
    tests.check_connected(expected_components=1)
    tests.check('part budget',build.brick_count<=400,f'{build.brick_count} / 400')
    tests.check('two bicycle wheels',sum(p.content.ldraw_id=='2903c01' for p in build.flattened_placements)==2)
    tests.check('pelican bill is long',build.named('long_bill').width>=10)
    tests.check('wide stability base',build.width>=32 and build.depth>=12)
    return tests.report()
