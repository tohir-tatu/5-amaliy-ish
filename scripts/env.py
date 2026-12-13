# env.py — «Bo'ron» sahnasi: hovli muhiti (uy, devorlar, yo'lak, maysa, daraxtlar, fonar, osmon)
import bpy, bmesh, math, random
from mathutils import Vector, Matrix

random.seed(7)
D = bpy.data

# ---------------------------------------------------------------- yordamchilar
def coll(name, parent=None):
    c = D.collections.get(name) or D.collections.new(name)
    if c.name not in [x.name for x in (parent or bpy.context.scene.collection).children]:
        (parent or bpy.context.scene.collection).children.link(c)
    return c

def link(ob, c):
    for uc in list(ob.users_collection):
        uc.objects.unlink(ob)
    c.objects.link(ob)
    return ob

def mesh_obj(name, bm, c, mat=None, smooth=False):
    me = D.meshes.new(name)
    bm.to_mesh(me); bm.free()
    if smooth:
        for p in me.polygons: p.use_smooth = True
    ob = D.objects.new(name, me)
    c.objects.link(ob)
    if mat: me.materials.append(mat)
    return ob

def box(name, c, size, loc, mat=None, bevel=0.0, rot=(0, 0, 0)):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=Vector(size), verts=bm.verts)
    ob = mesh_obj(name, bm, c, mat)
    ob.location = loc; ob.rotation_euler = rot
    if bevel:
        m = ob.modifiers.new('Bevel', 'BEVEL'); m.width = bevel; m.segments = 2
        m.limit_method = 'ANGLE'
    return ob

def cyl(name, c, r1, r2, h, loc, mat=None, seg=16, rot=(0, 0, 0)):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=seg, radius1=r1, radius2=r2, depth=h)
    bmesh.ops.translate(bm, vec=(0, 0, h / 2), verts=bm.verts)
    ob = mesh_obj(name, bm, c, mat, smooth=True)
    ob.location = loc; ob.rotation_euler = rot
    return ob

def nodes_mat(name):
    m = D.materials.get(name) or D.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    for n in list(nt.nodes): nt.nodes.remove(n)
    out = nt.nodes.new('ShaderNodeOutputMaterial'); out.location = (600, 0)
    bs = nt.nodes.new('ShaderNodeBsdfPrincipled'); bs.location = (300, 0)
    nt.links.new(bs.outputs[0], out.inputs[0])
    return m, nt, bs

def N(nt, t, loc=(0, 0), **kw):
    n = nt.nodes.new(t); n.location = loc
    for k, v in kw.items():
        if k.startswith('i_'):
            key = k[2:].replace('__', ' ')
            n.inputs[key].default_value = v
        else:
            setattr(n, k, v)
    return n

def L(nt, a, b):
    nt.links.new(a, b)

def simple_mat(name, col, rough=0.5, metal=0.0, **extra):
    m, nt, bs = nodes_mat(name)
    bs.inputs['Base Color'].default_value = (*col, 1)
    bs.inputs['Roughness'].default_value = rough
    bs.inputs['Metallic'].default_value = metal
    for k, v in extra.items():
        bs.inputs[k.replace('_', ' ')].default_value = v
    m.diffuse_color = (*col, 1)
    return m

# ---------------------------------------------------------------- materiallar
def mat_wood(name='Yogoch', c1=(0.32, 0.18, 0.08), c2=(0.16, 0.08, 0.03), scale=(1, 1, 12)):
    m, nt, bs = nodes_mat(name)
    tc = N(nt, 'ShaderNodeTexCoord', (-1100, 0))
    mp = N(nt, 'ShaderNodeMapping', (-900, 0)); mp.inputs['Scale'].default_value = scale
    L(nt, tc.outputs['Object'], mp.inputs['Vector'])
    ns = N(nt, 'ShaderNodeTexNoise', (-700, 0), i_Scale=3.0, i_Detail=8.0, i_Distortion=2.5)
    L(nt, mp.outputs[0], ns.inputs['Vector'])
    wv = N(nt, 'ShaderNodeTexWave', (-500, 0), i_Scale=4.0, i_Distortion=8.0, i_Detail=4.0)
    L(nt, ns.outputs['Color'], wv.inputs['Vector'])
    cr = N(nt, 'ShaderNodeValToRGB', (-250, 0))
    cr.color_ramp.elements[0].color = (*c2, 1); cr.color_ramp.elements[1].color = (*c1, 1)
    L(nt, wv.outputs['Fac'], cr.inputs[0]); L(nt, cr.outputs[0], bs.inputs['Base Color'])
    bs.inputs['Roughness'].default_value = 0.7
    bp = N(nt, 'ShaderNodeBump', (0, -250), i_Strength=0.15)
    L(nt, wv.outputs['Fac'], bp.inputs['Height']); L(nt, bp.outputs[0], bs.inputs['Normal'])
    m.diffuse_color = (*c1, 1)
    return m

