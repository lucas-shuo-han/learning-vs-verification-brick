import bricklayer as bl
from brickwright import TestContext


def create_build():
    b=bl.LegoBuild()
    C=bl.Color
    def put(pid,col,x,y,z,r=bl.Rotation.DEG_0,name=None):
        return b.add(bl.Element(pid,col),(x,y,z),rotation=r,name=name)
    put('74611',C.DARK_BLUISH_GRAY,0,0,-1/3,name='foot')
    for x,y in [(0,2),(0,3),(7,2),(7,3),(2,0),(3,0),(4,0),(5,0),(0,4),(0,5),(7,4),(7,5),(2,7),(3,7),(4,7),(5,7)]:
        put('6141',C.DARK_BLUISH_GRAY,x,y,0)
    put('47453',C.LIGHT_BLUISH_GRAY,0,0,1/3,name='base_front')
    put('47453',C.LIGHT_BLUISH_GRAY,0,4,1/3,bl.Rotation.DEG_180,name='base_back')
    put('60474',C.DARK_BLUISH_GRAY,2,2,19/3,name='waist_ring')
    put('87081',C.LIGHT_BLUISH_GRAY,2,2,20/3,name='waist')
    put('74611',C.TRANS_CLEAR,0,0,23/3,name='chamber_floor')
    for x,y,r in [(0,0,3),(4,0,0),(4,4,1),(0,4,2)]:
        panel=put('4041',C.TRANS_CLEAR,x,y,25/3,bl.Rotation(r),name='glass_lower_'+str(r))
        put('4041',C.TRANS_CLEAR,x,y,34/3,bl.Rotation(r),name='glass_upper_'+str(r))
        for c in panel.find_connectors('antistud'):
            put('85861',C.TRANS_CLEAR,int(c.position.x-0.5),int(c.position.y-0.5),8)
        for c in panel.find_connectors('stud',facing=bl.Direction.UP):
            put('6141',C.TRANS_CLEAR,int(c.position.x-0.5),int(c.position.y-0.5),43/3)
    for x,y,r in [(2,0,0),(2,7,0),(0,2,1),(7,2,1)]:
        b.add(bl.plate(4,1,C.TRANS_CLEAR),(x,y,44/3),rotation=bl.Rotation(r))
    for x,y in [(0,2),(0,3),(7,2),(7,3),(2,0),(3,0),(4,0),(5,0),(0,4),(0,5),(7,4),(7,5),(2,7),(3,7),(4,7),(5,7)]:
        put('6141',C.TRANS_CLEAR,x,y,15)
    put('47453',C.TRANS_CLEAR,0,0,46/3,name='taper_front')
    put('47453',C.TRANS_CLEAR,0,4,46/3,bl.Rotation.DEG_180,name='taper_back')
    put('60474',C.DARK_BLUISH_GRAY,2,2,64/3,name='cap_rim')
    put('3943b',C.LIGHT_BLUISH_GRAY,2,2,65/3,name='cap')
    put('14769',C.LIGHT_BLUISH_GRAY,3,3,71/3,name='cap_top')
    put('60474',C.DARK_PINK,2,2,8,name='lava_pool')
    put('87081',C.BRIGHT_PINK,2,2,25/3,name='large_blob')
    put('3943b',C.BRIGHT_PINK,2,2,28/3,name='large_blob_shoulder')
    tip=put('30367c',C.BRIGHT_PINK,3,3,34/3,name='large_blob_tip')
    # Thin transparent support follows each blob's crown stud.
    stem=bl.Element('3062b',C.TRANS_CLEAR)
    for i in range(2):
        tip=b.connect(stem,stem.find_connector('antistud'),to=tip.find_connector('stud',facing=bl.Direction.UP))
    droplet=bl.Element('3941',C.BRIGHT_PINK)
    tip=b.connect(droplet,droplet.find_connector('antistud',toward=bl.Direction.RIGHT),to=tip.find_connector('stud',facing=bl.Direction.UP),name='middle_blob')
    dome=bl.Element('30367c',C.BRIGHT_PINK)
    tip=b.connect(dome,dome.find_connector('antistud',toward=bl.Direction.RIGHT),to=tip.find_connector('stud',toward=bl.Direction.RIGHT),name='middle_blob_top')
    for i in range(2):
        tip=b.connect(stem,stem.find_connector('antistud'),to=tip.find_connector('stud',facing=bl.Direction.UP))
    tip=b.connect(dome,dome.find_connector('antistud',toward=bl.Direction.LEFT),to=tip.find_connector('stud',facing=bl.Direction.UP),name='small_blob')
    return b


def run_tests():
    b=create_build()
    tests=TestContext(b)
    tests.check_no_floating()
    tests.check_no_collisions()
    tests.check_connected(expected_components=1)
    tests.check('part budget',b.brick_count<=400,str(b.brick_count))
    tests.check('tall tapered clear chamber',
                b.named('taper_front').content.color == bl.Color.TRANS_CLEAR
                and b.named('chamber_floor').width > b.named('cap_rim').width
                and b.named('cap_rim').center.z-b.named('chamber_floor').center.z > 12,
                '8-stud chamber tapers to a 4-stud cap')
    tests.check('three levels of pink lava',
                b.named('large_blob').center.z < b.named('middle_blob').center.z < b.named('small_blob').center.z
                and b.named('large_blob').width > b.named('small_blob').width,
                'Large bottom mass, middle mass and small rounded upper blob')
    tests.check('wide stable foot and narrow waist',
                b.named('foot').width == 8 and b.named('waist').width == 4,
                'Symmetric eight-stud footprint with a four-stud neck')
    return tests.report()
