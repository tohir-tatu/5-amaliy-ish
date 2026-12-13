# anim.py — «Bo'ron»: osmon va bulutlar, quyosh, chaqmoq, yomg'ir, namlik, kameralar, render
import bpy, bmesh, math, random
from mathutils import Vector
from bpy_extras import anim_utils
import env
from sim import FR, FPS

D = bpy.data
random.seed(11)

def fcurves_of(idblock):
    ad = getattr(idblock, 'animation_data', None)
    if not ad or not ad.action: return []
    cb = anim_utils.action_get_channelbag_for_slot(ad.action, ad.action_slot)
    return list(cb.fcurves) if cb else []

def key(idb, path, frames_vals, interp='BEZIER', index=-1):
    """frames_vals: [(kadr, qiymat), ...]; path — RNA yo'li."""
    for f, v in frames_vals:
        if index >= 0:
            getattr(idb, path)[index] = v
        else:
            exec_set(idb, path, v)
        idb.keyframe_insert(path, frame=f, index=index)
    owner = idb.id_data
    full = path if owner == idb else idb.path_from_id(path)
    for fc in fcurves_of(owner):
        if fc.data_path == full and (index < 0 or fc.array_index == index):
            for k in fc.keyframe_points: k.interpolation = interp

def exec_set(idb, path, v):
    if path.startswith('['):
        idb[path[2:-2]] = v
    elif '.' in path or '[' in path:
        obj = idb.path_resolve(path.rsplit('.', 1)[0]) if '.' in path else idb
        setattr(obj, path.rsplit('.', 1)[1], v)
    else:
        setattr(idb, path, v)

STORM = [(1, 0.0), (FR(4), 0.05), (FR(8), 0.55), (FR(10), 0.9), (FR(13), 1.0), (FR(24), 1.0), (FR(27), 0.7), (900, 0.6)]
WET = [(1, 0.0), (FR(10.5), 0.0), (FR(16), 1.0), (900, 1.0)]
FLASHES = [(10.1, 1.0), (10.35, 0.6), (15.6, 0.8), (20.8, 1.0), (21.0, 0.5), (24.6, 0.6)]

def flash_keys(base, peak):
    ks = [(1, base)]
    for t, a in FLASHES:
        f = FR(t)
        ks += [(f - 1, base), (f, base + peak * a), (f + 1, base + peak * a * 0.3), (f + 2, base + peak * a * 0.8), (f + 5, base)]
    ks.sort(); return ks

