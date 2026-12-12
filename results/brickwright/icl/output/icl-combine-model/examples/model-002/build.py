import bricklayer as bl
from brickwright import TestContext

BLUE=bl.Color.BLUE
EDGE=bl.Color.MEDIUM_AZURE
DARK=bl.Color.DARK_BLUE
SILVER=bl.Color.LIGHT_BLUISH_GRAY

def create_build():
    b=bl.LegoBuild()
    def put(pid,col,x,y,z,name=None,rot=bl.Rotation.DEG_0):
        return b.add(bl.Element(pid,col),(x,y,z),rotation=rot,name=name)
    def box(x,y,z,w,d,h,c,name=None):
        return b.add(bl.fill_box((0,0,0),(w,d,h),c),(x,y,z),name=name)
    # Low, cross-bonded display terrain holds both feet and the shovel.
    for x in (0,8):
        put('3036',bl.Color.DARK_TAN,x,0,0)
        put('3036',bl.Color.DARK_TAN,x,6,0)
    for x in (0,4,8,12):
        for y in (0,8):
            b.add(bl.plate(4,4,bl.Color.REDDISH_BROWN),(x,y,1/3))
    for x in (0,8):
        put('3035',bl.Color.REDDISH_BROWN,x,4,1/3)
    ground=2/3
    # Small irregular dirt mound; the raised boot occupies its rear shoulder.
    box(9,3,ground,6,6,1,bl.Color.REDDISH_BROWN,'dirt_mound')
    for x in (9,11,13):
        put('3039',bl.Color.DARK_TAN,x,1,ground)
    for y in (3,5,7):
        put('3039',bl.Color.DARK_TAN,15,y,ground,rot=bl.Rotation.DEG_90)
    put('30385',bl.Color.TRANS_RED,14,3,ground+1,'red_gem')
    put('3040b',bl.Color.DARK_ORANGE,14,5,ground+1)
    # The two broad boots and short, asymmetrically bent legs.
    for x,z,label in ((5,ground,'grounded'),(10,ground+1,'raised')):
        box(x,5,z,3,3,1,DARK,label+'_boot')
        for xx in range(x,x+3):
            put('3040b',BLUE,xx,3,z)
        box(x,5,z+1,3,3,4-z,BLUE,label+'_leg')
        box(x,4,z+1,3,1,1,EDGE,label+'_knee')
    box(5,4,5,8,4,1,DARK,'hip_armor')
    box(6,5,6,6,4,1,BLUE)
    box(6,5,7,6,4,1,BLUE)
    box(6,5,8,6,4,1,BLUE)
    box(6,5,9,6,4,1,BLUE)
    # Belt wraps the front; a bright gold buckle is embedded in it.
    box(6,4,6,2,1,1,bl.Color.BLACK)
    box(8,4,6,2,1,1,bl.Color.PEARL_GOLD,'buckle')
    box(10,4,6,2,1,1,bl.Color.BLACK)
    # Breastplate, projecting slightly ahead of the torso.
    box(7,4,7,4,1,2,BLUE,'breastplate')
    put('3037',EDGE,7,3,9)
    # Thick pauldrons and gauntlets: one arm reaches the shovel shaft.
    box(4,5,8,2,3,1,BLUE,'weapon_shoulder')
    box(12,5,8,2,3,1,BLUE,'free_shoulder')
    for x in (4,12):
        put('3039',EDGE,x,5,9)
        put('3004',BLUE,x,7,9)
    box(4,5,7,2,2,1,DARK)
    box(3,5,6,3,1,1,BLUE,'weapon_gauntlet')
    put('3023',BLUE,3,4,7,rot=bl.Rotation.DEG_90)
    box(12,5,7,2,2,1,DARK)
    box(12,4,6,2,2,1,BLUE,'free_gauntlet')
    # Six-stud-wide closed helmet with two deep, black eye slits.
    box(6,6,10,6,3,1,BLUE,'helmet_jaw')
    put('3005',BLUE,6,5,10)
    put('3005',BLUE,11,5,10)
    for x in (7,9):
        cheek=put('11211',BLUE,x,5,10)
        grille=bl.Element('2412b',DARK)
        b.connect(grille,grille.find_connector('antistud',toward=bl.Direction.RIGHT),to=cheek.find_connector('stud',facing=bl.Direction.FRONT,toward=bl.Direction.RIGHT),target_rotation=bl.rotation_about(bl.Vec3(1,0,0),90))
    box(4,6,11,10,2,1,BLUE)
    box(6,8,11,6,1,1,BLUE)
    for x in (6,10):
        put('3023',BLUE,x,5,11)
        put('3023',bl.Color.BLACK,x,5,11+1/3,'eye_'+str(x))
        put('3023',BLUE,x,5,11+2/3)
    put('3004',BLUE,8,5,11)
    box(6,5,12,6,4,1,BLUE,'helmet_brow')
    for x in (6,8,10):
        put('3039',BLUE,x,5,13)
        put('3039',BLUE,x,7,13,rot=bl.Rotation.DEG_180)
    # Ivory horns sweep outward from reinforced blue temples and then up.
    for x in (4,12):
        box(x,6,12,2,2,1,bl.Color.WHITE,'horn_root_'+str(x))
    for x in (2,12):
        put('3020',bl.Color.WHITE,x,6,13,'horn_sweep_'+str(x))
    for x in (2,14):
        put('3941',bl.Color.WHITE,x,6,13+1/3)
        cone=put('3942c',bl.Color.WHITE,x,6,14+1/3,'horn_'+str(x))
        tip=bl.Element('59900',bl.Color.WHITE)
        b.connect(tip,tip.find_connector('tube'),to=cone.find_connector('stud',facing=bl.Direction.UP),name='horn_tip_'+str(x))
    # Broad shovel blade, silver cutting edge, and long wooden sword-like grip.
    box(3,3,ground,2,1,1/3,SILVER,'shovel_edge')
    box(1,3,1,4,1,2,SILVER,'shovel_blade')
    put('3004',bl.Color.DARK_BLUISH_GRAY,3,3,3,'shovel_socket')
    for z in (4,5):
        put('3062b',bl.Color.REDDISH_BROWN,3,3,z,'shaft_'+str(z))
    put('3022',BLUE,3,3,6,'gripping_fingers')
    box(3,3,6+1/3,1,1,2/3,BLUE)
    for z in (7,8):
        put('3062b',bl.Color.REDDISH_BROWN,3,3,z)
    put('3623',SILVER,2,3,9,'handle_bottom')
    put('3005',SILVER,2,3,9+1/3)
    put('3005',SILVER,4,3,9+1/3)
    put('3623',SILVER,2,3,10+1/3,'handle_pommel')
    # A few embedded stones tie the vignette together.
    for x,y in ((1,8),(7,1),(3,10)):
        put('3039',bl.Color.DARK_BLUISH_GRAY,x,y,ground)
    return b

def run_tests():
    build=create_build()
    tests=TestContext(build)
    tests.check_no_floating()
    tests.check_no_collisions()
    tests.check_connected(expected_components=1)
    tests.check('at most 400 parts',build.brick_count<=400,str(build.brick_count))
    tests.check('two large ivory horns',all('horn_tip_'+str(x) in build.names for x in (2,14)))
    tests.check('raised foot on dirt',build.named('raised_boot').alignment_box[0].z == build.named('dirt_mound').alignment_box[1].z)
    tests.check('red gem in mound',build.named('red_gem').content.color==bl.Color.TRANS_RED)
    tests.check('broad shovel blade',build.named('shovel_blade').alignment_width==4)
    return tests.report()
