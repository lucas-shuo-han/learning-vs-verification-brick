import bricklayer as bl
from brickwright import TestContext


def create_build():
    b = bl.LegoBuild()
    C=bl.Color
    def part(id,color,x,y,z,name=None,rot=bl.Rotation.DEG_0):
        return b.add(bl.Element(id,color),(x,y,z),rotation=rot,name=name)
    def box(a,c,color,name):
        return b.add_raw(bl.fill_box(a,c,color),name=name)
    # A long, shallow office on a solid interlocked display floor.
    part('92438',C.DARK_BLUISH_GRAY,0,0,0,'floor_front')
    part('3034',C.DARK_BLUISH_GRAY,0,8,0)
    part('3034',C.DARK_BLUISH_GRAY,8,8,0)
    for x in range(0,16,4):
        for y in (0,4): part('3031',C.TAN,x,y,1/3)
        part('3020',C.TAN,x,8,1/3)
    # Rear wall with a deliberately head-cracking, four-stud doorway.
    box((0,9,2/3),(1,10,11/3),C.SAND_GREEN,'rear_right_pier')
    box((5,9,2/3),(16,10,11/3),C.SAND_GREEN,'rear_wall')
    box((0,0,2/3),(1,9,4),C.SAND_GREEN,'side_wall')
    # Thin dark skirting on the exposed wall.
    box((1,8,2/3),(2,9,1),C.DARK_BLUISH_GRAY,'door_jamb_base')
    box((1,9,2/3),(2,10,11/3),C.REDDISH_BROWN,'door_jamb_right')
    box((5,8,2/3),(6,9,11/3),C.REDDISH_BROWN,'door_jamb_left')
    part('3666',C.REDDISH_BROWN,0,9,11/3,'door_lintel')
    part('4477',C.SAND_GREEN,6,9,11/3)
    # Filing cabinets: drawer fronts, contrasting rails and tiny label slots.
    for x in (6,8):
        for level in range(3):
            z=2/3+level
            part('11211',C.LIGHT_BLUISH_GRAY,x,7,z, 'drawer_%s_%s'%(x,level))
            part('3004',C.DARK_BLUISH_GRAY,x,8,z)
            mount=b.named('drawer_%s_%s'%(x,level))
            tile=bl.Element('3069b',C.DARK_BLUISH_GRAY)
            b.connect(tile,tile.find_connector('antistud',toward=bl.Direction.RIGHT),to=mount.find_connector('stud',facing=bl.Direction.FRONT,toward=bl.Direction.RIGHT),name='handle_%s_%s'%(x,level))
        part('3068b',C.LIGHT_BLUISH_GRAY,x,7,11/3,'cabinet_cap_%s'%x)
    # Very low desk, wide enough for two stacks of paperwork.
    for x in (9,14): part('3005',C.DARK_BROWN,x,3,2/3)
    for x in (9,14): part('3005',C.DARK_BROWN,x,4,2/3)
    part('3795',C.REDDISH_BROWN,9,3,5/3,'desktop')
    part('3023',C.WHITE,10,3,2,'paperwork')
    part('3069b',C.WHITE,10,3,7/3)
    part('3069b',C.DARK_BLUE,13,3,2,'inbox')
    # Two real minifigures folded forward at their hip joints, feet stud-mounted.
    def worker(name,x,y,female=False):
        f=bl.minifig(torso_color=C.DARK_PINK if female else C.DARK_BLUE,
            leg_color=C.BLACK if female else C.DARK_BLUISH_GRAY,
            headwear_id='87990' if female else None,headwear_color=C.DARK_BROWN,
            pose=bl.MinifigPose(left_leg=75,right_leg=75,left_arm=15,right_arm=15))
        sole=f.flattened_placements[1].find_connector('antistud',toward=bl.Direction.FRONT)
        # sole is the foremost antistud when the legs are swung up.
        target=b.find_connector('stud',toward=(x+.5,y+.5,2/3),facing=bl.Direction.UP)
        b.connect(f,sole,to=target,target_rotation=bl.rotation_about(bl.Vec3(1,0,0),75),name=name)
    worker('stooping_man',3,8)
    worker('hunched_woman',11,8,True)
    # Cut-away ceiling: its forward half is omitted to expose the cramped interior.
    # Rear lintel and side wall support the spanning plates.
    part('3034',C.WHITE,0,6,4,'ceiling_front_right')
    part('3034',C.WHITE,8,6,4,'ceiling_front_left')
    part('3034',C.WHITE,0,8,4,'ceiling_rear_right')
    part('3034',C.WHITE,8,8,4,'ceiling_rear_left')
    # Interlocked ceiling skin bridges all panel seams.
    for x,w in ((0,6),(6,4),(10,6)):
        b.add(bl.plate(w,4,C.WHITE),(x,6,13/3),name='ceiling_skin_%s'%x)
    # A pendant hangs below the already low ceiling beside the worker's head.
    part('4073',C.DARK_BLUISH_GRAY,14,6,11/3,'light_stem_top')
    part('4073',C.DARK_BLUISH_GRAY,14,6,10/3,'light_stem_bottom')
    part('4740',C.TRANS_YELLOW,14,6,3,'hanging_light')
    # Orient the open cutaway toward the presentation camera.
    presented=bl.LegoBuild()
    turn=bl.Pose(bl.Rotation.DEG_180.matrix)
    for p in b.placements:
        presented.add_raw(p.content,turn.compose(p.pose),name=b.name_of(p))
    return presented


def run_tests():
    b=create_build()
    tests=TestContext(b)
    tests.check_no_floating()
    tests.check_no_collisions()
    tests.check_connected(expected_components=1)
    tests.check('At most 400 parts',b.brick_count<=400,str(b.brick_count))
    tests.check('Two bent workers',all(n in b.names for n in ('stooping_man','hunched_woman')))
    tests.check('Low office',b.named('ceiling_front_right').bounding_box[0].z-2/3 < 3.5)
    tests.check('Filing cabinets and desk',all(n in b.names for n in ('cabinet_cap_6','cabinet_cap_8','desktop')))
    tests.check('Pendant below ceiling', b.named('hanging_light').bounding_box[0].z < b.named('ceiling_front_left').bounding_box[0].z-0.5)
    gap=b.named('ceiling_rear_left').bounding_box[0].z-b.named('cabinet_cap_8').bounding_box[1].z
    tests.check('Cabinets nearly touch ceiling',0 <= gap <= 1/3,str(gap))
    for name in ('stooping_man','hunched_woman'):
        torso=next(p for p in b.named(name).content.flattened_placements if p.content.ldraw_id=='973')
        pose=b.named(name).pose.compose(torso.pose)
        tests.check(name+' bent almost double',abs(pose.rotation.entries[2][2]) < 0.3)
    return tests.report()
