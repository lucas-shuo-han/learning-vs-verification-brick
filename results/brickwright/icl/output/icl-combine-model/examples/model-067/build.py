import math
import bricklayer as bl
from brickwright import TestContext
C=bl.Color

def shark():
    s=bl.LegoBuild()
    # White lower jaw and belly; nose faces -Y.
    # belly spine
    s.add(bl.plate(6,2,C.WHITE),(-1,-4,0),rotation=bl.Rotation.DEG_90,name='belly')
    s.add(bl.brick(2,2,color=C.LIGHT_BLUISH_GRAY),(-1,0,1/3))
    s.add(bl.brick(2,1,color=C.DARK_BLUISH_GRAY),(-1,-1,1/3))
    # Dark opening, backed by the throat, under overhanging upper snout.
    s.add(bl.tile(2,2,C.DARK_RED),(-1,-3,1/3))
    s.add(bl.plate(4,2,C.LIGHT_BLUISH_GRAY),(-1,-4,4/3),rotation=bl.Rotation.DEG_90)
    for x in [-1,0]:
        s.add(bl.Element('15070',C.WHITE),(x,-4,5/3))
        s.add(bl.Element('50950',C.LIGHT_BLUISH_GRAY),(x,-4,2))
    s.add(bl.plate(2,2,C.LIGHT_BLUISH_GRAY),(-1,0,4/3))
    s.add(bl.slope(1,2,2,C.DARK_BLUISH_GRAY),(0,0,2),rotation=bl.Rotation.DEG_180)
    # Two swept pectoral fins, and a forked tail.
    for x,r in [(-1,bl.Rotation.DEG_270),(0,bl.Rotation.DEG_90)]:
        s.add(bl.Element('49668',C.LIGHT_BLUISH_GRAY),(x,0,5/3),rotation=r)
    s.add(bl.plate(4,1,C.LIGHT_BLUISH_GRAY),(-1,1,-1/3),rotation=bl.Rotation.DEG_90)
    for x,r in [(-1,bl.Rotation.DEG_270),(0,bl.Rotation.DEG_90)]:
        s.add(bl.Element('49668',C.DARK_BLUISH_GRAY),(x,4,2/3),rotation=r)
    s.add(bl.plate(2,1,C.LIGHT_BLUISH_GRAY),(-1,4,1/3))
    # Black eyes on side studs.
    for x,r in [(-1,bl.Rotation.DEG_270),(0,bl.Rotation.DEG_90)]:
        eye=s.add(bl.Element('87087',C.LIGHT_BLUISH_GRAY),(x,-1,5/3),rotation=r)
        disk=bl.Element('98138',C.BLACK)
        s.connect(disk,'antistud',to=eye.find_connector('stud',facing=bl.Direction.RIGHT if x==-1 else bl.Direction.LEFT))
    s.add(bl.Element('22890',C.DARK_BLUISH_GRAY),(-1,3,0),rotation=bl.Rotation.DEG_90,name='ball')
    return s

