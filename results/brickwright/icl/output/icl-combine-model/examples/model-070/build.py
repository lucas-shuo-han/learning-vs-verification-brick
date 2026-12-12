import math
import bricklayer as bl
from brickwright import TestContext

C=bl.Color

def create_build():
    b=bl.LegoBuild()
    def put(pid,c,x,y,z,rot=0,name=None):
        return b.add(bl.Element(pid,c),(x,y,z),rotation=bl.Rotation(rot),name=name)
    def box(x,y,z,w,d,h,c,name=None):
        m=bl.fill_box((0,0,0),(w,d,h),c)
        return b.add(m,(x,y,z),name=name)
    # Two crossed plate courses make a broad, rigid sea plinth.
    for x in (0,16):
        put('91405',C.DARK_TURQUOISE,x,0,0)
    for y in (0,6):
        for x in (0,8,16,24):
            put('3036',C.DARK_TURQUOISE,x,y,1/3)
    for x in (0,8,16,24):
        put('3035',C.DARK_TURQUOISE,x,12,1/3)
    # Undersea cross-ties bridge the central seam.
    for y in (0,4,8,12):
        put('3035',C.MEDIUM_AZURE,12,y,2/3)
    # A six-colour masonry arch, two studs thick, with an open sky beneath.
    rainbow=[C.RED,C.ORANGE,C.YELLOW,C.BRIGHT_GREEN,C.MEDIUM_AZURE,C.DARK_PURPLE]
    ids={1:'3004',2:'3003',3:'3002',4:'3001',6:'2456',8:'3007',10:'3006'}
    for row in range(16):
        cells=[]
        for x in range(32):
            r=math.sqrt((x+.5-16)**2+(row+.5)**2)
            cells.append(min(5,int(16-r)) if 10<=r<16 else None)
        x=0
        while x<32:
            col=cells[x]
            if col is None:
                x+=1; continue
            end=x+1
            while end<32 and cells[end]==col: end+=1
            while x<end:
                w=max(k for k in ids if k<=end-x)
                put(ids[w],rainbow[col],x,11,1+row,1 if w==1 else 0,name=f'rainbow_{row}_{x}')
                x+=w
    # Root pads attach the arch to both plate courses.
    for x in (0,24): put('3035',C.WHITE,x,10,2/3)
    # Rounded, layered cloud banks, in front of the rainbow feet.
    for x in (0,26):
        put('3795',C.WHITE,x,6,2/3)
        box(x,8,1,6,3,1,C.WHITE)
        box(x+1,8,2,4,3,1,C.WHITE)
        for dx in (0,2,4):
            put('15068',C.WHITE,x+dx,6,1)
            put('15068',C.WHITE,x+dx,8,3)
        put('3069b',C.WHITE,x+2,10,3)
    # Shallow rolling wave crests across the foreground and below the arch.
    for x,y in [(1,1),(7,0),(13,0),(22,1),(27,3),(0,3),(21,6),(14,9)]:
        z=1 if 12<=x<20 else 2/3
        put('3020',C.MEDIUM_AZURE,x,y,z)
        for dx in (0,2): put('15068',C.MEDIUM_AZURE,x+dx,y,z+1/3)
    for x,y in [(5,2),(10,3),(23,4),(28,0),(1,14),(23,14)]:
        put('3069b',C.TRANS_LIGHT_BLUE,x,y,2/3)
    # Clear central pedestal: secure support without a heavy visual column.
    box(18,5,1,2,2,7,C.TRANS_CLEAR,name='clear_support')
    # Spray rises to the tail, with several little white foamy crests.
    box(7,5,2/3,2,2,3,C.WHITE,name='spray_column')
    for x,y,z in [(5,4,2/3),(9,5,2/3),(7,3,2/3),(8,7,2/3)]:
        put('3039',C.WHITE,x,y,z)
    put('3020',C.WHITE,6,5,11/3)
    # Tail flukes spread fore-and-aft and the peduncle curls up into the body.
    put('3020',C.BLUE,6,3,4,1,name='front_fluke')
    put('3020',C.BLUE,6,7,4,1,name='back_fluke')
    put('3020',C.BLUE,6,5,13/3,1)
    put('15068',C.BLUE,6,3,13/3)
    put('15068',C.BLUE,6,9,13/3,2)
    box(8,5,14/3,3,2,1,C.BLUE)
    box(9,5,17/3,3,2,1,C.BLUE)
    box(10,5,20/3,3,2,1,C.BLUE)
    box(11,5,23/3,4,2,2/3,C.BLUE)
    for x,z in [(8,17/3),(9,20/3),(10,23/3)]:
        for y in (5,6): put('54200',C.BLUE,x,y,z,3)
    for y in (5,6): put('54200',C.BLUE,11,y,25/3,3)
    # Pale underside is opposite the rainbow; blue back faces upward/back.
    put('3034',C.LIGHT_AQUA,15,5,8,name='belly_keel')
    box(14,4,25/3,12,4,1,C.LIGHT_AQUA,name='pale_belly')
    for y in (4,6):
        put('3660',C.LIGHT_AQUA,12,y,25/3,3)

    box(12,4,28/3,12,4,1,C.BLUE,name='body')
    # Eye bricks form both cheeks on the rounded melon.
    for y,rot in [(4,0),(7,2)]:
        cheek=put('11211',C.BLUE,24,y,28/3,rot,name=f'cheek_{y}')
        eye=bl.Element('98138',C.BLACK)
        target=cheek.find_connector('stud',facing=bl.Direction.FRONT if y==4 else bl.Direction.BACK,toward=bl.Direction.LEFT)
        b.connect(eye,eye.find_connector('antistud'),to=target,name=f'eye_{y}')
    box(24,5,28/3,2,2,2/3,C.BLUE)
    # Long, narrow rostrum projects beyond the bulbous forehead.
    put('3795',C.BLUE,24,5,10)
    put('3020',C.LIGHT_AQUA,26,5,29/3,name='lower_jaw')
    put('93606',C.BLUE,26,5,31/3,1,name='beak_tip')
    for y in (4,6):
        put('93606',C.BLUE,12,y,31/3,3)
        put('93606',C.BLUE,22,y,31/3,1)
    for x in (16,18,20):
        if x!=20: put('11477',C.BLUE,x,4,31/3,3)
        put('11477',C.BLUE,x,7,31/3,3)
    # Dorsal fin has its own studded spine between the curved shoulders.
    put('3020',C.BLUE,16,5,31/3)
    put('3023',C.BLUE,20,5,31/3,1)
    put('3039',C.BLUE,17,5,32/3,3)
    put('3040b',C.BLUE,17,6,35/3,3,name='dorsal_fin')
    # Near pectoral flipper, projecting out from the pale belly.
    finmount=put('87087',C.BLUE,20,3,28/3,name='flipper_mount')
    # A bridging plate ties that projecting mount into the shoulder.
    put('3023',C.BLUE,20,3,31/3,1)
    fin=bl.Element('3023',C.BLUE)
    fp=b.connect(fin,fin.find_connector('antistud',toward=bl.Direction.LEFT),to=finmount.find_connector('stud',facing=bl.Direction.FRONT),name='pectoral_fin')
    tip=bl.Element('11477',C.BLUE)
    b.connect(tip,tip.find_connector('antistud',toward=bl.Direction.BACK),to=fp.find_connector('stud',toward=bl.Direction.DOWN),name='flipper_tip')
    return b

def run_tests():
    b=create_build()
    tests=TestContext(b)
    tests.check_no_floating()
    tests.check_no_collisions()
    tests.check_connected(expected_components=1)
    tests.check('At most 400 parts',b.brick_count<=400,f'{b.brick_count} parts')
    tests.check('Six rainbow colours',all(any(p.content.color==c and (b.name_of(p) or '').startswith('rainbow') for p in b.placements) for c in [C.RED,C.ORANGE,C.YELLOW,C.BRIGHT_GREEN,C.MEDIUM_AZURE,C.DARK_PURPLE]))
    tests.check('Dolphin features',all(n in b.names for n in ['pale_belly','dorsal_fin','pectoral_fin','front_fluke','back_fluke','beak_tip','eye_4']))
    tests.check('Broad stable sea base',b.width>=32 and b.depth>=16)
    return tests.report()
