# sim.py — «Bo'ron»: Cloth, Soft Body, Rigid Body, Force Field va zarrachalar
import bpy, bmesh, math, random
from mathutils import Vector
import env

D = bpy.data
FPS = 30
FR = lambda s: int(round(s * FPS)) + 1          # soniya -> kadr

ROPE_Z, ROPE_SAG, POST_X = 2.32, 0.07, 3.0
LEDGE_Y = -0.78
def rope_z(x):
    return ROPE_Z - ROPE_SAG * (1 - (x / POST_X) ** 2)

# Ssenariy vaqtlari (soniya) — panel ham shu qiymatlarni ishlatadi
T = dict(
    pin1=13.2,          # choyshab o'ng qisqichi uziladi
    pin2=23.2,          # qolgan qisqichlar uziladi, choyshab yerga tushadi
    gust=(17.3, 18.9, 20.4),   # suvli sharlarni qulatuvchi shamol zarbalari
)

# ----------------------------------------------------------------- materiallar
def mat_cloth(name, c1, c2, pattern='stripe', scale=8.0, rough=0.85, sheen=0.6):
    m, nt, bs = env.nodes_mat(name)
    N, L = env.N, env.L
    uv = N(nt, 'ShaderNodeTexCoord', (-1000, 0))
    if pattern == 'stripe':
        w = N(nt, 'ShaderNodeTexWave', (-700, 0), i_Scale=scale, i_Distortion=0.0, wave_profile='SIN', bands_direction='X')
        L(nt, uv.outputs['UV'], w.inputs['Vector']); fac = w.outputs['Fac']
    elif pattern == 'check':
        w = N(nt, 'ShaderNodeTexChecker', (-700, 0), i_Scale=scale)
        L(nt, uv.outputs['UV'], w.inputs['Vector']); fac = w.outputs['Fac']
    else:
        w = N(nt, 'ShaderNodeTexNoise', (-700, 0), i_Scale=scale, i_Detail=2.0)
        L(nt, uv.outputs['UV'], w.inputs['Vector']); fac = w.outputs['Fac']
    cr = N(nt, 'ShaderNodeValToRGB', (-450, 0))
    cr.color_ramp.elements[0].color = (*c1, 1); cr.color_ramp.elements[1].color = (*c2, 1)
    if pattern != 'noise':
        cr.color_ramp.interpolation = 'CONSTANT'; cr.color_ramp.elements[1].position = 0.75
    L(nt, fac, cr.inputs[0])
    # to'qima iplari (mayda bump)
    tw = N(nt, 'ShaderNodeTexWave', (-700, -350), i_Scale=420.0, i_Distortion=1.0, i_Detail=0.0)
    L(nt, uv.outputs['UV'], tw.inputs['Vector'])
    bp = N(nt, 'ShaderNodeBump', (0, -350), i_Strength=0.08)
    L(nt, tw.outputs['Fac'], bp.inputs['Height']); L(nt, bp.outputs[0], bs.inputs['Normal'])
    wet = N(nt, 'ShaderNodeValue', (-450, -250)); wet.name = 'Wet'; wet.label = 'wet'
    dk = N(nt, 'ShaderNodeMix', (-200, 0), data_type='RGBA', blend_type='MULTIPLY')
    dk.inputs[7].default_value = (0.7, 0.7, 0.72, 1)
    L(nt, wet.outputs[0], dk.inputs[0]); L(nt, cr.outputs[0], dk.inputs[6])
    L(nt, dk.outputs[2], bs.inputs['Base Color'])
    bs.inputs['Roughness'].default_value = rough
    bs.inputs['Sheen Weight'].default_value = sheen
    bs.inputs['Subsurface Weight'].default_value = 0.15
    bs.inputs['Subsurface Radius'].default_value = (0.02, 0.02, 0.02)
    m.diffuse_color = (*c2, 1)
    return m

