import bricklayer as bl
from brickwright import TestContext


def create_build():
    b = bl.LegoBuild()
    C = bl.Color
    def part(pid, color, x,y,z, name=None, rot=bl.Rotation.DEG_0):
        return b.add(bl.Element(pid,color),(x,y,z),rotation=rot,name=name)
    def brick(w,d,x,y,z,c,name=None):
        return b.add(bl.brick(w,d,color=c),(x,y,z),name=name)
    def plate(w,d,x,y,z,c,name=None):
        return b.add(bl.plate(w,d,color=c),(x,y,z),name=name)
    # A low, wide display plinth and two clear supports keep the flying broom stable.
    plate(16,8,-5,-5,0,C.DARK_BLUE,'plinth_front')
    plate(16,8,-5,3,0,C.DARK_BLUE,'plinth_back')
    for x in [-5,3]:
        plate(8,8,x,-1,1/3,C.DARK_BLUE)
    for y in [-2,5]:
        for z in [2/3,5/3]:
            brick(2,2,1,y,z,C.TRANS_CLEAR,'support_%s_%s'%(y,z))
        plate(2,2,1,y,8/3,C.TRANS_CLEAR)
    # Long laminated wooden shaft, overlapping joints.
    for y in [-6,0]:
        b.add(bl.plate(6,2,color=C.REDDISH_BROWN),(1,y,3),rotation=bl.Rotation.DEG_90)
    for y in [-6,2]:
        b.add(bl.plate(8,2,color=C.DARK_BROWN),(1,y,10/3),rotation=bl.Rotation.DEG_90)
    # Broad fan of straw, with staggered tips and lengthwise grain.
    plate(6,6,-1,8,3,C.TAN,'straw_core')
    for x in range(-1,5):
        start=10
        length=6 if x in [-1,4] else 8
        b.add(bl.plate(length,1,color=C.BRIGHT_LIGHT_YELLOW if x%2 else C.TAN),(x,start,10/3),rotation=bl.Rotation.DEG_90)
        b.add(bl.tile(6,1,color=C.TAN if x%2 else C.DARK_TAN),(x,start,11/3),rotation=bl.Rotation.DEG_90)
    plate(4,2,0,8,11/3,C.REDDISH_BROWN,'straw_binding')
    for x in [0,2]:
        b.add(bl.tile(2,2,color=C.DARK_BROWN),(x,8,4))
    # Seated robes and yellow feet straddle the shaft.
    plate(6,4,-1,0,11/3,C.BLUE,'robe_hem')
    for x in [-1,3]:
        plate(2,2,x,-1,4,C.YELLOW)
        part('15068',C.YELLOW,x,-1,13/3,name='foot_'+str(x))
    brick(4,2,0,1,4,C.BLUE)
    brick(4,2,0,3,4,C.BLUE)
    for x in [-1,4]:
        b.add(bl.slope(1,2,color=C.BLUE),(x,1,4))
        b.add(bl.slope(1,2,color=C.BLUE),(x,3,4),rotation=bl.Rotation.DEG_180)
    for z in [5,6]:
        brick(4,2,0,1,z,C.BLUE)
        brick(4,1,0,3,z,C.BLUE)
        if z==6:
            brick(4,1,0,4,z,C.BLUE)
        else:
            brick(2,1,0,4,z,C.BLUE)
            brick(1,1,3,4,z,C.BLUE)
    # Shell mounted to the back: a broad green domed carapace.
    shell_mount=part('87087',C.BLUE,2,4,5,'shell_mount',bl.Rotation.DEG_180)
    # This replaces the central rear volume in the upper robe below.
    shell=bl.Element('3960',C.DARK_GREEN)
    spacer=bl.Element('6141',C.DARK_GREEN)
    sp=b.connect(spacer,spacer.find_connector('antistud'),to=shell_mount.find_connector('stud',facing=bl.Direction.BACK))
    b.connect(shell,shell.find_connector('tube'),to=sp.find_connector('stud'),name='shell')
    # Front-reaching arm terminates in a yellow hand wrapped over the shaft.
    brick(2,2,0,-3,11/3,C.YELLOW,'gripping_hand')
    plate(3,2,-1,-3,14/3,C.YELLOW)
    b.add(bl.plate(4,1,color=C.BLUE),(-1,-2,5),rotation=bl.Rotation.DEG_90,name='gripping_sleeve_lower')
    for y in [-2,0]:
        brick(1,1,-1,y,16/3,C.BLUE)
    b.add(bl.plate(4,1,color=C.BLUE),(-1,-2,19/3),rotation=bl.Rotation.DEG_90)
    # Raised opposite arm and gold wand.
    plate(4,2,3,1,7,C.BLUE,'raised_sleeve')
    b.add(bl.brick(2,1,color=C.BLUE),(5,1,22/3),rotation=bl.Rotation.DEG_90)
    brick(1,1,6,1,22/3,C.YELLOW,'wand_hand')
    brick(1,1,6,2,22/3,C.YELLOW)
    wand=None
    for i in range(4):
        wand=part('3062b',C.PEARL_GOLD,6,1,25/3+i,'wand_'+str(i))
    gem=bl.Element('30153',C.TRANS_RED)
    b.connect(gem,'bar',to=wand.find_connector('clip'),name='red_gem')
    # Big yellow turtle head, low snout and a pair of thick circular spectacles.
    plate(2,2,1,2,7,C.YELLOW,'neck')
    for y in [0,2]:
        brick(6,2,-1,y,22/3,C.YELLOW)
    for x in [-1,1,3]:
        brick(2,2,x,1,25/3,C.YELLOW)
    brick(6,1,-1,3,25/3,C.YELLOW)
    for x in [0,3]:
        brick(1,1,x,0,25/3,C.YELLOW)
    mounts=[]
    for x in [-1,4]:
        mounts.append(part('87087',C.YELLOW,x,0,25/3,'eye_mount_'+str(x)))
    bridge=bl.plate(6,1,color=C.BLACK)
    frame=b.connect(bridge,bridge.find_connector('antistud',toward=bl.Direction.RIGHT),to=mounts[0].find_connector('stud',facing=bl.Direction.FRONT),name='spectacle_bridge')
    for i, side in enumerate([bl.Direction.RIGHT,bl.Direction.LEFT]):
        lens=bl.Element('4740',C.BLACK)
        spacer=bl.Element('6141',C.BLACK)
        rim=b.connect(spacer,spacer.find_connector('antistud'),to=frame.find_connector('stud',toward=side))
        ring=b.connect(lens,'tube',to=rim.find_connector('stud'),name='glasses_'+str(i))
        eye=bl.Element('98138p07',C.WHITE)
        b.connect(eye,'tube',to=ring.find_connector('stud'),name='eye_'+str(i))
    # Turtle muzzle projecting beneath the glasses.
    plate(2,2,1,-1,7,C.YELLOW)
    plate(2,1,1,-1,22/3,C.YELLOW)
    b.add(bl.tile(2,1,color=C.YELLOW),(1,-1,23/3),name='snout')
    plate(6,4,-1,0,28/3,C.YELLOW,'head_top')
    # Wide blue hat brim with a tall, tapering cone.
    brick(2,2,1,1,29/3,C.BLUE)
    part('44375b',C.BLUE,1,1,32/3,'hat_brim')
    part('3943b',C.BLUE,0,0,11,'hat_lower')
    part('4032a',C.DARK_BLUE,1,1,13,'hat_band')
    tip=part('3942c',C.BLUE,1,1,40/3,'hat_upper')
    cone=bl.Element('4589',C.BLUE)
    b.connect(cone,cone.find_connector('tube'),to=tip.find_connector('stud'),name='hat_tip')
    return b


def run_tests():
    build=create_build()
    tests=TestContext(build)
    tests.check_no_floating()
    tests.check_no_collisions()
    tests.check_connected(expected_components=1)
    tests.check('at most 400 parts',build.brick_count<=400,str(build.brick_count))
    tests.check('two round spectacles',sum(n.startswith('glasses_') for n in build.names)==2)
    tests.check('wizard accessories',all(n in build.names for n in ['hat_tip','wand_hand','red_gem','shell','gripping_hand']))
    tests.check('broad straw bundle',build.named('straw_core').alignment_width>=6)
    tests.check('wide stable plinth',build.named('plinth_front').alignment_width>=16)
    return tests.report()
