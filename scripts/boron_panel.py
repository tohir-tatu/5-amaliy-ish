# boron_panel.py — «Bo'ron» boshqaruv paneli (3D oyna > N > Bo'ron)
# Fayl ochilganda avtomatik ro'yxatdan o'tadi (Blender "Allow Execution" so'rasa — ruxsat bering).
import bpy

FPS = 30
AKTLAR = [
    ("1. Sokin kech", 0.0), ("2. Shamol kuchayadi", 4.0), ("3. Chaqmoq va yomg'ir", 10.0),
    ("4. Qisqich uziladi", 13.0), ("5. Sharlar qulaydi", 17.0), ("6. Choyshab tushadi", 23.0), ("7. Bo'ron tinadi", 26.0),
]
MATO_PRESET = {   # massa, taranglik, bukilish, havo
    'SHOYI':  (0.15, 5.0, 0.05, 1.5),
    'PAXTA':  (0.30, 15.0, 0.5, 1.0),
    'JINSI':  (1.00, 40.0, 10.0, 1.0),
}
SHAR_PRESET = {   # elastik(pull), siqilish(push), bukilish, massa
    'YUMSHOQ': (0.55, 0.45, 0.8, 1.0),
    'ORTA':    (0.78, 0.70, 3.0, 0.9),
    'QATTIQ':  (0.96, 0.95, 8.0, 0.8),
}

def _tag(context):
    context.scene.update_tag()
    for o in context.scene.objects:
        if o.type == 'MESH' and any(m.type in ('CLOTH', 'SOFT_BODY') for m in o.modifiers):
            o.update_tag()

class BORON_OT_mato_preset(bpy.types.Operator):
    bl_idname = "boron.mato_preset"; bl_label = "Mato preseti"; bl_options = {'REGISTER', 'UNDO'}
    mato: bpy.props.StringProperty()
    turi: bpy.props.StringProperty()
    def execute(self, context):
        sc = context.scene
        m, t, b, h = MATO_PRESET[self.turi]
        sc[f'{self.mato}_massa'] = m; sc[f'{self.mato}_taranglik'] = t
        sc[f'{self.mato}_bukilish'] = b; sc[f'{self.mato}_havo'] = h
        _tag(context); return {'FINISHED'}

class BORON_OT_shar_preset(bpy.types.Operator):
    bl_idname = "boron.shar_preset"; bl_label = "Shar preseti"; bl_options = {'REGISTER', 'UNDO'}
    shar: bpy.props.StringProperty()
    turi: bpy.props.StringProperty()
    def execute(self, context):
        sc = context.scene
        p, s, b, m = SHAR_PRESET[self.turi]
        sc[f'{self.shar}_elastik'] = p; sc[f'{self.shar}_siqilish'] = s
        sc[f'{self.shar}_bukilish'] = b; sc[f'{self.shar}_massa'] = m
        _tag(context); return {'FINISHED'}

class BORON_OT_akt(bpy.types.Operator):
    bl_idname = "boron.akt"; bl_label = "Aktga o'tish"
    t: bpy.props.FloatProperty()
    def execute(self, context):
        context.scene.frame_set(int(round(self.t * FPS)) + 1); return {'FINISHED'}

class BORON_OT_bake(bpy.types.Operator):
    bl_idname = "boron.bake"; bl_label = "Qayta hisoblash (Bake)"
    bl_description = "Barcha mato, Soft Body, Rigid Body va yomg'ir keshlarini qayta hisoblaydi (bir necha daqiqa)"
    def execute(self, context):
        bpy.ops.ptcache.free_bake_all()
        context.scene.frame_set(1)
        bpy.ops.ptcache.bake_all(bake=True)
        self.report({'INFO'}, "Simulyatsiya qayta hisoblandi"); return {'FINISHED'}

class BORON_OT_free(bpy.types.Operator):
    bl_idname = "boron.free"; bl_label = "Keshni tozalash"
    def execute(self, context):
        bpy.ops.ptcache.free_bake_all(); return {'FINISHED'}

class BORON_OT_maysa(bpy.types.Operator):
    bl_idname = "boron.maysa"; bl_label = "Maysani ko'rsatish/yashirish"
    bl_description = "3D oynada o't tutamlarini yoqadi/o'chiradi (renderga ta'sir qilmaydi)"
    def execute(self, context):
        m = bpy.data.objects['Yer'].modifiers.get('Maysa')
        if m: m.show_viewport = not m.show_viewport
        return {'FINISHED'}