def mat_balloon(name, col):
    m, nt, bs = env.nodes_mat(name)
    bs.inputs['Base Color'].default_value = (*col, 1)
    bs.inputs['Roughness'].default_value = 0.12
    bs.inputs['Transmission Weight'].default_value = 0.55
    bs.inputs['IOR'].default_value = 1.34
    bs.inputs['Subsurface Weight'].default_value = 0.4
    bs.inputs['Subsurface Radius'].default_value = (0.08, 0.08, 0.08)
    bs.inputs['Coat Weight'].default_value = 0.8
    bs.inputs['Coat Roughness'].default_value = 0.05
    m.diffuse_color = (*col, 1)
    return m

def mat_flag(img_path):
    m, nt, bs = env.nodes_mat('Bayroq_UZ')
    N, L = env.N, env.L
    tx = N(nt, 'ShaderNodeTexImage', (-500, 0))
    img = D.images.load(img_path); img.pack(); tx.image = img
    uv = N(nt, 'ShaderNodeTexCoord', (-750, 0)); L(nt, uv.outputs['UV'], tx.inputs['Vector'])
    L(nt, tx.outputs['Color'], bs.inputs['Base Color'])
    bs.inputs['Roughness'].default_value = 0.6; bs.inputs['Sheen Weight'].default_value = 0.4
    m.diffuse_color = (0.1, 0.6, 0.7, 1)
    return m

# ----------------------------------------------------------------- yordamchilar
def grid_cloth(name, c, w, h, nx, ny, x0, y0, z_top, keep=None):
    """Vertikal mato to'ri. Yuqori qirra arqon egriligi bo'yicha joylashadi.
    keep(u,v) -> False bo'lgan yuzlar olib tashlanadi (ko'ylak shakli uchun)."""
    bm = bmesh.new()
    verts = {}
    for j in range(ny + 1):
        for i in range(nx + 1):
            u, v = i / nx, j / ny
            x = x0 + (u - 0.5) * w
            z = rope_z(x) - 0.012 - v * h if z_top is None else z_top - v * h
            verts[i, j] = bm.verts.new((x, y0, z))
    uvl = bm.loops.layers.uv.new('UVMap')
    for j in range(ny):
        for i in range(nx):
            uc, vc = (i + 0.5) / nx, (j + 0.5) / ny
            if keep and not keep(uc, vc):
                continue
            f = bm.faces.new((verts[i, j], verts[i + 1, j], verts[i + 1, j + 1], verts[i, j + 1]))
            for lp, (a, b) in zip(f.loops, ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))):
                lp[uvl].uv = (a / nx, 1 - b / ny)
    loose = [v for v in bm.verts if not v.link_faces]
    bmesh.ops.delete(bm, geom=loose, context='VERTS')
    me = D.meshes.new(name); bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = True
    ob = D.objects.new(name, me); c.objects.link(ob)
    return ob

def pin_groups(ob, groups):
    """groups: {'nom': [(x, radius), ...]} — arqonga eng yaqin qatordagi uchlar."""
    top_z = {}
    for v in ob.data.vertices:
        key = round(v.co.x, 4)
        top_z[key] = max(top_z.get(key, -9), v.co.z)
    out = {}
    for gname, spots in groups.items():
        vg = ob.vertex_groups.new(name=gname)
        idx = []
        for v in ob.data.vertices:
            if abs(v.co.z - top_z[round(v.co.x, 4)]) > 1e-4 or v.co.z < rope_z(v.co.x) - 0.03:
                continue
            for (px, r) in spots:
                if abs(v.co.x - px) <= r:
                    idx.append(v.index)
        vg.add(idx, 1.0, 'REPLACE')
        out[gname] = idx
    vp = ob.vertex_groups.new(name='Pin')
    vp.add([v.index for v in ob.data.vertices], 0.0, 'REPLACE')
    return out

def add_pin_mix(ob, gname, release_frame_driver=None):
    m = ob.modifiers.new(f'Pin_{gname}', 'VERTEX_WEIGHT_MIX')
    m.vertex_group_a = 'Pin'; m.vertex_group_b = gname
    m.mix_mode = 'ADD'; m.mix_set = 'ALL'; m.normalize = False
    m.mask_constant = 1.0
    return m

