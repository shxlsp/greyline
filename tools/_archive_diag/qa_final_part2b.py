import sys, json, time, ctypes
sys.path.insert(0, r"C:\project\engine\greyline\tools")
import qa_lib as q
import win_util as wu

UE_PID = 56936
user32 = ctypes.windll.user32
kernel32 = ctypes.windll.kernel32

def rp(code):
    r = q.run_py(code)
    return json.loads(r) if isinstance(r, str) and r.strip().startswith(("{", "[")) else r

def set_ai_tick(on):
    return rp(f"""
import unreal
w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
ais = unreal.GameplayStatics.get_all_actors_of_class(w, unreal.GreylineEnemyAI)
for a in ais:
    a.set_actor_tick_enabled({str(on)})
{{"ai_count": len(ais), "tick_on": {str(on)}}}
""")

# 确认还活着，不在大厅就重开
st = rp("""
import unreal, asyncio
w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
p = unreal.GameplayStatics.get_player_pawn(w, 0)
if p.is_dead() or p.lobby_pre_raid:
    gm = unreal.GameplayStatics.get_game_mode(w)
    gm.open_main_map_lobby()
    await asyncio.sleep(4.5)
    w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
    hud = unreal.GameplayStatics.get_player_controller(w, 0).get_hud()
    hud.test_click_button("deploy", "")
    await asyncio.sleep(3.0)
set_ok = True
{"hp": 0, "ok": True}
""")
rp("""
import unreal, asyncio
w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
p = unreal.GameplayStatics.get_player_pawn(w, 0)
p.close_all_ui()
p.debug_teleport(0.0, -16500.0, 3452.0)
p.debug_set_yaw_pitch(90.0, -8.0)
await asyncio.sleep(0.4)
"ok"
""")
set_ai_tick(False)

res = {}
res["dmg"] = rp("""
import unreal
w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
p = unreal.GameplayStatics.get_player_pawn(w, 0)
h0 = p.get_health()
p.apply_raw_damage_for_test(30.0)
{"hp_before": h0, "hp_after": round(p.get_health(),1), "flash": round(p.damage_flash_timer, 2), "dmg_yaw": round(p.last_damage_dir_yaw,1)}
""")
q.shot("14_damage_direction")
print("DAMAGE:", res["dmg"], flush=True)

res["heal"] = rp("""
import unreal, asyncio
w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
p = unreal.GameplayStatics.get_player_pawn(w, 0)
uid = ""
t = p.rig_bag.export_text() + p.main_bag.export_text()
chunks = t.split("(Uid=")[1:]
for pref in ("I_MED_IFAK", "I_MED_FIRSTAID", "I_MED_ADV", "I_MED_BANDAGE"):
    for c in chunks:
        if 'ItemId="' + pref + '"' in c:
            uid = c.split(",",1)[0]
            break
    if uid: break
hp0 = round(p.get_health(), 1)
started = p.start_use_med_item_by_uid(uid) if uid else False
await asyncio.sleep(1.0)
{"uid_ok": bool(uid), "started": started, "hp_before": hp0}
""")
print("HEAL START:", res["heal"], flush=True)
q.shot("17_heal_in_progress")
time.sleep(5.0)
res["heal_after"] = rp("import unreal\nw=unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()\np=unreal.GameplayStatics.get_player_pawn(w,0)\nround(p.get_health(),1)")
print("HP AFTER HEAL:", res["heal_after"], flush=True)

def force_foreground(hwnd):
    cur_tid = kernel32.GetCurrentThreadId()
    fg_hwnd = user32.GetForegroundWindow()
    fg_tid = user32.GetWindowThreadProcessId(fg_hwnd, None)
    user32.AttachThreadInput(cur_tid, fg_tid, True)
    user32.ShowWindow(hwnd, 9)
    user32.BringWindowToTop(hwnd)
    user32.SetForegroundWindow(hwnd)
    user32.SetActiveWindow(hwnd)
    user32.SetFocus(hwnd)
    user32.AttachThreadInput(cur_tid, fg_tid, False)

class KEYBDINPUT(ctypes.Structure):
    _fields_ = [("wVk", ctypes.c_ushort), ("wScan", ctypes.c_ushort), ("dwFlags", ctypes.c_ulong), ("time", ctypes.c_ulong), ("dwExtraInfo", ctypes.c_void_p)]
class INPUT_UNION(ctypes.Union):
    _fields_ = [("ki", KEYBDINPUT), ("pad", ctypes.c_byte * 24)]
class INPUT(ctypes.Structure):
    _fields_ = [("type", ctypes.c_ulong), ("u", INPUT_UNION)]

def send_key(vk, up=False):
    inp = INPUT()
    inp.type = 1
    inp.u.ki.wVk = vk
    inp.u.ki.dwFlags = 2 if up else 0
    user32.SendInput(1, ctypes.byref(inp), ctypes.sizeof(INPUT))

