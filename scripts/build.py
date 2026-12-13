# build.py — «Bo'ron» sahnasini to'liq qurish, bake qilish va saqlash
import bpy, sys, os, time
HERE = '/home/claude/boron'
sys.path.insert(0, HERE)
OUT = sys.argv[-1] if sys.argv[-1].endswith('.blend') else os.path.join(HERE, 'Boron_5_amaliy.blend')
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene; sc.name = "Bo'ron"
sc.render.fps = 30; sc.frame_start = 1; sc.frame_end = 900
sc.unit_settings.system = 'METRIC'
import env, sim, anim
E = env.build(); S = sim.build(E); anim.build(S)
# skriptlarni .blend ichida saqlash
for fn in ('env.py', 'sim.py', 'anim.py', 'boron_panel.py', 'build.py'):
    t = bpy.data.texts.new(fn); t.write(open(os.path.join(HERE, fn), encoding='utf-8').read())
bpy.data.texts['boron_panel.py'].use_module = True
exec(compile(bpy.data.texts['boron_panel.py'].as_string(), 'boron_panel.py', 'exec'), {'__name__': '__main__'})
sc.frame_set(1)
if os.environ.get('NOBAKE') is None:
    t = time.time()
    # bake paytida og'ir GN (maysa, barglar) ko'rinishini vaqtincha o'chiramiz
    heavy = [m for o in bpy.data.objects for m in o.modifiers if m.type == 'NODES']
    for m in heavy: m.show_viewport = False
    bpy.ops.ptcache.bake_all(bake=True)
    for m in heavy: m.show_viewport = True
    print('BAKE_SECONDS', round(time.time() - t))
sc.frame_set(1)
bpy.ops.wm.save_as_mainfile(filepath=OUT, compress=True)
print('SAVED', OUT)