def cloth_mod(ob, p, self_col=False, wind_coll=None):
    cm = ob.modifiers.new('Cloth', 'CLOTH')
    s = cm.settings; cs = cm.collision_settings
    s.quality = p['quality']; s.mass = p['mass']; s.air_damping = p['air']
    s.tension_stiffness = p['tension']; s.compression_stiffness = p['tension']
    s.shear_stiffness = p['shear']; s.bending_stiffness = p['bend']
    s.tension_damping = 5; s.compression_damping = 5; s.shear_damping = 5; s.bending_damping = 0.5
    s.vertex_group_mass = 'Pin'; s.pin_stiffness = 1.0
    s.time_scale = 1.0
    cs.collision_quality = 4; cs.distance_min = 0.008
    cs.use_self_collision = self_col; cs.self_distance_min = 0.006; cs.self_friction = 5
    if wind_coll: s.effector_weights.collection = wind_coll
    cm.point_cache.frame_start = 1; cm.point_cache.frame_end = 900
    return cm

CLOTH_PRESETS = {
    # nom: (mass kg, tension, shear, bending, air)
    'Paxta (choyshab)':   dict(quality=7, mass=0.30, tension=15, shear=5, bend=0.5, air=1.0),
    'Qalin (sochiq)':     dict(quality=7, mass=0.70, tension=30, shear=15, bend=3.0, air=1.0),
    'Yupqa (ko\'ylak)':   dict(quality=8, mass=0.15, tension=8, shear=3, bend=0.08, air=1.5),
    'Bayroq matosi':      dict(quality=7, mass=0.08, tension=20, shear=8, bend=0.3, air=1.2),
}
BALLOON_PRESETS = {
    # nom: (pull, push, bend, mass, rang)
    'Yumshoq': dict(pull=0.55, push=0.45, bend=0.8, mass=1.0, col=(0.85, 0.05, 0.08)),
    'Orta':    dict(pull=0.78, push=0.70, bend=3.0, mass=0.9, col=(0.05, 0.30, 0.90)),
    'Qattiq':  dict(pull=0.96, push=0.95, bend=8.0, mass=0.8, col=(0.95, 0.70, 0.02)),
}

def clothespin(name, c, loc, mat_w, mat_m):
    """Yog'och kir qisqichi: ikki bo'lak + prujina; yagona obyekt."""
    bm = bmesh.new()
    for s in (-1, 1):
        t = bmesh.ops.create_cube(bm, size=1.0)['verts']
        bmesh.ops.scale(bm, vec=(0.011, 0.007, 0.075), verts=t)
        bmesh.ops.translate(bm, vec=(0, s * 0.0045, -0.012), verts=t)
    me = D.meshes.new(name); bm.to_mesh(me); bm.free()
    ob = D.objects.new(name, me); c.objects.link(ob)
    me.materials.append(mat_w)
    ob.location = loc
    bv = ob.modifiers.new('Bevel', 'BEVEL'); bv.width = 0.002; bv.segments = 2
    return ob

