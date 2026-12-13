import bricklayer as bl
from brickwright import TestContext

BLUE = bl.Color.BLUE
WHITE = bl.Color.WHITE


def capsule(n=1, extra_plates=0):
    """A balloon bubble: narrow foot, swollen cylinder, and domed end."""
    b = bl.LegoBuild()
    b.add_raw(bl.Element('24947', BLUE), name='lower_round')
    z = 4/3
    for i in range(n):
        b.add_raw(bl.Element('3941', BLUE), bl.Pose(translation=bl.Position(0,0,z)))
        z += 1
    for i in range(extra_plates):
        b.add_raw(bl.Element('4032', BLUE), bl.Pose(translation=bl.Position(0,0,z)))
        z += 1/3
    b.add_raw(bl.Element('30367c', BLUE), bl.Pose(translation=bl.Position(0,0,z)), name='upper_round')
    return b


def create_build():
    b = bl.LegoBuild()
    # Two overlapping courses make the broad white display plinth rigid.
    for y,d in [(0,6),(6,8),(14,6)]:
        b.add(bl.plate(16,d,WHITE),(0,y,0))
    for x in (0,8):
        for y,d in [(0,8),(8,8),(16,4)]:
            b.add(bl.plate(8,d,WHITE),(x,y,1/3))
    feet={(6,6),(8,6),(6,13),(8,13)}
    for x in range(0,16,2):
        for y in range(0,20,2):
            cells={(x+i,y+j) for i in range(2) for j in range(2)}
            if cells & feet:
                for xx,yy in sorted(cells):
                    elem=bl.plate(1,1,WHITE) if (xx,yy) in feet else bl.tile(1,1,WHITE)
                    b.add(elem,(xx,yy,2/3))
            else:
                b.add(bl.tile(2,2,WHITE),(x,y,2/3))
    # Four rounded weight-bearing legs, anchored to the plinth studs.
    for i,(x,y) in enumerate(sorted(feet)):
        b.add_raw(capsule(2),bl.Pose(translation=bl.Position(x+.5,y+.5,1)),name=f'leg_{i}')
    for label,y in [('front',6),('rear',13)]:
        b.add(bl.plate(3,1,BLUE),(6,y,16/3),name=label+'_leg_twist')
        b.add(bl.Element('87087' if label=='front' else '4070',BLUE),(7,y,17/3),rotation=bl.Rotation.DEG_180,name=label+'_joint')
    # Horizontal belly joins both leg pairs through narrow end knots.
    body=capsule(2,2)
    b.connect(body,body.named('lower_round').find_connector('tube'),
              to=b.named('front_joint').find_connector('stud',facing=bl.Direction.BACK),
              target_rotation=bl.rotation_about(bl.Vec3(1,0,0),-90),name='body')
    # Neck and raised tail rise from the shoulder and rump twists.
    for name,joint in [('neck','front_joint'),('tail','rear_joint')]:
        seg=capsule(1)
        b.connect(seg,seg.named('lower_round').find_connector('tube'),
                  to=b.named(joint).find_connector('stud',facing=bl.Direction.UP),name=name)
    b.add(bl.Element('87087',BLUE),(7,6,10),name='head_joint')
    muzzle=capsule(1)
    b.connect(muzzle,muzzle.named('lower_round').find_connector('tube'),
              to=b.named('head_joint').find_connector('stud',facing=bl.Direction.FRONT),
              target_rotation=bl.rotation_about(bl.Vec3(1,0,0),90),name='long_muzzle')
    b.add(bl.plate(3,1,BLUE),(6,6,11),name='ear_twist')
    for i,x in enumerate((6.5,8.5)):
        b.add_raw(capsule(1),bl.Pose(translation=bl.Position(x,6.5,34/3)),name=f'ear_{i}')
    return b


def run_tests():
    b=create_build()
    tests=TestContext(b)
    tests.check_no_floating()
    tests.check_no_collisions()
    tests.check_connected(expected_components=1)
    tests.check('part budget', b.brick_count <=400, f'{b.brick_count} / 400 parts')
    tests.check('four anchored legs',all(f'leg_{i}' in b.names for i in range(4)))
    tests.check('two upright ears',all(b.named(f'ear_{i}').height>3 for i in range(2)))
    tests.check('raised tail',b.named('tail').bounding_box[1].z>b.named('body').bounding_box[1].z+2)
    tests.check('long muzzle',b.named('long_muzzle').depth>3.8)
    tests.check('wide stable plinth',b.named('leg_0').bounding_box[0].z==1 and b.width>=16)
    sculpture_names=['body','neck','tail','long_muzzle']+[f'ear_{i}' for i in range(2)]+[f'leg_{i}' for i in range(4)]
    tests.check('blue rounded balloon segments',all(all(p.content.color == BLUE for p in b.named(n).content.flattened_placements) for n in sculpture_names))
    tests.check('four stud-anchored feet',all(abs(b.named(f'leg_{i}').bounding_box[0].z-1)<1e-6 for i in range(4)))
    return tests.report()
