import bricklayer as bl
from brickwright import TestContext
Y=bl.Color.YELLOW

def create_build():
    b=bl.LegoBuild()
    def add(pid,col,pos,rot=bl.Rotation.DEG_0,name=None):
        return b.add(bl.Element(pid,col),pos,rotation=rot,name=name)
    def box(a,c,col=Y):
        b.add_raw(bl.fill_box(a,c,col))
    # A broad flat keel sits below the curved end caps for tabletop stability.
    for x in range(0,20,4):
        for z in (-2/3,-1/3):
            b.add(bl.plate(4,4,Y),(x,2,z))
    # Low, broad keel and an interlocked pressure hull.
    for x in range(0,20,4):
        b.add(bl.plate(4,4,Y),(x,2,0))
    for x in range(0,20,2):
        b.add(bl.inverted_slope(2,3,1,Y),(x,0,1/3))
        b.add(bl.inverted_slope(2,3,1,Y),(x,5,1/3),rotation=bl.Rotation.DEG_180)
    box((0,3,1/3),(20,5,4/3))
    box((0,0,4/3),(20,8,7/3))
    # Two complete layers, with selected side-facing sockets for windows.
    for x in range(0,20,2):
        for y in (0,7):
            pid='11211' if x in (4,8,12,16) else '3004'
            add(pid,Y,(x,y,7/3),bl.Rotation.DEG_0 if y==0 else bl.Rotation.DEG_180)
        if x in (0,18):
            for xx in (x,x+1):
                for yy in range(1,7):
                    end=xx in (0,19) and yy==3
                    add('87087' if end else '3005',Y,(xx,yy,7/3),bl.Rotation.DEG_270 if xx==0 else bl.Rotation.DEG_90,name=('nose_mount' if xx==0 else 'tail_mount') if end else None)
        else:
            b.add(bl.brick(6,2,1,Y),(x,1,7/3),rotation=bl.Rotation.DEG_90)
    for y in (0,2,4,6):
        for x in (0,4,8,12,16):
            b.add(bl.brick(4,2,1,Y),(x,y,10/3))
            b.add(bl.brick(4,2,1,Y),(x,y,13/3))
    for x in range(0,20,2):
        add('15068',Y,(x,0,16/3))
        add('15068',Y,(x,6,16/3),bl.Rotation.DEG_180)
    box((0,2,16/3),(20,6,6))
    # Smooth deck surrounding a raised open conning hatch.
    for x in range(0,20,2):
        if x not in (6,8,10,12):
            b.add(bl.tile(2,2,Y),(x,2,6))
            b.add(bl.tile(2,2,Y),(x,4,6))
    # Red circular rims with smaller blue glass centers.
    for x in (4,8,12,16):
        for y in (0,7):
            side=bl.Direction.FRONT if y==0 else bl.Direction.BACK
            mount=next(p for p in b.placements if isinstance(p.content,bl.Element) and p.content.ldraw_id=='11211' and abs(p.alignment_box[0].x-x)<.01 and abs(p.alignment_box[0].y-y)<.01)
            dish=bl.Element('43898',bl.Color.RED)
            spacer=b.connect(bl.plate(1,1,Y),'antistud',to=mount.find_connector('stud',facing=side,toward=bl.Direction.RIGHT))
            rim=b.connect(dish,'tube',to=spacer.find_connector('stud',facing=side))
            glass=bl.Element('14769',bl.Color.TRANS_LIGHT_BLUE)
            b.connect(glass,'tube',to=rim.find_connector('stud',facing=side))
    # Rounded end caps carried on axial stud mounts.
    for name,side in [('nose_mount',bl.Direction.RIGHT),('tail_mount',bl.Direction.LEFT)]:
        target=b.named(name).find_connector('stud',facing=side)
        for i in range(3):
            p=b.connect(bl.plate(1,1,Y),'antistud',to=target)
            target=p.find_connector('stud',facing=side)
        cap=b.connect(bl.Element('3961',Y),'tube',to=target,name=name+'_cap')
        target=cap.find_connector('stud',toward=bl.Direction.FRONT)
        e=bl.Element('14769' if name=='nose_mount' else '3941',Y)
        source=e.find_connector('antistud',toward=cap.pose.inverse.apply(target.position))
        shaft=b.connect(e,source,to=target,target_rotation=cap.pose.rotation)
        if name=='tail_mount':
            prop=bl.Element('87751',bl.Color.RED)
            b.connect(prop,prop.find_connector('antistud',facing=bl.Direction.FRONT),to=shaft.find_connector('stud',toward=bl.Direction.UP),name='propeller')
    # Raised coaming, with an actual well around the crewman's legs.
    box((6,2,6),(11,3,8))
    box((6,5,6),(11,6,8))
    box((6,3,6),(7,5,8))
    box((10,3,6),(11,5,8))
    b.add(bl.plate(4,1,bl.Color.RED),(6,2,8))
    b.add(bl.plate(4,1,bl.Color.RED),(7,5,8))
    b.add(bl.plate(3,1,bl.Color.RED),(6,3,8),rotation=bl.Rotation.DEG_90)
    b.add(bl.plate(3,1,bl.Color.RED),(10,2,8),rotation=bl.Rotation.DEG_90)
    crew=bl.minifig(torso_color=bl.Color.WHITE,leg_color=bl.Color.DARK_BLUE,headwear_id='85974',headwear_color=bl.Color.REDDISH_BROWN,pose=bl.MinifigPose(left_arm=65,right_arm=65))
    b.add(bl.brick(2,2,1,Y),(8,3,6))
    b.add(crew,(8,3,7),name='long_haired_man')
    hinge=add('3937',Y,(8,5,25/3),bl.Rotation.DEG_180)
    lidhinge=b.connect(bl.Element('3938',Y),'hinge_12_in',to=hinge.find_connector('hinge_12_on'),mounting=bl.Mounting(angle=90),name='open_hinge')
    lid=b.connect(bl.Element('3960',Y),'tube',to=lidhinge.find_connector('stud',toward=bl.Direction.LEFT),name='open_hatch')
    b.connect(bl.Element('98138',bl.Color.RED),'tube',to=lid.find_connector('stud'))
    # Three individually bent periscopes with black optical ends.
    for i,(x,y,h) in enumerate([(12,2,4),(13,4,3),(12,5,2)]):
        for z in range(h):
            add('3062b',Y,(x,y,6+z))
        elbow=add('87087',Y,(x,y,6+h),name='periscope_'+str(i))
        add('98138',Y,(x,y,7+h))
        tip=b.connect(bl.Element('3062b',Y),'tube',to=elbow.find_connector('stud',facing=bl.Direction.FRONT))
        b.connect(bl.Element('98138',bl.Color.BLACK),'tube',to=tip.find_connector('stud',facing=bl.Direction.FRONT))
    return b

def run_tests():
    b=create_build()
    tests=TestContext(b)
    tests.check_no_floating()
    tests.check_no_collisions()
    tests.check_connected(expected_components=1)
    tests.check('Part budget',b.brick_count<=400,str(b.brick_count))
    parts=b.flattened_placements
    tests.check('Eight red circular porthole rims',sum(p.content.ldraw_id=='43898' and p.content.color==bl.Color.RED for p in parts)==8)
    tests.check('Three bent periscopes',all('periscope_'+str(i) in b.names for i in range(3)))
    tests.check('Open vertical hatch',abs(b.named('open_hatch').find_connector('stud').axis.z)<0.01)
    tests.check('Long-haired crewman',any(p.content.ldraw_id=='85974' for p in parts))
    tests.check('Large rear propeller',b.named('propeller').center.x>22)
    tests.check('Broad stable keel',sum(abs(p.bounding_box[0].z+2/3)<0.01 for p in parts)>=5)
    tests.check('Predominantly bright yellow',sum(p.content.color==Y for p in parts)>0.75*len(parts))
    return tests.report()
