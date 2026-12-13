import bricklayer as bl
from math import radians

from brickwright import TestContext

DARK = bl.Color.BLACK
METAL = bl.Color.DARK_BLUISH_GRAY
STONE = bl.Color.LIGHT_BLUISH_GRAY
STONE_D = bl.Color.DARK_BLUISH_GRAY
BLUE = bl.Color.BLUE
BLUE_L = bl.Color.MEDIUM_AZURE
BLUE_D = bl.Color.DARK_BLUE
IVORY = bl.Color.WHITE


def create_build():
    b = bl.LegoBuild()

    def box(pos, size, color, name=None):
        return b.add(bl.fill_box((0, 0, 0), size, color), pos, name=name)

    # ---- low stone dais with three shallow steps -------------------------
    box((0, 0, 0), (16, 22, 1 / 3), STONE_D, 'ground')
    box((0, 3, 1 / 3), (16, 19, 1 / 3), STONE, 'step_1')
    box((0, 6, 2 / 3), (16, 16, 1 / 3), STONE_D, 'step_2')
    box((2, 9, 1), (12, 13, 1 / 3), STONE, 'dais')

    # A couple of smooth flagstones on the exposed treads.
    for (x, y, z) in [(0, 0, 1 / 3), (4, 0, 1 / 3), (8, 0, 1 / 3), (12, 0, 1 / 3),
                      (0, 3, 2 / 3), (4, 3, 2 / 3), (8, 3, 2 / 3), (12, 3, 2 / 3),
                      (0, 6, 1), (4, 6, 1), (8, 6, 1), (12, 6, 1)]:
        b.add(bl.tile(2, 2, STONE if (x // 4 + y) % 2 else STONE_D), (x, y, z))

    # ---- throne: legs, seat and a high dark-metal back -------------------
    for x in (6, 10):
        for y in (15, 17):
            box((x, y, 4 / 3), (1, 1, 11 / 3), DARK, f'core_leg_{x}_{y}')

    seat = b.add(bl.plate(6, 6, METAL), (5, 13, 5), name='seat')

    # ---- tall fan of sword blades on a low dark rail ---------------------
    box((3, 17, 5 + 1 / 3), (10, 1, 1), METAL, 'sword_rail')
    fan_heights = [1, 1, 2, 4, 2, 1, 1]
    fan_angles = [-55, -42, -30, 0, 30, 42, 55]
    for i, (x, height, angle) in enumerate(zip((4, 5, 6, 8, 10, 11, 12), fan_heights, fan_angles)):
        col = None
        for k in range(height):
            col = b.add(bl.Element('87087', DARK), (x, 17, 6 + 1 / 3 + k),
                        name=f'fan_post_{i}_{k}')
        side_stud = col.find_connector('stud', facing=bl.Direction.FRONT)
        R = bl.rotation_about(bl.Vec3(1, 0, 0), 90) @ bl.rotation_about(bl.Vec3(0, 0, 1),
                                                                        radians(90 + angle))
        clip = b.connect(bl.Element('15712', DARK), 'antistud', to=side_stud,
                         target_rotation=R, name=f'fan_clip_{i}')
        b.connect(bl.Element('59', STONE), 'bar',
                  to=clip.find_connector('clip'), name=f'fan_sword_{i}')

    # ---- sword arm rests on slender dark supports -----------------------
    for side, post_x in ((0, 4), (1, 11)):
        box((post_x, 14, 4 / 3), (1, 1, 14 / 3), DARK, f'arm_post_{side}')
        clip = b.add(bl.Element('15712', DARK), (post_x, 14, 6), name=f'arm_clip_{side}')
        b.connect(bl.Element('59', STONE), 'bar', to=clip.find_connector('clip'),
                  target_rotation=bl.rotation_about(bl.Vec3(1, 0, 0), 90), name=f'arm_sword_{side}')

    # ---- four sword-blade legs standing on the dais ----------------------
    leg_positions = [(4, 15, bl.Rotation.DEG_270), (12, 15, bl.Rotation.DEG_90),
                     (4, 19, bl.Rotation.DEG_270), (12, 19, bl.Rotation.DEG_90)]
    for idx, (x, y, rot) in enumerate(leg_positions):
        box((x, y, 1 + 1 / 3), (1, 1, 1), DARK, f'leg_plinth_{idx}')
        c = b.add(bl.Element('4085c', DARK), (x, y, 2 + 1 / 3), rotation=rot,
                  name=f'leg_clip_{idx}')
        b.connect(bl.Element('59', STONE), 'bar', to=c.find_connector('clip'),
                  target_rotation=bl.rotation_about(bl.Vec3(0, 0, 1), 180),
                  name=f'leg_sword_{idx}')

    # ---- squat knight in bright blue armour ------------------------------
    # two separate, short legs hanging over the seat edge
    for i, x in enumerate((6, 9)):
        box((x, 10, 3), (1, 2, 7 / 3), BLUE, f'knight_shin_{i}')
        box((x, 9, 8 / 3), (1, 3, 1 / 3), BLUE_D, f'knight_boot_{i}')
    # hips and a broad armoured lap
    box((6, 13, 5 + 1 / 3), (4, 2, 2 / 3), BLUE_D, 'knight_hips')
    box((6, 11, 5 + 1 / 3), (4, 2, 2 / 3), BLUE, 'knight_lap')
    box((6, 10, 6), (4, 5, 1 / 3), BLUE_L, 'knight_waist')
    b.add(bl.tile(1, 1, bl.Color.PEARL_GOLD), (7, 10, 6 + 1 / 3), name='knight_buckle')
    # torso, breastplate, shoulders and arms
    box((6, 12, 6 + 1 / 3), (4, 3, 4 / 3), BLUE, 'knight_torso')
    box((6, 11, 6 + 1 / 3), (4, 1, 1 / 3), BLUE_L, 'knight_breastplate')
    box((6, 11, 6 + 2 / 3), (4, 1, 1 / 3), DARK, 'knight_belt')
    for i, x in enumerate((5, 10)):
        box((x, 10, 6 + 1 / 3), (1, 4, 2 / 3), DARK, f'knight_gauntlet_{i}')
        box((x, 10, 7), (1, 4, 2 / 3), BLUE, f'knight_arm_{i}')
    for i, x in enumerate((5, 9)):
        box((x, 12, 7 + 2 / 3), (2, 3, 2 / 3), BLUE_L, f'knight_pauldron_{i}')
    b.add(bl.tile(1, 1, bl.Color.PEARL_GOLD), (5, 13, 8 + 1 / 3), name='pauldron_trim_0')
    b.add(bl.tile(1, 1, bl.Color.PEARL_GOLD), (10, 13, 8 + 1 / 3), name='pauldron_trim_1')
    # neck and layered blue helmet with a black eye slit
    box((7, 12, 7 + 2 / 3), (2, 2, 2 / 3), BLUE_D, 'knight_neck')
    box((6, 11, 8 + 1 / 3), (4, 3, 1 / 3), BLUE, 'helmet_jaw')
    box((6, 10, 8 + 2 / 3), (1, 4, 1 / 3), BLUE, 'helmet_side_l')
    box((7, 10, 8 + 2 / 3), (1, 4, 1 / 3), DARK, 'helmet_eye_l')
    box((8, 10, 8 + 2 / 3), (1, 4, 1 / 3), BLUE, 'helmet_nose')
    box((9, 10, 8 + 2 / 3), (1, 4, 1 / 3), DARK, 'helmet_eye_r')
    box((6, 11, 9), (4, 3, 2 / 3), BLUE, 'helmet_dome')
    box((6, 10, 9), (4, 1, 2 / 3), BLUE_L, 'helmet_brow')

    # two large ivory horns crowning the helmet
    b.add(bl.Element('3942c', IVORY), (5, 11, 9 + 2 / 3), name='ivory_horn_0')
    b.add(bl.Element('3942c', IVORY), (9, 11, 9 + 2 / 3), name='ivory_horn_1')

    # ---- broad shovel leaning against the left arm rest ------------------
    b.add(bl.plate(2, 1, DARK), (2, 11, 1 + 1 / 3), name='shovel_base')
    base_clip = b.add(bl.Element('4085c', DARK), (3, 11, 1 + 2 / 3),
                      rotation=bl.Rotation.DEG_180, name='shovel_base_clip')
    shaft = bl.Element('4095', bl.Color.REDDISH_BROWN)
    s = b.connect(shaft, shaft.find_connector('bar', toward=bl.Direction.DOWN),
                  to=base_clip.find_connector('clip'), name='shovel_shaft')
    # broad upright blade clipped to the shaft
    bar = min(s.find_connectors('bar'), key=lambda c: abs(c.position.z - 3.3))
    blade_clip = b.connect(
        bl.Element('15712', DARK), 'clip', to=bar,
        target_rotation=bl.rotation_about(bl.Vec3(0, 0, 1), 180),
        name='shovel_blade_clip',
    )
    blade = bl.Element('3021', bl.Color.METALLIC_SILVER)
    blade_stud = min(
        [c for c in blade.connectors if c.type.name == 'stud'],
        key=lambda c: abs(c.position.x) + abs(c.position.y + 0.5) + abs(c.position.z - 0.333),
    )
    b.connect(blade, blade_stud, to=blade_clip.find_connector('antistud'),
              target_rotation=bl.rotation_about(bl.Vec3(1, 0, 0), 90), name='shovel_blade')
    top = max(s.find_connectors('post'), key=lambda c: c.position.z)
    b.connect(bl.Element('3062b', bl.Color.REDDISH_BROWN), 'open_stud', to=top,
              name='shovel_grip')

    return b


def run_tests():
    build = create_build()
    tests = TestContext(build)
    tests.check_no_floating()
    tests.check_no_collisions()
    tests.check_connected(expected_components=1)
    tests.check('at most 400 parts', build.brick_count <= 400, str(build.brick_count))
    tests.check('three shallow steps', all(n in build.names for n in ('step_1', 'step_2', 'dais')))
    tests.check('sword-blade fan', all(f'fan_sword_{i}' in build.names for i in range(7)))
    tests.check('sword armrests', all(n in build.names for n in ('arm_sword_0', 'arm_sword_1')))
    tests.check('sword legs', all(n in build.names for n in ('leg_sword_0', 'leg_sword_1')))
    tests.check('knight seated in throne', 'knight_torso' in build.names and 'seat' in build.names)
    tests.check('two ivory horns', all(n in build.names for n in ('ivory_horn_0', 'ivory_horn_1')))
    tests.check('broad shovel', 'shovel_blade' in build.names and 'shovel_shaft' in build.names)
    return tests.report()
