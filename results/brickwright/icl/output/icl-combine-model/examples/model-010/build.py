import bricklayer as bl
from brickwright import TestContext

C = bl.Color

def create_build():
    b = bl.LegoBuild()
    def put(pid, color, x,y,z,rot=bl.Rotation.DEG_0,name=None):
        return b.add(bl.Element(pid,color),(x,y,z),rotation=rot,name=name)
    # Broad, low, octagonal footprint. Alternating plate seams bind the belly.
    for y in range(0,10,2):
        x,w = (2,8) if y in (0,8) else (0,12)
        b.add(bl.plate(w,2,C.GREEN),(x,y,0))
    for x in range(0,12,2):
        y,d = (2,6) if x in (0,10) else (0,10)
        b.add(bl.plate(d,2,C.GREEN),(x,y,1/3),rotation=bl.Rotation.DEG_90)
    # Rounded lower body and structural core.
    for z in (2/3,5/3,8/3):
        for y in range(0,10,2):
            x,w=(2,8) if y in (0,8) else (0,12)
            for xx in range(x,x+w,2):
                if y==0:
                    put('11211',C.GREEN,xx,0,z,name=f'face_{xx}_{z}')
                    b.add(bl.brick(2,1,color=C.GREEN),(xx,1,z))
                elif xx in (0,10) and z==8/3:
                    put('3039',C.GREEN,xx,y,z,bl.Rotation.DEG_270 if xx==0 else bl.Rotation.DEG_90)
                else:
                    put('3003',C.GREEN,xx,y,z)
    # A second transverse skin prevents separate vertical columns.
    for x in range(2,10,2):
        b.add(bl.plate(10,2,C.GREEN),(x,0,11/3),rotation=bl.Rotation.DEG_90)
    # Curving shoulders taper to the little saddle at the crown.
    for x in (2,4,6,8):
        put('93606',C.GREEN,x,0,4)
        put('93606',C.GREEN,x,6,4,bl.Rotation.DEG_180)
    for x in (2,4,6,8):
        put('3003',C.GREEN,x,4,4)
    for x in (2,8):
        put('15068',C.GREEN,x,4,5,bl.Rotation.DEG_270 if x==2 else bl.Rotation.DEG_90)
    put('3020',C.GREEN,4,4,5,name='crown')
    seat=put('3023',C.DARK_GREEN,5,4,16/3,name='seat')
    # Large round white eyes with black pupils, built out from the face.
    for x in (2,8):
        mount=b.named(f'face_{x}_{8/3}')
        disk=bl.Element('18674',C.WHITE)
        eye=b.connect(disk,disk.find_connector('antistud',toward=bl.Direction.RIGHT),to=mount.find_connector('stud',facing=bl.Direction.FRONT,toward=bl.Direction.RIGHT),name=f'eye_{x}')
        pupil=bl.Element('98138',C.BLACK)
        b.connect(pupil,'antistud',to=eye.find_connector('stud',toward=bl.Direction.LEFT),name=f'pupil_{x}')
    # Red upturned mouth: a broad low bar with raised corner dots.
    for x in (4,6):
        mount=b.named(f'face_{x}_{2/3}')
        tile=bl.Element('3069b',C.RED)
        b.connect(tile,tile.find_connector('antistud',toward=bl.Direction.RIGHT),to=mount.find_connector('stud',facing=bl.Direction.FRONT,toward=bl.Direction.RIGHT),name=f'smile_{x}')
    for x in (2,8):
        mount=b.named(f'face_{x}_{5/3}')
        dot=bl.Element('98138',C.RED)
        b.connect(dot,'antistud',to=mount.find_connector('stud',facing=bl.Direction.FRONT,toward=bl.Direction.LEFT if x==2 else bl.Direction.RIGHT),name=f'smile_corner_{x}')
    knight=bl.minifig(torso_color=C.PEARL_SILVER,arm_color=C.PEARL_SILVER,hand_color=C.LIGHT_BLUISH_GRAY,leg_color=C.PEARL_SILVER,hips_color=C.DARK_BLUISH_GRAY,headwear_id='3844',headwear_color=C.PEARL_SILVER,pose=bl.MinifigPose(left_leg=90,right_leg=90,right_arm=75,left_arm=25))
    source=knight.named(['legs','left_leg']).find_connector('antistud',facing=bl.Direction.UP,toward=bl.Direction.BACK)
    rider=b.connect(knight,source,to=seat.find_connector('stud',toward=bl.Direction.LEFT),target_rotation=bl.Mat3.IDENTITY,name='knight')
    sword=bl.Element('3847',C.PEARL_SILVER)
    b.connect(sword,sword.find_connector('bar',toward=bl.Direction.DOWN),to=b.named(['knight','body','right_hand']).find_connector('clip'),name='sword')
    shield=bl.Element('3846',C.YELLOW)
    b.connect(shield,shield.find_connector('bar',toward=bl.Direction.BACK),to=b.named(['knight','body','left_hand']).find_connector('clip'),name='shield')
    return b


def run_tests():
    b=create_build()
    tests=TestContext(b)
    tests.check_no_floating()
    tests.check_no_collisions()
    tests.check_connected(expected_components=1)
    tests.check('At most 400 parts',b.brick_count<=400,str(b.brick_count))
    tests.check('Broad blob wider than rider',b.named('crown').width>=4,'12-stud body and minifigure rider')
    tests.check('Boots clear the ground',b.named(['knight','legs']).bounding_box[0].z>4,'Seated on the crown')
    tests.check('Sword and yellow shield',b.named('shield').content.color==C.YELLOW and b.named('sword').content.ldraw_id=='3847','Shortsword and yellow triangular shield')
    tests.check('Two round eyes',all(b.named(f'eye_{x}').content.ldraw_id=='18674' and b.named(f'pupil_{x}').content.color==C.BLACK for x in (2,8)),'White round eyes with dark pupils')
    tests.check('Broad upturned red smile',all(b.named(f'smile_{x}').content.color==C.RED for x in (4,6)) and b.named('smile_corner_2').center.z>b.named('smile_4').center.z,'Raised red corners above a four-stud red mouth')
    tests.check('Raised sword',b.named('sword').bounding_box[1].z>b.named(['knight','head']).bounding_box[1].z,'Blade rises above helmet')
    tests.check('Wide stable footprint',b.width>=12 and b.depth>=10 and b.bounding_box[0].z==0,'Low interlocked belly on a broad plate footprint')
    return tests.report()