def mat_brick():
    m, nt, bs = nodes_mat('Gisht')
    tc = N(nt, 'ShaderNodeTexCoord', (-1000, 0))
    br = N(nt, 'ShaderNodeTexBrick', (-600, 0), i_Scale=1.0, i_Mortar__Size=0.01, i_Brick__Width=0.25, i_Row__Height=0.075,
           i_Color1=(0.42, 0.17, 0.09, 1), i_Color2=(0.30, 0.12, 0.07, 1), i_Mortar=(0.55, 0.52, 0.47, 1))
    br.offset = 0.5
    # devorlar o'qlarga parallel: (x+y, z) koordinatasi g'ishtni har ikki yo'nalishda to'g'ri yotqizadi
    sp = N(nt, 'ShaderNodeSeparateXYZ', (-900, 200)); L(nt, tc.outputs['Object'], sp.inputs[0])
    ad = N(nt, 'ShaderNodeMath', (-750, 200), operation='ADD'); L(nt, sp.outputs[0], ad.inputs[0]); L(nt, sp.outputs[1], ad.inputs[1])
    cb = N(nt, 'ShaderNodeCombineXYZ', (-750, 0)); L(nt, ad.outputs[0], cb.inputs[0]); L(nt, sp.outputs[2], cb.inputs[1])
    L(nt, cb.outputs[0], br.inputs['Vector'])
    ns = N(nt, 'ShaderNodeTexNoise', (-600, -300), i_Scale=40.0, i_Detail=6.0)
    L(nt, tc.outputs['Object'], ns.inputs['Vector'])
    mx = N(nt, 'ShaderNodeMix', (-300, 0), data_type='RGBA', blend_type='MULTIPLY', i_Factor=0.35)
    L(nt, br.outputs['Color'], mx.inputs[6]); L(nt, ns.outputs['Color'], mx.inputs[7])
    L(nt, mx.outputs[2], bs.inputs['Base Color'])
    wet = N(nt, 'ShaderNodeValue', (-300, -250)); wet.label = 'wet'; wet.name = 'Wet'
    mr = N(nt, 'ShaderNodeMapRange', (0, -250), i_To__Min=0.85, i_To__Max=0.35)
    L(nt, wet.outputs[0], mr.inputs['Value']); L(nt, mr.outputs[0], bs.inputs['Roughness'])
    bp = N(nt, 'ShaderNodeBump', (0, -450), i_Strength=0.4, invert=True)
    L(nt, br.outputs['Fac'], bp.inputs['Height']); L(nt, bp.outputs[0], bs.inputs['Normal'])
    m.diffuse_color = (0.4, 0.16, 0.08, 1)
    return m

def mat_plaster():
    m, nt, bs = nodes_mat('Suvoq')
    tc = N(nt, 'ShaderNodeTexCoord', (-900, 0))
    ns = N(nt, 'ShaderNodeTexNoise', (-700, 0), i_Scale=3.0, i_Detail=10.0)
    L(nt, tc.outputs['Object'], ns.inputs['Vector'])
    cr = N(nt, 'ShaderNodeValToRGB', (-450, 0))
    cr.color_ramp.elements[0].color = (0.62, 0.50, 0.36, 1); cr.color_ramp.elements[1].color = (0.80, 0.68, 0.52, 1)
    L(nt, ns.outputs['Fac'], cr.inputs[0]); L(nt, cr.outputs[0], bs.inputs['Base Color'])
    bs.inputs['Roughness'].default_value = 0.9
    n2 = N(nt, 'ShaderNodeTexNoise', (-450, -300), i_Scale=60.0, i_Detail=4.0)
    L(nt, tc.outputs['Object'], n2.inputs['Vector'])
    bp = N(nt, 'ShaderNodeBump', (0, -300), i_Strength=0.12)
    L(nt, n2.outputs['Fac'], bp.inputs['Height']); L(nt, bp.outputs[0], bs.inputs['Normal'])
    m.diffuse_color = (0.75, 0.62, 0.47, 1)
    return m

def mat_ground():
    """Yo'lak toshlari + maysa tuprog'i; 'Wet' qiymati yomg'irda yerni namlaydi."""
    m, nt, bs = nodes_mat('Yer')
    tc = N(nt, 'ShaderNodeTexCoord', (-1400, 0))
    sep = N(nt, 'ShaderNodeSeparateXYZ', (-1200, 300)); L(nt, tc.outputs['Object'], sep.inputs[0])
    # yo'lak maskasi: |x|<4.2 va -1.9<y<1.9  (yumshoq chegara)
    ax = N(nt, 'ShaderNodeMath', (-1000, 400), operation='ABSOLUTE'); L(nt, sep.outputs[0], ax.inputs[0])
    mx_ = N(nt, 'ShaderNodeMapRange', (-800, 400), i_From__Min=4.3, i_From__Max=4.0); L(nt, ax.outputs[0], mx_.inputs['Value'])
    ay = N(nt, 'ShaderNodeMath', (-1000, 200), operation='ABSOLUTE'); L(nt, sep.outputs[1], ay.inputs[0])
    my_ = N(nt, 'ShaderNodeMapRange', (-800, 200), i_From__Min=2.1, i_From__Max=1.8); L(nt, ay.outputs[0], my_.inputs['Value'])
    mask = N(nt, 'ShaderNodeMath', (-600, 300), operation='MULTIPLY')
    L(nt, mx_.outputs[0], mask.inputs[0]); L(nt, my_.outputs[0], mask.inputs[1])
    # toshlar (voronoi plitalar)
    vor = N(nt, 'ShaderNodeTexVoronoi', (-1000, -100), i_Scale=2.2, feature='DISTANCE_TO_EDGE')
    L(nt, tc.outputs['Object'], vor.inputs['Vector'])
    vc = N(nt, 'ShaderNodeTexVoronoi', (-1000, -400), i_Scale=2.2)
    L(nt, tc.outputs['Object'], vc.inputs['Vector'])
    gap = N(nt, 'ShaderNodeMapRange', (-800, -100), i_From__Min=0.0, i_From__Max=0.05)
    L(nt, vor.outputs['Distance'], gap.inputs['Value'])
    sc = N(nt, 'ShaderNodeValToRGB', (-800, -400))
    sc.color_ramp.elements[0].color = (0.30, 0.28, 0.25, 1); sc.color_ramp.elements[1].color = (0.52, 0.48, 0.42, 1)
    L(nt, vc.outputs['Color'], sc.inputs[0])
    ns = N(nt, 'ShaderNodeTexNoise', (-1000, -700), i_Scale=25.0, i_Detail=8.0)
    L(nt, tc.outputs['Object'], ns.inputs['Vector'])
    stn = N(nt, 'ShaderNodeMix', (-550, -300), data_type='RGBA', blend_type='MULTIPLY', i_Factor=0.4)
    L(nt, sc.outputs[0], stn.inputs[6]); L(nt, ns.outputs['Color'], stn.inputs[7])
    stone = N(nt, 'ShaderNodeMix', (-350, -200), data_type='RGBA')
    stone.inputs[7].default_value = (0.0, 0.0, 0.0, 1)   # chok rangi
    stone.inputs[6].default_value = (0.08, 0.07, 0.06, 1)
    L(nt, gap.outputs[0], stone.inputs[0]); L(nt, stn.outputs[2], stone.inputs[7])
    # tuproq/maysa rangi
    ns2 = N(nt, 'ShaderNodeTexNoise', (-1000, 700), i_Scale=4.0, i_Detail=10.0)
    L(nt, tc.outputs['Object'], ns2.inputs['Vector'])
    gc = N(nt, 'ShaderNodeValToRGB', (-800, 700))
    gc.color_ramp.elements[0].color = (0.05, 0.09, 0.02, 1); gc.color_ramp.elements[1].color = (0.16, 0.20, 0.05, 1)
    L(nt, ns2.outputs['Fac'], gc.inputs[0])
    fin = N(nt, 'ShaderNodeMix', (-150, 200), data_type='RGBA')
    L(nt, mask.outputs[0], fin.inputs[0]); L(nt, gc.outputs[0], fin.inputs[6]); L(nt, stone.outputs[2], fin.inputs[7])
    # namlik: rang to'qroq, sirt yaltiroq
    wet = N(nt, 'ShaderNodeValue', (-350, -600)); wet.name = 'Wet'; wet.label = 'wet'
    dark = N(nt, 'ShaderNodeMix', (50, 200), data_type='RGBA', blend_type='MULTIPLY')
    dark.inputs[7].default_value = (0.55, 0.55, 0.55, 1)
    L(nt, wet.outputs[0], dark.inputs[0]); L(nt, fin.outputs[2], dark.inputs[6])
    L(nt, dark.outputs[2], bs.inputs['Base Color'])
    rr = N(nt, 'ShaderNodeMapRange', (50, -500), i_To__Min=0.85, i_To__Max=0.15)
    L(nt, wet.outputs[0], rr.inputs['Value']); L(nt, rr.outputs[0], bs.inputs['Roughness'])
    bp = N(nt, 'ShaderNodeBump', (50, -750), i_Strength=0.5)
    L(nt, gap.outputs[0], bp.inputs['Height']); L(nt, bp.outputs[0], bs.inputs['Normal'])
    m.diffuse_color = (0.3, 0.3, 0.25, 1)
    return m

