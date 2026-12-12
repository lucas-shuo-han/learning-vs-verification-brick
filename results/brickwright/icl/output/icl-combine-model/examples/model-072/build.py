import bricklayer as bl
from brickwright import TestContext


def cat_panel():
    c=bl.LegoBuild()
    def p(w,d,x,y,z,color,name=None):
        return c.add(bl.plate(w,d,color),(x,y,z),name=name)
    tan=bl.Color.TAN; gray=bl.Color.LIGHT_BLUISH_GRAY; pink=bl.Color.BRIGHT_PINK
    # A thick baked rectangular biscuit, with an inset pink icing layer.
    p(12,6,0,2,0,tan,'pastry_lower')
    p(12,2,0,8,0,tan,'pastry_upper')
    p(8,6,1,3,1/3,pink)
    c.add(bl.plate(6,2,pink),(9,3,1/3),rotation=bl.Rotation.DEG_90)
    # Exposed pastry rim.
    for x in (0,11):
        c.add(bl.plate(8,1,tan),(x,2,1/3),rotation=bl.Rotation.DEG_90)
    p(10,1,1,2,1/3,tan)
    p(10,1,1,9,1/3,tan)
    # Sprinkle studs, deliberately sparse to retain a clear frosting silhouette.
    for x,y in [(2,4),(5,4),(8,4),(3,6),(7,6),(9,7),(2,8),(6,8)]:
        c.add(bl.Element('6141',bl.Color.DARK_PINK),(x,y,2/3))
    # Four little pixel paws beneath the biscuit.
    for x,y in [(1,0),(4,1),(8,0),(11,1)]:
        p(2,2,x,1,-1/3,gray)
        p(2,2,x,0,0,gray)
    # Kinked tail on the trailing edge.
    p(4,2,-3,5,-1/3,gray)
    p(2,2,-3,5,0,gray)
    p(2,2,-4,6,1/3,gray)
    p(2,2,-4,7,2/3,gray)
    # Large overlapping head plate bridges the face to the biscuit.
    p(8,6,10,2,2/3,gray,'head')
    p(4,2,12,1,1/3,gray)
    p(2,2,10,8,2/3,gray)
    p(2,2,16,8,2/3,gray)
    p(2,2,10,7,1,gray)
    p(2,2,16,7,1,gray)
    # Face is a smooth, graphic pixel mosaic.
    black=bl.Color.BLACK; white=bl.Color.WHITE
    for x in range(10,18):
        for y in range(2,8):
            col=gray
            if (x,y) in [(11,5),(12,5),(15,5),(16,5),(12,4),(16,4)]: col=black
            if (x,y) in [(11,6),(15,6)]: col=white
            if (x,y) in [(10,3),(17,3)]: col=pink
            if (x,y) in [(13,4),(12,2),(13,2),(14,2),(15,2),(11,3),(15,3)]: col=black
            if y==7 and x in (10,11,16,17): continue
            c.add(bl.Element('3070b',col),(x,y,1))
    for x in (10,17):
        c.add(bl.Element('3070b',pink),(x,8,4/3))
    return c


def create_build():
    b=bl.LegoBuild()
    dark=bl.Color.DARK_BLUE
    for x in (0,16): b.add(bl.Element('92438',dark),(x,0,0))
    b.add(bl.Element('92438',dark),(8,0,1/3))
    for x in (0,24): b.add(bl.Element('41539',dark),(x,0,1/3))
    # Six colored ribbons form a load-bearing pixel staircase.
    colors=[bl.Color.DARK_PURPLE,bl.Color.BLUE,bl.Color.GREEN,bl.Color.YELLOW,bl.Color.ORANGE,bl.Color.RED]
    mount=None
    for r in range(9):
        cells=[i for i in range(8) if 0 <= r-i//2 < 6]
        if not cells: continue
        z=2/3+r*4/3
        for i in cells:
            col=colors[r-i//2]
            if i==7 and r==7:
                mount=b.add(bl.Element('11211',col),(2+2*i,3,z),name='cat_mount')
                b.add(bl.Element('3004',col),(2+2*i,4,z))
            else:
                b.add(bl.Element('3003',col),(2+2*i,3,z))
        # Offset the cap joints from the brick joints, binding the staircase.
        lo=2+2*min(cells); hi=4+2*max(cells)
        x=lo
        if r%2 and hi-lo>=4:
            b.add(bl.plate(2,2,colors[r-min(cells)//2]),(x,3,z+1)); x+=2
        while x<hi:
            w=min(4,hi-x)
            i=(x-2)//2
            b.add(bl.plate(w,2,colors[r-i//2]),(x,3,z+1))
            x+=w
    panel=cat_panel()
    source=panel.find_connector('antistud',toward=(2.5,4.5,0))
    target=mount.find_connector('stud',facing=bl.Direction.FRONT,toward=bl.Direction.RIGHT)
    spacer=bl.Element('3020',bl.Color.TAN)
    backing=b.connect(spacer,spacer.find_connector('antistud',toward=bl.Direction.RIGHT),to=target,target_rotation=bl.rotation_about(bl.Vec3(1,0,0),90),name='backing')
    panel_target=backing.find_connector('stud',toward=target.position)
    b.connect(panel,source,to=panel_target,target_rotation=bl.rotation_about(bl.Vec3(1,0,0),90),name='cat')
    # White stars and small stellar pinpricks across the midnight plinth.
    for x,y in [(2,1),(8,6),(21,1),(28,5)]:
        b.add(bl.Element('3024',bl.Color.WHITE),(x,y,2/3))
        for dx,dy in [(-1,0),(1,0),(0,-1),(0,1)]:
            b.add(bl.Element('3070b',bl.Color.WHITE),(x+dx,y+dy,2/3))
    for x,y in [(5,6),(12,1),(18,6),(25,2),(30,1)]:
        b.add(bl.Element('98138',bl.Color.WHITE),(x,y,2/3))
    # Orient the decorated side toward the standard display camera.
    display=bl.LegoBuild()
    display.add(b,(0,0,0),rotation=bl.Rotation.DEG_180,name='scene')
    return display


def run_tests():
    build=create_build()
    tests=TestContext(build)
    tests.check_no_floating()
    tests.check_no_collisions()
    tests.check_connected(expected_components=1)
    tests.check('At most 400 parts',build.brick_count<=400,str(build.brick_count))
    palette={p.content.color for p in build.flattened_placements}
    tests.check('Six rainbow colors',all(c in palette for c in [bl.Color.RED,bl.Color.ORANGE,bl.Color.YELLOW,bl.Color.GREEN,bl.Color.BLUE,bl.Color.DARK_PURPLE]))
    tests.check('Pastry, frosting, gray cat and white stars',all(c in palette for c in [bl.Color.TAN,bl.Color.BRIGHT_PINK,bl.Color.LIGHT_BLUISH_GRAY,bl.Color.WHITE]))
    tests.check('Elevated cat',build.named(['scene','cat']).bounding_box[0].z>4)
    tests.check('Broad display footing',build.width >= 30 and build.depth >= 8)
    tests.check('Stepped structural rainbow',len([p for p in build.flattened_placements if p.content.ldraw_id=='3003']) >= 40)
    return tests.report()