def build_world(sc):
    w = D.worlds.new('Boron_osmoni'); sc.world = w; w.use_nodes = True
    nt = w.node_tree
    for n in list(nt.nodes): nt.nodes.remove(n)
    N, L = env.N, env.L
    out = N(nt, 'ShaderNodeOutputWorld', (1200, 0))
    sky = N(nt, 'ShaderNodeTexSky', (-200, 300), sky_type='MULTIPLE_SCATTERING')
    sky.sun_elevation = math.radians(2.2); sky.sun_rotation = math.radians(250); sky.sun_size = math.radians(1.2)
    sky.air_density = 1.4; sky.aerosol_density = 2.5
    # bulutlar: yo'nalish vektorini gorizontga proyeksiyalab, 4D shovqin bilan siljitamiz
    tc = N(nt, 'ShaderNodeTexCoord', (-1200, -200))
    sep = N(nt, 'ShaderNodeSeparateXYZ', (-1000, -200)); L(nt, tc.outputs['Generated'], sep.inputs[0])
    add = N(nt, 'ShaderNodeMath', (-850, -350), operation='ADD', i_Value=0.08); L(nt, sep.outputs['Z'], add.inputs[0])
    add.inputs[1].default_value = 0.08
    vd = N(nt, 'ShaderNodeVectorMath', (-700, -200), operation='DIVIDE')
    L(nt, tc.outputs['Generated'], vd.inputs[0]); L(nt, add.outputs[0], vd.inputs[1])
    ns = N(nt, 'ShaderNodeTexNoise', (-500, -200), noise_dimensions='4D', i_Scale=0.35, i_Detail=12.0, i_Roughness=0.62)
    ns.name = 'Bulut'
    L(nt, vd.outputs[0], ns.inputs['Vector'])
    # bo'ron darajasi (0..1) — bulut qalinligi
    storm = N(nt, 'ShaderNodeValue', (-500, -450)); storm.name = 'Boron'; storm.label = "Bo'ron"
    lo = N(nt, 'ShaderNodeMapRange', (-300, -450), i_From__Min=0.0, i_From__Max=1.0, i_To__Min=0.62, i_To__Max=0.30)
    L(nt, storm.outputs[0], lo.inputs['Value'])
    mr = N(nt, 'ShaderNodeMapRange', (-250, -200))
    L(nt, ns.outputs['Fac'], mr.inputs['Value']); L(nt, lo.outputs[0], mr.inputs['From Min'])
    hi = N(nt, 'ShaderNodeMath', (-300, -600), operation='ADD'); L(nt, lo.outputs[0], hi.inputs[0]); hi.inputs[1].default_value = 0.22
    L(nt, hi.outputs[0], mr.inputs['From Max'])
    # faqat osmonda (gorizontdan yuqorida)
    hz = N(nt, 'ShaderNodeMapRange', (-250, -750), i_From__Min=-0.02, i_From__Max=0.12); L(nt, sep.outputs['Z'], hz.inputs['Value'])
    cov = N(nt, 'ShaderNodeMath', (0, -300), operation='MULTIPLY'); L(nt, mr.outputs[0], cov.inputs[0]); L(nt, hz.outputs[0], cov.inputs[1])
    # bulut rangi: kechki iliq -> bo'ronli ko'kimtir-kulrang
    cc = N(nt, 'ShaderNodeMix', (0, 0), data_type='RGBA')
    cc.inputs[6].default_value = (0.55, 0.32, 0.22, 1); cc.inputs[7].default_value = (0.035, 0.045, 0.06, 1)
    L(nt, storm.outputs[0], cc.inputs[0])
    sk = N(nt, 'ShaderNodeMix', (250, 200), data_type='RGBA', blend_type='MIX')
    L(nt, cov.outputs[0], sk.inputs[0]); L(nt, sky.outputs[0], sk.inputs[6]); L(nt, cc.outputs[2], sk.inputs[7])
    # bo'ronda umumiy qorong'ilashish
    dk = N(nt, 'ShaderNodeMapRange', (250, -250), i_From__Min=0, i_From__Max=1, i_To__Min=1.0, i_To__Max=0.06)
    L(nt, storm.outputs[0], dk.inputs['Value'])
    bg = N(nt, 'ShaderNodeBackground', (700, 100)); L(nt, sk.outputs[2], bg.inputs['Color'])
    fl = N(nt, 'ShaderNodeValue', (250, -450)); fl.name = 'Chaqmoq'; fl.label = 'Chaqmoq'
    st = N(nt, 'ShaderNodeMath', (500, -300), operation='ADD'); L(nt, dk.outputs[0], st.inputs[0]); L(nt, fl.outputs[0], st.inputs[1])
    L(nt, st.outputs[0], bg.inputs['Strength'])
    L(nt, bg.outputs[0], out.inputs['Surface'])
    # animatsiya
    key(storm.outputs[0], 'default_value', STORM)
    key(fl.outputs[0], 'default_value', flash_keys(0.0, 6.0), 'LINEAR')
    key(ns.inputs['W'], 'default_value', [(1, 0.0), (900, 6.0)], 'LINEAR')
    return w

def build_lights(sc):
    C = env.coll('Yoritish')
    bpy.ops.object.light_add(type='SUN', rotation=(math.radians(84), 0, math.radians(250 - 90)))
    sun = bpy.context.object; sun.name = 'Quyosh'; env.link(sun, C)
    sun.data.color = (1.0, 0.45, 0.22); sun.data.angle = math.radians(1.5)
    key(sun.data, 'energy', [(1, 3.0), (FR(4), 2.6), (FR(8), 1.2), (FR(10), 0.15), (FR(27), 0.15), (900, 0.5)])
    # chaqmoq yorug'ligi (katta yuzali manba osmonda)
    bpy.ops.object.light_add(type='AREA', location=(-4, -12, 14))
    lt = bpy.context.object; lt.name = 'Chaqmoq_nuri'; env.link(lt, C)
    lt.data.shape = 'DISK'; lt.data.size = 12; lt.data.color = (0.75, 0.82, 1.0)
    lt.rotation_euler = Vector((4, 12, -14)).to_track_quat('-Z', 'Y').to_euler()
    key(lt.data, 'energy', flash_keys(0.0, 90000.0), 'LINEAR')
    # sovuq to'ldiruvchi nur (bo'ronda sahna butunlay qorayib ketmasligi uchun)
    bpy.ops.object.light_add(type='AREA', location=(6, 10, 8))
    fl = bpy.context.object; fl.name = 'Toldiruvchi_nur'; env.link(fl, C)
    fl.data.size = 10; fl.data.color = (0.55, 0.65, 0.9)
    fl.rotation_euler = Vector((-6, -10, -7)).to_track_quat('-Z', 'Y').to_euler()
    key(fl.data, 'energy', [(1, 150), (FR(8), 600), (FR(12), 900), (900, 900)])
    # fonar yonishi (miltillab)
    lp = D.objects['Fonar_nuri']
    key(lp.data, 'energy', [(1, 0), (FR(1.0), 0), (FR(1.1), 160), (FR(1.2), 10), (FR(1.35), 200), (FR(1.45), 60), (FR(1.6), 220)], 'CONSTANT')
    gm = D.materials['Fonar_shishasi'].node_tree.nodes['Principled BSDF'].inputs['Emission Strength']
    key(gm, 'default_value', [(1, 0.2), (FR(1.0), 0.2), (FR(1.1), 18), (FR(1.2), 2), (FR(1.35), 22), (FR(1.45), 6), (FR(1.6), 25)], 'CONSTANT')

