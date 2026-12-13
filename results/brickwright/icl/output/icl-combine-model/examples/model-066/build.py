import bricklayer as bl
from brickwright import TestContext
C=bl.Color

def create_build():
    b=bl.LegoBuild()
    def add(pid,c,x,y,z,r=bl.Rotation.DEG_0,name=None):
        return b.add(bl.Element(pid,c),(x,y,z),rotation=r,name=name)
    def box(a,d,c):
        b.add_raw(bl.fill_box(a,d,c))
    # A rigid soil plinth. The opening is genuinely lower than the surrounding lawn.
    add('91405',C.DARK_BROWN,0,0,0,name='foundation')
    box((0,0,1/3),(16,3,4/3),C.REDDISH_BROWN)
    box((0,3,1/3),(3,7,4/3),C.REDDISH_BROWN)
    box((7,3,1/3),(16,7,4/3),C.REDDISH_BROWN)
    box((0,7,1/3),(16,16,4/3),C.REDDISH_BROWN)
    box((0,0,4/3),(16,3,5/3),C.OLIVE_GREEN)
    box((0,3,4/3),(3,7,5/3),C.OLIVE_GREEN)
    box((7,3,4/3),(16,7,5/3),C.OLIVE_GREEN)
    box((0,7,4/3),(16,16,5/3),C.OLIVE_GREEN)
    add('3031',C.DARK_BROWN,3,3,1/3,name='hole_floor')
    # Low, irregular spoil heap next to the excavation.
    for x,y,pid in [(1,3,'3003'),(1,5,'3022'),(3,7,'3003'),(5,1,'3022')]:
        add(pid,C.DARK_TAN,x,y,5/3)
    for x,y,z in [(1,3,8/3),(1,5,2),(3,7,8/3),(5,1,2)]:
        add('15068',C.REDDISH_BROWN,x,y,z)
    # Roots and seven-brick trunk.
    for x,y,r in [(5,8,bl.Rotation.DEG_270),(9,8,bl.Rotation.DEG_90),(7,6,bl.Rotation.DEG_0),(7,10,bl.Rotation.DEG_180)]:
        b.add(bl.slope(2,2,color=C.REDDISH_BROWN),(x,y,5/3),rotation=r)
    for k in range(7):
        add('3941',C.REDDISH_BROWN,7,8,5/3+k,name='trunk_'+str(k))
    # Three individually identifiable woody limbs, bonded across the trunk.
    b.add(bl.plate(10,2,color=C.REDDISH_BROWN),(3,8,26/3),name='cross_branch')
    b.add(bl.plate(8,2,color=C.REDDISH_BROWN),(7,3,9),rotation=bl.Rotation.DEG_90,name='front_branch')
    b.add(bl.plate(4,2,color=C.REDDISH_BROWN),(3,6,9),rotation=bl.Rotation.DEG_90,name='left_branch')
    b.add(bl.plate(4,2,color=C.REDDISH_BROWN),(11,7,9),rotation=bl.Rotation.DEG_90,name='right_branch')
    # Each sack is built around a rounded belly, sloping shoulders and a tied neck.
    def bag():
        m=bl.LegoBuild()
        def raw(pid,c,x,y,z):
            return m.add_raw(bl.Element(pid,c),bl.Pose(translation=bl.Position(x,y,z)))
        raw('4032',C.YELLOW,0,0,0)
        front=raw('11211',C.YELLOW,0,-0.5,1/3)
        raw('3004',C.YELLOW,0,0.5,1/3)
        raw('98100',C.YELLOW,0,0,4/3)
        raw('4073',C.REDDISH_BROWN,0,0,7/3)
        raw('4073',C.YELLOW,0,0,8/3)
        raw('3062b',C.REDDISH_BROWN,0,0,3)
        tag=bl.Element('3069bpw2',C.TAN)
        m.connect(tag,tag.find_connector('antistud',toward=bl.Position(-0.5,0,0)),to=front.find_connector('stud',facing=bl.Direction.FRONT,toward=bl.Direction.RIGHT),target_rotation=bl.rotation_about(bl.Vec3(1,0,0),90))
        return m
    sack=bag()
    for i,(x,y) in enumerate([(3.5,6.5),(12.5,7.5),(8.5,3.5)]):
        b.add_raw(sack,bl.Pose(translation=bl.Position(x,y,5)),name='money_bag_'+str(i+1))
    # Four large quarter domes form one rounded crown, on a cross-bonded deck.
    for x,y in [(2,7),(11,7),(6,10)]:
        add('2423',C.DARK_GREEN,x,y,28/3)
    add('3022',C.DARK_GREEN,7,7,28/3)
    b.add(bl.plate(8,6,color=C.DARK_GREEN),(4,6,29/3),name='canopy_core')
    b.add(bl.plate(8,2,color=C.DARK_GREEN),(4,4,29/3))
    for x,y,r in [(4,4,270),(8,4,0),(8,8,90),(4,8,180)]:
        add('49612',C.GREEN,x,y,10,bl.Rotation(r//90),name='crown_'+str(r))
    # The tool is clipped discreetly to the lawn, lying beside the dug hole.
    clip=add('15712',C.DARK_TAN,9,3,5/3,name='shovel_rest')
    shovel=bl.Element('3837',C.LIGHT_BLUISH_GRAY)
    b.connect(shovel,'bar',to=clip.find_connector('clip'),target_rotation=bl.rotation_about(bl.Vec3(1,0,0),90),name='shovel')
    for x,y in [(12,3),(13,12),(3,12),(10,13),(8,1)]:
        add('4073',C.GREEN,x,y,5/3)
    return b

def run_tests():
    b=create_build()
    tests=TestContext(b)
    tests.check_no_floating()
    tests.check_no_collisions()
    tests.check_connected(expected_components=1)
    tests.check('at most 400 pieces',b.brick_count<=400,str(b.brick_count))
    tests.check('three suspended money bags',all('money_bag_'+str(i) in b.names for i in range(1,4)))
    tests.check('excavated hole below lawn',b.named('hole_floor').alignment_box[1].z < 5/3)
    tests.check('small shovel included','shovel' in b.names)
    tests.check('broad stable foundation',b.named('foundation').width >= b.width-1)
    bags=[b.named('money_bag_'+str(i)) for i in range(1,4)]
    tests.check('bags clear of ground',all(p.bounding_box[0].z > 4 for p in bags))
    tests.check('three narrow tied necks',sum(n for e,n in b.list_elements().items() if e.ldraw_id=='4073' and e.color==C.REDDISH_BROWN)==3)
    tests.check('rounded green crown',sum(n for e,n in b.list_elements().items() if e.ldraw_id=='49612' and e.color==C.GREEN)==4)
    return tests.report()