def mat_leaves(name, c1, c2):
    m, nt, bs = nodes_mat(name)
    tc = N(nt, 'ShaderNodeTexCoord', (-900, 0))
    vr = N(nt, 'ShaderNodeTexVoronoi', (-700, 0), i_Scale=18.0)
    L(nt, tc.outputs['Object'], vr.inputs['Vector'])
    cr = N(nt, 'ShaderNodeValToRGB', (-450, 0))
    cr.color_ramp.elements[0].color = (*c1, 1); cr.color_ramp.elements[1].color = (*c2, 1)
    L(nt, vr.outputs['Color'], cr.inputs[0]); L(nt, cr.outputs[0], bs.inputs['Base Color'])
    bs.inputs['Roughness'].default_value = 0.6
    bs.inputs['Subsurface Weight'].default_value = 0.0
    bs.inputs['Transmission Weight'].default_value = 0.0
    bp = N(nt, 'ShaderNodeBump', (0, -300), i_Strength=0.8)
    L(nt, vr.outputs['Distance'], bp.inputs['Height']); L(nt, bp.outputs[0], bs.inputs['Normal'])
    m.diffuse_color = (*c2, 1)
    return m

def mat_emit(name, col, strength):
    m, nt, bs = nodes_mat(name)
    bs.inputs['Base Color'].default_value = (*col, 1)
    bs.inputs['Emission Color'].default_value = (*col, 1)
    bs.inputs['Emission Strength'].default_value = strength
    m.diffuse_color = (*col, 1)
    return m

