import bricklayer as bl
from brickwright import TestContext

OCHRE=bl.Color.DARK_TAN
DARK=bl.Color.DARK_BLUISH_GRAY
METAL=bl.Color.LIGHT_BLUISH_GRAY

def create_build():
    b=bl.LegoBuild()
    def add(part,color,pos,name=None,rot=bl.Rotation.DEG_0):
        return b.add(bl.Element(part,color),pos,rotation=rot,name=name)
    def box(a,c,color):
        b.add_raw(bl.fill_box(a,c,color))
    # Four widely spaced wheelsets carry a cross-laminated chassis.
    for i,y in enumerate((2,6,16,20)):
        add('2878c01',bl.Color.BLACK,(2,y,0),f'wheelset_{i}')
    for y in (0,8,16):
        b.add(bl.plate(8,8,bl.Color.BLACK),(0,y,1))
    for x in (0,2,4,6):
        add('4282',DARK,(x,0,4/3),rot=bl.Rotation.DEG_90)
        add('3034',DARK,(x,16,4/3),rot=bl.Rotation.DEG_90)
    # Long diesel body, with dark sill and ochre panelwork.
    box((0,1,5/3),(8,24,8/3),OCHRE)
    box((0,1,8/3),(1,23,17/3),OCHRE)
    box((7,1,8/3),(8,23,17/3),OCHRE)
    box((1,22,8/3),(7,24,17/3),OCHRE)
    box((1,1,8/3),(7,3,17/3),OCHRE)
    for y in (7,13,19):
        box((1,y,8/3),(7,y+1,17/3),OCHRE)
    # Front fascia support and the two separate cab windows.
    for z in (8/3,11/3,14/3):
        add('30414' if z==8/3 else '3010',OCHRE,(2,0,z))
        add('3005',OCHRE,(0,0,z))
        add('3005',OCHRE,(1,0,z))
        add('3005',OCHRE,(6,0,z))
        add('3005',OCHRE,(7,0,z))
    for x in (0,3,4,7):
        box((x,0,17/3),(x+1,4,23/3),OCHRE)
    for i,x in enumerate((1,5)):
        b.add(bl.window(2,1,2,pane_color=bl.Color.TRANS_BLACK,frame_color=bl.Color.BLACK),(x,0,17/3),name=f'cab_window_{i}')
    box((0,4,17/3),(8,5,23/3),OCHRE)
    for y in (5,13,21):
        b.add(bl.plate(8,8,OCHRE),(0,y,17/3)) if y<21 else None
    add('3035',OCHRE,(0,21,17/3))
    for x in (0,4):
        add('3031',DARK,(x,0,23/3))
        add('3020',DARK,(x,4,23/3))
    # Low rear hood and black louvres.
    for y in (7,9,11,17,19,21):
        for x in (1,3,5):
            add('2412b',bl.Color.BLACK,(x,y,6),f'vent_{x}_{y}')
    for x in (0,7):
        for y in (6,10,14,18,22):
            add('3024',bl.Color.BRIGHT_LIGHT_ORANGE,(x,y,6))
    # Brick-built scowling face, built flat and then stud-mounted vertically.
    f=bl.LegoBuild()
    f.add(bl.plate(6,4,METAL),(0,0,0),name='face_plate')
    for x in (1,4):
        f.add(bl.Element('4032',bl.Color.WHITE),(x-1,2,1/3))
        f.add(bl.Element('98138',bl.Color.BLACK),(x,2,2/3))
    # Frown: black downturned corners and a narrow clenched mouth.
    f.add(bl.plate(4,1,bl.Color.BLACK),(1,0,1/3))
    f.add(bl.tile(2,1,bl.Color.WHITE),(2,0,2/3))
    f.add(bl.plate(2,1,METAL),(2,1,1/3))
    for x,angle in ((0, -18),(4,18)):
        p=f.add(bl.Element('6141',DARK),(x,3,2/3))
        e=bl.tile(2,1,bl.Color.BLACK)
        f.connect(e,e.find_connector('antistud',toward=bl.Direction.RIGHT),to=p.find_connector('stud',facing=bl.Direction.UP),mounting=bl.Mounting(angle=angle))
    target=b.named('wheelset_0') # fascia at the front, below glazing
    support=b.placements[0]
    # Use the bottom-right face stud as the registration point.
    fascia=next(p for p in b.placements if isinstance(p.content,bl.Element) and p.content.ldraw_id=='30414')
    src=f.named('face_plate').find_connector('antistud',toward=bl.Position(1.5,0.5,0))
    dst=fascia.find_connector('stud',facing=bl.Direction.FRONT,toward=bl.Direction.RIGHT)
    b.connect(f,src,to=dst,target_rotation=bl.rotation_about(bl.Vec3(1,0,0),90),name='angry_face')
    # Red buffer beam and buffers visually anchor the locomotive front.
    add('3008',bl.Color.DARK_RED,(0,0,5/3))
    # Rigid, broad-footed mechanical arm. Joint housings are locked by the spine.
    def joint_bolt(x,y,z):
        p=add('11211',DARK,(x,y,z),rot=bl.Rotation.DEG_90)
        e=bl.Element('4032',DARK)
        c=e.find_connector('antistud',toward=bl.Position(-0.5,0.5,0))
        face=p.find_connector('stud',facing=bl.Direction.LEFT,toward=bl.Direction.FRONT)
        disc=b.connect(e,c,to=face)
        stud=disc.find_connector('stud',toward=bl.Direction.UP)
        b.connect(bl.Element('98138',bl.Color.PEARL_SILVER),'antistud',to=stud)
    # Two laminated risers form its pedestal.
    box((2,12,6),(6,16,7),DARK)
    box((3,13,7),(5,15,9),METAL)
    box((3,13,9),(4,15,10),METAL)
    joint_bolt(4,13,9)
    # A stepped elbow brings the arm forward; overlapping plates tie each stage.
    for y,z in ((11,10),(9,11)):
        box((3,y,z),(5,y+4,z+1),METAL)
    box((3,7,12),(5,9,13),METAL)
    box((3,9,12),(4,11,13),METAL)
    joint_bolt(4,9,12)
    # Long horizontal forearm projects above the cab, but not beyond wheel footprint.
    add('4282',DARK,(3,0,13),rot=bl.Rotation.DEG_90,name='arm_lower_flange')
    box((3,0,40/3),(5,11,43/3),METAL)
    add('4282',DARK,(3,0,43/3),rot=bl.Rotation.DEG_90,name='arm_upper_flange')
    # Wrist and two opposed hooked jaws, held visibly wide open.
    box((2,0,44/3),(5,2,47/3),DARK)
    joint_bolt(5,0,44/3)
    add('3034',METAL,(0,0,47/3),name='claw_crosshead')
    for x in (0,7):
        box((x,0,12),(x+1,2,47/3),METAL)
    for x in (0,6):
        add('3020',METAL,(x,0,35/3),rot=bl.Rotation.DEG_90,name=f'claw_tip_{x}')
    return bl.translate_to_ground(b)


def run_tests():
    b=create_build()
    t=TestContext(b)
    t.check_no_floating()
    t.check_no_collisions()
    t.check_connected(expected_components=1)
    t.check('At most 400 parts',b.brick_count<=400,str(b.brick_count))

    t.check('Long diesel proportions',b.depth>=24 and b.width<=11)
    t.check('Four wheelsets',sum(n for e,n in b.list_elements().items() if e.ldraw_id=='2878c01')==4)
    t.check('Dark roof vents',sum(n for e,n in b.list_elements().items() if e.ldraw_id=='2412b')>=12)
    left=b.named('claw_tip_0').bounding_box
    right=b.named('claw_tip_6').bounding_box
    cab=b.named('cab_window_0').bounding_box
    t.check('Claw held open above cab',right[0].x-left[1].x>=4 and left[0].z>cab[1].z)
    face=b.named('angry_face').bounding_box
    t.check('Gray face below two cab windows',face[1].z<cab[1].z and 'cab_window_1' in b.names)
    t.check('Rigid roof arm',b.named('arm_lower_flange').bounding_box[0].z>cab[1].z)
    return t.report()
