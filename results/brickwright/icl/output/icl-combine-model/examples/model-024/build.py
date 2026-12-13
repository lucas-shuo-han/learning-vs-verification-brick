import bricklayer as bl
from brickwright import TestContext


def create_build():
    b = bl.LegoBuild()
    C=bl.Color
    def put(pid,col,pos,rot=bl.Rotation.DEG_0,name=None):
        return b.add(bl.Element(pid,col),pos,rotation=rot,name=name)
    # Compact four-stud-wide ride-on chassis and two axles.
    for y in (1,8):
        axle=put('2926',C.RED,(0,y,1),name=f'axle_{y}')
        for side in (bl.Direction.LEFT,bl.Direction.RIGHT):
            b.connect(bl.Element('4624c01',C.YELLOW),'hinge_3_on',
                      to=axle.find_connector('hinge_3_in',toward=side),name=f'wheel_{y}_{side.name}')
    put('3030',C.RED,(0,0,4/3),bl.Rotation.DEG_90,'chassis')
    # Boiler core, with rounded red shoulders and a yellow band.
    put('3001',C.RED,(0,1,5/3),name='boiler_lower')
    put('3001',C.RED,(0,3,5/3))
    put('3004',C.RED,(1,0,5/3))
    front=put('11211',C.RED,(1,0,8/3),name='front_mount')
    put('3001',C.RED,(0,1,8/3))
    put('3001',C.RED,(0,3,8/3))
    for y,col in ((1,C.RED),(3,C.YELLOW)):
        pid='3039' if y==1 else '15068'
        put(pid,col,(0,y,11/3),bl.Rotation.DEG_270)
        put(pid,col,(2,y,11/3),bl.Rotation.DEG_90)
    # Smooth green smokebox disc centered with a sideways jumper.
    jump=bl.Element('15573',C.GREEN)
    jp=b.connect(jump,jump.find_connector('antistud',toward=bl.Direction.RIGHT),
                 to=front.find_connector('stud',facing=bl.Direction.FRONT,toward=bl.Direction.RIGHT),
                 target_rotation=bl.rotation_about(bl.Vec3(1,0,0),90),name='front_jumper')
    dish=bl.Element('67095',C.GREEN)
    b.connect(dish,dish.find_connector('antistud',toward=bl.Position(0,0,0)),to=jp.find_connector('stud',facing=bl.Direction.FRONT),name='green_front')
    # Tall blue stack with a broad lip, on a yellow saddle.
    saddle=put('3022',C.YELLOW,(1,1,14/3),name='funnel_saddle')
    put('3941',C.BLUE,(1,1,5),name='blue_funnel')
    put('4032a',C.BLUE,(1,1,6),name='funnel_lip')
    put('14769',C.BLACK,(1,1,19/3),name='funnel_mouth')
    # Open rear cab: low red sides, a backrest, no roof.
    for x in (0,3):
        put('3004',C.RED,(x,6,5/3),bl.Rotation.DEG_90)
        put('3069b',C.RED,(x,6,8/3),bl.Rotation.DEG_90)
    put('3010',C.RED,(0,9,5/3),name='cab_back')
    put('3710',C.RED,(0,9,8/3))
    put('3069b',C.RED,(0,9,3))
    put('3069b',C.RED,(2,9,3))
    # Seated pink pig: round tummy, forward feet and expressive pig head.
    put('3022',C.DARK_PURPLE,(1,7,5/3),name='seat')
    tummy=put('30367',C.BRIGHT_PINK,(1,7,2),name='pig_body')
    for x in (1,2):
        put('3024',C.BRIGHT_PINK,(x,6,5/3),name=f'pig_foot_{x}')
    head=bl.Element('67887p01',C.BRIGHT_PINK)
    hp=b.connect(head,'antistud',to=tummy.find_connector('stud',facing=bl.Direction.UP),name='pig_head')
    b.connect(bl.Element('4485b',C.DARK_PURPLE),'tube',to=hp.find_connector('stud',facing=bl.Direction.UP),name='purple_cap')
    # Flat, rail-free paved display base. All four tyres touch its surface.
    # A discreet vertical bar and two clips retain the ride on the base,
    # rather than relying on tyre friction for connectivity.
    model=bl.LegoBuild()
    model.add(bl.Element('92438',C.DARK_TAN),(-2,-3,0),rotation=bl.Rotation.DEG_90,name='base')
    model.add_raw(bl.translate_to_ground(b),bl.Pose(translation=bl.Position(0,0,2/3)),name='locomotive')
    for x in (-2,0,2,4):
        for y in range(-3,13,2):
            if (x,y)==(0,5):
                for dx,dy in ((1,0),(0,1),(1,1)):
                    model.add(bl.tile(1,1,C.TAN),(x+dx,y+dy,1/3))
            else:
                model.add(bl.Element('3068b',C.TAN),(x,y,1/3))
    model.add(bl.Element('3024',C.BLACK),(0,5,1/3))
    model.add(bl.Element('60897',C.BLACK),(0,5,2/3),rotation=bl.Rotation.DEG_270)
    model.add_raw(bl.Element('60897',C.BLACK),bl.Pose(rotation=bl.Rotation.DEG_270.matrix,translation=bl.Position(.5,5.5,31/24)))
    model.add_raw(bl.Element('87994',C.BLACK),bl.Pose(translation=bl.Position(-.5,5.5,2/3)))
    return model


def run_tests():
    build=create_build()
    tests=TestContext(build)
    tests.check_no_floating()
    tests.check_no_collisions()
    tests.check_connected(expected_components=1)
    tests.check('Part budget',build.brick_count<=400,f'{build.brick_count} / 400')
    tests.check('Four small wheels',sum(p.content.ldraw_id=='4624c01' for p in build.flattened_placements)==4,'Two wheels per axle')
    tests.check('Pig with purple cap',any(p.content.ldraw_id=='67887p01' for p in build.flattened_placements) and any(p.content.ldraw_id=='4485b' and p.content.color==bl.Color.DARK_PURPLE for p in build.flattened_placements),'Pink seated pig in open cab')
    wheels=[p for p in build.flattened_placements if p.content.ldraw_id=='4624c01']
    tests.check('Tyres directly on paved base',all(abs(p.bounding_box[0].z-2/3)<1e-6 for p in wheels),'Four equal-height wheel contacts; no rails')
    train=build.named('locomotive').content
    tests.check('Blue funnel and green circular front',train.named('blue_funnel').content.color==bl.Color.BLUE and train.named('green_front').content.color==bl.Color.GREEN,'Blue chimney and green 3-stud round smokebox')
    tests.check('Yellow boiler detailing',sum(p.content.color==bl.Color.YELLOW and p.content.ldraw_id!='4624c01' for p in train.flattened_placements)>=3,'Yellow curved boiler band and chimney saddle')
    tests.check('Compact stable footprint',build.width==8 and build.depth==16,'Single connected 8 x 16 stud base')
    return tests.report()
