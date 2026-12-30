# -*- coding: utf-8 -*-
import math, os, random, struct, wave
import unreal

TAG = "GREYLINE_ALL_ASSETS"
unreal.log(TAG + " start")

asset_tools = unreal.AssetToolsHelpers.get_asset_tools()
mat_lib = unreal.MaterialEditingLibrary
el = unreal.EditorAssetLibrary

def make_mat(name, rgb, metallic=0.0, roughness=0.7, emissive=None, unlit=False, opacity=None, two_sided=False):
    path = "/Game/Materials"
    full = f"{path}/{name}"
    if el.does_asset_exist(full):
        el.delete_asset(full)
    mat = asset_tools.create_asset(name, path, unreal.Material, unreal.MaterialFactoryNew())
    if unlit:
        try:
            mat.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
        except Exception:
            pass
    if two_sided:
        try: mat.set_editor_property("two_sided", True)
        except Exception: pass
    # Base Color 使用参数名 "Color"，便于 C++ SetVectorParameterValue("Color", ...) 动态改色
    bc = mat_lib.create_material_expression(mat, unreal.MaterialExpressionVectorParameter, -420, 0)
    bc.set_editor_property("parameter_name", "Color")
    bc.set_editor_property("default_value", unreal.LinearColor(rgb[0], rgb[1], rgb[2], 1.0))
    mat_lib.connect_material_property(bc, "", unreal.MaterialProperty.MP_BASE_COLOR)

    me = mat_lib.create_material_expression(mat, unreal.MaterialExpressionScalarParameter, -420, 180)
    me.set_editor_property("parameter_name", "Metallic")
    me.set_editor_property("default_value", metallic)
    mat_lib.connect_material_property(me, "", unreal.MaterialProperty.MP_METALLIC)

    re = mat_lib.create_material_expression(mat, unreal.MaterialExpressionScalarParameter, -420, 340)
    re.set_editor_property("parameter_name", "Roughness")
    re.set_editor_property("default_value", roughness)
    mat_lib.connect_material_property(re, "", unreal.MaterialProperty.MP_ROUGHNESS)

    em = emissive if emissive is not None else (rgb[0]*0.03, rgb[1]*0.03, rgb[2]*0.03)
    ee = mat_lib.create_material_expression(mat, unreal.MaterialExpressionVectorParameter, -420, -180)
    ee.set_editor_property("parameter_name", "EmissiveColor")
    ee.set_editor_property("default_value", unreal.LinearColor(em[0], em[1], em[2], 1.0))
    mat_lib.connect_material_property(ee, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)

    if opacity is not None:
        mat.set_editor_property("blend_mode", unreal.BlendMode.BLEND_TRANSLUCENT)
        oe = mat_lib.create_material_expression(mat, unreal.MaterialExpressionScalarParameter, -420, 500)
        oe.set_editor_property("parameter_name", "Opacity")
        oe.set_editor_property("default_value", opacity)
        mat_lib.connect_material_property(oe, "", unreal.MaterialProperty.MP_OPACITY)
        try: mat.set_editor_property("cast_shadow", False)
        except Exception: pass

    mat_lib.recompile_material(mat)
    el.save_asset(full)
    return mat