def build():
    sc = bpy.context.scene
    C_ENV = coll('Muhit')
    C_HOUSE = coll('Uy_va_devorlar', C_ENV)
    C_NAT = coll('Tabiat', C_ENV)
    C_PROPS = coll('Jihozlar', C_ENV)

    M = {}
    M['ground'] = mat_ground(); M['brick'] = mat_brick(); M['plaster'] = mat_plaster()
    M['wood'] = mat_wood(); M['wood_dark'] = mat_wood('Yogoch_toq', (0.20, 0.11, 0.05), (0.08, 0.04, 0.02))
    M['bark'] = mat_wood('Daraxt_poʻstlogʻi', (0.22, 0.16, 0.11), (0.07, 0.05, 0.03), scale=(3, 3, 1))
    M['metal'] = simple_mat('Qora_metall', (0.02, 0.02, 0.02), 0.35, 1.0)
    M['roof'] = simple_mat('Tom_shifer', (0.18, 0.20, 0.22), 0.55, 0.6)
    M['frame'] = simple_mat('Rom_oq', (0.80, 0.78, 0.72), 0.4)
    M['window'] = mat_emit('Deraza_nuri', (1.0, 0.62, 0.30), 6.0)
    M['glass_lamp'] = mat_emit('Fonar_shishasi', (1.0, 0.70, 0.38), 25.0)
    M['door'] = mat_wood('Eshik', (0.28, 0.12, 0.05), (0.12, 0.05, 0.02), scale=(1, 1, 8))
    M['leaf1'] = mat_leaf_card('Barg_yashil', (0.02, 0.07, 0.015), (0.10, 0.20, 0.03))
    M['leaf2'] = mat_leaf_card('Barg_sariq', (0.12, 0.12, 0.02), (0.42, 0.26, 0.04))
    M['leaf_in'] = mat_leaves('Barg_ichki', (0.01, 0.025, 0.005), (0.03, 0.06, 0.01))
    M['bush'] = mat_leaves('Buta', (0.02, 0.06, 0.01), (0.07, 0.15, 0.03))
    M['pot'] = simple_mat('Tuvak', (0.45, 0.18, 0.08), 0.75)
    M['concrete'] = mat_plaster()

    # ---- yer (katta tekislik, simulyatsiya uchun to'qnashuv sirti)
    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=2, y_segments=2, size=20)
    g = mesh_obj('Yer', bm, C_ENV, M['ground'])
    g.location = (0, 0, 0)

    # ---- uy (orqa fon): 12 m fasad, ikki deraza, eshik, tom bo'g'otlari
    hy = -5.5
    box('Uy_fasad', C_HOUSE, (14, 0.4, 3.6), (0, hy, 1.8), M['plaster'], 0.02)
    box('Uy_sokol', C_HOUSE, (14.05, 0.45, 0.45), (0, hy + 0.03, 0.225), M['brick'], 0.01)
    box('Tom', C_HOUSE, (14.6, 1.6, 0.12), (0, hy + 0.35, 3.72), M['roof'], 0.01, rot=(math.radians(-12), 0, 0))
    for i, x in enumerate((-3.6, 0.2, 3.9)):
        if i == 1:
            box('Eshik', C_HOUSE, (1.0, 0.12, 2.15), (x, hy + 0.21, 1.075), M['door'], 0.01)
            box('Eshik_romi', C_HOUSE, (1.2, 0.1, 2.3), (x, hy + 0.19, 1.15), M['frame'], 0.01)
            box('Ayvon_pogona', C_HOUSE, (1.8, 0.8, 0.18), (x, hy + 0.6, 0.09), M['concrete'], 0.01)
            continue
        box(f'Deraza_{i}', C_HOUSE, (1.4, 0.06, 1.3), (x, hy + 0.2, 1.75), M['window'])
        box(f'Deraza_romi_{i}', C_HOUSE, (1.6, 0.12, 1.5), (x, hy + 0.17, 1.75), M['frame'], 0.01)
        box(f'Deraza_ustun_{i}', C_HOUSE, (0.06, 0.1, 1.3), (x, hy + 0.25, 1.75), M['frame'])
        box(f'Deraza_rigel_{i}', C_HOUSE, (1.4, 0.1, 0.06), (x, hy + 0.25, 1.95), M['frame'])
        box(f'Deraza_tokcha_{i}', C_HOUSE, (1.75, 0.3, 0.06), (x, hy + 0.35, 1.06), M['frame'], 0.01)

    # ---- yon g'isht devorlar (panjara)
    for s in (-1, 1):
        box(f'Devor_yon_{"chap" if s < 0 else "ong"}', C_HOUSE, (0.35, 10, 2.0), (s * 7.2, -0.6, 1.0), M['brick'], 0.01)
        box(f'Devor_qopqoq_{"chap" if s < 0 else "ong"}', C_HOUSE, (0.45, 10.1, 0.08), (s * 7.2, -0.6, 2.04), M['concrete'], 0.01)

    # ---- sharlar turadigan past devor (tokcha) — to'qnashuvda qatnashadi
    ledge = box('Past_devor', C_HOUSE, (2.9, 0.38, 0.88), (-1.35, -0.78, 0.44), M['brick'], 0.01)
    box('Past_devor_qopqoq', C_HOUSE, (3.0, 0.48, 0.06), (-1.35, -0.78, 0.93), M['concrete'], 0.008)

    # ---- kir arqoni ustunlari (ikki tayanch)
    for s in (-1, 1):
        cyl(f'Ustun_{"chap" if s < 0 else "ong"}', C_PROPS, 0.075, 0.065, 2.55, (s * 3.0, 0, 0), M['wood_dark'], 12)
        box(f'Ustun_tirgak_{"chap" if s < 0 else "ong"}', C_PROPS, (0.5, 0.06, 0.06), (s * 3.0 - s * 0.1, 0, 2.36), M['wood_dark'], 0.005)
        cyl(f'Ustun_poydevor_{"chap" if s < 0 else "ong"}', C_PROPS, 0.18, 0.16, 0.08, (s * 3.0, 0, 0), M['concrete'], 16)

    # ---- bayroq ustuni
    cyl('Bayroq_ustuni', C_PROPS, 0.04, 0.03, 5.2, (5.4, -2.6, 0), M['metal'], 16)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.06, location=(5.4, -2.6, 5.24))
    o = bpy.context.object; o.name = 'Bayroq_shari'; link(o, C_PROPS); o.data.materials.append(simple_mat('Oltin', (0.8, 0.6, 0.2), 0.25, 1.0))
    cyl('Bayroq_poydevor', C_PROPS, 0.3, 0.25, 0.15, (5.4, -2.6, 0), M['concrete'], 20)

    # ---- fonar (ko'cha chirog'i)
    fx, fy = 4.6, 0.9
    cyl('Fonar_ustuni', C_PROPS, 0.06, 0.045, 3.0, (fx, fy, 0), M['metal'], 16)
    cyl('Fonar_asosi', C_PROPS, 0.14, 0.09, 0.35, (fx, fy, 0), M['metal'], 16)
    box('Fonar_qalpoq', C_PROPS, (0.32, 0.32, 0.05), (fx, fy, 3.42), M['metal'], 0.01)
    cyl('Fonar_tomcha', C_PROPS, 0.2, 0.02, 0.16, (fx, fy, 3.44), M['metal'], 4, rot=(0, 0, math.radians(45)))
    box('Fonar_shisha', C_PROPS, (0.24, 0.24, 0.36), (fx, fy, 3.2), M['glass_lamp'])
    cyl('Fonar_tag', C_PROPS, 0.12, 0.16, 0.06, (fx, fy, 2.98), M['metal'], 4, rot=(0, 0, math.radians(45)))
    bpy.ops.object.light_add(type='POINT', location=(fx, fy, 3.2))
    lp = bpy.context.object; lp.name = 'Fonar_nuri'; link(lp, C_PROPS)
    lp.data.energy = 220; lp.data.color = (1.0, 0.66, 0.36); lp.data.shadow_soft_size = 0.12

    # deraza ichidan chiquvchi yumshoq nur
    for i, x in enumerate((-3.6, 3.9)):
        bpy.ops.object.light_add(type='AREA', location=(x, hy + 0.6, 1.75), rotation=(math.radians(-90), 0, 0))
        a = bpy.context.object; a.name = f'Deraza_nuri_{i}'; link(a, C_HOUSE)
        a.data.size = 1.3; a.data.energy = 60; a.data.color = (1.0, 0.62, 0.32)
        a.rotation_euler = (math.radians(90), 0, 0)

    # ---- o'rindiq va tuvaklar (dekor)
    box('Orindiq_oyoq1', C_PROPS, (0.08, 0.4, 0.42), (2.1, -4.8, 0.21), M['metal'])
    box('Orindiq_oyoq2', C_PROPS, (0.08, 0.4, 0.42), (3.5, -4.8, 0.21), M['metal'])
    for k in range(4):
        box(f'Orindiq_taxta{k}', C_PROPS, (1.7, 0.09, 0.035), (2.8, -4.95 + k * 0.1, 0.44), M['wood'], 0.006)
    for k in range(3):
        box(f'Orindiq_suyanchiq{k}', C_PROPS, (1.7, 0.03, 0.08), (2.8, -5.05, 0.6 + k * 0.12), M['wood'], 0.006)
    for i, (x, y, s) in enumerate([(-6.3, -4.6, 1.0), (-5.6, -4.9, 0.75), (6.4, 3.2, 0.9), (-6.5, 3.0, 1.1)]):
        cyl(f'Tuvak_{i}', C_PROPS, 0.18 * s, 0.24 * s, 0.42 * s, (x, y, 0), M['pot'], 20)
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3, radius=0.32 * s, location=(x, y, 0.62 * s))
        b = bpy.context.object; b.name = f'Tuvak_gul_{i}'; link(b, C_NAT); b.data.materials.append(M['bush'])
        b.scale = (1, 1, 1.15)
        d = b.modifiers.new('Disp', 'DISPLACE'); d.strength = 0.12
        t = D.textures.new(f'gul_tex{i}', 'CLOUDS'); t.noise_scale = 0.12; d.texture = t

    # ---- an'anaviy so'ri (supa), dasturxon, ko'rpachalar va yostiqlar
    sx_, sy_ = -4.6, -3.0
    M['kurpa'] = simple_mat('Korpacha', (0.55, 0.05, 0.06), 0.8, sheen_weight=0.8) if False else simple_mat('Korpacha', (0.55, 0.05, 0.06), 0.8)
    M['kurpa2'] = simple_mat('Korpacha_2', (0.08, 0.20, 0.45), 0.8)
    M['dastur'] = simple_mat('Dasturxon', (0.85, 0.75, 0.45), 0.6)
    M['choynak'] = simple_mat('Choynak_chinni', (0.92, 0.94, 0.97), 0.15)
    box('Sori_supa', C_PROPS, (2.2, 2.0, 0.08), (sx_, sy_, 0.48), M['wood'], 0.01)
    for ix in (-1, 1):
        for iy in (-1, 1):
            box(f'Sori_oyoq_{ix}{iy}', C_PROPS, (0.1, 0.1, 0.45), (sx_ + ix * 1.0, sy_ + iy * 0.9, 0.225), M['wood_dark'], 0.005)
    for k, (dx, dy, w, d) in enumerate([(0, -0.95, 2.2, 0.05), (-1.08, 0, 0.05, 2.0), (1.08, 0, 0.05, 2.0)]):
        box(f'Sori_panjara_{k}', C_PROPS, (w, d, 0.05), (sx_ + dx, sy_ + dy, 0.85), M['wood_dark'], 0.005)
        for j in range(7):
            t_ = (j - 3) / 3.3
            px = sx_ + dx + (t_ * w / 2 if w > 1 else 0); py = sy_ + dy + (t_ * d / 2 if d > 1 else 0)
            box(f'Sori_tayoq_{k}_{j}', C_PROPS, (0.035, 0.035, 0.32), (px, py, 0.68), M['wood_dark'])
    for k, (dx, dy, w, d, mm) in enumerate([(-0.75, 0, 0.55, 1.8, 'kurpa'), (0.75, 0, 0.55, 1.8, 'kurpa'), (0, -0.7, 0.95, 0.5, 'kurpa2')]):
        o = box(f'Korpacha_{k}', C_PROPS, (w, d, 0.06), (sx_ + dx, sy_ + dy, 0.55), M[mm], 0.02)
    for k, (dx, dy) in enumerate([(-0.9, -0.6), (-0.9, 0.5), (0.9, -0.6), (0.9, 0.5)]):
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.18, location=(sx_ + dx, sy_ + dy, 0.66))
        y_ = bpy.context.object; y_.name = f'Yostiq_{k}'; link(y_, C_PROPS); y_.scale = (0.7, 1.4, 0.6)
        y_.data.materials.append(M['kurpa2' if k % 2 else 'kurpa']); [setattr(p, 'use_smooth', True) for p in y_.data.polygons]
    box('Xontaxta', C_PROPS, (0.9, 0.7, 0.05), (sx_, sy_ + 0.1, 0.72), M['wood'], 0.01)
    for ix in (-1, 1):
        for iy in (-1, 1):
            box(f'Xontaxta_oyoq_{ix}{iy}', C_PROPS, (0.05, 0.05, 0.17), (sx_ + ix * 0.38, sy_ + 0.1 + iy * 0.28, 0.6), M['wood_dark'])
    box('Dasturxon', C_PROPS, (0.8, 0.6, 0.006), (sx_, sy_ + 0.1, 0.748), M['dastur'])
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.08, location=(sx_ - 0.15, sy_ + 0.1, 0.82))
    ch = bpy.context.object; ch.name = 'Choynak'; link(ch, C_PROPS); ch.scale = (1, 1, 0.85); ch.data.materials.append(M['choynak'])
    for p in ch.data.polygons: p.use_smooth = True
    cyl('Choynak_jomragi', C_PROPS, 0.012, 0.008, 0.09, (sx_ - 0.07, sy_ + 0.1, 0.8), M['choynak'], 8, rot=(0, math.radians(55), 0))
    for k in range(3):
        cyl(f'Piyola_{k}', C_PROPS, 0.028, 0.04, 0.045, (sx_ + 0.12 + k * 0.1, sy_ + 0.05, 0.751), M['choynak'], 16)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.12, location=(sx_ + 0.2, sy_ + 0.28, 0.78))
    ns_ = bpy.context.object; ns_.name = 'Non'; link(ns_, C_PROPS); ns_.scale = (1, 1, 0.22)
    ns_.data.materials.append(simple_mat('Non', (0.65, 0.35, 0.12), 0.7))

    # ---- kir tog'orasi va chelak (kir yoyish yonida)
    M['togora'] = simple_mat("Togora_rux", (0.55, 0.57, 0.58), 0.35, 0.9)
    tg = cyl("Kir_togorasi", C_PROPS, 0.3, 0.42, 0.22, (2.6, 0.9, 0.0), M['togora'], 32)
    so = tg.modifiers.new('S', 'SOLIDIFY'); so.thickness = 0.01
    cyl("Chelak", C_PROPS, 0.12, 0.15, 0.3, (3.3, 1.3, 0.0), simple_mat('Chelak_plastik', (0.05, 0.35, 0.55), 0.4), 24)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.28, location=(2.6, 0.9, 0.2))
    kk = bpy.context.object; kk.name = "Togoradagi_kirlar"; link(kk, C_PROPS); kk.scale = (1, 1, 0.35)
    kk.data.materials.append(simple_mat('Kirlar', (0.75, 0.75, 0.8), 0.9))
    dk = kk.modifiers.new('D', 'DISPLACE'); dk.strength = 0.06; tx_ = D.textures.new('kir_tex', 'CLOUDS'); tx_.noise_scale = 0.08; dk.texture = tx_

    # ---- daraxtlar: tanasi, shoxlari va bargli tojlari
    def tree(name, x, y, h, crown, leafmat):
        tr = cyl(f'{name}_tana', C_NAT, 0.22, 0.12, h, (x, y, 0), M['bark'], 14)
        crowns = []
        for k in range(8):
            a = k / 8 * math.tau + random.uniform(-0.3, 0.3)
            r = crown * random.uniform(0.35, 0.6)
            cx, cy, cz = x + math.cos(a) * r, y + math.sin(a) * r * 0.7, h + random.uniform(-0.3, 0.7)
            # shox
            v = Vector((cx - x, cy - y, cz - (h - 0.6)))
            br = cyl(f'{name}_shox{k}', C_NAT, 0.07, 0.03, v.length, (x, y, h - 0.6), M['bark'], 8)
            br.rotation_euler = v.to_track_quat('Z', 'Y').to_euler()
            crowns.append((cx, cy, cz, crown * random.uniform(0.45, 0.65)))
        crowns.append((x, y, h + 0.9, crown * 0.85))
        objs = []
        for k, (cx, cy, cz, r) in enumerate(crowns):
            bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3, radius=r, location=(cx, cy, cz))
            b = bpy.context.object; b.name = f'{name}_toj{k}'; link(b, C_NAT)
            b.data.materials.append(leafmat)
            b.scale = (1, 1, 0.8)
            dd = b.modifiers.new('Barglar', 'DISPLACE'); dd.strength = r * 0.35
            t = D.textures.new(f'{name}_tex{k}', 'CLOUDS'); t.noise_scale = r * 0.35; t.noise_depth = 3; dd.texture = t
            for p in b.data.polygons: p.use_smooth = True
            gm = b.modifiers.new('Barg_bargi', 'NODES'); gm.node_group = leaf_group(leafmat)
            objs.append(b)
        return objs
    crowns = []
    crowns += tree('Daraxt_A', -5.4, -3.2, 3.4, 1.6, M['leaf1'])
    crowns += tree('Daraxt_B', 5.9, -4.3, 3.0, 1.4, M['leaf2'])
    crowns += tree('Daraxt_C', -8.8, 4.5, 3.8, 1.8, M['leaf1'])

    # ---- maysa: Geometry Nodes bilan o't tutamlari (yo'lakdan tashqarida)
    grass_clump = make_grass_clump(C_NAT)
    scatter_grass(g, grass_clump)

    # ---- uzoq fon: tepaliklar siluetlari
    for i in range(7):
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3, radius=random.uniform(3, 5),
                                              location=(-18 + i * 6 + random.uniform(-1, 1), -16 - random.uniform(0, 3), random.uniform(-1.5, 0)))
        b = bpy.context.object; b.name = f'Fon_daraxtzor_{i}'; link(b, C_NAT)
        b.scale = (1.3, 0.8, 0.9); b.data.materials.append(M['bush'])
        dd = b.modifiers.new('D', 'DISPLACE'); dd.strength = 0.9
        t = D.textures.new(f'fon_tex{i}', 'CLOUDS'); t.noise_scale = 1.2; dd.texture = t

    return {'ground': g, 'ledge': ledge, 'crowns': crowns, 'M': M}

