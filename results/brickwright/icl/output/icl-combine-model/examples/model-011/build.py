import bricklayer as bl
from brickwright import TestContext
C=bl.Color

def create_build():
    b=bl.LegoBuild()
    def add(pid,c,x,y,z,r=0,name=None):
        return b.add(bl.Element(pid,c),(x,y,z),bl.Rotation(r),name=name)
    def box(x,y,z,w,d,h,c):
        b.add_raw(bl.fill_box((x,y,z),(x+w,y+d,z+h),c))
    spans=[(4,8),(2,12),(0,16),(0,16),(0,16),(0,16),(2,12),(4,8)]
    # Cross-bonded bottom crust and substantial cooked patty.
    for i,(start,length) in enumerate(spans):
        box(2*i,start,1,2,length,1/3,C.DARK_TAN)
        box(start,2*i,4/3,length,2,1,C.TAN)
        if i in (2,5):
            box(1,2*i,7/3,14,2,1,C.REDDISH_BROWN)
            add('11211',C.REDDISH_BROWN,0,2*i,7/3,3,name=f'wheel_mount_left_{i}')
            add('11211',C.REDDISH_BROWN,15,2*i,7/3,1,name=f'wheel_mount_right_{i}')
        else:
            box(start,2*i,7/3,length,2,1,C.REDDISH_BROWN)
        box(2*i,start,10/3,2,length,1/3,C.YELLOW)
        box(start,2*i,11/3,length,2,1/3,C.GREEN)
    # Ruffled lettuce projects beyond the sandwich in individual lobes.
    lettuce=[(3,1,0),(11,1,0),(1,3,3),(14,3,1),(0,7,3),(14,8,1),(3,13,2),(11,14,2)]
    lettuce_cells=set()
    for x,y,r in lettuce:
        add('15068',C.BRIGHT_GREEN,x,y,4,r)
        lettuce_cells.update((xx,yy) for xx in range(x,x+2) for yy in range(y,y+2))
    # Top bun: a continuous baked ring surrounding the open cockpit.
    # Small rows allow the hole to be genuinely empty rather than painted black.
    for y in range(16):
        lo,ln=spans[y//2]
        ranges=[(lo,lo+ln)] if not 6<=y<12 else [(lo,3),(13,lo+ln)]
        for a,e in ranges:
            if e>a:
                runs=[]
                for x in range(a,e):
                    if (x,y) not in lettuce_cells:
                        if runs and runs[-1][-1]==x-1: runs[-1].append(x)
                        else: runs.append([x])
                for run in runs: box(run[0],y,4,len(run),1,1,C.TAN)
                box(a,y,5,e-a,1,1/3,C.TAN)
    for x in range(2,14,2):
        add('15068',C.TAN,x,2,16/3)
        add('15068',C.TAN,x,12,16/3,2)
    for y in range(4,12,2):
        add('15068',C.TAN,1,y,16/3,3)
        add('15068',C.TAN,13,y,16/3,1)
    # Sesame seeds on the broad front cap and rear edge.
    for i,(x,y) in enumerate([(4,4),(7,5),(10,4),(12,5),(5,1),(9,1),(4,14),(8,14),(11,14),(0,6),(15,10)]):
        add('98138',C.WHITE,x,y,16/3,name=f'sesame_{i}')
    # Four thick circular pickle slices. Stacked round plates form dark rind;
    # a pale-green face and seed dots make the vegetable identity unmistakable.
    for side in ('left','right'):
        for i in (2,5):
            wheel=bl.LegoBuild()
            for k,c in enumerate([C.DARK_GREEN,C.GREEN,C.GREEN,C.DARK_GREEN]):
                wheel.add(bl.Element('11213',c),(0,0,k/3))
            wheel.add(bl.Element('60474',C.LIME),(1,1,4/3))
            for x,y in [(2,1),(4,2),(3,4),(1,3)]:
                wheel.add(bl.Element('98138',C.TAN),(x,y,5/3))
            mount=b.named(f'wheel_mount_{side}_{i}')
            direction=bl.Direction.RIGHT if side=='left' else bl.Direction.LEFT
            target=mount.find_connector('stud',facing=direction,toward=bl.Direction.FRONT)
            source=wheel.find_connector('antistud',toward=(3,3,0))
            b.connect(wheel,source,to=target,target_rotation=bl.rotation_about(bl.Vec3(0,1,0),-90 if side=='left' else 90),name=f'pickle_{side}_{i}')
    # Seated yellow sponge: brown shorts, white waistband, square porous head.
    box(4,8,4,4,2,1,C.REDDISH_BROWN)
    box(4,8,5,4,2,1/3,C.WHITE)
    box(4,8,16/3,4,2,1,C.YELLOW)
    box(3,9,19/3,6,1,1/3,C.YELLOW)
    box(4,9,20/3,4,1,5/3,C.YELLOW)
    add('3005',C.YELLOW,4,8,19/3)
    mouth=add('11211',C.YELLOW,5,8,19/3)
    add('3005',C.YELLOW,7,8,19/3)
    for x in (4,6):
        p=add('11211',C.YELLOW,x,8,22/3)
        eye=bl.Element('98138p07',C.WHITE)
        b.connect(eye,'antistud',to=p.find_connector('stud',facing=bl.Direction.FRONT,toward=bl.Direction.RIGHT),name=f'sponge_eye_{x}')
    for j,s in enumerate(mouth.find_connectors('stud',facing=bl.Direction.FRONT)):
        b.connect(bl.Element('3070b',C.WHITE),'antistud',to=s,name=f'sponge_tooth_{j}')
    for x in range(4,8):
        add('3070b',C.YELLOW,x,8,25/3)
        add('98138' if x in (4,7) else '3070b',C.BRIGHT_LIGHT_ORANGE if x in (4,7) else C.YELLOW,x,9,25/3)
    for x in (3,8):
        add('3005',C.YELLOW,x,9,16/3)
        # Arms are locked into the full-width shoulder plate above.
    # Pink starfish: lime shorts, broad belly, two arms, and pointed crown.
    box(10,9,4,2,2,1,C.LIME)
    box(9,9,5,4,2,1,C.BRIGHT_PINK)
    box(9,10,6,4,1,1,C.BRIGHT_PINK)
    add('3005',C.BRIGHT_PINK,9,9,6)
    add('3005',C.BRIGHT_PINK,12,9,6)
    smile=add('11211',C.BRIGHT_PINK,10,9,6)
    tile=bl.Element('3069b',C.DARK_PINK)
    b.connect(tile,tile.find_connector('antistud',toward=bl.Direction.RIGHT),to=smile.find_connector('stud',facing=bl.Direction.FRONT,toward=bl.Direction.RIGHT))
    add('11211',C.BRIGHT_PINK,10,9,7,name='star_face')
    add('3004',C.BRIGHT_PINK,10,10,7)
    add('3942c',C.BRIGHT_PINK,10,9,8,name='star_tip')
    for j,s in enumerate(b.named('star_face').find_connectors('stud',facing=bl.Direction.FRONT)):
        b.connect(bl.Element('98138p07',C.WHITE),'antistud',to=s,name=f'star_eye_{j}')
    for x,r in [(8,3),(13,1)]:
        add('3023',C.BRIGHT_PINK,x if x==8 else 12,10,7)
        add('3040b',C.BRIGHT_PINK,x,10,22/3,r)
    # Cockpit control, in front of the sponge.
    add('3829c01',C.BLACK,5,6,4,name='steering')
    return b

def run_tests():
    b=create_build()
    t=TestContext(b)
    t.check_no_floating()
    t.check_no_collisions()
    t.check_connected(expected_components=1)
    t.check('At most 400 parts',b.brick_count<=400,str(b.brick_count))
    t.check('Four thick pickle wheels',sum(n.startswith('pickle_') for n in b.names)==4)
    t.check('Sesame seed bun',sum(n.startswith('sesame_') for n in b.names)>=10)
    t.check('Two side-by-side characters',all(n in b.names for n in ['sponge_eye_4','sponge_eye_6','star_eye_0','star_eye_1']))
    wheels=[p for n,p in b.names.items() if n.startswith('pickle_')]
    bottoms=[p.bounding_box[0].z for p in wheels]
    t.check('Four wheels share the support plane',max(bottoms)-min(bottoms)<1e-6 and abs(min(bottoms)-b.bounding_box[0].z)<1e-6)
    t.check('Thick pickle slices',all(p.width>=1.5 for p in wheels))
    colors={p.content.color for p in b.flattened_placements}
    t.check('Bun patty cheese and lettuce',all(c in colors for c in [C.TAN,C.REDDISH_BROWN,C.YELLOW,C.GREEN]))
    t.check('Open cockpit steering position',b.named('steering').bounding_box[0].z < 5)
    return t.report()