def build_rain(sc):
    C = env.coll('Yomgir', env.coll('Simulyatsiya'))
    bm = bmesh.new(); bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=13)
    em = env.mesh_obj('Yomgir_bulut', bm, C); em.location = (0, 1.0, 9.0)
    em.hide_render = True; em.display_type = 'WIRE'
    em.scale = (1.0, 0.8, 1.0)
    # tomchi: X o'qi bo'ylab cho'zilgan ingichka kapsula
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=6, v_segments=4, radius=0.5)
    bmesh.ops.scale(bm, vec=(0.12, 0.0045, 0.0045), verts=bm.verts)
    drop = env.mesh_obj('Yomgir_tomchisi', bm, C, smooth=True)
    drop.location = (0, 0, -60)
    m, nt, bs = env.nodes_mat('Yomgir_suvi')
    bs.inputs['Base Color'].default_value = (0.8, 0.85, 0.9, 1)
    bs.inputs['Roughness'].default_value = 0.05; bs.inputs['Transmission Weight'].default_value = 1.0
    bs.inputs['IOR'].default_value = 1.33
    bs.inputs['Emission Color'].default_value = (0.6, 0.7, 0.85, 1); bs.inputs['Emission Strength'].default_value = 0.15
    drop.data.materials.append(m)
    ps_mod = em.modifiers.new('Yomgir', 'PARTICLE_SYSTEM')
    ps = ps_mod.particle_system.settings; ps.name = 'Yomgir_zarrachalari'
    ps.count = 14000; ps.frame_start = FR(10.3); ps.frame_end = FR(26.0); ps.lifetime = 32
    ps.emit_from = 'FACE'; ps.normal_factor = -11.0; ps.factor_random = 0.6
    ps.render_type = 'OBJECT'; ps.instance_object = drop; ps.particle_size = 1.0; ps.size_random = 0.5
    ps.use_rotations = True; ps.rotation_mode = 'VEL'
    ps.effector_weights.collection = D.collections['Shamol_maydonlari']; ps.effector_weights.all = 0.004
    ps.display_percentage = 15
    ps_mod.particle_system.point_cache.frame_end = 900
    g = D.objects['Yer_toqnashuv']; g.collision.use_particle_kill = True
    return em

def build_wet():
    vals = []
    for m in D.materials:
        if m.use_nodes and 'Wet' in m.node_tree.nodes:
            key(m.node_tree.nodes['Wet'].outputs[0], 'default_value', WET)
            vals.append(m.name)
    return vals

def tree_sway(S):
    wind = S['wind']
    for o in D.objects:
        if '_toj' in o.name or '_shox' in o.name or o.name.startswith('Tuvak_gul'):
            o.rotation_euler = o.rotation_euler
            o.keyframe_insert('rotation_euler', frame=1)
            for fc in fcurves_of(o):
                if fc.data_path != 'rotation_euler' or fc.array_index == 2: continue
                md = fc.modifiers.new('NOISE'); md.scale = 14 + random.uniform(-3, 3); md.strength = 0.07
                md.phase = random.uniform(0, 100)
                # tebranish shamol bilan birga kuchayib, bo'ron tingach so'nadi
                md.use_restricted_range = True
                md.frame_start = FR(3); md.frame_end = FR(28.5)
                md.blend_in = FR(9) - FR(3); md.blend_out = FR(28.5) - FR(25)