_LEAF = {}
def leaf_group(leafmat):
    key = leafmat.name
    if key in _LEAF: return _LEAF[key]
    # barg: ikki tomonli rombsimon yassi shakl
    bm = bmesh.new()
    pts = [(0, 0, 0), (0.035, 0.022, 0.004), (0.09, 0, 0.012), (0.035, -0.022, 0.004)]
    vs = [bm.verts.new(p) for p in pts]; bm.faces.new(vs)
    me = D.meshes.new('Barg_' + key); bm.to_mesh(me); bm.free()
    lo = D.objects.new('Barg_' + key, me); D.collections['Tabiat'].objects.link(lo)
    lo.hide_render = True; lo.hide_viewport = True; lo.location = (0, 0, -50)
    me.materials.append(leafmat)
    ng = D.node_groups.new('Barglar_' + key, 'GeometryNodeTree')
    ng.interface.new_socket('Geometry', in_out='INPUT', socket_type='NodeSocketGeometry')
    ng.interface.new_socket('Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry')
    nt = ng
    gi = nt.nodes.new('NodeGroupInput'); go = nt.nodes.new('NodeGroupOutput')
    isv = nt.nodes.new('GeometryNodeIsViewport')
    sw = nt.nodes.new('GeometryNodeSwitch'); sw.input_type = 'FLOAT'
    sw.inputs['False'].default_value = 1100.0; sw.inputs['True'].default_value = 120.0
    nt.links.new(isv.outputs[0], sw.inputs['Switch'])
    dist = nt.nodes.new('GeometryNodeDistributePointsOnFaces')
    nt.links.new(gi.outputs[0], dist.inputs['Mesh']); nt.links.new(sw.outputs[0], dist.inputs['Density'])
    oi = nt.nodes.new('GeometryNodeObjectInfo'); oi.inputs['Object'].default_value = lo
    inst = nt.nodes.new('GeometryNodeInstanceOnPoints')
    nt.links.new(dist.outputs['Points'], inst.inputs['Points']); nt.links.new(oi.outputs['Geometry'], inst.inputs['Instance'])
    rv = nt.nodes.new('FunctionNodeRandomValue'); rv.data_type = 'FLOAT_VECTOR'
    rv.inputs['Min'].default_value = (0, 0, 0); rv.inputs['Max'].default_value = (6.28, 6.28, 6.28)
    nt.links.new(rv.outputs['Value'], inst.inputs['Rotation'])
    rs = nt.nodes.new('FunctionNodeRandomValue'); rs.data_type = 'FLOAT'
    rs.inputs['Min'].default_value = 0.7; rs.inputs['Max'].default_value = 1.5
    nt.links.new(rs.outputs['Value'], inst.inputs['Scale'])
    sm = nt.nodes.new('GeometryNodeSetMaterial'); sm.inputs['Material'].default_value = D.materials['Barg_ichki']
    nt.links.new(gi.outputs[0], sm.inputs['Geometry'])
    jo = nt.nodes.new('GeometryNodeJoinGeometry')
    nt.links.new(sm.outputs[0], jo.inputs[0]); nt.links.new(inst.outputs[0], jo.inputs[0])
    nt.links.new(jo.outputs[0], go.inputs[0])
    _LEAF[key] = ng
    return ng

