# -*- coding: utf-8 -*-
"""在 UE Python 环境内生成 M1 材质资产（PBR/自发光）并合成战术枪声 WAV 导入为 SoundWave。
可重跑；所有资产写入工程 Content/Materials 与 Content/Audio。
运行方式：invoke_ue.ps1 调 UnrealEditor-Cmd.exe -run=pythonscript -script=<本文件>
"""
import math
import os
import random
import struct
import wave
import unreal

TAG = "GREYLINE_M1_ASSETS"
unreal.log(TAG + " start")

# ---------------- 1. 材质生成 ----------------
asset_tools = unreal.AssetToolsHelpers.get_asset_tools()
mat_lib = unreal.MaterialEditingLibrary
el = unreal.EditorAssetLibrary


def make_pbr_material(name, base_rgb, metallic=0.0, roughness=0.7, emissive_rgb=None, unlit=False, opacity=None):
    path = "/Game/Materials"
    full = f"{path}/{name}"
    if el.does_asset_exist(full):
        el.delete_asset(full)
    mat = asset_tools.create_asset(name, path, unreal.Material, unreal.MaterialFactoryNew())
    mat_lib.delete_all_material_expressions(mat) if hasattr(mat_lib, "delete_all_material_expressions") else None

    if unlit:
        try:
            mat.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
        except Exception:
            # UE 5.x 可能使用 shading_models 数组属性
            pass

    if emissive_rgb is not None or unlit:
        c = mat_lib.create_material_expression(mat, unreal.MaterialExpressionVectorParameter, -400, 0)
        col = unreal.LinearColor(*((emissive_rgb or base_rgb)), 1.0)
        c.set_editor_property("default_value", col)
        # 名称设为 Color 便于后续 C++ 动态改色
        c.set_editor_property("parameter_name", "EmissiveColor")
        mat_lib.connect_material_property(c, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
        # 若为普通受光材质，同时给个低基础色
        bc = mat_lib.create_material_expression(mat, unreal.MaterialExpressionConstant3Vector, -400, -180)
        bc.set_editor_property("constant", unreal.LinearColor(base_rgb[0], base_rgb[1], base_rgb[2], 1.0))
        if not unlit:
            mat_lib.connect_material_property(bc, "", unreal.MaterialProperty.MP_BASE_COLOR)
    else:
        bc = mat_lib.create_material_expression(mat, unreal.MaterialExpressionVectorParameter, -400, 0)
        bc.set_editor_property("parameter_name", "Color")
        bc.set_editor_property("default_value", unreal.LinearColor(base_rgb[0], base_rgb[1], base_rgb[2], 1.0))
        mat_lib.connect_material_property(bc, "", unreal.MaterialProperty.MP_BASE_COLOR)

    me = mat_lib.create_material_expression(mat, unreal.MaterialExpressionScalarParameter, -400, 180)
    me.set_editor_property("parameter_name", "Metallic")
    me.set_editor_property("default_value", metallic)
    mat_lib.connect_material_property(me, "", unreal.MaterialProperty.MP_METALLIC)

    re = mat_lib.create_material_expression(mat, unreal.MaterialExpressionScalarParameter, -400, 320)
    re.set_editor_property("parameter_name", "Roughness")
    re.set_editor_property("default_value", roughness)
    mat_lib.connect_material_property(re, "", unreal.MaterialProperty.MP_ROUGHNESS)

    if opacity is not None:
        try:
            mat.set_editor_property("blend_mode", unreal.BlendMode.BLEND_TRANSLUCENT)
            oe = mat_lib.create_material_expression(mat, unreal.MaterialExpressionScalarParameter, -400, 460)
            oe.set_editor_property("parameter_name", "Opacity")
            oe.set_editor_property("default_value", opacity)
            mat_lib.connect_material_property(oe, "", unreal.MaterialProperty.MP_OPACITY)
        except Exception as ex:
            unreal.log_warning(f"{TAG} opacity skipped: {ex}")

    try:
        mat_lib.recompile_material(mat)
    except Exception as ex:
        unreal.log_warning(f"{TAG} recompile warning {name}: {ex}")
    el.save_asset(full)
    unreal.log(f"{TAG} material saved {full}")
    return mat


try:
    make_pbr_material("M_GunMetal", (0.075, 0.078, 0.085), metallic=0.85, roughness=0.36)
    make_pbr_material("M_Polymer", (0.04, 0.042, 0.038), metallic=0.05, roughness=0.72)
    make_pbr_material("M_RailAccent", (0.36, 0.27, 0.16), metallic=0.15, roughness=0.56)
    make_pbr_material("M_RedDot", (0.2, 0.0, 0.0), emissive_rgb=(18.0, 0.6, 0.35), unlit=True, roughness=1.0)
    make_pbr_material("M_TargetBody", (0.58, 0.59, 0.58), metallic=0.0, roughness=0.85)
    make_pbr_material("M_TargetHead", (0.82, 0.22, 0.09), metallic=0.0, roughness=0.75)
    make_pbr_material("M_HitFlash", (0.3, 0.05, 0.02), emissive_rgb=(5.0, 0.7, 0.18), unlit=True, roughness=1.0)
    make_pbr_material("M_RangeFloor", (0.11, 0.115, 0.12), metallic=0.0, roughness=0.92)
    make_pbr_material("M_RangeWall", (0.24, 0.25, 0.26), metallic=0.0, roughness=0.88)
    make_pbr_material("M_RangeAccent", (0.72, 0.52, 0.06), metallic=0.1, roughness=0.65)
    make_pbr_material("M_DistSign", (0.07, 0.26, 0.65), metallic=0.1, roughness=0.5)
except Exception as ex:
    unreal.log_error(f"{TAG} material build failed: {ex}")
    raise

# ---------------- 2. 合成 WAV 枪声与机械音 ----------------
sr = 44100
out_dir = os.path.join(unreal.Paths.project_saved_dir(), "GenAudio").replace("\\", "/")
os.makedirs(out_dir, exist_ok=True)
rng = random.Random(20261227)


def clamp16(x):
    v = max(-0.99, min(0.99, x))
    return int(v * 32767.0)


def lowpass(samples, alpha):
    out = []
    prev = 0.0
    for s in samples:
        prev = prev + alpha * (s - prev)
        out.append(prev)
    return out


def write_wav(fname, samples):
    fpath = os.path.join(out_dir, fname)
    with wave.open(fpath, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(b"".join(struct.pack("<h", clamp16(x)) for x in samples))
    return fpath


def synth_shot(dur, crack_hz, body_hz, punch_gain, tail_gain, metallic_ring=0.0):
    n = int(sr * dur)
    raw = [0.0] * n
    # 1) 超音速爆音 crack（前 18ms 宽带冲击）
    crack_len = int(sr * 0.018)
    for i in range(crack_len):
        t = i / sr
        env = math.exp(-t * 260.0)
        raw[i] += (rng.uniform(-1.0, 1.0) * 0.75 + math.sin(2 * math.pi * crack_hz * t) * 0.55) * env * 1.4
    # 2) 低频膛压 punch（110->45Hz 下扫正弦）
    phase = 0.0
    for i in range(int(sr * 0.11)):
        t = i / sr
        freq = body_hz + 80.0 * math.exp(-t * 65.0)
        phase += 2 * math.pi * freq / sr
        env = math.exp(-t * 34.0)
        raw[i] += math.tanh(math.sin(phase) * 1.8) * env * punch_gain
    # 3) 金属腔体谐振尾音（距离感来源）
    for i in range(int(sr * 0.16)):
        t = i / sr
        env = math.exp(-t * 26.0)
        raw[i] += (math.sin(2 * math.pi * 640 * t) * 0.35 + math.sin(2 * math.pi * 1130 * t) * 0.22) * env * metallic_ring
    # 4) 中低频滤波噪声尾音
    noise_tail = [rng.uniform(-1, 1) * math.exp(-(i / sr) * 15.0) for i in range(n)]
    tail = lowpass(noise_tail, 0.22)
    for i in range(n):
        raw[i] += tail[i] * tail_gain
    # 5) 简单软限幅，保留爆发力不削顶
    return [math.tanh(x * 1.15) * 0.92 for x in raw]


def synth_click(freqs, dur=0.07):
    n = int(sr * dur)
    out = [0.0] * n
    for i in range(n):
        t = i / sr
        env = math.exp(-t * 90.0)
        v = 0.0
        for idx, f in enumerate(freqs):
            v += math.sin(2 * math.pi * f * t) / (idx + 1.5)
        click = rng.uniform(-1, 1) * math.exp(-t * 600.0) * 0.8
        out[i] = (v * env * 0.6 + click) * 0.8
    return out


def mix_at(base, overlay, offset_sec):
    off = int(offset_sec * sr)
    for i, v in enumerate(overlay):
        if 0 <= off + i < len(base):
            base[off + i] += v * 0.8


wav_map = {
    "S_AR556": synth_shot(0.48, 1650, 105, 1.15, 0.55, 0.35),
    "S_SMG9": synth_shot(0.34, 2100, 95, 0.95, 0.40, 0.25),
    "S_P92": synth_shot(0.38, 1850, 120, 1.0, 0.45, 0.3),
    "S_DryFire": synth_click([3400, 5200], 0.06),
}

# 换弹三段机械声：退弹匣 -> 上弹匣 -> 拍拉机柄
rl = [0.0] * int(sr * 0.95)
mix_at(rl, synth_click([2600, 4100, 6300], 0.08), 0.04)
mix_at(rl, synth_click([1700, 2900, 4400], 0.10), 0.44)
mix_at(rl, synth_click([3100, 4800, 7100], 0.12), 0.70)
wav_map["S_Reload"] = rl

for asset_name, samples in wav_map.items():
    fpath = write_wav(asset_name + ".wav", samples)
    task = unreal.AssetImportTask()
    task.filename = fpath
    task.destination_path = "/Game/Audio"
    task.destination_name = asset_name
    task.replace_existing = True
    task.automated = True
    task.save = True
    asset_tools.import_asset_tasks([task])
    imported = el.load_asset(f"/Game/Audio/{asset_name}")
    unreal.log(f"{TAG} audio {asset_name} imported={imported is not None}")

unreal.log(TAG + " ALL DONE OK")
