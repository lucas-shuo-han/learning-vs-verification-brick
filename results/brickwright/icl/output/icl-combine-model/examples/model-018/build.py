import bricklayer as bl
from brickwright import TestContext

R=bl.Color.RED
D=bl.Color.DARK_BLUISH_GRAY
K=bl.Color.BLACK
L=bl.Color.LIGHT_BLUISH_GRAY

def create_build():
    b=bl.LegoBuild()
    def p(w,d,x,y,z,c=R,name=None,rot=bl.Rotation.DEG_0):
        return b.add(bl.plate(w,d,c),(x,y,z),rotation=rot,name=name)
    def br(w,d,x,y,z,c=R,name=None,rot=bl.Rotation.DEG_0):
        return b.add(bl.brick(w,d,color=c),(x,y,z),rotation=rot,name=name)
    def sl(w,d,x,y,z,c=R,rot=bl.Rotation.DEG_0):
        return b.add(bl.slope(w,d,color=c),(x,y,z),rotation=rot)
    def el(id,x,y,z,c=R,name=None,rot=bl.Rotation.DEG_0):
        return b.add(bl.Element(id,c),(x,y,z),rotation=rot,name=name)
    def face_disc(mount,c,size='14769',facing=bl.Direction.FRONT):
        e=bl.Element(size,c)
        return b.connect(e,e.find_connector('antistud',toward=bl.Direction.DOWN),to=mount.find_connector('stud',facing=facing,toward=bl.Direction.RIGHT))

    # Six broad feet, squat shins and overlapping armoured thigh beams.
    for side in [-1,1]:
        fx=-4 if side==-1 else 12
        tx=-3 if side==-1 else 8
        for i,y in enumerate([0,3,6]):
            prefix=f'leg_{side}_{i}'
            p(3,2,fx,y,0,K,prefix+'_foot',bl.Rotation.DEG_90)
            br(2,2,fx,y+1,1/3,D,prefix+'_shin')
            p(2,2,fx,y+1,4/3,L)
            p(6,2,tx,y+1,5/3,D,prefix+'_thigh')
            # outer knee cover and upper red strut
            sl(2,2,fx,y+1,2,R)
            p(4,2,tx+1 if side==-1 else tx,y+1,2,R)
            for xx in [fx,fx+1]:
                b.add(bl.tile(1,1,L),(xx,y,1/3))
    # Wide, cross-laminated chassis ties all six legs together.
    p(10,6,0,1,7/3,D,'chassis')
    p(10,2,0,7,7/3,D,'rear_chassis')
    p(8,4,1,0,8/3,R,'shell_base_right',bl.Rotation.DEG_90)
    p(8,4,5,0,8/3,R,'shell_base_left',bl.Rotation.DEG_90)
    br(6,1,2,3,3,R)
    br(6,2,2,4,3,R)
    br(6,2,2,6,3,R)
    # Rounded carapace shoulders and back armour.
    for x in [0,8]:
        for y in [2,4,6]:
            sl(2,2,x,y,3,R,bl.Rotation.DEG_90 if x==0 else bl.Rotation.DEG_270)
    p(8,4,1,3,4,R,'upper_carapace')
    p(8,1,1,7,4,R)
    for x in [1,3,5,7]:
        el('15068',x,6,13/3,R,rot=bl.Rotation.DEG_180)
    for x in [1,7]:
        el('15068',x,3,13/3,R)
    for x in [3,5]:
        el('2412b',x,4,13/3,D)
        el('2412b',x,5,13/3,D)
    # Round glass cockpit with a dark gasket and rounded transparent roof.
    p(6,4,2,-1,3,R,'cockpit_deck')
    el('60474',3,-1,10/3,K,'cockpit_ring')
    el('60474',3,-1,11/3,D)
    el('6222',3,-1,4,bl.Color.TRANS_LIGHT_BLUE,'round_cockpit')
    jumper=el('87580',4,0,5,K)
    dome=bl.Element('3960',bl.Color.TRANS_LIGHT_BLUE)
    b.connect(dome,dome.find_connector('antistud'),to=jumper.find_connector('stud',facing=bl.Direction.UP),name='cockpit_dome')
    # Two short eye stalks flank the cockpit.
    for x in [1,8]:
        p(1,1,x,0,3,D)
        br(1,1,x,0,10/3,D)
        br(1,1,x,0,13/3,R,name=f'eye_stalk_{x}')
        eye=el('11211',x,0,16/3,R,name=f'eye_housing_{x}')
        lens=bl.Element('4740',bl.Color.TRANS_YELLOW)
        spacer=bl.Element('4073',R)
        mount=b.connect(spacer,spacer.find_connector('antistud'),to=eye.find_connector('stud',facing=bl.Direction.FRONT,toward=bl.Direction.RIGHT))
        placed_lens=b.connect(lens,lens.find_connector('tube'),to=mount.find_connector('stud',facing=bl.Direction.FRONT))
        pupil=bl.Element('98138',K)
        b.connect(pupil,pupil.find_connector('tube'),to=placed_lens.find_connector('stud',facing=bl.Direction.FRONT))
        p(2,1,x,0,19/3,R)
    # Forearms are short, rigid mechanical cantilevers integrated into the chassis.
    p(4,2,9,-2,8/3,D,'large_arm',bl.Rotation.DEG_90)
    p(4,2,8,-3,3,D,'large_wrist')
    el('3941',8,-2,10/3,L,'large_pivot')
    el('4032a',8,-2,13/3,R)
    p(4,2,-1,-2,8/3,D,'small_arm',bl.Rotation.DEG_90)
    p(4,2,-3,-3,3,D,'small_wrist')
    el('3941',-1,-2,10/3,L,'small_pivot')
    el('4032a',-1,-2,13/3,R)

    # Enormous open crusher claw: a broad palm and two long tapered jaws.
    p(6,4,10,-6,10/3,R,'giant_palm')
    br(6,2,10,-4,11/3,R)
    p(2,2,10,-8,10/3,R)
    p(2,2,14,-8,10/3,R)
    br(2,2,10,-6,11/3,R)
    br(2,2,14,-6,11/3,R)
    sl(2,2,10,-8,11/3,R)
    sl(2,2,14,-8,11/3,R)
    p(2,2,10,-10,10/3,R)
    p(2,2,14,-10,10/3,R)
    p(2,2,10,-11,11/3,R)
    p(2,2,14,-11,11/3,R)
    for x in [10,14]:
        p(2,2,x,-7,3,D)
    sl(2,2,10,-11,4,bl.Color.TAN,bl.Rotation.DEG_90)
    sl(2,2,14,-11,4,bl.Color.TAN,bl.Rotation.DEG_270)
    for x in [10,14]:
        p(2,2,x,-9,3,D)
        el('15068',x,-6,14/3,R)
    for x in [12,14]:
        el('15068',x,-4,14/3,R,rot=bl.Rotation.DEG_180)

    # Small gripping claw wraps around a stud-locked faceted grey boulder.
    p(4,4,-5,-6,10/3,R,'small_palm')
    br(4,1,-5,-3,11/3,R)
    p(4,1,-5,-8,11/3,R,rot=bl.Rotation.DEG_90)
    p(4,1,-2,-8,11/3,R,rot=bl.Rotation.DEG_90)
    p(4,2,-5,-8,4,D,'rock_cradle')
    sl(1,2,-5,-8,13/3,R)
    sl(1,2,-2,-8,13/3,R)
    br(2,2,-4,-8,13/3,L,'rock_core')
    sl(2,2,-4,-8,16/3,L)
    el('15068',-5,-5,11/3,R,rot=bl.Rotation.DEG_180)
    el('15068',-3,-5,11/3,R,rot=bl.Rotation.DEG_180)
    return b


def run_tests():
    build=create_build()
    tests=TestContext(build)
    tests.check_no_floating()
    tests.check_no_collisions()
    tests.check_connected(expected_components=1)
    tests.check('at most 400 parts',build.brick_count<=400,f'{build.brick_count} parts')
    feet=[p for n,p in build.names.items() if n.endswith('_foot')]
    tests.check('six grounded mechanical feet',len(feet)==6 and all(abs(p.bounding_box[0].z)<0.01 for p in feet),'Six wide feet in two rows of three')
    tests.check('round cockpit and two eyes',all(n in build.names for n in ['round_cockpit','eye_stalk_1','eye_stalk_8']),'Central dome and two raised stalks')
    tests.check('asymmetric claws with captured rock',all(n in build.names for n in ['giant_palm','small_palm','rock_core','rock_cradle']) and build.named('giant_palm').width>build.named('small_palm').width,'Large crusher and smaller rock gripper')
    return tests.report()