def mat_leaf_card(name, c1, c2):
    m, nt, bs = nodes_mat(name)
    oi = N(nt, 'ShaderNodeObjectInfo', (-700, 0))
    cr = N(nt, 'ShaderNodeValToRGB', (-450, 0))
    cr.color_ramp.elements[0].color = (*c1, 1); cr.color_ramp.elements[1].color = (*c2, 1)
    L(nt, oi.outputs['Random'], cr.inputs[0]); L(nt, cr.outputs[0], bs.inputs['Base Color'])
    bs.inputs['Roughness'].default_value = 0.45
    bs.inputs['Subsurface Weight'].default_value = 0.25
    bs.inputs['Subsurface Radius'].default_value = (0.01, 0.02, 0.005)
    bs.inputs['Sheen Weight'].default_value = 0.2
    m.diffuse_color = (*c2, 1)
    return m

def make_grass_clump(c):
    bm = bmesh.new()
    for k in range(9):
        a = random.uniform(0, math.tau); h = random.uniform(0.12, 0.26)
        off = Vector((random.uniform(-0.03, 0.03), random.uniform(-0.03, 0.03), 0))
        bend = Vector((math.cos(a), math.sin(a), 0)) * random.uniform(0.03, 0.08)
        side = Vector((-math.sin(a), math.cos(a), 0)) * 0.008
        segs = 4; prev = None
        for s in range(segs + 1):
            t = s / segs
            p = off + bend * t * t + Vector((0, 0, h * t))
            w = 1 - t
            v1 = bm.verts.new(p - side * w); v2 = bm.verts.new(p + side * w)
            if prev: bm.faces.new((prev[0], prev[1], v2, v1))
            prev = (v1, v2)
    me = D.meshes.new('Ot_tutam'); bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = True
    ob = D.objects.new('Ot_tutam', me); c.objects.link(ob)
    ob.hide_render = True; ob.hide_viewport = True; ob.location = (0, 0, -50)
    m, nt, bs = nodes_mat('Ot')
    tc = N(nt, 'ShaderNodeTexCoord', (-700, 0))
    sep = N(nt, 'ShaderNodeSeparateXYZ', (-500, 0)); L(nt, tc.outputs['Generated'], sep.inputs[0])
    cr = N(nt, 'ShaderNodeValToRGB', (-300, 0))
    cr.color_ramp.elements[0].color = (0.02, 0.045, 0.01, 1); cr.color_ramp.elements[1].color = (0.14, 0.20, 0.045, 1)
    L(nt, sep.outputs['Z'], cr.inputs[0]); L(nt, cr.outputs[0], bs.inputs['Base Color'])
    bs.inputs['Roughness'].default_value = 0.55
    m.diffuse_color = (0.1, 0.2, 0.03, 1)
    me.materials.append(m)
    return ob