def build(E):
    sc = bpy.context.scene
    M = E['M']
    C_SIM = env.coll('Simulyatsiya')
    C_CL = env.coll('Matolar', C_SIM)
    C_SB = env.coll('Suvli_sharlar', C_SIM)
    C_FX = env.coll('Shamol_maydonlari', C_SIM)
    C_FX2 = env.coll('Shamol_zarbalari_sharlar', C_SIM)
    C_COL = env.coll('Toqnashuv', C_SIM)
    C_RB = env.coll('Qisqichlar', C_SIM)

    # ---- boshqaruv obyekti (panel shu obyekt xossalarini o'zgartiradi)
    ctl = D.objects.new('Boshqaruv_Paneli', None); C_SIM.objects.link(ctl)
    ctl.empty_display_type = 'PLAIN_AXES'; ctl.empty_display_size = 0.3; ctl.location = (0, 3, 0)
    def prop(name, val, mn, mx, desc):
        sc[name] = val
        ui = sc.id_properties_ui(name); ui.update(min=mn, max=mx, soft_min=mn, soft_max=mx, description=desc)
    prop('shamol_kuchi', 1.0, 0.0, 3.0, "Asosiy shamol kuchi koeffitsiyenti")
    prop('turbulentlik', 1.0, 0.0, 3.0, "Shamol girdoblari kuchi")
    prop('zarba_kuchi', 1.0, 0.0, 3.0, "Sharlarni qulatuvchi zarbalar kuchi")
    prop('qisqich1_vaqt', T['pin1'], 1.0, 29.0, "Choyshab o'ng qisqichi uzilish vaqti, s")
    prop('qisqich2_vaqt', T['pin2'], 1.0, 29.0, "Qolgan qisqichlar uzilish vaqti, s")

    # ---- to'qnashuv sirtlari (ko'rinmas yer + past devor + ustunlar)
    bm = bmesh.new(); bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=14)
    gcol = env.mesh_obj('Yer_toqnashuv', bm, C_COL)
    gcol.hide_render = True; gcol.display_type = 'WIRE'
    cm = gcol.modifiers.new('Collision', 'COLLISION')
    gcol.collision.cloth_friction = 8; gcol.collision.damping = 0.4; gcol.collision.friction_factor = 0.6
    gcol.collision.thickness_outer = 0.01
    for nm in ('Past_devor', 'Past_devor_qopqoq', 'Ustun_chap', 'Ustun_ong'):
        o = D.objects[nm]; o.modifiers.new('Collision', 'COLLISION'); C_COL.objects.link(o)
        o.collision.damping = 0.3; o.collision.friction_factor = 0.5; o.collision.thickness_outer = 0.01; o.collision.thickness_inner = 0.02

    # ---- arqon
    cu = D.curves.new('Kir_arqoni', 'CURVE'); cu.dimensions = '3D'
    sp = cu.splines.new('POLY'); xs = [-POST_X + i * 0.2 for i in range(31)]
    sp.points.add(len(xs) - 1)
    for p, x in zip(sp.points, xs): p.co = (x, 0, rope_z(x), 1)
    cu.bevel_depth = 0.0055; cu.bevel_resolution = 3
    rope = D.objects.new('Kir_arqoni', cu); C_CL.objects.link(rope)
    cu.materials.append(env.simple_mat('Arqon', (0.75, 0.72, 0.62), 0.9))

    # ---- matolar
    m_sheet = mat_cloth('Choyshab_paxta', (0.92, 0.92, 0.88), (0.55, 0.72, 0.90), 'stripe', 7.0)
    m_towel = mat_cloth('Sochiq', (0.95, 0.45, 0.10), (0.98, 0.80, 0.30), 'stripe', 3.0, rough=0.95, sheen=1.0)
    m_shirt = mat_cloth('Koylak', (0.70, 0.12, 0.10), (0.92, 0.90, 0.85), 'check', 14.0, rough=0.7, sheen=0.4)

    sheet = grid_cloth('Choyshab', C_CL, 2.0, 1.45, 46, 34, -1.6, 0.0, None)
    sheet.data.materials.append(m_sheet)
    pin_groups(sheet, {'Pin_chap': [(-2.58, 0.05)], 'Pin_orta': [(-1.6, 0.05)], 'Pin_ong': [(-0.62, 0.05)]})
    pm_l = add_pin_mix(sheet, 'Pin_chap'); pm_m = add_pin_mix(sheet, 'Pin_orta'); pm_r = add_pin_mix(sheet, 'Pin_ong')

    towel = grid_cloth('Sochiq', C_CL, 0.75, 1.05, 20, 28, 0.15, 0.0, None)
    towel.data.materials.append(m_towel)
    pin_groups(towel, {'Pin_qisqich': [(-0.2, 0.04), (0.5, 0.04)]})
    add_pin_mix(towel, 'Pin_qisqich')

    def shirt_shape(u, v):
        if v < 0.30: return True                                   # yelka + yenglar
        if 0.22 < u < 0.78: return True                            # tana
        return False
    shirt = grid_cloth('Koylak', C_CL, 1.25, 0.95, 36, 28, 1.65, 0.0, None, keep=shirt_shape)
    shirt.data.materials.append(m_shirt)
    pin_groups(shirt, {'Pin_qisqich': [(1.32, 0.03), (1.98, 0.03)]})
    add_pin_mix(shirt, 'Pin_qisqich')

    # mato modifikatorlari
    cl_sheet = cloth_mod(sheet, CLOTH_PRESETS['Paxta (choyshab)'], self_col=True, wind_coll=C_FX)
    cl_towel = cloth_mod(towel, CLOTH_PRESETS['Qalin (sochiq)'], wind_coll=C_FX)
    cl_shirt = cloth_mod(shirt, CLOTH_PRESETS['Yupqa (ko\'ylak)'], self_col=True, wind_coll=C_FX)
    for o, th in ((sheet, 0.003), (towel, 0.008), (shirt, 0.002)):
        so = o.modifiers.new('Qalinlik', 'SOLIDIFY'); so.thickness = th; so.offset = 0
        ss = o.modifiers.new('Silliqlash', 'SUBSURF'); ss.levels = 0; ss.render_levels = 1

    # ---- bayroq
    flag = grid_cloth('Bayroq', C_CL, 1.5, 0.75, 40, 20, 5.44 + 0.75, -2.6, 5.12)
    flag.data.materials.append(mat_flag('/home/claude/boron/flag_uz.png'))
    vg = flag.vertex_groups.new(name='Pin_ustun')
    vg.add([v.index for v in flag.data.vertices if v.co.x < 5.44 + 0.001], 1.0, 'REPLACE')
    flag.vertex_groups.new(name='Pin').add([v.index for v in flag.data.vertices], 0.0, 'REPLACE')
    add_pin_mix(flag, 'Pin_ustun')
    cl_flag = cloth_mod(flag, CLOTH_PRESETS['Bayroq matosi'], wind_coll=C_FX)
    cl_flag.settings.effector_weights.wind = 6.0; cl_flag.settings.effector_weights.turbulence = 2.0
    ss = flag.modifiers.new('Silliqlash', 'SUBSURF'); ss.levels = 0; ss.render_levels = 1

    # ---- pin uzilishi: driver (kadr < vaqt*fps)
    def drive_release(mod, prop_name):
        fc = mod.driver_add('mask_constant'); d = fc.driver; d.type = 'SCRIPTED'
        v = d.variables.new(); v.name = 't'; v.targets[0].id_type = 'SCENE'; v.targets[0].id = sc; v.targets[0].data_path = f'["{prop_name}"]'
        d.expression = f'1.0 if frame < t*{FPS}+1 else 0.0'
    drive_release(pm_r, 'qisqich1_vaqt')
    drive_release(pm_m, 'qisqich2_vaqt')
    # chap qisqich 0.25 s kechroq uziladi (choyshab bir tomondan sirg'alib tushadi)
    fc = pm_l.driver_add('mask_constant'); d = fc.driver; d.type = 'SCRIPTED'
    v = d.variables.new(); v.name = 't'; v.targets[0].id_type = 'SCENE'; v.targets[0].id = sc; v.targets[0].data_path = '["qisqich2_vaqt"]'
    d.expression = f'1.0 if frame < (t+0.25)*{FPS}+1 else 0.0'

    # ---- kir qisqichlari (Rigid Body: uzilgach yerga tushadi)
    sc.rigidbody_world is None and bpy.ops.rigidbody.world_add()
    rbw = sc.rigidbody_world
    rbw.collection = D.collections.new('RigidBody_dunyo')
    rbw.point_cache.frame_start = 1; rbw.point_cache.frame_end = 900
    rbw.substeps_per_frame = 10; rbw.solver_iterations = 20
    for k in ('force','vortex','magnetic','harmonic','charge','lennardjones','wind','curve_guide','texture','smokeflow','turbulence','drag','boid'):
        setattr(rbw.effector_weights, k, 0.0)   # shamol faqat mato va sharlarga ta'sir qiladi
    def rb(ob, typ, mass=0.01, kinematic=False):
        rbw.collection.objects.link(ob)
        bpy.context.view_layer.objects.active = ob
        ob.rigid_body.type = typ; ob.rigid_body.mass = mass; ob.rigid_body.kinematic = kinematic
        ob.rigid_body.collision_shape = 'BOX' if typ == 'ACTIVE' else 'MESH'
        ob.rigid_body.friction = 0.6; ob.rigid_body.restitution = 0.35
        ob.rigid_body.collision_margin = 0.002
    # rigid body yaratish uchun obyektni sahnada tanlab, operator chaqiramiz
    def rb_add(ob, typ, mass=0.01, kinematic=False):
        for o in bpy.context.view_layer.objects: o.select_set(False)
        ob.select_set(True); bpy.context.view_layer.objects.active = ob
        bpy.ops.rigidbody.object_add(type=typ)
        ob.rigid_body.mass = mass; ob.rigid_body.kinematic = kinematic
        ob.rigid_body.collision_shape = 'BOX' if typ == 'ACTIVE' else 'MESH'
        ob.rigid_body.friction = 0.6; ob.rigid_body.restitution = 0.35
        ob.rigid_body.collision_margin = 0.002
    rbg = env.box('Yer_RigidBody', C_COL, (14, 14, 0.5), (0, 0, -0.25))
    rbg.hide_render = True; rbg.display_type = 'WIRE'
    rb_add(rbg, 'PASSIVE'); rbg.rigid_body.collision_shape = 'BOX'
    rb_add(D.objects['Past_devor'], 'PASSIVE'); D.objects['Past_devor'].rigid_body.collision_shape = 'BOX'
    pins = []
    spots = [('Qisqich_choyshab_chap', -2.58, 'qisqich2_vaqt', 0.25), ('Qisqich_choyshab_orta', -1.6, 'qisqich2_vaqt', 0.0),
             ('Qisqich_choyshab_ong', -0.62, 'qisqich1_vaqt', 0.0),
             ('Qisqich_sochiq_1', -0.2, None, 0), ('Qisqich_sochiq_2', 0.5, None, 0),
             ('Qisqich_koylak_1', 1.32, None, 0), ('Qisqich_koylak_2', 1.98, None, 0)]
    mw = D.materials.get('Yogoch')
    for nm, x, pr, dt in spots:
        o = clothespin(nm, C_RB, (x, 0.0, rope_z(x) + 0.01), mw, None)
        o.rotation_euler = (0, 0, random.uniform(-0.15, 0.15))
        if pr:
            rb_add(o, 'ACTIVE', 0.008, True)
            fc = o.rigid_body.driver_add('kinematic'); d = fc.driver; d.type = 'SCRIPTED'
            v = d.variables.new(); v.name = 't'; v.targets[0].id_type = 'SCENE'; v.targets[0].id = sc; v.targets[0].data_path = f'["{pr}"]'
            d.expression = f'frame < (t+{dt})*{FPS}+1'
        pins.append(o)

    # ---- suvli sharlar (Soft Body) — past devor ustida
    balloons = []
    sx = [-2.25, -1.35, -0.45]
    for i, (key, x) in enumerate(zip(('Yumshoq', 'Orta', 'Qattiq'), sx)):
        p = BALLOON_PRESETS[key]
        r = 0.15
        bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=3, radius=r)
        # suvli shar shakli: pastga osilgan tomchi
        for v in bm.verts:
            z = v.co.z / r
            v.co.z *= 0.92
            k = 1.0 + 0.10 * (-z)
            v.co.x *= k; v.co.y *= k
        ob = env.mesh_obj(f'Suvli_shar_{key}', bm, C_SB, mat_balloon(f'Shar_{key}', p['col']), smooth=True)
        zb = 0.96 + r * 0.92 + 0.012
        ob.location = (x, LEDGE_Y + 0.02 * (i - 1), zb)
        sb = ob.modifiers.new('Softbody', 'SOFT_BODY'); s = sb.settings
        s.mass = p['mass']; s.friction = 0.8; s.speed = 1.0; s.gravity = 9.81
        # Goal: zarbagacha shar tokchada joyida turadi (yengil titraydi), zarba paytida bo'shatiladi
        s.use_goal = True; s.goal_default = 0.7; s.goal_spring = 0.6; s.goal_friction = 2.0
        s.goal_min = 0.0; s.goal_max = 1.0
        s.use_edges = True; s.pull = p['pull']; s.push = p['push']; s.damping = 1.5; s.bend = p['bend']
        s.use_stiff_quads = False; s.plastic = 0
        s.use_edge_collision = True; s.use_face_collision = True
        s.use_self_collision = False
        s.collision_collection = C_COL
        s.step_min = 8; s.step_max = 200; s.use_auto_step = True; s.error_threshold = 0.1
        s.ball_size = 0.49
        s.effector_weights.collection = C_FX2
        sb.point_cache.frame_start = 1; sb.point_cache.frame_end = 900
        col = ob.modifiers.new('Collision', 'COLLISION')
        ob.collision.thickness_outer = 0.01; ob.collision.cloth_friction = 6
        # tugun (rezina bog'ich): eng yuqori uchga vertex parent
        top = max(ob.data.vertices, key=lambda v: v.co.z)
        bmk = bmesh.new(); bmesh.ops.create_cone(bmk, cap_ends=True, segments=10, radius1=0.022, radius2=0.006, depth=0.035)
        bmesh.ops.translate(bmk, vec=(0, 0, 0.012), verts=bmk.verts)
        kn = env.mesh_obj(f'Shar_tuguni_{key}', bmk, C_SB, D.materials[f'Shar_{key}'], smooth=True)
        kn.parent = ob; kn.parent_type = 'VERTEX'; kn.parent_vertices = (top.index, 0, 0)
        kn.location = (0, 0, 0)
        balloons.append(ob)
        # panel xossalari va driverlar
        for nm, val, mn, mx, path, dsc in (
                (f'{key}_elastik', p['pull'], 0.1, 0.999, 'pull', 'Cho\'zilishga qarshilik (Pull)'),
                (f'{key}_siqilish', p['push'], 0.1, 0.999, 'push', 'Siqilishga qarshilik (Push)'),
                (f'{key}_bukilish', p['bend'], 0.0, 10.0, 'bend', 'Bukilish qattiqligi (Bend)'),
                (f'{key}_massa', p['mass'], 0.1, 3.0, 'mass', 'Massa')):
            prop(nm, val, mn, mx, dsc)
            fc = ob.driver_add(f'modifiers["Softbody"].settings.{path}'); d = fc.driver; d.type = 'AVERAGE'
            v = d.variables.new(); v.targets[0].id_type = 'SCENE'; v.targets[0].id = sc; v.targets[0].data_path = f'["{nm}"]'

    # mato parametrlari uchun panel xossalari
    for o, cm_, nm in ((sheet, cl_sheet, 'Choyshab'), (towel, cl_towel, 'Sochiq'), (shirt, cl_shirt, 'Koylak'), (flag, cl_flag, 'Bayroq')):
        s = cm_.settings
        for pname, path, mn, mx, dsc in (('massa', 'mass', 0.01, 3.0, 'Uch massasi, kg'),
                                          ('taranglik', 'tension_stiffness', 1, 100, 'Cho\'zilish qattiqligi'),
                                          ('bukilish', 'bending_stiffness', 0.0, 20, 'Bukilish qattiqligi'),
                                          ('havo', 'air_damping', 0.0, 10, 'Havo qarshiligi')):
            key = f'{nm}_{pname}'
            prop(key, float(getattr(s, path)), mn, mx, dsc)
            for pth in ([path, 'compression_stiffness'] if path == 'tension_stiffness' else [path]):
                fc = o.driver_add(f'modifiers["Cloth"].settings.{pth}'); d = fc.driver; d.type = 'AVERAGE'
                v = d.variables.new(); v.targets[0].id_type = 'SCENE'; v.targets[0].id = sc; v.targets[0].data_path = f'["{key}"]'

    # ---- shamol maydonlari
    def field(name, typ, loc, rot, c, **kw):
        bpy.ops.object.effector_add(type=typ, location=loc, rotation=rot)
        o = bpy.context.object; o.name = name; env.link(o, c)
        for k, v in kw.items(): setattr(o.field, k, v)
        return o
    wind = field('Shamol', 'WIND', (0, -9, 1.5), (-math.pi / 2, 0, 0), C_FX, flow=0.0, noise=1.5, seed=3)
    turb = field('Girdob', 'TURBULENCE', (0, -1, 2), (0, 0, 0), C_FX, size=1.2, flow=0.0, noise=0.0)
    # ssenariy egri chizig'i: 'egri' xossasi 0..1, kuch = egri * koeffitsiyent * asos
    def curve_prop(o, keys):
        o['egri'] = 0.0
        for f, v in keys:
            o['egri'] = v; o.keyframe_insert('["egri"]', frame=f)
    wind_keys = [(1, 0.04), (FR(4), 0.10), (FR(7), 0.45), (FR(10), 0.70), (FR(13), 1.0), (FR(16), 0.9),
                 (FR(19), 1.05), (FR(22), 0.9), (FR(23), 0.35), (FR(24.2), 0.12), (FR(25.5), 0.05), (FR(26.5), 0.04), (FR(29), 0.02), (900, 0.02)]
    curve_prop(wind, wind_keys); curve_prop(turb, wind_keys)
    def drive_strength(o, k_prop, base):
        fc = o.field.driver_add('strength'); d = fc.driver; d.type = 'SCRIPTED'
        a = d.variables.new(); a.name = 'e'; a.targets[0].id = o; a.targets[0].data_path = '["egri"]'
        b = d.variables.new(); b.name = 'k'; b.targets[0].id_type = 'SCENE'; b.targets[0].id = sc; b.targets[0].data_path = f'["{k_prop}"]'
        d.expression = f'e*k*{base}'
    drive_strength(wind, 'shamol_kuchi', 1600.0)
    drive_strength(turb, 'turbulentlik', 1500.0)

    # sharlarni qulatuvchi zarbalar (faqat sharlarga ta'sir qiladi)
    gusts = []
    for i, (b, t) in enumerate(zip(balloons, T['gust'])):
        g = field(f'Shamol_zarbasi_{i + 1}', 'WIND', (b.location.x, LEDGE_Y - 0.85, b.location.z), (-math.pi / 2, 0, 0), C_FX2,
                  shape='POINT', falloff_type='SPHERE', use_max_distance=True, distance_max=0.9, flow=0.0)
        g['egri'] = 0.0
        for f, v in ((1, 0.0), (FR(t) - 3, 0.0), (FR(t), 1.0), (FR(t) + 6, 1.0), (FR(t) + 12, 0.0)):
            g['egri'] = v; g.keyframe_insert('["egri"]', frame=f)
        drive_strength(g, 'zarba_kuchi', 2.5)
        gusts.append(g)
        b['ozod_vaqt'] = t
        for pth, val in (('goal_spring', 0.6), ('goal_friction', 2.0)):
            fc = b.driver_add(f'modifiers["Softbody"].settings.{pth}'); d = fc.driver; d.type = 'SCRIPTED'
            v = d.variables.new(); v.name = 't'; v.targets[0].id = b; v.targets[0].data_path = '["ozod_vaqt"]'
            d.expression = f'{val} if frame < t*{FPS}+1 else 0.0'
    return dict(sheet=sheet, towel=towel, shirt=shirt, flag=flag, balloons=balloons, wind=wind, turb=turb,
                gusts=gusts, ctl=ctl, pins=pins)
