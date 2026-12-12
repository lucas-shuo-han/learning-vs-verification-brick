import bricklayer as bl
from brickwright import TestContext


def create_build():
    b = bl.LegoBuild()
    C = bl.Color
    def part(pid, color, x,y,z, name=None, rot=bl.Rotation.DEG_0):
        return b.add(bl.Element(pid,color),(x,y,z),rotation=rot,name=name)
    def box(x,y,z,w,d,h,color,name):
        m=bl.fill_box((0,0,0),(w,d,h),color)
        return b.add(m,(x,y,z),name=name)
    # A low, interlocked oval-ish tournament plinth, with a forward lance rest.
    for x in [-6,-2,2,6,10,14]:
        for y in [-8,0,8]:
            part('3035',C.DARK_BLUISH_GRAY,x,y,0,rot=bl.Rotation.DEG_90)
    # Above plates run across the seams of the lower layer.
    for y in range(-8,16,4):
        for x in [-6,2,10]:
            part('3035',C.DARK_GREEN,x,y,1/3)
    for x in [0,8]:
        for y in [-8,8]:
            part('3020',C.DARK_GREEN,x,y,2/3)
    for x in [-4,4,12]:
        part('3020',C.DARK_GREEN,x,7,2/3)
    part('3020',C.DARK_GREEN,8,0,2/3)
    # Extension for the discreet forward rest, interlocked into the base.
    for y in [-16,-12]:
        part('3035',C.DARK_BLUISH_GRAY,-6,y,0)
        part('3035',C.DARK_GREEN,-6,y,1/3)
    part('3034',C.DARK_GREEN,-4,-12,2/3,rot=bl.Rotation.DEG_90)
    part('3034',C.DARK_GREEN,-6,-16,2/3,rot=bl.Rotation.DEG_90)
    # Broad webbed feet in a staggered fighting stance.
    for i,(x,y) in enumerate([(0,-3),(5,2)]):
        part('3020',C.ORANGE,x,y,2/3, name=f'foot_{i}')
        part('3020',C.ORANGE,x,y+2,2/3)
        for dx in [0,1,2,3]:
            part('11477',C.BRIGHT_LIGHT_ORANGE,x+dx,y,1)
        box(x+1,y+2,1,2,2,2,C.ORANGE,f'leg_{i}')
    # White pear-shaped torso, with an offset tail and a forward chest.
    part('3035',C.WHITE,0,0,3,name='hip_bridge')
    box(1,0,10/3,6,4,1,C.WHITE,'lower_body')
    part('3036',C.WHITE,0,-1,13/3,name='belly_bridge')
    box(0,-1,14/3,8,6,2,C.WHITE,'torso')
    b.add(bl.plate(12,4,color=C.WHITE),(-2,1,20/3),name='outstretched_wing_bridge')
    part('3034',C.WHITE,0,-1,20/3)
    part('3020',C.WHITE,-4,-1,20/3)
    part('3022',C.WHITE,8,-1,20/3)
    box(1,1,7,6,3,1,C.WHITE,'shoulders')
    # Belly curved feather tips.
    for x in [0,2,4,6]:
        part('3039',C.WHITE,x,-1,7)
    for x in [2,4]:
        part('3039',C.WHITE,x,4,7,rot=bl.Rotation.DEG_180)
    # Wing raised to the lance, white fingers embracing its top.
    box(-2,1,17/3,2,3,1,C.WHITE,'lance_wing')
    # Shield wing reaches outward and forward.
    box(8,0,17/3,2,4,1,C.WHITE,'shield_wing')
    part('3034',C.WHITE,9,-3,16/3,rot=bl.Rotation.DEG_90,name='shield_forearm')
    shield_mount=part('11211',C.WHITE,9,-3,17/3,name='shield_grip')
    shield=bl.Element('3961',C.GREEN)
    sp=b.connect(shield,shield.find_connector('antistud',toward=bl.Direction.RIGHT),
        to=shield_mount.find_connector('stud',facing=bl.Direction.FRONT,toward=bl.Direction.RIGHT),name='round_leaf_shield')
    # Central vein and small leaf boss, attached on the dish's central studs.
    vein=bl.plate(6,1,color=C.LIME)
    vp=b.connect(vein,vein.find_connector('antistud',toward=bl.Position(-0.5,0,0)),
        to=sp.find_connector('stud',toward=bl.Direction.UP),
        target_rotation=sp.pose.rotation @ bl.Rotation.DEG_90.matrix,name='leaf_vein')
    boss=bl.Element('98138',C.DARK_GREEN)
    b.connect(boss,'antistud',to=vp.find_connector('stud',toward=bl.Direction.DOWN),name='leaf_boss')
    # Neck and oversized duck head.
    box(2,0,8,4,3,1,C.WHITE,'neck')
    part('3035',C.WHITE,0,-1,9,name='head_foundation')
    box(1,0,28/3,6,3,2,C.WHITE,'head_core')
    # Front of face: eyes and the severe, downturned black eyebrows.
    for x in range(1,7):
        for z in [28/3,31/3]:
            if not (z==28/3 and x in [2,3,4,5]):
                part('3005',C.WHITE,x,-1,z)
    for x in range(1,7):
        part('3005',C.WHITE,x,3,28/3)
        part('3005',C.WHITE,x,3,31/3)
    # Side-studded mounts sit in the forward face above the cheek row.
    for x in [1,2,3,4,5,6]:
        mount=part('87087' if x in [2,5] else '3005',C.WHITE,x,-1,34/3,name=f'brow_mount_{x}')
        if x in [2,5]:
            brow=bl.Element('3069b',C.BLACK)
            b.connect(brow,brow.find_connector('antistud',toward=bl.Direction.RIGHT),
                to=mount.find_connector('stud',facing=bl.Direction.FRONT),
                mounting=bl.Mounting(angle=-22 if x==2 else 22),name=f'eyebrow_{x}')
    # Eye studs below each brow, affixed as facial surface details.
    for x in [2,5]:
        # Replace a plain cheek brick with a side-studded one.
        old=next(p for p in b.placements if isinstance(p.content,bl.Element) and p.content.ldraw_id=='3005' and p.alignment_box[0]==bl.Position(x,-1,31/3))
        b.remove(old)
        eye=part('87087',C.WHITE,x,-1,31/3)
        b.connect(bl.Element('98138',C.BLACK),'antistud',to=eye.find_connector('stud',facing=bl.Direction.FRONT),name=f'eye_{x}')
    box(1,0,34/3,6,4,1,C.WHITE,'crown')
    for x in [1,3,5]:
        part('3039',C.WHITE,x,-1,37/3)
        part('3039',C.WHITE,x,2,37/3,rot=bl.Rotation.DEG_180)
    # Broad spatulate golden bill, with a fine dark mouth seam.
    part('3020',C.YELLOW,2,-2,28/3,name='lower_bill')
    part('3020',C.DARK_ORANGE,2,-3,29/3,name='mouth_line')
    part('3020',C.YELLOW,2,-3,10,name='upper_bill')
    b.add(bl.tile(4,1,color=C.YELLOW),(2,-3,31/3))
    # Forty-eight-stud leek: layered stalk, pale cut end facing the enemy.
    for i,y in enumerate(range(-28,12,4)):
        col=C.WHITE if y < -20 else C.LIME if y < -12 else C.GREEN
        part('3020',col,-4,y,7,rot=bl.Rotation.DEG_90,name=f'stalk_lower_{i}')
    for i,y in enumerate(range(-28,12,2)):
        col=C.WHITE if y < -20 else C.LIME if y < -12 else C.GREEN
        if i==0:
            end=part('11211',col,-4,y,22/3,name='stalk_core_0')
            part('3004',col,-4,y+1,22/3)
            cut=bl.Element('3068b',C.WHITE)
            b.connect(cut,cut.find_connector('antistud',toward=bl.Position(-0.5,-0.5,0)),to=end.find_connector('stud',facing=bl.Direction.FRONT,toward=bl.Direction.RIGHT),name='white_cut_face')
        else:
            part('3004',col,-4,y,22/3,rot=bl.Rotation.DEG_90,name=f'stalk_core_{i}')
    for i,y in enumerate(range(-26,10,4)):
        col=C.WHITE if y < -20 else C.LIME if y < -12 else C.GREEN
        part('3020',col,-4,y,25/3,rot=bl.Rotation.DEG_90,name=f'stalk_top_{i}')
    for y,col in [(-28,C.WHITE),(10,C.GREEN)]:
        part('3022',col,-4,y,25/3)
    # Three long overlapping green leaf blades fan out behind the hand.
    for x,y,length,col in [(-5,8,10,C.DARK_GREEN),(-4,10,10,C.GREEN),(-3,8,12,C.DARK_GREEN)]:
        box(x,y,26/3,1,length,1/3,col,f'leek_blade_{x}')
    part('3020',C.GREEN,-5,8,9,rot=bl.Rotation.DEG_90)
    part('3022',C.WHITE,-4,0,26/3,name='gripping_fingers')
    # Clear two-stud rest beneath the very long lance, not its visual tip.
    box(-4,-16,2/3,2,2,19/3,C.TRANS_CLEAR,'lance_rest')
    return b


def run_tests():
    build=create_build()
    tests=TestContext(build)
    tests.check_no_floating()
    tests.check_no_collisions()
    tests.check_connected(expected_components=1)
    tests.check('At most 400 parts',build.brick_count<=400,str(build.brick_count))
    tests.check('Two eyes and severe black brows',all(n in build.names for n in ['eye_2','eye_5','eyebrow_2','eyebrow_5']))
    duck_height=(max(p.bounding_box[1].z for p in build.flattened_placements if p.content.color==bl.Color.WHITE)-build.named('foot_0').bounding_box[0].z)*1.2
    lance_length=build.named('leek_blade_-3').bounding_box[1].y-build.named('white_cut_face').bounding_box[0].y
    tests.check('Lance is three duck heights', 2.8 <= lance_length/duck_height <= 3.2, f'{lance_length:.1f} studs / {duck_height:.1f} studs')
    tests.check('Forward white cut end',build.named('stalk_core_0').content.color==bl.Color.WHITE and build.named('stalk_core_0').center.y < -20)
    tests.check('Leaf shield and stable lance rest',all(n in build.names for n in ['round_leaf_shield','lance_rest','foot_0','foot_1']))
    return tests.report()
