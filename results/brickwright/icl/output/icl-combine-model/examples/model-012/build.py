import bricklayer as bl
from brickwright import TestContext

Y=bl.Color.YELLOW
O=bl.Color.ORANGE
K=bl.Color.BLACK

def create_build():
    b=bl.LegoBuild()
    def add(pid,col,x,y,z,rot=bl.Rotation.DEG_0,name=None):
        return b.add(bl.Element(pid,col),(x,y,z),rotation=rot,name=name)
    def box(x,y,z,X,Y_,Z,col=Y):
        b.add_raw(bl.fill_box((x,y,z),(X,Y_,Z),color=col))
    def slope(x,y,z,X,Y_,Z,d,col=Y):
        b.add_raw(bl.fill_slope((x,y,z),(X,Y_,Z),toward=d,color=col))
    # Wide four-point running gear, recessed below the yellow shell.
    for y in (3,11):
        for x,r in ((1,bl.Rotation.DEG_180),(7,bl.Rotation.DEG_0)):
            p=add('4488',K,x,y,0,r)
            b.connect(bl.Element('30027ac01',K),'hinge_3_on',to=p.find_connector('hinge_3_in'),name='wheel_%s_%s'%(x,y))
    for y in (2,8):
        add('3036',K,1,y,2/3)
    for x in (1,5):
        b.add(bl.plate(12,4,color=K),(x,2,1),rotation=bl.Rotation.DEG_90)
    # Broad belly and rising breast / tail.
    for y in (2,8):
        b.add(bl.plate(10,6,color=Y),(0,y,4/3))
    box(1,3,5/3,9,13,8/3)
    slope(1,0,5/3,9,3,11/3,bl.Direction.FRONT)
    slope(1,13,5/3,9,16,11/3,bl.Direction.BACK)
    # The cockpit is genuinely hollow, not a figure on a solid roof.
    box(3,3,8/3,7,7,11/3)
    box(2,3,11/3,8,7,14/3)
    box(3,12,8/3,7,13,11/3)
    # Rounded flanks read as the duck's folded wings.
    for y in (3,5,7,9,11):
        b.add(bl.slope(2,3,color=Y),(0,y,8/3),rotation=bl.Rotation.DEG_270)
        b.add(bl.slope(2,3,color=Y),(7,y,8/3),rotation=bl.Rotation.DEG_90)
    # Smooth wing rims, framing the opening.
    for x in (2,7):
        for y in (7,9,11):
            b.add(bl.tile(2,1,color=Y),(x,y,11/3),rotation=bl.Rotation.DEG_90)
    # Neck, cheeks and large duck head.
    box(3,2,11/3,7,3,14/3)
    box(2,2,14/3,8,6,20/3)
    box(2,1,17/3,8,2,20/3)
    box(3,1,20/3,7,6,23/3)
    for x in (2,7):
        box(x,1,20/3,x+1,2,23/3)
        box(x,4,20/3,x+1,6,23/3)
        r=bl.Rotation.DEG_270 if x==2 else bl.Rotation.DEG_90
        p=add('11211',Y,x,2,20/3,r)
        spacer=bl.Element('3024',Y)
        mount=b.connect(spacer,'antistud',to=p.find_connector('stud',facing=bl.Direction.RIGHT if x==2 else bl.Direction.LEFT,toward=bl.Direction.FRONT))
        e=bl.Element('4740',bl.Color.WHITE)
        eye=b.connect(e,'tube',to=mount.find_connector('stud'),name='eye_'+str(x))
        pupil=bl.Element('98138',K)
        b.connect(pupil,'antistud',to=eye.find_connector('stud',toward=bl.Direction.FRONT))
    # Curved crown with a smooth center.
    for x in (2,4,6):
        add('15068',Y,x,1,23/3)
        add('15068',Y,x,4,23/3,bl.Rotation.DEG_180)
        b.add(bl.plate(2,1,color=Y),(x,3,23/3))
        b.add(bl.tile(2,1,color=Y),(x,3,8))
    # Two orange bill lobes with a dark-orange mouth seam.
    b.add(bl.plate(6,4,color=O),(2,-2,16/3),name='lower_bill')
    b.add(bl.plate(6,2,color=bl.Color.DARK_ORANGE),(2,-2,17/3))
    for x in (2,4,6):
        add('15068',O,x,-2,6)
    b.add(bl.plate(6,1,color=O),(2,0,17/3))
    # Low seat and short driver in the open rear cockpit.
    b.add(bl.plate(2,2,color=bl.Color.REDDISH_BROWN),(4,9,8/3),name='seat')
    box(4,11,8/3,6,12,13/3,bl.Color.REDDISH_BROWN)
    driver=bl.minifig(legs_id='41879b',torso_color=bl.Color.DARK_BLUE,leg_color=bl.Color.DARK_BLUISH_GRAY,headwear_id='3878',headwear_color=K)
    b.add(driver,(4,9,3),name='driver')
    add('3829c01',K,4,7,8/3,name='steering')
    # Stud-built slender umbrella mast, anchored behind the seat.
    box(4,12,11/3,6,14,4,K)
    p=None
    for i in range(5):
        p=add('3062b',K,5,12,4+i,name='mast_'+str(i))
    canopy=bl.Element('4094b',K)
    b.connect(canopy,'tube',to=p.find_connector('stud',facing=bl.Direction.UP),name='umbrella')
    return bl.translate_to_ground(b)


def run_tests():
    build=create_build()
    tests=TestContext(build)
    tests.check_no_floating()
    tests.check_no_collisions()
    tests.check_connected(expected_components=1)
    els=build.list_elements()
    tests.check('At most 400 parts',build.brick_count<=400,str(build.brick_count))
    tests.check('Four small wheels',sum(n for e,n in els.items() if e.ldraw_id=='30027ac01')==4)
    tests.check('Yellow duck with orange bill',sum(n for e,n in els.items() if e.color==Y)>30 and sum(n for e,n in els.items() if e.color==O)>=5)
    tests.check('Short driver and black top hat',any(e.ldraw_id=='41879b' for e in els) and any(e.ldraw_id=='3878' and e.color==K for e in els))
    tests.check('Black umbrella',any(e.ldraw_id=='4094b' and e.color==K for e in els))
    return tests.report()