class _Base:
    bl_space_type = 'VIEW_3D'; bl_region_type = 'UI'; bl_category = "Bo'ron"

class BORON_PT_main(_Base, bpy.types.Panel):
    bl_label = "Bo'ron — boshqaruv"
    def draw(self, context):
        sc = context.scene; L = self.layout
        c = L.column(align=True)
        c.label(text="Ssenariy (30 s, 900 kadr):", icon='SEQUENCE')
        for nm, t in AKTLAR:
            c.operator("boron.akt", text=f"{nm}  ({t:.0f} s)").t = t
        L.separator()
        c = L.column(align=True)
        c.operator("boron.bake", icon='PHYSICS')
        c.operator("boron.free", icon='TRASH')
        c.operator("boron.maysa", icon='OUTLINER_OB_CURVES')
        L.label(text="Qiymat o'zgartirilgach: Bake → Space", icon='INFO')

class BORON_PT_shamol(_Base, bpy.types.Panel):
    bl_label = "Shamol va qisqichlar"; bl_parent_id = "BORON_PT_main"
    def draw(self, context):
        sc = context.scene; c = self.layout.column(align=True)
        for k, t in (('shamol_kuchi', "Shamol kuchi"), ('turbulentlik', "Girdoblar"), ('zarba_kuchi', "Sharlarga zarba"),
                     ('qisqich1_vaqt', "1-qisqich uzilishi, s"), ('qisqich2_vaqt', "Choyshab tushishi, s")):
            c.prop(sc, f'["{k}"]', text=t)

class BORON_PT_mato(_Base, bpy.types.Panel):
    bl_label = "Matolar (Cloth)"; bl_parent_id = "BORON_PT_main"
    def draw(self, context):
        sc = context.scene
        for nm, t in (('Choyshab', "Choyshab"), ('Sochiq', "Sochiq"), ('Koylak', "Ko'ylak"), ('Bayroq', "Bayroq")):
            b = self.layout.box(); b.label(text=t, icon='MOD_CLOTH')
            r = b.row(align=True)
            for k, lab in (('SHOYI', "Shoyi"), ('PAXTA', "Paxta"), ('JINSI', "Jinsi")):
                op = r.operator("boron.mato_preset", text=lab); op.mato = nm; op.turi = k
            c = b.column(align=True)
            for p, lab in (('massa', "Massa"), ('taranglik', "Taranglik"), ('bukilish', "Bukilish"), ('havo', "Havo qarshiligi")):
                c.prop(sc, f'["{nm}_{p}"]', text=lab)

class BORON_PT_shar(_Base, bpy.types.Panel):
    bl_label = "Suvli sharlar (Soft Body)"; bl_parent_id = "BORON_PT_main"
    def draw(self, context):
        sc = context.scene
        for nm, t in (('Yumshoq', "Qizil shar"), ('Orta', "Ko'k shar"), ('Qattiq', "Sariq shar")):
            b = self.layout.box(); b.label(text=t, icon='MOD_SOFT')
            r = b.row(align=True)
            for k, lab in (('YUMSHOQ', "Yumshoq"), ('ORTA', "O'rta"), ('QATTIQ', "Qattiq")):
                op = r.operator("boron.shar_preset", text=lab); op.shar = nm; op.turi = k
            c = b.column(align=True)
            for p, lab in (('elastik', "Cho'zilish (Pull)"), ('siqilish', "Siqilish (Push)"), ('bukilish', "Bukilish"), ('massa', "Massa")):
                c.prop(sc, f'["{nm}_{p}"]', text=lab)

CLASSES = (BORON_OT_mato_preset, BORON_OT_shar_preset, BORON_OT_akt, BORON_OT_bake, BORON_OT_free, BORON_OT_maysa,
           BORON_PT_main, BORON_PT_shamol, BORON_PT_mato, BORON_PT_shar)

def register():
    for c in CLASSES:
        try: bpy.utils.unregister_class(c)
        except Exception: pass
        bpy.utils.register_class(c)

def unregister():
    for c in reversed(CLASSES):
        bpy.utils.unregister_class(c)

if __name__ == "__main__":
    register()
