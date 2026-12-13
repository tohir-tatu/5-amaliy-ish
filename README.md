# 5-amaliy ish: Mato va deformatsiyalanuvchi jismlar simulyatsiyasi — «Bo‘ron»

**Fan:** Realistik vizual effektlar va simulyatsiya
**Bajardi:** Qarshiyev Tohir, 240-23 guruh (TATU)
**Qabul qildi:** Jo‘rayev Azizbek
**Dastur:** Blender 5.2 LTS (Cycles)

![Umumiy ko‘rinish](media/umumiy.jpg)

## Ssenariy (30 s, 900 kadr, 30 fps)

Kechki hovlida ikki yog‘och ustun orasidagi arqonga choyshab, sochiq va ko‘ylak yoyilgan, burchakda O‘zbekiston bayrog‘i,
past devor ustida uchta suvli shar. Bo‘ron boshlanadi: shamol kuchayadi, chaqmoq chaqnab yomg‘ir yog‘adi, choyshab qisqichi
uziladi, shamol zarbalari sharlarni yerga qulatadi, oxirida choyshab tushib qizil sharni yopadi.

| Akt | Vaqt | Voqea |
|---|---|---|
| 1 | 0–4 s | Sokin kech, fonar yonadi |
| 2 | 4–10 s | Shamol kuchayadi, matolar va bayroq hilpiraydi |
| 3 | 10–13 s | Chaqmoq, bo‘ron osmoni, yomg‘ir |
| 4 | 13–17 s | Choyshabning o‘ng qisqichi uziladi |
| 5 | 17–23 s | Suvli sharlar tokchadan qulaydi |
| 6 | 23–26 s | Choyshab tushib, qizil sharni yopadi |
| 7 | 26–30 s | Bo‘ron tinadi |

![Kadrlar](media/kadrlar.jpg)

## Fayllar

| Fayl | Tavsif |
|---|---|
| `Boron_5_amaliy.blend` | Sahna — simulyatsiya keshlari (bake) ichida saqlangan |
| `media/Boron_animatsiya.mp4` | Render qilingan animatsiya (640×360) |
| `scripts/` | Sahnani to‘liq quruvchi Python skriptlar (`build.py` → env, sim, anim, panel) |

## Ishlatilgan texnologiyalar

- **Cloth** — choyshab (46×34 to‘r), sochiq, ko‘ylak, bayroq; Self Collision; vertex group orqali **pinning**
- **Pin uzilishi** — Vertex Weight Mix + driver (qisqich belgilangan soniyada bo‘shaydi)
- **Soft Body** — uch xil qattiqlikdagi suvli shar (Pull/Push/Bend), Goal bilan tokchada ushlab turish
- **Collision**, **Rigid Body** (uzilgan qisqichlar), **Force Fields** (Wind, Turbulence)
- **Particles** — 14 000 yomg‘ir tomchisi; **Geometry Nodes** — maysa va daraxt barglari
- **«Bo‘ron» boshqaruv paneli** (3D oyna › N): shamol, qisqichlar vaqti, mato va shar presetlari, Bake

## Ishga tushirish

1. `Boron_5_amaliy.blend` ni Blender 5.2 da oching, so‘ralsa **Allow Execution** ni bosing.
2. Space — animatsiyani ko‘rish. N › «Bo‘ron» — parametrlarni o‘zgartirib, **Qayta hisoblash (Bake)**.
3. Full HD video: Render › Render Animation (Ctrl+F12), Cycles GPU (OptiX) tavsiya etiladi.
