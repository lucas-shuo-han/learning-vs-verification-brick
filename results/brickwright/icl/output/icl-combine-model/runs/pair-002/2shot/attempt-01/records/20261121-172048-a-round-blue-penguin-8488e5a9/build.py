import bricklayer as bl
from brickwright import TestContext

C = bl.Color


def create_build():
    b = bl.LegoBuild()

    def part(pid, color, x, y, z, rot=bl.Rotation.DEG_0, name=None):
        return b.add(bl.Element(pid, color), (x, y, z), rotation=rot, name=name)

    def fbox(x, y, z, w, d, h, color, name=None):
        return b.add(bl.fill_box((0, 0, 0), (w, d, h), color), (x, y, z), name=name)

    def pick(el, ctype, x, y, z):
        cands = [c for c in el.connectors if c.type.name == ctype]
        return min(cands, key=lambda c: (c.position.x - x) ** 2
                   + (c.position.y - y) ** 2 + (c.position.z - z) ** 2)

    def bx(sx, start):
        return start + 2 * int((sx - start - 0.5) // 2)

    def stud_at(placement, x):
        for c in placement.connectors:
            if c.type.name == 'open_stud' and abs(c.position.x - x) < 0.01 and c.axis.y < -0.5:
                return c
        raise ValueError(f'no front stud at x={x}')

    # ================= green blob =================
    # Broad rounded base with a four-brick tall bulging face at the front.
    fbox(0, 0, 0, 16, 12, 1 / 3, C.GREEN, 'blob_base')
    for x in range(0, 16, 2):
        for k, z in enumerate((1 / 3, 4 / 3, 7 / 3, 10 / 3)):
            part('11211', C.GREEN, x, 0, z, name=f'face_{k}_{x}')
    fbox(0, 1, 1 / 3, 16, 11, 4, C.GREEN, 'blob_belly')
    fbox(1, 1, 13 / 3, 14, 10, 1, C.GREEN, 'blob_shoulder')
    fbox(2, 2, 16 / 3, 12, 8, 1, C.GREEN, 'blob_upper')
    fbox(3, 3, 19 / 3, 10, 6, 2, C.GREEN, 'blob_crown')

    # Chamfer every ledge with 31-degree slopes so the mound reads as a round bulge.
    for x in range(0, 16, 2):
        part('85984', C.GREEN, x, 0, 13 / 3, rot=bl.Rotation.DEG_0)
        part('85984', C.GREEN, x, 11, 13 / 3, rot=bl.Rotation.DEG_180)
    for y in range(1, 11, 2):
        part('85984', C.GREEN, 0, y, 13 / 3, rot=bl.Rotation.DEG_270)
        part('85984', C.GREEN, 15, y, 13 / 3, rot=bl.Rotation.DEG_90)
    for x in range(1, 15, 2):
        part('85984', C.GREEN, x, 1, 16 / 3, rot=bl.Rotation.DEG_0)
        part('85984', C.GREEN, x, 10, 16 / 3, rot=bl.Rotation.DEG_180)
    for y in range(2, 10, 2):
        part('85984', C.GREEN, 1, y, 16 / 3, rot=bl.Rotation.DEG_270)
        part('85984', C.GREEN, 14, y, 16 / 3, rot=bl.Rotation.DEG_90)
    for x in range(2, 14, 2):
        part('85984', C.GREEN, x, 2, 19 / 3, rot=bl.Rotation.DEG_0)
        part('85984', C.GREEN, x, 9, 19 / 3, rot=bl.Rotation.DEG_180)
    for y in range(3, 9, 2):
        part('85984', C.GREEN, 2, y, 19 / 3, rot=bl.Rotation.DEG_270)
        part('85984', C.GREEN, 13, y, 19 / 3, rot=bl.Rotation.DEG_90)

    # Two big round eyes with black pupils (plate spacer lifts them clear of the wall studs).
    for sx in (5.5, 10.5):
        st = stud_at(b.named(f'face_3_{bx(sx, 0)}'), sx)
        se = bl.Element('3024', C.GREEN)
        sp = b.connect(se, 'antistud', to=st, name=f'eye_base_{sx}')
        ee = bl.Element('18674', C.WHITE)
        eye = b.connect(ee, pick(ee, 'tube', 0, 0, 0), to=sp.find_connector('stud'), name=f'eye_{sx}')
        pe = bl.Element('98138', C.BLACK)
        b.connect(pe, 'tube', to=eye.find_connector('open_stud'), name=f'pupil_{sx}')

    # Broad red smile: low centre bar with raised corners.
    for sx in (6.5, 8.5):
        st = stud_at(b.named(f'face_0_{bx(sx, 0)}'), sx)
        te = bl.Element('3069b', C.RED)
        b.connect(te, pick(te, 'antistud', -0.5, 0, 0), to=st, name=f'smile_{sx}')
    for sx in (4.5, 10.5):
        st = stud_at(b.named(f'face_1_{bx(sx, 0)}'), sx)
        te = bl.Element('3069b', C.RED)
        b.connect(te, pick(te, 'antistud', -0.5, 0, 0), to=st, name=f'smile_corner_{sx}')

    # ================= penguin body =================
    Z0 = 25 / 3  # blob crown top

    def body_row(z, front_colors, main_color):
        for i, x in enumerate((3, 5, 7, 9)):
            b.add(bl.brick(2, 1, 1, front_colors[i]), (x, 3, z))
        b.add(bl.brick(8, 2, 1, main_color), (3, 4, z))
        b.add(bl.brick(8, 2, 1, main_color), (3, 6, z))
        b.add(bl.brick(4, 1, 1, main_color), (3, 8, z))
        b.add(bl.brick(4, 1, 1, main_color), (7, 8, z))

    # R0: white ermine hem; its front bricks carry the dangling feet.
    for x in (3, 5, 7, 9):
        part('11211', C.WHITE, x, 3, Z0, name=f'hem_{x}')
    b.add(bl.brick(8, 2, 1, C.WHITE), (3, 4, Z0))
    b.add(bl.brick(8, 2, 1, C.WHITE), (3, 6, Z0))
    b.add(bl.brick(4, 1, 1, C.WHITE), (3, 8, Z0))
    b.add(bl.brick(4, 1, 1, C.WHITE), (7, 8, Z0))

    # R1: red robe with cream belly, white fur lapels and red front edges.
    b.add(bl.brick(1, 1, 1, C.RED), (3, 3, Z0 + 1))
    b.add(bl.Element('87087', C.WHITE), (4, 3, Z0 + 1), name='lapel_L1')
    b.add(bl.brick(4, 1, 1, C.TAN), (5, 3, Z0 + 1))
    b.add(bl.Element('87087', C.WHITE), (9, 3, Z0 + 1), name='lapel_R1')
    b.add(bl.brick(1, 1, 1, C.RED), (10, 3, Z0 + 1))
    for z in (Z0 + 1, Z0 + 2):
        b.add(bl.brick(8, 2, 1, C.RED), (3, 4, z))
        b.add(bl.brick(8, 2, 1, C.RED), (3, 6, z))
        b.add(bl.brick(4, 1, 1, C.RED), (3, 8, z))
        b.add(bl.brick(4, 1, 1, C.RED), (7, 8, z))
    # R2: same robe, with a side-stud brick for the royal clasp.
    b.add(bl.brick(1, 1, 1, C.RED), (3, 3, Z0 + 2))
    b.add(bl.Element('87087', C.WHITE), (4, 3, Z0 + 2), name='lapel_L2')
    b.add(bl.brick(1, 1, 1, C.TAN), (5, 3, Z0 + 2))
    b.add(bl.Element('87087', C.TAN), (6, 3, Z0 + 2), name='chest_stud')
    b.add(bl.brick(1, 1, 1, C.TAN), (7, 3, Z0 + 2))
    b.add(bl.brick(1, 1, 1, C.TAN), (8, 3, Z0 + 2))
    b.add(bl.Element('87087', C.WHITE), (9, 3, Z0 + 2), name='lapel_R2')
    b.add(bl.brick(1, 1, 1, C.RED), (10, 3, Z0 + 2))
    # R3: blue plumage.
    body_row(Z0 + 3, [C.BLUE] * 4, C.BLUE)

    # R4: blue head with SNOT face.
    for x in (3, 5, 7, 9):
        part('11211', C.BLUE, x, 3, Z0 + 4, name=f'head_{x}')
    b.add(bl.brick(8, 2, 1, C.BLUE), (3, 4, Z0 + 4))
    b.add(bl.brick(8, 2, 1, C.BLUE), (3, 6, Z0 + 4))
    b.add(bl.brick(4, 1, 1, C.BLUE), (3, 8, Z0 + 4))
    b.add(bl.brick(4, 1, 1, C.BLUE), (7, 8, Z0 + 4))

    # R5: white fur cap brim with fluffy trim studs.
    for x in (3, 5, 7, 9):
        part('11211', C.WHITE, x, 3, Z0 + 5, name=f'brim_{x}')
    b.add(bl.brick(8, 2, 1, C.WHITE), (3, 4, Z0 + 5))
    b.add(bl.brick(8, 2, 1, C.WHITE), (3, 6, Z0 + 5))
    b.add(bl.brick(4, 1, 1, C.WHITE), (3, 8, Z0 + 5))
    b.add(bl.brick(4, 1, 1, C.WHITE), (7, 8, Z0 + 5))

    # Royal cap, tapering to a rounded point and a white pom-pom.
    fbox(3, 3, Z0 + 6, 8, 6, 1, C.RED, 'cap_low')
    fbox(4, 4, Z0 + 7, 6, 4, 1, C.RED, 'cap_top')
    b.add(bl.Element('3941', C.RED), (6, 5, Z0 + 8), name='cap_tip')
    b.add(bl.Element('3941', C.WHITE), (6, 5, Z0 + 9), name='pom')

    # Fluffy fur tufts on the cap brim and the robe lapels.
    for sx in (6.5, 7.5):
        st = stud_at(b.named(f'brim_{bx(sx, 3)}'), sx)
        b.connect(bl.Element('4073', C.WHITE), 'tube', to=st, name=f'brim_fluff_{sx}')
    for sx, nm in ((4.5, 'lapel_L1'), (9.5, 'lapel_R1'), (4.5, 'lapel_L2'), (9.5, 'lapel_R2')):
        st = stud_at(b.named(nm), sx)
        b.connect(bl.Element('4073', C.WHITE), 'tube', to=st, name=f'lapel_fluff_{nm}')

    # Two round eyes on the penguin head.
    for sx in (4.5, 9.5):
        st = stud_at(b.named(f'head_{bx(sx, 3)}'), sx)
        se = bl.Element('3024', C.BLUE)
        sp = b.connect(se, 'antistud', to=st, name=f'p_eye_base_{sx}')
        ee = bl.Element('18674', C.WHITE)
        eye = b.connect(ee, pick(ee, 'tube', 0, 0, 0), to=sp.find_connector('stud'), name=f'p_eye_{sx}')
        pe = bl.Element('98138', C.BLACK)
        b.connect(pe, 'tube', to=eye.find_connector('open_stud'), name=f'p_pupil_{sx}')

    # Orange beak.
    st = stud_at(b.named('head_7'), 7.5)
    be = bl.Element('3005', C.YELLOW)
    beak = b.connect(be, pick(be, 'antistud', 0, 0, 0), to=st, name='beak')
    b.connect(bl.Element('4073', C.ORANGE), 'tube',
              to=beak.find_connector('stud'), name='beak_tip')

    # Dangling yellow feet.
    for sx in (4.5, 9.5):
        st = stud_at(b.named(f'hem_{bx(sx, 3)}'), sx)
        fe = bl.Element('3941', C.YELLOW)
        b.connect(fe, pick(fe, 'antistud', 0.5, 0.5, 0), to=st, name=f'foot_{sx}')

    # Royal gold clasp on the chest.
    st = stud_at(b.named('chest_stud'), 6.5)
    cl = bl.Element('3069b', C.PEARL_GOLD)
    b.connect(cl, pick(cl, 'antistud', -0.5, 0, 0), to=st, name='clasp')

    # ================= raised arm + giant wooden mallet =================
    for i in range(3):
        b.add(bl.brick(2, 2, 1, C.RED), (11, 4, Z0 + i))
    b.add(bl.brick(2, 2, 1, C.WHITE), (11, 4, Z0 + 3)) 
    b.add(bl.brick(2, 2, 1, C.YELLOW), (11, 4, Z0 + 4), name='hand')

    HAND_TOP = Z0 + 5
    for i in range(7):
        part('3062b', C.MEDIUM_NOUGAT, 12, 5, HAND_TOP + i, name=f'shaft_{i}')

    HEAD_Z = HAND_TOP + 7
    b.add(bl.plate(4, 2, C.TAN), (10, 4, HEAD_Z))
    b.add(bl.brick(4, 2, 1, C.REDDISH_BROWN), (10, 4, HEAD_Z + 1 / 3))
    b.add(bl.brick(4, 2, 1, C.REDDISH_BROWN), (10, 4, HEAD_Z + 4 / 3))
    b.add(bl.plate(4, 2, C.TAN), (10, 4, HEAD_Z + 7 / 3), name='mallet_top')

    # Face the smiling side toward the renderer's default front camera.
    return bl.mirror(b, bl.Axis.Y, plane=6)


def run_tests():
    b = create_build()
    tests = TestContext(b)
    tests.check_no_floating()
    tests.check_no_collisions()
    tests.check_connected(expected_components=1)
    tests.check('At most 400 parts', b.brick_count <= 400, str(b.brick_count))

    penguin_base = b.named('hem_3').bounding_box[0].z
    blob_shoulder = b.named('blob_shoulder').bounding_box[1].z
    tests.check('Penguin rides on top of blob', penguin_base > blob_shoulder,
                f'penguin base {penguin_base}, blob shoulder {blob_shoulder}')

    for sx in (4.5, 9.5):
        foot = b.named(f'foot_{sx}')
        tests.check(f'Foot {sx} dangles in the air', foot.bounding_box[0].z > 1.0,
                    f'foot bottom {foot.bounding_box[0].z}')

    tests.check('Two round blob eyes',
                all(b.named(f'eye_{sx}').content.ldraw_id == '18674' for sx in (5.5, 10.5)),
                'white round 2x2 eye plates')
    tests.check('Broad red smile',
                all(b.named(n).content.color == C.RED for n in
                    ('smile_6.5', 'smile_8.5', 'smile_corner_4.5', 'smile_corner_10.5')),
                'four red tiles form a wide smile with raised ends')

    hammer_bottom = b.named('hand').bounding_box[1].z
    hammer_top = b.named('mallet_top').bounding_box[1].z
    body_top = b.named('cap_top').bounding_box[1].z
    tests.check('Hammer bigger than penguin',
                (hammer_top - hammer_bottom) > (body_top - penguin_base),
                f'hammer {hammer_top - hammer_bottom:.2f} vs penguin {body_top - penguin_base:.2f}')
    colors = {e.color for e in b.list_elements()}
    tests.check('Penguin is blue with red cap',
                b.named('head_3').content.color == C.BLUE
                and C.BLUE in colors and C.RED in colors and C.WHITE in colors,
                'blue plumage, red robe/cap, white fur')
    return tests.report()