specs = [
    # 枪械与命中
    ("M_GunMetal", (0.08,0.085,0.095), 0.85, 0.34, None, False, None),
    ("M_Polymer", (0.042,0.044,0.04), 0.05, 0.72, None, False, None),
    ("M_RailAccent", (0.36,0.27,0.16), 0.15, 0.55, None, False, None),
    ("M_WoodAccent", (0.36,0.17,0.07), 0.05, 0.48, None, False, None),
    ("M_RedDot", (1.0,0.05,0.02), 0.0, 1.0, (18.0,0.5,0.2), True, None),
    ("M_OpticsGlass", (0.03,0.08,0.06), 0.5, 0.08, None, False, 0.28),
    ("M_HitFlash", (0.5,0.06,0.02), 0.0, 1.0, (5.0,0.7,0.18), True, None),
    # 靶机
    ("M_TargetBody", (0.58,0.59,0.58), 0.0, 0.85, None, False, None),
    ("M_TargetHead", (0.82,0.22,0.09), 0.0, 0.75, None, False, None),
    ("M_RangeAccent", (0.86,0.62,0.06), 0.2, 0.6, None, False, None),
    ("M_RangeFloor", (0.13,0.14,0.15), 0.0, 0.9, None, False, None),
    ("M_RangeWall", (0.26,0.27,0.28), 0.0, 0.85, None, False, None),
    ("M_DistSign", (0.07,0.26,0.65), 0.1, 0.5, None, False, None),
    # 物资容器与掉落包
    ("M_CrateWeapon", (0.17,0.28,0.19), 0.35, 0.55, None, False, None),
    ("M_CrateMed", (0.86,0.88,0.90), 0.0, 0.55, None, False, None),
    ("M_CrateFile", (0.30,0.34,0.40), 0.55, 0.45, None, False, None),
    ("M_CrateSafe", (0.14,0.16,0.23), 0.75, 0.30, None, False, None),
    ("M_CrateTool", (0.52,0.35,0.12), 0.3, 0.6, None, False, None),
    ("M_CorpsePouch", (0.13,0.12,0.09), 0.0, 0.9, None, False, None),
    # AI 动态配色（"Color" 参数）
    ("M_PropColor", (0.35,0.38,0.34), 0.05, 0.8, None, False, None),
    # 撤离与烟雾特效
    ("M_ExtractGreen", (0.1,0.8,0.2), 0.0, 0.5, (0.5,4.5,1.0), True, None),
    ("M_ExtractBeam", (0.1,1.0,0.25), 0.0, 1.0, (0.35,3.6,0.85), True, 0.20),
    ("M_SmokePuff", (0.60,0.62,0.64), 0.0, 1.0, None, False, 0.78),
    # 港湾地图 PBR 材质
    ("M_Concrete", (0.44,0.43,0.40), 0.0, 0.88, None, False, None),
    ("M_Asphalt", (0.11,0.12,0.13), 0.0, 0.92, None, False, None),
    ("M_RoadWhite", (0.78,0.78,0.74), 0.0, 0.8, None, False, None),
    ("M_ContainerRed", (0.62,0.15,0.10), 0.35, 0.6, None, False, None),
    ("M_ContainerBlue", (0.11,0.28,0.52), 0.35, 0.6, None, False, None),
    ("M_ContainerTeal", (0.09,0.40,0.38), 0.3, 0.6, None, False, None),
    ("M_ContainerYellow", (0.75,0.53,0.11), 0.25, 0.62, None, False, None),
    ("M_ContainerOlive", (0.29,0.35,0.19), 0.3, 0.65, None, False, None),
    ("M_ContainerWhite", (0.70,0.71,0.68), 0.2, 0.65, None, False, None),
    ("M_SteelDark", (0.13,0.15,0.17), 0.75, 0.4, None, False, None),
    ("M_SteelRust", (0.36,0.19,0.10), 0.45, 0.72, None, False, None),
    ("M_BuildingWall", (0.55,0.53,0.49), 0.0, 0.86, None, False, None),
    ("M_BuildingDark", (0.20,0.22,0.25), 0.35, 0.58, None, False, None),
    ("M_GlassBlue", (0.06,0.13,0.20), 0.85, 0.12, None, False, None),
    ("M_WoodCrate", (0.46,0.32,0.18), 0.0, 0.85, None, False, None),
    ("M_Sandbag", (0.50,0.44,0.31), 0.0, 0.95, None, False, None),
    ("M_SafetyYellow", (0.86,0.63,0.08), 0.1, 0.5, None, False, None),
    ("M_TankOlive", (0.20,0.25,0.16), 0.4, 0.6, None, False, None),
    ("M_LampWarm", (1.0,0.85,0.6), 0.0, 1.0, (3.2,2.4,1.4), True, None),
    ("M_SignRed", (0.7,0.1,0.08), 0.0, 1.0, (2.2,0.2,0.12), True, None),
]
for s in specs:
    make_mat(*s)
unreal.log(TAG + f" materials done: {len(specs)}")

# 中文字体 FontFace 导入落盘
font_src = r"C:\Program Files\Epic Games\UE_5.9\Engine\Content\Slate\Fonts\DroidSansFallback.ttf"
if el.does_asset_exist("/Game/Fonts/DroidSansFallback"):
    el.delete_asset("/Game/Fonts/DroidSansFallback")
ftask = unreal.AssetImportTask()
ftask.filename = font_src
ftask.destination_path = "/Game/Fonts"
ftask.destination_name = "DroidSansFallback"
ftask.replace_existing = True
ftask.automated = True
ftask.save = True
asset_tools.import_asset_tasks([ftask])
fa = el.load_asset("/Game/Fonts/DroidSansFallback.DroidSansFallback")
unreal.log(f"{TAG} font imported: {fa} class={fa.get_class().get_name() if fa else 'NONE'} saved_exists={el.does_asset_exist('/Game/Fonts/DroidSansFallback')}")

# 合成音效 WAV
sr = 44100
out_dir = os.path.join(unreal.Paths.project_saved_dir(), "GenAudio").replace("\\", "/")
os.makedirs(out_dir, exist_ok=True)
rng = random.Random(20261227)

def clamp16(x):
    return int(max(-0.99, min(0.99, x)) * 32767.0)

def lowpass(samples, alpha):
    out = []; prev = 0.0
    for s in samples:
        prev = prev + alpha * (s - prev)
        out.append(prev)
    return out

def write_wav(fname, samples):
    fpath = os.path.join(out_dir, fname)
    with wave.open(fpath, "wb") as wf:
        wf.setnchannels(1); wf.setsampwidth(2); wf.setframerate(sr)
        wf.writeframes(b"".join(struct.pack("<h", clamp16(x)) for x in samples))
    return fpath

