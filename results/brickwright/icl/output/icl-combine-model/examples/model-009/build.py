import math
import bricklayer as bl
from brickwright import TestContext

C=bl.Color

def create_build():
    b=bl.LegoBuild()
    def add(pid,col,pos,rot=bl.Rotation.DEG_0,name=None):
        return b.add(bl.Element(pid,col),pos,rotation=rot,name=name)
    def box(a,z,col):
        b.add_raw(bl.fill_box(a,z,col))
    # A broad, interlocked dark cobblestone plinth.
    for x in (0,10):
        b.add(bl.plate(10,6,C.BLACK),(x,0,0))
        b.add(bl.plate(10,6,C.BLACK),(x,6,0))
    for x in (0,4,8,12,16):
        for y in (0,6):
            b.add(bl.plate(6,4,C.DARK_BLUISH_GRAY),(x,y,1/3),rotation=bl.Rotation.DEG_90)
    b.add(bl.plate(4,2,C.DARK_BLUISH_GRAY),(0,5,2/3),rotation=bl.Rotation.DEG_90)
    # The bench: curved apron, four legs, slatted seat and swept back.
    for x in (6,13):
        for y in (5,8):
            add('3062b',C.BLACK,(x,y,2/3))

    for y in (5,8):
        add('3308a',C.BLACK,(6,y,5/3))
    b.add(bl.plate(10,4,C.BLACK),(5,5,11/3))
    for y in (5,6,7):
        b.add(bl.plate(10,1,C.BLACK),(5,y,4),name='seat_'+str(y))
    for x in (5,6,13,14):
        add('3062b',C.BLACK,(x,8,4))
    for x in (5,14):
        add('3062b',C.BLACK,(x,8,5))
    add('3308a',C.BLACK,(6,8,5))
    for x in (5,14):
        add('11477',C.BLACK,(x,7,6),bl.Rotation.DEG_180)
    # Little seated cloak, dangling feet and a white mask.
    for x in (8,10):
        b.add(bl.plate(2,1,C.BLACK),(x,4,4+1/3),rotation=bl.Rotation.DEG_90,name='foot_'+str(x))
    b.add(bl.plate(4,1,C.BLACK),(8,6,13/3),name='cloak_hem')
    b.add(bl.brick(2,2,color=C.BLACK),(9,5,14/3))
    for x,rot in ((8,bl.Rotation.DEG_270),(11,bl.Rotation.DEG_90)):
        b.add(bl.slope(1,2,color=C.BLACK),(x,5,14/3),rotation=bl.Rotation.DEG_0)
    b.add(bl.plate(4,2,C.BLACK),(8,5,17/3))
    b.add(bl.brick(4,2,color=C.WHITE),(8,5,6),name='mask_lower')
    for x in (8,9,10,11):
        add('87087' if x in (8,11) else '3005',C.WHITE,(x,5,7),name='face_'+str(x))
    b.add(bl.brick(4,1,color=C.WHITE),(8,6,7))
    # Featureless black eye sockets stand proud of the white face.
    for x in (8,11):
        eye=bl.Element('98138',C.BLACK)
        b.connect(eye,eye.find_connector('tube'),to=b.named('face_'+str(x)).find_connector('stud',facing=bl.Direction.FRONT),name='eye_'+str(x))
    b.add(bl.plate(4,2,C.WHITE),(8,5,8))
    for x,angle in ((8,90),(11,-90)):
        socket=add('85861',C.WHITE,(x,5,25/3))
        horn=bl.Element('11089',C.WHITE)
        b.connect(horn,'bar',to=socket.find_connector('clip'),target_rotation=bl.Rotation.DEG_90 if angle==90 else bl.Rotation.DEG_270,name='horn_'+str(x))
    # Lamp pedestal and slender iron column.
    b.add(bl.plate(2,2,C.BLACK),(2,8,2/3))
    add('3941',C.BLACK,(2,8,1))
    b.add(bl.brick(2,2,color=C.BLACK),(2,8,2))

    for k in range(10):
        add('3062b',C.BLACK,(2,8,4+k))

    add('6183',C.BLACK,(2,8,14),name='lamp_arch')
    # Pendant light hangs from the far end of the arch.
    add('3062b',C.BLACK,(7,8,13))
    add('4032a',C.BLACK,(7,8,38/3))
    add('3941',C.TRANS_YELLOW,(7,8,35/3),name='lamp_glass')
    add('4032a',C.BLACK,(7,8,34/3))
    add('59900',C.BLACK,(7,8,31/3))
    # Curled iron ornament rises from the crown of the curved arm.
    for x,rot in ((4,bl.Rotation.DEG_270),(5,bl.Rotation.DEG_90)):
        tip=add('85861',C.BLACK,(x,8,16))
        curl=bl.Element('53451',C.BLACK)
        curl_rotation=rot.matrix @ bl.rotation_about(bl.Vec3(1,0,0),90)
        b.connect(curl,'bar',to=tip.find_connector('clip'),target_rotation=curl_rotation,name='lamp_scroll_'+str(x))
    # Embossed circular ironwork on the foot of the post.
    ornament=add('87087',C.BLACK,(2,8,3))
    medallion=bl.Element('98138',C.PEARL_SILVER)
    b.connect(medallion,'tube',to=ornament.find_connector('stud',facing=bl.Direction.FRONT))
    # Mushrooms clustered beside the bench's right leg.
    for i,(x,y,h) in enumerate(((15,6,1),(17,7,2),(18,4,1))):
        stem=None
        for k in range(h):
            stem=add('3062b',C.TAN,(x,y,2/3+k))
        cap=bl.Element('43898' if h==2 else '4740',C.WHITE if i!=2 else C.LIGHT_AQUA)
        b.connect(cap,cap.find_connector('tube'),to=stem.find_connector('stud',facing=bl.Direction.UP),name='mushroom_'+str(i))
    # Nail: long, single-edged silver shaft, chisel point, black grip and flat pommel.
    nail=bl.LegoBuild()
    spine=nail.add(bl.plate(8,1,C.LIGHT_BLUISH_GRAY),(0,0,0),name='blade')
    nail.add(bl.slope(1,2,color=C.LIGHT_BLUISH_GRAY),(0,0,1/3),rotation=bl.Rotation.DEG_270)
    nail.add(bl.tile(6,1,C.LIGHT_BLUISH_GRAY),(2,0,1/3))
    nail.add(bl.plate(4,1,C.DARK_BLUISH_GRAY),(7,0,-1/3))
    nail.add(bl.tile(3,1,C.BLACK),(8,0,0))
    nail.add(bl.plate(1,1,C.LIGHT_BLUISH_GRAY),(11,0,-1/3))
    nail.add(bl.plate(2,1,C.LIGHT_BLUISH_GRAY),(10,0,-2/3))
    nail.add(bl.tile(1,1,C.LIGHT_BLUISH_GRAY),(11,0,0))
    mount=add('87087',C.BLACK,(14,5,13/3),name='nail_mount')
    rotation=bl.rotation_about(bl.Vec3(0,1,0),-105) @ bl.rotation_about(bl.Vec3(1,0,0),90)
    source=spine.find_connector('antistud',toward=bl.Position(3.5,.5,0))
    b.connect(nail,source,to=mount.find_connector('stud',facing=bl.Direction.FRONT),target_rotation=rotation,name='nail')
    # Low cobbles leave a clear silhouette and bind the scene to its base.
    for x,y,w,col in ((1,2,4,C.DARK_TAN),(6,1,3,C.LIGHT_BLUISH_GRAY),(10,2,4,C.DARK_BLUISH_GRAY),(2,5,2,C.LIGHT_BLUISH_GRAY),(17,10,2,C.DARK_TAN),(11,10,4,C.LIGHT_BLUISH_GRAY),(7,9,2,C.DARK_TAN),(1,10,2,C.DARK_BLUISH_GRAY)):
        b.add(bl.tile(w,1,col),(x,y,2/3))
    # Present the open front of the bench, rather than its back.
    display=bl.LegoBuild()
    turn=bl.Pose.from_rotation(bl.Rotation.DEG_180)
    for p in b.placements:
        display.add_raw(p.content,turn.compose(p.pose),name=b.name_of(p))
    return display

def run_tests():
    b=create_build()
    tests=TestContext(b)
    tests.check_no_floating()
    tests.check_no_collisions()
    tests.check_connected(expected_components=1)
    tests.check('part budget',b.brick_count<=400,str(b.brick_count))
    tests.check('two long white horns',all(b.named('horn_'+str(x)).content.color==C.WHITE for x in (8,11)))
    tests.check('three pale mushrooms',all('mushroom_'+str(i) in b.names for i in range(3)))
    tests.check('lamp above the mask',b.named('lamp_arch').center.z>b.named('mask_lower').center.z)
    figure_height=max(b.named('horn_'+str(x)).bounding_box[1].z for x in (8,11))-b.named('cloak_hem').bounding_box[0].z
    tests.check('nail longer than the horned figure',b.named('nail').height>figure_height)
    tests.check('broad supporting plinth',b.width>=20 and b.depth>=12 and b.bounding_box[0].z==0)
    tests.check('curved black bench',sum(p.content.ldraw_id=='3308a' and p.content.color==C.BLACK for p in b.flattened_placements)==3)
    return tests.report()