SHOTS = [
    # (nom, boshlanish_s, tugash_s, kamera_boshi, kamera_oxiri, nishon_boshi, nishon_oxiri, fokus)
    ('Kamera_1_Umumiy', 0.0, 4.0, (5.6, 7.6, 2.5), (4.5, 6.2, 2.2), (-0.8, -1.2, 1.1), (-0.8, -0.8, 1.3), 24),
    ('Kamera_2_Kirlar', 4.0, 10.0, (2.4, 5.2, 1.55), (-1.0, 4.7, 1.75), (0.3, 0.0, 1.55), (-0.7, 0.0, 1.7), 35),
    ('Kamera_3_Osmon', 10.0, 13.0, (3.9, 3.9, 0.35), (3.5, 3.4, 0.5), (2.6, -2.4, 3.3), (2.2, -2.4, 3.6), 20),
    ('Kamera_4_Qisqich', 13.0, 17.0, (0.7, 2.6, 2.05), (0.25, 2.3, 1.85), (-0.62, 0.1, 2.05), (-0.9, 0.4, 1.6), 40),
    ('Kamera_5_Sharlar', 17.0, 23.0, (-4.3, 2.0, 0.7), (-3.7, 1.6, 0.5), (-1.4, -0.6, 0.75), (-1.2, -0.2, 0.3), 30),
    ('Kamera_6_Yopilish', 23.0, 26.0, (0.4, 2.6, 1.45), (-0.1, 2.2, 1.05), (-2.0, -0.1, 0.8), (-2.1, 0.2, 0.2), 30),
    ('Kamera_7_Yakun', 26.0, 30.0, (-0.8, 2.4, 0.9), (5.4, 7.6, 3.6), (-1.8, 0.2, 0.3), (-0.6, -1.4, 1.3), 26),
]

def build_cameras(sc):
    C = env.coll('Kameralar')
    sc.timeline_markers.clear()
    cams = []
    for i, (nm, t0, t1, c0, c1, n0, n1, lens) in enumerate(SHOTS):
        f0, f1 = FR(t0), FR(t1) - (0 if i == len(SHOTS) - 1 else 1)
        if i == len(SHOTS) - 1: f1 = 900
        cd = D.cameras.new(nm); cd.lens = lens; cd.sensor_width = 36
        cd.dof.use_dof = True; cd.dof.aperture_fstop = 4.0
        cam = D.objects.new(nm, cd); C.objects.link(cam)
        tg = D.objects.new(nm + '_nishon', None); C.objects.link(tg); tg.empty_display_size = 0.15
        cd.dof.focus_object = tg
        con = cam.constraints.new('TRACK_TO'); con.target = tg; con.track_axis = 'TRACK_NEGATIVE_Z'; con.up_axis = 'UP_Y'
        for o, a, b in ((cam, c0, c1), (tg, n0, n1)):
            o.location = a; o.keyframe_insert('location', frame=f0)
            o.location = b; o.keyframe_insert('location', frame=f1)
            for fc in fcurves_of(o):
                for k in fc.keyframe_points:
                    k.interpolation = 'BEZIER'; k.easing = 'AUTO'
        # yengil "qo'l kamerasi" tebranishi
        cam.rotation_euler = (0, 0, 0)
        mk = sc.timeline_markers.new(nm.split('_', 2)[2] if nm.count('_') >= 2 else nm, frame=f0); mk.camera = cam
        cams.append(cam)
    sc.camera = cams[0]
    return cams

def render_settings(sc):
    sc.render.engine = 'CYCLES'
    sc.cycles.device = 'GPU'
    sc.cycles.samples = 128; sc.cycles.adaptive_threshold = 0.02; sc.cycles.use_denoising = True
    sc.cycles.preview_samples = 16; sc.cycles.use_preview_denoising = True
    sc.cycles.max_bounces = 8; sc.cycles.transmission_bounces = 8; sc.cycles.transparent_max_bounces = 16
    sc.cycles.caustics_reflective = False; sc.cycles.caustics_refractive = False
    sc.cycles.blur_glossy = 1.0
    sc.render.use_persistent_data = True
    sc.render.resolution_x = 1920; sc.render.resolution_y = 1080; sc.render.resolution_percentage = 100
    sc.render.fps = FPS; sc.frame_start = 1; sc.frame_end = 900
    sc.render.use_motion_blur = True; sc.render.motion_blur_shutter = 0.5
    sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'
    sc.view_settings.exposure = -0.4
    sc.render.image_settings.media_type = 'VIDEO' if hasattr(sc.render.image_settings, 'media_type') else None
    try:
        sc.render.image_settings.file_format = 'FFMPEG'
        sc.render.ffmpeg.format = 'MPEG4'; sc.render.ffmpeg.codec = 'H264'
        sc.render.ffmpeg.constant_rate_factor = 'HIGH'; sc.render.ffmpeg.ffmpeg_preset = 'GOOD'
    except Exception as e:
        print('ffmpeg', e)
    sc.render.filepath = '//render/Boron_animatsiya.mp4'

def build(S):
    sc = bpy.context.scene
    build_world(sc); build_lights(sc); build_rain(sc); build_wet(); tree_sway(S)
    cams = build_cameras(sc); render_settings(sc)
    return cams
