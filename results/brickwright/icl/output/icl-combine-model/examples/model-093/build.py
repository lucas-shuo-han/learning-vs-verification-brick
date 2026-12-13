import bricklayer as bl
from brickwright import TestContext

R=bl.Color.RED
P=bl.Color.TAN
G=bl.Color.PEARL_GOLD

def create_build():
    b=bl.LegoBuild()
    def add(pid,c,x,y,z,rot=bl.Rotation.DEG_0,name=None):
        return b.add(bl.Element(pid,c),(x,y,z),rotation=rot,name=name)
    def brick(w,d,c,x,y,z,name=None):
        return b.add(bl.brick(w,d,color=c),(x,y,z),name=name)
    def plate(w,d,c,x,y,z,name=None):
        return b.add(bl.plate(w,d,color=c),(x,y,z),name=name)
    # Wide, double-layer display footing. Upper plates bridge the seam.
    for x in (0,12):
        for y in (0,6): plate(12,6,bl.Color.DARK_TAN,x,y,0)
    for x in (0,6,12,18):
        for y in (0,6): plate(6,6,bl.Color.DARK_TAN,x,y,1/3)
    # Coiled tail: four macaroni quadrants surrounding the feet.
    for x,y,rot in [(1,1,270),(7,1,0),(7,7,90),(1,7,180)]:
        add('48092',R,x,y,2/3,bl.Rotation(rot//90),name='tail_'+str(rot))
    for x,y,w,d in [(5,1,2,1),(5,10,2,1),(1,5,1,2),(10,5,1,2)]:
        e=bl.brick(max(w,d),1,color=R)
        b.add(e,(x,y,2/3),rotation=bl.Rotation.DEG_90 if d>w else bl.Rotation.DEG_0)
    # Seam ties keep the whole display one assembly.
    for x,y in [(10,0),(19,5)]: plate(4,2,bl.Color.DARK_TAN,x,y,2/3)
    # Two feet and long narrow legs.
    for x in (4,7):
        b.add(bl.plate(3,2,color=R),(x,4,2/3),rotation=bl.Rotation.DEG_90)
        add('11477',R,x,5,1)
        for z in (1,2): brick(1,1,R,x+1,6,z)
        for dx in (0,1): add('98138',P,x+dx,4,1)
    plate(4,2,R,5,6,3,name='hips')
    brick(2,2,R,6,6,10/3)
    # Slim upright torso with stacked pale belly scutes.
    for i in range(6):
        z=13/3+i
        s=add('11211',R,6,6,z,name='belly_mount_'+str(i))
        if i==3:
            plate(6,1,R,6,7,z,name='rim_arm')
            plate(2,1,R,6,7,z+1/3)
            plate(2,1,R,6,7,z+2/3)
        else: brick(2,1,R,6,7,z)
        tile=bl.tile(2,1,color=P)
        b.connect(tile,tile.find_connector('antistud',toward=bl.Direction.RIGHT),to=s.find_connector('stud',facing=bl.Direction.FRONT,toward=bl.Direction.RIGHT),name='belly_'+str(i))
    # Neck and broad expressive head.
    plate(5,1,R,6,6,31/3,name='raised_arm')
    plate(2,1,R,6,6,32/3)
    plate(2,1,R,6,6,11)
    brick(2,1,R,6,7,31/3)
    plate(4,4,R,5,5,34/3)
    brick(4,2,R,5,6,35/3)
    eyes=add('30414',R,5,5,35/3,name='eye_mount')
    for x in (5.5,8.5):
        e=bl.Element('3024',bl.Color.WHITE)
        ep=b.connect(e,e.find_connector('antistud'),to=eyes.find_connector('stud',facing=bl.Direction.FRONT,toward=(x,5,12)),name='eye_'+str(x))
        pupil=bl.Element('98138',bl.Color.BLACK)
        b.connect(pupil,'antistud',to=ep.find_connector('stud'),name='pupil_'+str(x))
    plate(4,2,R,5,6,38/3)
    for x in (5,7): plate(2,2,R,x,6,13)
    # Projecting muzzle and cream lower jaw.
    b.add(bl.plate(4,2,color=P),(6,2,11),rotation=bl.Rotation.DEG_90,name='jaw')
    b.add(bl.plate(4,2,color=R),(6,1,34/3),rotation=bl.Rotation.DEG_90)
    for x,rot in [(6,bl.Rotation.DEG_270),(7,bl.Rotation.DEG_90)]:
        s=add('87087',R,x,2,35/3,rot)
        whip=bl.Element('88704',P)
        post=whip.find_connector('post',toward=bl.Direction.DOWN)
        side=bl.Direction.RIGHT if x==6 else bl.Direction.LEFT
        b.connect(whip,post,to=s.find_connector('stud',facing=side),name='whisker_'+str(x))
    for x in (6,7):
        add('85861',R,x,1,35/3)
        add('98138',bl.Color.BLACK,x,1,12)
    # Two small branched antlers.
    for x in (5,8):
        root=add('85861',R,x,7,40/3)
        ant=bl.Element('1613',P)
        b.connect(ant,ant.find_connector('post'),to=root.find_connector('stud'),name='antler_'+str(x))
    # Gong: solid rear pedestal carries its centre, leaving the gold rim exposed.
    plate(4,4,bl.Color.DARK_RED,14,6,2/3)
    for z in range(1,7): brick(2,2,bl.Color.DARK_RED,15,8,z)
    b.add(bl.plate(3,2,color=bl.Color.DARK_RED),(15,7,7),rotation=bl.Rotation.DEG_90)
    support=add('11211',bl.Color.DARK_RED,15,7,22/3,name='gong_support')
    disk=bl.Element('3961',G)
    gong=b.connect(disk,disk.find_connector('antistud',toward=bl.Position(-.5,-.5,0)),to=support.find_connector('stud',facing=bl.Direction.FRONT,toward=bl.Direction.RIGHT),target_rotation=bl.rotation_about(bl.Vec3(1,0,0),90),name='gong')
    hub=bl.Element('4032',G)
    hp=b.connect(hub,hub.find_connector('antistud',toward=bl.Position(-.5,-.5,0)),to=gong.find_connector('stud',toward=bl.Position(15,5,7)),target_rotation=gong.pose.rotation,name='gong_boss')
    cap=bl.Element('14769',G)
    b.connect(cap,cap.find_connector('antistud',toward=bl.Position(-.5,-.5,0)),to=hp.find_connector('stud',toward=bl.Position(15,5,7)),target_rotation=gong.pose.rotation)
    # Arms: lower hand reaches around the left rim, upper hand raises the striker.
    brick(1,1,R,11,7,23/3)
    b.add(bl.plate(3,1,color=R),(11,5,26/3),rotation=bl.Rotation.DEG_90,name='rim_hand')
    b.add(bl.plate(2,1,color=R),(12,5,26/3),rotation=bl.Rotation.DEG_90)
    plate(2,1,R,11,5,9)
    add('11477',P,11,6,9)
    brick(1,1,R,10,6,32/3)
    hand=add('60475b',R,10,6,35/3,name='mallet_hand')
    rod=bl.Element('30374',bl.Color.REDDISH_BROWN)
    rp=b.connect(rod,'bar',to=hand.find_connector('clip',toward=bl.Direction.FRONT),target_rotation=bl.rotation_about(bl.Vec3(0,1,0),25),name='mallet_handle')
    head=bl.Element('3062b',bl.Color.DARK_TAN)
    b.connect(head,head.find_connector('stud'),to=rp.find_connector('post',toward=bl.Direction.UP),name='mallet_head')
    return b

def run_tests():
    b=create_build()
    t=TestContext(b)
    t.check_no_floating()
    t.check_no_collisions()
    t.check_connected(expected_components=1)
    t.check('at most 400 pieces',b.brick_count<=400,str(b.brick_count))
    t.check('two antlers and long whiskers',all(n in b.names for n in ('antler_5','antler_8','whisker_6','whisker_7')))
    t.check('gold round gong',b.named('gong').content.ldraw_id=='3961' and b.named('gong').content.color==G)
    t.check('six pale belly segments',sum(n.startswith('belly_') and not n.startswith('belly_mount') for n in b.names)==6)
    t.check('tail coils around feet',sum(n.startswith('tail_') for n in b.names)==4)
    t.check('wide grounded display footing',b.width >= 20 and b.depth >= 10 and abs(b.bounding_box[0].z) < 1e-6)
    t.check('mallet held above rim hand',b.named('mallet_head').center.z > b.named('rim_hand').center.z + 2)
    t.check('slender upright body',b.named('belly_mount_5').center.z-b.named('belly_mount_0').center.z >= 5)
    return t.report()