def wind_layer(d,idx):
    m=bl.LegoBuild()
    m.add_raw(bl.Element('3679',C.DARK_BLUISH_GRAY),name='pivot')
    color=C.DARK_BLUISH_GRAY if idx%3==0 else C.LIGHT_BLUISH_GRAY
    pid={2:'4032a',4:'60474',6:'11213',8:'74611'}[d]
    m.add(bl.Element(pid,color),(-d//2,-d//2,0))
    if d>=6:
        m.add(bl.Element('6222',color),(-2,-2,1/3))
    else:
        m.add(bl.brick(2,2,color=color),(-1,-1,1/3))
    if d>=4:
        # Tangential, swept bands circling the column.
        for r in range(4):
            piece=bl.LegoBuild()
            piece.add(bl.plate(d-2,1,color),(-d//2+1,-d//2,1/3))
            piece.add(bl.Element('11477',C.SAND_BLUE if idx%4==0 else color),(-d//2,-d//2,2/3),rotation=bl.Rotation.DEG_90)
            m.add_raw(piece,bl.Pose(bl.Rotation(r).matrix))
    m.add(bl.Element('3680',C.DARK_BLUISH_GRAY),(-1,-1,4/3),name='next')
    if idx in (3,6,9):
        # An outward-reaching socket, embedded in the wind band.
        m.add(bl.plate(3,1,C.DARK_BLUISH_GRAY),(0,-d//2-2,2/3),rotation=bl.Rotation.DEG_90)
        m.add(bl.Element('14418',C.DARK_BLUISH_GRAY),(0,-d//2-2,1),rotation=bl.Rotation.DEG_270,name='shark_socket')
    return m

def create_build():
    b=bl.LegoBuild()
    b.add(bl.Element('91405',C.DARK_BLUE),(-8,-8,0),name='water')
    # Interlocking concentric streaks of surf and foam.
    spots=set()
    for radius,n in [(3,16),(5,24),(7,30)]:
        for i in range(n):
            a=i*math.tau/n+radius*.22
            x=round(radius*math.cos(a));y=round(radius*math.sin(a))
            if (x,y) in spots or (abs(x)<3 and abs(y)<3):continue
            spots.add((x,y))
            b.add(bl.Element('6141',C.WHITE if i%4==0 else (C.TRANS_LIGHT_BLUE if i%2 else C.MEDIUM_AZURE)),(x,y,1/3))
    b.add(bl.Element('60474',C.TRANS_LIGHT_BLUE),(-2,-2,1/3))
    b.add(bl.Element('3941',C.DARK_BLUISH_GRAY),(-1,-1,2/3),name='tip')
    base=b.add(bl.Element('3680',C.DARK_BLUISH_GRAY),(-1,-1,5/3))
    prev=base
    ds=[2,2,4,4,4,6,6,6,8,8,8,8]
    for i,d in enumerate(ds):
        layer=wind_layer(d,i)
        target=prev.find_connector('turntable_socket')
        p=b.connect(layer,layer.find_connector('turntable_pin'),to=target,mounting=bl.Mounting(angle=22),name='wind_%02d'%i)
        if i in (3,6,9):
            fish=shark()
            socket=b.named(['wind_%02d'%i,'shark_socket']).find_connector('towball_socket')
            # Local shark tail ball lies behind the head; pitch and roll vary.
            yaw=math.degrees(math.atan2(socket.position.y,socket.position.x))+90
            rot=bl.rotation_about(bl.Vec3(0,0,1),yaw) @ bl.rotation_about(bl.Vec3(1,0,0),{3:20,6:-15,9:25}[i])
            b.connect(fish,fish.find_connector('towball'),to=socket,target_rotation=rot,name='shark_%d'%i)
        prev=b.named(['wind_%02d'%i,'next'])
    # Broad, lumpy storm anvil, held by a central turntable connection.
    cloud=bl.LegoBuild()
    cloud.add_raw(bl.Element('3679',C.DARK_BLUISH_GRAY))
    cloud.add(bl.plate(8,8,C.DARK_BLUISH_GRAY),(-4,-4,0))
    for x in (-8,0):
        cloud.add(bl.plate(8,6,C.DARK_BLUISH_GRAY),(x,-3,1/3))
    for x in (-6,0,6):
        for y in (-3,3):
            cloud.add(bl.Element('11213',C.DARK_BLUISH_GRAY),(x-3,y-3,2/3))
            cloud.add(bl.Element('60474',C.LIGHT_BLUISH_GRAY),(x-2,y-2,1))
            for dx in (-2,0):
                for dy in (-2,0):
                    cloud.add(bl.Element('30367c',C.LIGHT_BLUISH_GRAY),(x+dx,y+dy,4/3))
    b.connect(cloud,cloud.find_connector('turntable_pin'),to=prev.find_connector('turntable_socket'),name='storm_cloud')
    return b

def run_tests():
    b=create_build()
    t=TestContext(b)
    t.check_no_floating()
    t.check_no_collisions()
    t.check_connected(expected_components=1)
    t.check('part budget',b.brick_count<=400,str(b.brick_count))
    t.check('three sharks',sum(k.startswith('shark_') for k in b.names)==3)
    t.check('tall widening funnel',len([k for k in b.names if k.startswith('wind_')])==12)
    t.check('broad storm cap',max(b.named('storm_cloud').width,b.named('storm_cloud').depth)>=14)
    sharks=[b.named('shark_%d'%i) for i in (3,6,9)]
    t.check('sharks at three distinct heights',min(abs(a.center.z-c.center.z) for a,c in zip(sharks,sharks[1:]))>2)
    t.check('three different shark tilts',len({p.pose.rotation.entries for p in sharks})==3)
    t.check('wide load-bearing water base',b.named('water').width==16 and b.named('water').depth==16)
    return t.report()
