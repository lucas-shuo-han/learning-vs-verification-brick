import bricklayer as bl
from brickwright import TestContext

C=bl.Color

def create_build():
    b=bl.LegoBuild()
    def box(a,z,color,name):
        return b.add_raw(bl.fill_box(a,z,color),name=name)
    # Interlocked low stone foundation; the three broad treads rise one plate each.
    box((0,0,0),(18,18,1/3),C.DARK_BLUISH_GRAY,'foundation')
    box((0,2,1/3),(18,18,2/3),C.LIGHT_BLUISH_GRAY,'step_two')
    box((0,4,2/3),(18,18,1),C.DARK_BLUISH_GRAY,'step_three')
    box((0,6,1),(18,18,4/3),C.LIGHT_BLUISH_GRAY,'dais')
    # Smooth stone treads: the next tier stops behind each tiled strip.
    for y,z in [(0,1/3),(2,2/3),(4,1)]:
        for x in range(0,18,2):
            b.add(bl.Element('3068b',C.DARK_TAN if (x+y)%10==0 else C.LIGHT_BLUISH_GRAY),(x,y,z),name=f'tread_{x}_{y}')
    # Flagstones around the throne, leave structural attachment points exposed.
    for y in range(6,18,2):
        for x in range(0,18,2):
            if 4<=x<14 and 8<=y<18: continue
            b.add(bl.Element('3068b',C.DARK_BLUISH_GRAY if (x+2*y)%8==0 else C.LIGHT_BLUISH_GRAY),(x,y,4/3))
    # Four load-bearing metal legs and a rigid lower seat frame.
    for x in (5,11):
        for y in (9,13):
            box((x,y,4/3),(x+2,y+2,4),C.BLACK,f'leg_{x}_{y}')
    box((5,9,4),(13,15,13/3),C.DARK_BLUISH_GRAY,'seat_frame')
    for x in (5,7,9,11):
        for y in (9,):
            b.add(bl.Element('3068b',C.BLACK),(x,y,13/3),name=f'seat_tile_{x}_{y}')
    # Behind the seat a stepped steel spine carries each clipped blade.
    # Upper rank: each mounting brick is tied to its neighbours by the rear wall.
    box((4,15,4/3),(14,17,6),C.BLACK,'rear_lower')
    box((6,15,6),(12,17,7),C.BLACK,'rear_middle')
    box((8,15,7),(10,17,8),C.BLACK,'rear_peak')
    def fan_sword(x,y,z,angle,pid,name,color=C.PEARL_SILVER):
        p=b.add(bl.Element('87087',C.BLACK),(x,y,z),name=name+'_mount')
        clip=bl.Element('15712',C.DARK_BLUISH_GRAY)
        ry=bl.rotation_about(bl.Vec3(0,1,0),angle)
        cp=b.connect(clip,'antistud',to=p.find_connector('stud',facing=bl.Direction.FRONT),target_rotation=ry @ bl.rotation_about(bl.Vec3(1,0,0),90),name=name+'_clip')
        e=bl.Element(pid,color)
        return b.connect(e,'bar',to=cp.find_connector('clip'),target_rotation=ry @ bl.rotation_about(bl.Vec3(0,0,1),90),name=name)
    for i,(x,z,a) in enumerate([(4,5,-32),(6,6,-17),(8,7,0),(10,6,17),(12,5,32)]):
        fan_sword(x,14,z,a,'59',f'crown_sword_{i}')
        # rear overhanging mount is secured underneath from the spine
        box((x,14,13/3 if x>=5 else 4/3),(x+1,15,z),C.BLACK,f'crown_post_{i}')
    for i,(x,z,a) in enumerate([(5,6,-25),(7,6,-10),(9,6,10),(11,6,25)]):
        fan_sword(x,12,z,a,'48495',f'inner_sword_{i}',C.PEARL_TITANIUM)
        box((x,12,13/3),(x+1,13,z),C.BLACK,f'inner_post_{i}')
    # Raised metal arm rails, on substantial uprights alongside the empty seat.
    for x in (4,13):
        box((x,9,4/3),(x+1,13,5),C.BLACK,f'arm_structure_{x}')
        for y in (9,10,12):
            b.add(bl.Element('3070b',C.DARK_BLUISH_GRAY),(x,y,5))
        box((x,11,5),(x+1,12,17/3),C.BLACK,f'arm_pommel_{x}')
        top=b.add(bl.Element('15712',C.BLACK),(x,11,17/3),name=f'arm_clip_{x}')
        b.connect(bl.Element('59',C.PEARL_SILVER),'bar',to=top.find_connector('clip'),target_rotation=bl.rotation_about(bl.Vec3(1,0,0),90),name=f'arm_sword_{x}')
    # Crossing plates under the stonework bind every row and edge into one raft.
    for x in (0,6,12):
        for y in (0,6,12):
            b.add(bl.plate(6,6,C.DARK_BLUISH_GRAY),(x,y,-1/3))
    # Sword-edged front legs: blades descend from the apron toward the stone.
    for x in (5,11):
        box((x,8,4/3),(x+1,9,14/3),C.BLACK,f'front_leg_core_{x}')
        fan_sword(x,8,14/3,180,'18031',f'leg_sword_{x}',C.PEARL_TITANIUM)
    # Full-footprint, cross-bonded lowest raft gives broad, flat ground contact.
    for x in (0,6,12):
        for y in (0,8):
            b.add(bl.plate(8,6,C.DARK_BLUISH_GRAY),(x,y,-2/3),rotation=bl.Rotation.DEG_90)
        b.add(bl.plate(6,2,C.DARK_BLUISH_GRAY),(x,16,-2/3))
    for x in (5,7,9,11):
        b.add(bl.tile(2,1,C.BLACK),(x,11,13/3),name=f'seat_rear_tile_{x}')
    return bl.translate_to_ground(b)


def run_tests():
    b=create_build()
    tests=TestContext(b)
    tests.check_no_floating()
    tests.check_no_collisions()
    tests.check_connected(expected_components=1)
    tests.check('At most 400 parts',b.brick_count<=400,f'{b.brick_count} parts')
    tests.check('Three shallow tiled steps',sum(n.startswith('tread_') for n in b.names)==27)
    tests.check('Sword armrests and descending sword legs', all(n in b.names for n in ('arm_sword_4','arm_sword_13','leg_sword_5','leg_sword_11')))
    tests.check('Fan of nine swords',sum(n.startswith(('crown_sword_','inner_sword_')) and not n.endswith(('_clip','_mount')) for n in b.names)==9)
    return tests.report()