def scatter_grass(ground, clump):
    ng = D.node_groups.new('Maysa_tarqatish', 'GeometryNodeTree')
    ng.interface.new_socket('Geometry', in_out='INPUT', socket_type='NodeSocketGeometry')
    ng.interface.new_socket('Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry')
    nt = ng
    gi = nt.nodes.new('NodeGroupInput'); gi.location = (-1200, 0)
    go = nt.nodes.new('NodeGroupOutput'); go.location = (900, 0)
    isv = nt.nodes.new('GeometryNodeIsViewport'); isv.location = (-1200, -300)
    sw = nt.nodes.new('GeometryNodeSwitch'); sw.input_type = 'FLOAT'; sw.location = (-1000, -300)
    sw.inputs['False'].default_value = 140.0; sw.inputs['True'].default_value = 12.0
    nt.links.new(isv.outputs[0], sw.inputs['Switch'])
    dist = nt.nodes.new('GeometryNodeDistributePointsOnFaces'); dist.location = (-800, 0)
    nt.links.new(gi.outputs[0], dist.inputs['Mesh']); nt.links.new(sw.outputs[0], dist.inputs['Density'])
    # yo'lak va uy ostini chiqarib tashlash
    pos = nt.nodes.new('GeometryNodeInputPosition'); pos.location = (-800, -400)
    sep = nt.nodes.new('ShaderNodeSeparateXYZ'); sep.location = (-600, -400); nt.links.new(pos.outputs[0], sep.inputs[0])
    def cmp(inp, op, val, loc):
        c = nt.nodes.new('FunctionNodeCompare'); c.data_type = 'FLOAT'; c.operation = op; c.location = loc
        nt.links.new(inp, c.inputs[0]); c.inputs[1].default_value = val; return c
    ab = nt.nodes.new('ShaderNodeMath'); ab.operation = 'ABSOLUTE'; ab.location = (-450, -350); nt.links.new(sep.outputs[0], ab.inputs[0])
    aby = nt.nodes.new('ShaderNodeMath'); aby.operation = 'ABSOLUTE'; aby.location = (-450, -500); nt.links.new(sep.outputs[1], aby.inputs[0])
    c1 = cmp(ab.outputs[0], 'LESS_THAN', 4.15, (-300, -350))
    c2 = cmp(aby.outputs[0], 'LESS_THAN', 1.95, (-300, -500))
    band = nt.nodes.new('FunctionNodeBooleanMath'); band.operation = 'AND'; band.location = (-150, -400)
    nt.links.new(c1.outputs[0], band.inputs[0]); nt.links.new(c2.outputs[0], band.inputs[1])
    c3 = cmp(sep.outputs[1], 'LESS_THAN', -5.3, (-300, -650))   # uy ostida
    c4a = cmp(ab.outputs[0], 'GREATER_THAN', 14.0, (-300, -800))  # yon devorlar tashqarisi
    c4b = cmp(sep.outputs[1], 'GREATER_THAN', 12.0, (-300, -950))  # kamera orqasi
    c4 = nt.nodes.new('FunctionNodeBooleanMath'); c4.operation = 'OR'; c4.location = (-150, -850)
    nt.links.new(c4a.outputs[0], c4.inputs[0]); nt.links.new(c4b.outputs[0], c4.inputs[1])
    bor = nt.nodes.new('FunctionNodeBooleanMath'); bor.operation = 'OR'; bor.location = (-100, -600)
    nt.links.new(band.outputs[0], bor.inputs[0]); nt.links.new(c3.outputs[0], bor.inputs[1])
    bor2 = nt.nodes.new('FunctionNodeBooleanMath'); bor2.operation = 'OR'; bor2.location = (50, -600)
    nt.links.new(bor.outputs[0], bor2.inputs[0]); nt.links.new(c4.outputs[0], bor2.inputs[1])
    dele = nt.nodes.new('GeometryNodeDeleteGeometry'); dele.domain = 'POINT'; dele.location = (100, 0)
    nt.links.new(dist.outputs['Points'], dele.inputs['Geometry']); nt.links.new(bor2.outputs[0], dele.inputs['Selection'])
    oi = nt.nodes.new('GeometryNodeObjectInfo'); oi.location = (100, -300); oi.inputs['Object'].default_value = clump
    inst = nt.nodes.new('GeometryNodeInstanceOnPoints'); inst.location = (350, 0)
    nt.links.new(dele.outputs[0], inst.inputs['Points']); nt.links.new(oi.outputs['Geometry'], inst.inputs['Instance'])
    rv = nt.nodes.new('FunctionNodeRandomValue'); rv.data_type = 'FLOAT_VECTOR'; rv.location = (100, -500)
    rv.inputs['Min'].default_value = (0, 0, 0); rv.inputs['Max'].default_value = (0.15, 0.15, 6.28)
    nt.links.new(rv.outputs['Value'], inst.inputs['Rotation'])
    rs = nt.nodes.new('FunctionNodeRandomValue'); rs.data_type = 'FLOAT'; rs.location = (100, -700)
    rs.inputs['Min'].default_value = 0.6; rs.inputs['Max'].default_value = 1.5
    nt.links.new(rs.outputs['Value'], inst.inputs['Scale'])
    jo = nt.nodes.new('GeometryNodeJoinGeometry'); jo.location = (650, 0)
    nt.links.new(gi.outputs[0], jo.inputs[0]); nt.links.new(inst.outputs[0], jo.inputs[0])
    nt.links.new(jo.outputs[0], go.inputs[0])
    m = ground.modifiers.new('Maysa', 'NODES'); m.node_group = ng
