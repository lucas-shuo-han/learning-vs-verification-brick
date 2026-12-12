import bricklayer as bl
from brickwright import TestContext

C=bl.Color

def create_build():
    b=bl.LegoBuild()
    def add(pid,c,x,y,z,rot=bl.Rotation.DEG_0,name=None):
        return b.add(bl.Element(pid,c),(x,y,z),rotation=rot,name=name)
    def box(x,y,z,w,d,h,c,name=None):
        return b.add_raw(bl.fill_box((x,y,z),(x+w,y+d,z+h),c),name=name)
    # Three joined terrain modules, their seams bridged by sleepers and soil.
    for y in (0,8,16):
        b.add(bl.plate(16,8,C.DARK_BLUISH_GRAY),(0,y,0))
    for y in range(0,24,2):
        add('3034',C.REDDISH_BROWN,1,y,1/3)
    # Two continuous metal rails; exposed studs give the pixel-world texture.
    for x in (2,7):
        for y in (0,6,12,18):
            b.add(bl.plate(6,1,C.LIGHT_BLUISH_GRAY),(x,y,2/3),rotation=bl.Rotation.DEG_90)
    # A stepped block of dirt with a grass cap beside the track.
    box(11,5,1/3,5,14,1,C.REDDISH_BROWN)
    box(12,8,4/3,4,8,1,C.REDDISH_BROWN)
    for x,y,w,d,z in [(11,5,5,3,4/3),(11,16,5,3,4/3),(11,8,1,8,4/3),(12,8,4,8,7/3)]:
        box(x,y,z,w,d,1/3,C.GREEN)
    for x,y in [(12,6),(14,17),(13,10),(14,14)]:
        add('3068b',C.BRIGHT_GREEN,x,y,5/3 if y in (6,17) else 8/3)
    
    def cart(y,label):
        # Concealed rail saddles lock the display to the track.
        b.add(bl.plate(8,6,C.BLACK),(1,y+1,1),name=label+'_saddle')
        box(2,y+1,4/3,6,6,1,C.BLACK)
        for x,rot in [(1,bl.Rotation.DEG_270),(8,bl.Rotation.DEG_90)]:
            for dy in (2,5):
                hub=add('87087',C.BLACK,x,y+dy,4/3,rot)
                wheel=bl.Element('14769',C.DARK_BLUISH_GRAY)
                b.connect(wheel,wheel.find_connector('antistud',toward=(0,0,0)),to=hub.find_connector('stud',facing=bl.Direction.RIGHT if x==1 else bl.Direction.LEFT),name=label+'_wheel_'+str(x)+'_'+str(dy))
        b.add(bl.plate(8,8,C.DARK_BLUISH_GRAY),(1,y,7/3),name=label+'_floor')
        # Open gray hopper with a lighter rolled rim.
        box(1,y,8/3,8,1,1,C.LIGHT_BLUISH_GRAY)
        box(1,y+7,8/3,8,1,1,C.LIGHT_BLUISH_GRAY)
        box(1,y+1,8/3,1,6,1,C.LIGHT_BLUISH_GRAY)
        box(8,y+1,8/3,1,6,1,C.LIGHT_BLUISH_GRAY)
        for xx,yy,w,d in [(1,y,8,1),(1,y+7,8,1),(1,y+1,1,6),(8,y+1,1,6)]:
            # Tiled rims keep the silhouette crisply square.
            if w==1:
                b.add(bl.tile(6,1,C.DARK_BLUISH_GRAY),(xx,yy,11/3),rotation=bl.Rotation.DEG_90)
            else:
                b.add(bl.tile(8,1,C.DARK_BLUISH_GRAY),(xx,yy,11/3))
    cart(2,'front_cart')
    cart(13,'rear_cart')
    # Coupler between the two carts, attached under both floors.
    b.add(bl.plate(5,1,C.BLACK),(4,9,2),rotation=bl.Rotation.DEG_90,name='coupler')
    b.add(bl.plate(5,1,C.BLACK),(5,9,2),rotation=bl.Rotation.DEG_90)
    # Four squat feet, a narrow torso and an oversize square green head.
    for x in (2,6):
        for y in (3,7):
            box(x,y,8/3,2,2,1/3,C.DARK_GREEN,name='foot_'+str(x)+'_'+str(y))
            box(x,y,3,2,2,2,C.GREEN)
    b.add(bl.plate(6,6,C.GREEN),(2,3,5),name='hips')
    box(4,5,16/3,2,2,8/3,C.GREEN)
    # Head spans six studs, with a pixel mosaic face on its front.
    for level in range(5):
        z=8+level
        box(2,4,z,6,5,1,C.GREEN)
        for x in range(2,8):
            shade=C.GREEN
            if (x,level) in [(2,4),(7,1),(6,4)]: shade=C.BRIGHT_GREEN
            mount=add('87087',shade,x,3,z)
            # A six by six pixel face is added below after the head structure.
    b.add(bl.plate(6,6,C.GREEN),(2,3,13),name='head_cap')
    # Sideways tiles on the head front: two eyes and the familiar angular mouth.
    # Black eyes occupy upper face, muzzle occupies lower face.
    black={(1,3),(4,3),(2,2),(3,2),(1,1),(2,1),(3,1),(4,1),(1,0),(4,0)}
    for level in range(5):
        for col in range(6):
            mounts=[p for p in b.placements if isinstance(p.content,bl.Element) and p.content.ldraw_id=='87087' and abs(p.center.x-(2.5+col))<0.01 and abs(p.pose.translation.z-(8+level))<0.01]
            mount=mounts[0]
            tile=bl.Element('3070b',C.BLACK if (col,level) in black else C.GREEN)
            b.connect(tile,'antistud',to=mount.find_connector('stud',facing=bl.Direction.FRONT))
    # The second load is a red cube with a broad white belt.
    box(2,14,8/3,6,6,2,C.RED)
    box(2,14,14/3,6,6,1,C.WHITE)
    box(2,14,17/3,6,6,2,C.RED)
    for x in (2,4,6):
        for y in (14,16,18):
            add('3068b',C.RED,x,y,23/3)
    return b


def run_tests():
    build=create_build()
    tests=TestContext(build)
    tests.check_no_floating()
    tests.check_no_collisions()
    tests.check_connected(expected_components=1)
    tests.check('At most 400 parts',build.brick_count<=400,str(build.brick_count))
    tests.check('Two minecarts',all(n+'_floor' in build.names for n in ('front_cart','rear_cart')))
    tests.check('Eight cart wheels',sum('wheel' in n for n in build.names)==8)
    tests.check('Four short creature legs',sum(n.startswith('foot_') for n in build.names)==4)
    tests.check('Red and white cargo',all(any(e.color==c for e in build.list_elements()) for c in (C.RED,C.WHITE)))
    tests.check('Square green head',build.named('head_cap').alignment_width==6 and build.named('head_cap').alignment_depth==6)
    return tests.report()