def synth_shot(dur, crack_hz, body_hz, punch_gain, tail_gain, metallic_ring=0.0):
    n = int(sr * dur)
    raw = [0.0] * n
    crack_len = int(sr * 0.018)
    for i in range(crack_len):
        t = i / sr
        env = math.exp(-t * 260.0)
        raw[i] += (rng.uniform(-1.0, 1.0) * 0.75 + math.sin(2*math.pi*crack_hz*t) * 0.55) * env * 1.4
    phase = 0.0
    for i in range(int(sr * 0.11)):
        t = i / sr
        freq = body_hz + 80.0 * math.exp(-t * 65.0)
        phase += 2*math.pi*freq/sr
        raw[i] += math.tanh(math.sin(phase)*1.8) * math.exp(-t*34.0) * punch_gain
    for i in range(int(sr * 0.16)):
        t = i / sr
        raw[i] += (math.sin(2*math.pi*640*t)*0.35 + math.sin(2*math.pi*1130*t)*0.22) * math.exp(-t*26.0) * metallic_ring
    tail = lowpass([rng.uniform(-1,1)*math.exp(-(i/sr)*15.0) for i in range(n)], 0.22)
    for i in range(n): raw[i] += tail[i] * tail_gain
    return [math.tanh(x*1.15)*0.92 for x in raw]

def synth_click(freqs, dur=0.07, decay=90.0):
    n = int(sr * dur)
    out = [0.0] * n
    for i in range(n):
        t = i / sr
        v = sum(math.sin(2*math.pi*f*t)/(idx+1.5) for idx, f in enumerate(freqs))
        click = rng.uniform(-1,1) * math.exp(-t*600.0) * 0.8
        out[i] = (v*math.exp(-t*decay)*0.6 + click) * 0.8
    return out

def mix_at(base, overlay, offset_sec, gain=0.8):
    off = int(offset_sec*sr)
    for i, v in enumerate(overlay):
        if 0 <= off+i < len(base): base[off+i] += v * gain

def synth_tone(freq, dur, decay=8.0):
    return [math.sin(2*math.pi*freq*(i/sr)) * math.exp(-(i/sr)*decay) * 0.45 for i in range(int(sr*dur))]

wav_map = {
    "S_AR556": synth_shot(0.48, 1650, 105, 1.15, 0.55, 0.35),
    "S_SMG9": synth_shot(0.34, 2100, 95, 0.95, 0.40, 0.25),
    "S_P92": synth_shot(0.38, 1850, 120, 1.0, 0.45, 0.3),
    "S_AK762": synth_shot(0.58, 1250, 82, 1.45, 0.70, 0.42),
    "S_SR25": synth_shot(0.72, 1500, 72, 1.55, 0.85, 0.55),
    "S_VECTOR": synth_shot(0.26, 2400, 135, 0.85, 0.32, 0.20),
    "S_DryFire": synth_click([3400, 5200], 0.06),
    "S_Explosion": synth_shot(2.4, 320, 42, 1.8, 1.6, 0.2),
    "S_ExtractBeep": synth_click([980, 1480], 0.16, 22.0),
    "S_HitMarker": synth_click([1900, 2650], 0.055, 140.0),
    "S_KillConfirm": synth_click([1320, 1980, 2640], 0.22, 20.0),
    "S_Loot": lowpass([rng.uniform(-0.6,0.6)*math.exp(-(i/sr)*11.0) for i in range(int(sr*0.42))], 0.35),
}
rl = [0.0] * int(sr * 0.95)
mix_at(rl, synth_click([2600, 4100, 6300], 0.08), 0.04)
mix_at(rl, synth_click([1700, 2900, 4400], 0.10), 0.44)
mix_at(rl, synth_click([3100, 4800, 7100], 0.12), 0.70)
wav_map["S_Reload"] = rl

done_tone = [0.0] * int(sr * 0.9)
mix_at(done_tone, synth_tone(587.33, 0.28), 0.0, 1.0)
mix_at(done_tone, synth_tone(783.99, 0.32), 0.14, 1.0)
mix_at(done_tone, synth_tone(1046.5, 0.5), 0.28, 1.0)
wav_map["S_ExtractDone"] = done_tone

heal = [0.0] * int(sr * 0.6)
mix_at(heal, lowpass([rng.uniform(-0.5,0.5) for _ in range(int(sr*0.2))], 0.2), 0.0, 1.0)
mix_at(heal, synth_tone(880.0, 0.35), 0.18, 0.8)
wav_map["S_Heal"] = heal

for name, samples in wav_map.items():
    fpath = write_wav(name + ".wav", samples)
    t = unreal.AssetImportTask()
    t.filename = fpath
    t.destination_path = "/Game/Audio"
    t.destination_name = name
    t.replace_existing = True
    t.automated = True
    t.save = True
    asset_tools.import_asset_tasks([t])

aud_count = sum(1 for n in wav_map if el.does_asset_exist("/Game/Audio/" + n))
unreal.log(f"{TAG} audio imported: {aud_count}/{len(wav_map)}")
unreal.log(TAG + " ALL DONE OK")