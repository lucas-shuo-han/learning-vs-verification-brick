import bricklayer as bl
from brickwright import TestContext


def create_build():
    b = bl.LegoBuild()
    C = bl.Color
    def put(pid, color, x, y, z, rot=bl.Rotation.DEG_0, name=None):
        return b.add(bl.Element(pid,color),(x,y,z),rotation=rot,name=name)
    def box(a, d, color, name=None):
        return b.add_raw(bl.fill_box(a,d,color),name=name)
    # A low, broad, solid display cradle locked into the belly.
    put('3032',C.DARK_BLUISH_GRAY,1,7,0,name='cradle_foot')
    box((2,7,1/3),(6,11,1),C.LIGHT_BLUISH_GRAY,'cradle')
    # Continuous underside and overlapping structure.
    for y in (2,6,10):
        put('3032',C.GREEN,1,y,1)
    put('3020',C.GREEN,2,0,1)
    put('3020',C.GREEN,2,14,1)
    put('3032',C.DARK_GREEN,2,0,2/3,bl.Rotation.DEG_90)
    put('3031',C.DARK_GREEN,2,13,2/3)
    put('3710',C.GREEN,2,16,1)
    box((1,4,4/3),(7,14,3),C.GREEN,'hull')
    box((1,2,4/3),(7,4,2),C.GREEN)
    box((2,0,4/3),(6,2,2),C.GREEN)
    box((2,14,4/3),(6,16,3),C.GREEN)
    # Stepped backing follows the underside of the curved nose.
    box((1,2,2),(7,3,7/3),C.GREEN)
    box((1,3,2),(7,4,8/3),C.GREEN)
    # Six-stud curved bow, with a soft sloping crown.
    for x in (1,3,5):
        put('93606',C.GREEN,x,0,2,name='bow_'+str(x))
    # Rounded shoulders on both sides of the cargo body.
    for y in (4,6,8,10):
        put('15068',C.GREEN,0,y,3,bl.Rotation.DEG_90)
        put('15068',C.GREEN,6,y,3,bl.Rotation.DEG_270)
    for y in (4,6,8,10,12):
        put('3020',C.GREEN,2,y,3)
    # Raised cockpit: green lower rim, dark wrap-around glazing, curved roof.
    box((2,5,10/3),(6,9,13/3),C.GREEN,'cockpit_base')
    put('3037',C.GREEN,2,3,10/3)
    box((2,5,13/3),(6,9,5),C.TRANS_BLACK,'window_strip')
    for x in (2,4):
        put('93606',C.GREEN,x,5,5,name='cockpit_roof_'+str(x))
    # Rear cargo hatch with contrasting latch and postal stripe.
    put('3068b',C.DARK_GREEN,2,10,10/3)
    put('3068b',C.DARK_GREEN,4,10,10/3)
    put('3069b',C.WHITE,3,12,10/3)
    put('3069b',C.PEARL_GOLD,3,13,10/3)
    # Red lateral tail fins, paired and swept back.
    for side,x in [('right',-2),('left',6)]:
        put('3032',C.RED,x,13,3,bl.Rotation.DEG_90,name='fin_'+side)
        put('30363',C.RED,x,13,10/3)
        put('30363',C.RED,x+2,13,10/3)
    # Tail top, and a tall third (dorsal) fin.
    put('3020',C.GREEN,2,14,3)
    box((3,14,10/3),(5,16,13/3),C.RED,'fin_dorsal_base')
    put('3298',C.RED,3,14,13/3,name='fin_dorsal_tip')
    # Rear-facing cylindrical engine, attached to two real side studs.
    mount=put('11211',C.DARK_BLUISH_GRAY,3,16,4/3,bl.Rotation.DEG_180,name='engine_mount')
    disc=bl.Element('60474',C.DARK_BLUISH_GRAY)
    eng=b.connect(disc,disc.find_connector('antistud',toward=bl.Position(0.5,0.5,0)),
                  to=mount.find_connector('stud',facing=bl.Direction.BACK,toward=bl.Direction.LEFT),
                  target_rotation=bl.rotation_about(bl.Vec3(1,0,0),-90),name='engine_ring')
    nozzle=bl.Element('4032a',C.BLACK)
    n=b.connect(nozzle,nozzle.find_connector('antistud',toward=bl.Position(0.5,0.5,0)),
                to=eng.find_connector('stud',toward=bl.Position(4.5,20,1.9166666667)),
                target_rotation=bl.rotation_about(bl.Vec3(1,0,0),-90),name='engine_nozzle')
    glow=bl.Element('4032a',C.TRANS_ORANGE)
    b.connect(glow,glow.find_connector('antistud',toward=bl.Position(0.5,0.5,0)),
              to=n.find_connector('stud',toward=bl.Position(4.5,20,1.9166666667)),
              target_rotation=bl.rotation_about(bl.Vec3(1,0,0),-90),name='engine_glow')
    return b


def run_tests():
    build=create_build()
    tests=TestContext(build)
    tests.check_no_floating()
    tests.check_no_collisions()
    tests.check_connected(expected_components=1)
    tests.check('At most 400 parts',build.brick_count<=400,str(build.brick_count))
    tests.check('Three red tail fins',all(n in build.names for n in ('fin_right','fin_left','fin_dorsal_tip')))
    tests.check('Raised cockpit',build.named('cockpit_roof_2').center.z > build.named('hull').center.z+1)
    tests.check('Solid low cradle',build.named('cradle').height<=1)
    return tests.report()
