import bricklayer as bl
from brickwright import TestContext

# Compact Minecraft-style starter shelter, open at the rear for viewing.
def create_build():
    b = bl.LegoBuild()
    C = bl.Color
    def put(part, color, x,y,z, name=None, rot=bl.Rotation.DEG_0):
        return b.add(bl.Element(part,color),(x,y,z),rotation=rot,name=name)
    # Two floor slabs, tied together by walls and furniture.
    put('3028',C.REDDISH_BROWN,0,0,0,'floor_front')
    put('3029',C.REDDISH_BROWN,0,6,0,'floor_back')
    soil=[C.REDDISH_BROWN,C.REDDISH_BROWN,C.REDDISH_BROWN,C.DARK_BROWN,C.MEDIUM_BROWN]
    # Five courses of crude dirt. Running bond stitches each corner.
    for level in range(5):
        z=1/3+level
        # Front leaves a four-stud timber doorway.
        for x in (0,2,8,10):
            put('3004',soil[(x//2+level*3)%5],x,0,z)
        for x in (0,11):
            if level%2==0:
                spans=[(1,2),(3,2),(5,2),(7,2),(9,1)]
            else:
                spans=[(1,1),(2,2),(4,2),(6,2),(8,2)]
            for y,n in spans:
                put('3004' if n==2 else '3005',soil[(y+level+x)%5],x,y,z,rot=bl.Rotation.DEG_90)
    # A timber plank door, inset visually through its contrasting oak colors.
    for x in range(4,8):
        for level in range(5):
            put('3005',C.DARK_TAN if x%2 else C.MEDIUM_NOUGAT,x,0,1/3+level,
                'door_plank_%s_%s'%(x,level))
    # A dark stud on the outside is the door latch.
    # Replace one plank cell with a side-studded brick.
    b.remove('door_plank_7_2')
    latch=put('87087',C.DARK_TAN,7,0,7/3,'door_latch_mount')
    cap=bl.Element('3070b',C.BLACK)
    b.connect(cap,'antistud',to=latch.find_connector('stud',facing=bl.Direction.FRONT),name='door_handle')
    # Roof slabs tie all wall courses and planks into one sturdy assembly.
    put('3028',C.REDDISH_BROWN,0,0,16/3,'roof_front')
    put('3029',C.REDDISH_BROWN,0,6,16/3,'roof_back')
    # A continuous flat, pixelated grass cap; seams cross the slab joint.
    for y in range(0,10,2):
        for x in range(0,12,2):
            color=[C.GREEN,C.GREEN,C.BRIGHT_GREEN,C.DARK_GREEN][(x//2+3*y//2)%4]
            put('3022',color,x,y,17/3,'grass_%s_%s'%(x,y))
    # Wooden bed frame, white pillow at its front, saturated red cover.
    for y in (4,6,8):
        put('3021',C.DARK_BROWN,1,y,1/3,'bed_frame_%s'%y)
    for y in (4,6,8):
        put('3021',C.WHITE if y==4 else C.RED,1,y,2/3)
        for x in (1,2,3):
            put('3069b',C.WHITE if y==4 else C.RED,x,y,1,rot=bl.Rotation.DEG_90)
    # Crafting block: checkerboard timber sides and nine-square working grid.
    for x in range(8,11):
        for y in range(6,9):
            put('3005',C.DARK_BROWN if (x+y)%2 else C.MEDIUM_NOUGAT,x,y,1/3)
            put('3024',C.REDDISH_BROWN,x,y,4/3)
            put('3070b',C.DARK_BROWN if x==9 or y==7 else C.TAN,x,y,5/3,'craft_grid_%s_%s'%(x,y))
    # One pixel torch, cantilevered from the inner front wall.
    # Thin mounting ledge locks onto the exposed wall stud in a deliberate notch.
    # The ledge occupies one plate of the fourth dirt course.
    # Locate a wall brick and replace it with plate courses around the torch seat.
    target=next(p for p in b.placements if p.content==bl.Element('3004',soil[(8//2+3*3)%5]) and p.alignment_box[0]==bl.Position(8,0,10/3))
    b.remove(target)
    put('3023',C.REDDISH_BROWN,8,0,10/3)
    put('3024',C.REDDISH_BROWN,8,0,11/3)
    put('3023',C.REDDISH_BROWN,8,0,4)
    put('3023',C.DARK_BROWN,9,0,11/3, 'torch_bracket',bl.Rotation.DEG_90)
    # The split plate course captures the cantilever without overlaps.
    put('3024',C.REDDISH_BROWN,9,1,4,'torch_stem')
    put('3024',C.YELLOW,9,1,13/3,'torch_light')
    put('3070b',C.TRANS_ORANGE,9,1,14/3,'torch_tip')
    person=bl.minifig(skin_color=C.LIGHT_NOUGAT,torso_color=C.DARK_TURQUOISE,leg_color=C.DARK_BLUE)
    person.remove('head')
    person.connect(bl.Element('19729p02',C.LIGHT_NOUGAT),'tube',to=person.named('body').find_connector('stud'),name='head')
    b.add(person,(5,5,1/3),rotation=bl.Rotation.DEG_180,name='occupant')
    return b


def run_tests():
    b=create_build()
    tests=TestContext(b)
    tests.check_no_floating()
    tests.check_no_collisions()
    tests.check_connected(expected_components=1)
    tests.check('At most 400 parts',b.brick_count<=400,str(b.brick_count))
    tests.check('Flat grass roof',len([n for n in b.names if n.startswith('grass_')])==30)
    tests.check('Red bed and crafting grid', 'bed_frame_4' in b.names and len([n for n in b.names if n.startswith('craft_grid_')])==9)
    tests.check('One wall torch','torch_bracket' in b.names and 'torch_tip' in b.names)
    rear_obstructions=[p for p in b.flattened_placements if p.bounding_box[0].y>=9 and p.bounding_box[0].x>=1 and p.bounding_box[1].x<=11 and p.bounding_box[0].z>=2 and p.bounding_box[1].z<=5]
    tests.check('Open rear above the furniture',not rear_obstructions)
    browns={bl.Color.REDDISH_BROWN,bl.Color.DARK_BROWN,bl.Color.MEDIUM_BROWN,bl.Color.MEDIUM_NOUGAT,bl.Color.DARK_TAN}
    tests.check('Predominantly earthen and timber construction',sum(p.content.color in browns for p in b.flattened_placements)>b.brick_count/2)
    head_top=b.named('occupant').bounding_box[1].z
    tests.check('Low ceiling above occupant',0 < 16/3-head_top < 1.5,str(16/3-head_top))
    return tests.report()
