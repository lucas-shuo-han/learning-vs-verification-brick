import bricklayer as bl
from brickwright import TestContext

C=bl.Color

def create_build():
    b=bl.LegoBuild()
    def add(pid,c,x,y,z,name=None,rot=bl.Rotation.DEG_0):
        return b.add(bl.Element(pid,c),(x,y,z),rotation=rot,name=name)
    def box(a,d,c):
        b.add_raw(bl.fill_box(a,d,c))
    # Broad, quiet expanse of sun-baked soil. Upper plates lock the seams.
    for x in (0,16):
        for y in (0,8,16):
            add('92438',C.DARK_TAN,x,y,0)
    for x in (0,8,16,24):
        for y in (0,6,12,18):
            add('3036',C.TAN,x,y,1/3)
    # Low stone foundation and hollow clapboard shell.
    box((4,9,2/3),(16,19,1),C.DARK_BLUISH_GRAY)
    # Thin courses create uneven, sun-bleached wooden siding.
    def siding(x,y,w,d,z,h):
        for k in range(h*3):
            col=C.TAN
            if (k + x + y)%11==2: col=C.DARK_TAN
            if (k + 2*x + y)%13==5: col=C.WHITE
            box((x,y,z+k/3),(x+w,y+d,z+(k+1)/3),col)
    # Front around the doorway and two dark glazed windows.
    for x in (4,7,12,15): siding(x,9,1,1,1,6)
    for x in (5,13):
        siding(x,9,2,1,1,1)
        b.add(bl.window(2,1,3,pane_color=C.TRANS_BLACK,frame_color=C.WHITE),(x,9,2),name='front_window_'+str(x))
        siding(x,9,2,1,5,2)
    b.add(bl.door(4,1,6,door_variant=bl.DoorVariant.WINDOWED,door_color=C.DARK_BROWN,frame_color=C.TAN),(8,9,1),name='front_door')
    # Side elevations have a window in each wall, leaving an empty interior.
    for x in (4,15):
        siding(x,10,1,3,1,6)
        siding(x,15,1,3,1,6)
        siding(x,13,1,2,1,2)
        b.add(bl.window(2,1,2,pane_color=C.TRANS_BLACK,frame_color=C.WHITE),(x,13,3),rotation=bl.Rotation.DEG_90,name='side_window_'+str(x))
        siding(x,13,1,2,5,2)
    siding(4,18,6,1,1,6)
    siding(10,18,6,1,1,6)
    # Eave tie plates and steep charcoal roof with a continuous ridge.
    for y in (9,13,17):
        b.add(bl.plate(12,2,C.DARK_BROWN),(4,y,7))
    for x,direction in ((3,bl.Direction.RIGHT),(10,bl.Direction.LEFT)):
        b.add_raw(bl.fill_slope((x,8,7+1/3),(x+7,20,12+1/3),toward=direction,color=C.DARK_BLUISH_GRAY))
    for y in (8,12,16): b.add(bl.tile(4,2,C.BLACK),(9,y,12+1/3),rotation=bl.Rotation.DEG_90)
    # Porch: worn deck, approach steps, slender timber posts and shallow canopy.
    box((6,5,2/3),(14,9,1),C.DARK_BROWN)
    for x in range(6,14):
        b.add(bl.plate(4,1,C.MEDIUM_NOUGAT if x%3 else C.DARK_TAN),(x,5,1),rotation=bl.Rotation.DEG_90)
    b.add(bl.plate(4,2,C.DARK_TAN),(8,3,2/3),name='porch_step')
    for x in (6,13):
        for z in range(5): add('3062b',C.DARK_BROWN,x,5,4/3+z)
    b.add(bl.plate(8,4,C.DARK_BROWN),(6,5,6+1/3),name='porch_canopy')
    for x in (6,10):
        b.add(bl.slope(4,3,1,C.DARK_BLUISH_GRAY),(x,5,6+2/3))
    # Tall open steel windmill: paired tapered trusses tied across their depth.
    for y in (12,15):
        b.add(bl.plate(6,2,C.DARK_BLUISH_GRAY),(23,y,2/3))
        add('64448',C.DARK_BLUISH_GRAY,23,y,1,name='lower_truss_'+str(y))
        add('64449',C.DARK_BLUISH_GRAY,23,y,6+1/3,name='upper_truss_'+str(y))
    for x in (23,27):
        b.add(bl.plate(4,2,C.DARK_BLUISH_GRAY),(x,12,6),rotation=bl.Rotation.DEG_90)
    b.add(bl.plate(4,2,C.DARK_BLUISH_GRAY),(25,12,16+1/3),rotation=bl.Rotation.DEG_90,name='windmill_crown')
    mount=add('3700',C.DARK_BLUISH_GRAY,25,12,16+2/3,name='rotor_bearing')
    axle=bl.Element('4519',C.BLACK)
    shaft=b.connect(axle,'axle',to=mount.find_connector('pin_hole'),name='rotor_shaft')
    fan=bl.Element('41530',C.LIGHT_BLUISH_GRAY)
    b.connect(fan,'axle_hole',to=shaft.find_connector('axle'),target_position=(26,11,16+2/3+7/12),name='eight_blade_rotor')
    # A narrow tail boom and upright weather vane behind the rotor.
    b.add(bl.plate(6,1,C.DARK_BLUISH_GRAY),(25,14,16+2/3),rotation=bl.Rotation.DEG_90,name='tail_boom')
    tail_mount=add('87087',C.DARK_BLUISH_GRAY,25,19,17,rot=bl.Rotation.DEG_90)
    vane=bl.tile(2,2,C.LIGHT_BLUISH_GRAY)
    b.connect(vane,vane.find_connector('antistud',toward=bl.Direction.RIGHT),to=tail_mount.find_connector('stud',facing=bl.Direction.LEFT),name='tail_vane')
    # Only a few stones and bleached patches break the surrounding emptiness.
    for x,y,w in [(14,3,4),(14,21,4),(2,3,2),(19,5,4),(22,20,3),(3,21,4),(29,8,2),(18,15,2),(10,1,3)]:
        b.add(bl.tile(w,1,C.DARK_TAN),(x,y,2/3))
    return b


def run_tests():
    b=create_build()
    tests=TestContext(b)
    tests.check_no_floating()
    tests.check_no_collisions()
    tests.check_connected(expected_components=1)
    tests.check('At most 400 parts',b.brick_count<=400,str(b.brick_count))
    tests.check('Tall open farm windmill',b.named('windmill_crown').center.z>15,'Lattice crown above farmhouse roof')
    tests.check('Eight-bladed farm rotor',b.named('eight_blade_rotor').content.ldraw_id=='41530','Eight thin radial metal blades')
    tests.check('Front porch and door',all(n in b.names for n in ('porch_canopy','porch_step','front_door')),'Covered porch with steps')
    return tests.report()