wins = [w for w in wu.enum_top_windows(UE_PID) if "预览" in w["title"]]
mob = {}
if wins:
    hwnd = wins[0]["hwnd"]
    rp("""
import unreal, asyncio
w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
p = unreal.GameplayStatics.get_player_pawn(w, 0)
p.close_all_ui()
p.debug_teleport(14800.0, 9000.0, 120.0)
p.debug_set_yaw_pitch(-90.0, 0.0)
await asyncio.sleep(0.5)
"pos reset"
""")
    force_foreground(hwnd)
    time.sleep(0.5)
    mob["fg_ok"] = (user32.GetForegroundWindow() == hwnd)

    send_key(0x57)
    time.sleep(0.9)
    mob["walk_speed"] = rp("import unreal\nw=unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()\np=unreal.GameplayStatics.get_player_pawn(w,0)\nround(p.get_velocity().size(),1)")
    send_key(0xA0)
    time.sleep(1.1)
    mob["sprint_speed"] = rp("import unreal\nw=unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()\np=unreal.GameplayStatics.get_player_pawn(w,0)\nround(p.get_velocity().size(),1)")
    send_key(0x43)
    time.sleep(0.05)
    send_key(0x43, True)
    time.sleep(0.3)
    mob["slide_state"] = rp("""
import unreal
w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
p = unreal.GameplayStatics.get_player_pawn(w, 0)
s1 = getattr(p, "is_sliding", None)
s2 = getattr(p, "b_is_sliding", None)
cc = p.get_component_by_class(unreal.CapsuleComponent)
hh = cc.get_unscaled_capsule_half_height() if cc else -1
{"is_sliding_a": s1, "is_sliding_b": s2, "capsule_half_h": round(hh,1), "speed": round(p.get_velocity().size(),1), "z": round(p.get_actor_location().z,1)}
""")
    q.shot("18_slide_apex")
    time.sleep(0.2)
    send_key(0x20)
    time.sleep(0.05)
    send_key(0x20, True)
    time.sleep(0.25)
    mob["after_slide_jump"] = rp("""
import unreal
w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
p = unreal.GameplayStatics.get_player_pawn(w, 0)
{"is_sliding": getattr(p, "is_sliding", getattr(p, "b_is_sliding", None)), "vel_z": round(p.get_velocity().z,1), "z": round(p.get_actor_location().z,1)}
""")
    send_key(0x57, True)
    send_key(0xA0, True)
    time.sleep(0.8)
    class MOUSEINPUT(ctypes.Structure):
        _fields_ = [("dx", ctypes.c_long), ("dy", ctypes.c_long), ("mouseData", ctypes.c_ulong), ("dwFlags", ctypes.c_ulong), ("time", ctypes.c_ulong), ("dwExtraInfo", ctypes.c_void_p)]
    class MIU(ctypes.Union):
        _fields_ = [("mi", MOUSEINPUT), ("pad", ctypes.c_byte * 24)]
    class MINP(ctypes.Structure):
        _fields_ = [("type", ctypes.c_ulong), ("u", MIU)]
    mi = MINP(); mi.type = 0; mi.u.mi.dwFlags = 0x0008
    user32.SendInput(1, ctypes.byref(mi), ctypes.sizeof(MINP))
    time.sleep(0.9)
    mob["real_rmb_ads_alpha"] = rp("import unreal\nw=unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()\np=unreal.GameplayStatics.get_player_pawn(w,0)\nround(p.debug_get_ads_alpha(),3)")
    mi2 = MINP(); mi2.type = 0; mi2.u.mi.dwFlags = 0x0010
    user32.SendInput(1, ctypes.byref(mi2), ctypes.sizeof(MINP))
    print("MOBILITY:", mob, flush=True)
res["mobility"] = mob

res["skills_nade"] = rp("""
import unreal, asyncio
w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
p = unreal.GameplayStatics.get_player_pawn(w, 0)
p.close_all_ui()
p.debug_teleport(8000.0, -6000.0, 130.0)
p.debug_set_yaw_pitch(90.0, -3.0)
await asyncio.sleep(0.5)
s1 = p.cast_skill1()
s2 = p.cast_skill2()
await asyncio.sleep(3.0)
smokes = []
for a in unreal.GameplayStatics.get_all_actors_of_class(w, unreal.Actor):
    cn = a.get_class().get_name()
    if "Smoke" in cn or "Puff" in cn or "Grenade" in cn:
        smokes.append((cn, a.get_name()))
g0 = p.grenade_count
n0 = p.throw_frag_grenade()
await asyncio.sleep(0.2)
g1 = p.grenade_count
{"skill1_ok": s1, "skill1_cd": round(p.get_skill1_cd_remaining(),1), "boost_timer": round(p.boost_timer,1),
 "skill2_ok": s2, "skill2_cd": round(p.get_skill2_cd_remaining(),1),
 "smoke_or_grenade_actors": smokes[:10], "nade_g0": g0, "nade_ret": n0, "nade_g1": g1}
""")
print("SKILLS & NADE:", res["skills_nade"], flush=True)
time.sleep(0.8)
q.shot("19_skill_smoke_and_nade")

with open(r"C:\project\engine\greyline\reports\qa_final_part2.json", "w", encoding="utf-8") as f:
    json.dump(res, f, ensure_ascii=False, indent=2)
print("PART2_DONE", flush=True)
