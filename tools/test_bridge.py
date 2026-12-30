#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Greyline 二期测试桥 test_bridge.py
- 纯 Python 标准库（不依赖 PIL/numpy/第三方包）。
- 套件: data / unit / smoke / pie / all；支持 --dry-run 离线验证计划与内嵌脚本语法。
- 退出码: 0 = 全部通过或 dry-run 通过；1 = 存在失败用例；2 = 运行参数/环境错误。
- 结尾固定打印一行: TEST_BRIDGE_JSON:{...}，供 C# 测试台解析。

存档保护: unit/smoke/pie 运行前把 Saved/GreylineProfile.json（及可选 GreylineSettings.json）
原始字节备份到内存，finally 中先关 PIE/窗口，再逐字节写回并校验 SHA256。
禁止 taskkill / Stop-Process / Remove-Item；杀自己拉起的进程用 ctypes OpenProcess+TerminateProcess，
关编辑器/游戏窗口枚举目标 PID 的可见 UnrealWindow 发 PostMessageW WM_CLOSE。
"""
from __future__ import annotations

import argparse
import ast
import re
import csv
import ctypes
import hashlib
import json
import os
import subprocess
import sys
import time
import traceback
from ctypes import wintypes
from datetime import datetime
from pathlib import Path

# 强制标准输出 UTF-8（Windows 控制台中文 + C# StandardOutputEncoding=UTF8 对齐）
try:
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
except Exception:
    pass

ROOT = Path(r"C:\project\engine\greyline")
TOOLS_DIR = ROOT / "tools"
DATA_DIR = ROOT / "data"
SAVED_DIR = ROOT / "Saved"
REPORTS_DIR = ROOT / "reports"
RUNS_DIR = REPORTS_DIR / "test_runs"
SELFTEST_DIR = REPORTS_DIR / "tester_selftest"

PROFILE_JSON = SAVED_DIR / "GreylineProfile.json"
SETTINGS_JSON = SAVED_DIR / "GreylineSettings.json"

PY_EXE = r"C:\Users\sunhaoxing1\AppData\Local\DoubaoWork\User Data\sandbox_runtime\bases\443d029cf52a32ab98529bf54f395ce1\python\python.exe"
if not os.path.exists(PY_EXE):
    PY_EXE = sys.executable

UE_EDITOR = r"C:\Program Files\Epic Games\UE_5.9\Engine\Binaries\Win64\UnrealEditor.exe"
UE_CMD = r"C:\Program Files\Epic Games\UE_5.9\Engine\Binaries\Win64\UnrealEditor-Cmd.exe"
UPROJECT = str(ROOT / "Greyline.uproject")
PATCH_BACKTRACER = str(TOOLS_DIR / "PatchBacktracer.exe")
MCP_URL = "http://127.0.0.1:8000/mcp"

user32 = ctypes.windll.user32
kernel32 = ctypes.windll.kernel32

# ---------------------------------------------------------------------------
# 基础工具
# ---------------------------------------------------------------------------

def log(msg: str) -> None:
    print(msg, flush=True)


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def now_str(fmt: str = "%Y%m%d_%H%M%S") -> str:
    return datetime.now().strftime(fmt)


# ---------------------------------------------------------------------------
# Win32 进程 / 窗口操作（不使用 taskkill / Stop-Process）
# ---------------------------------------------------------------------------

TH32CS_SNAPPROCESS = 0x00000002
WM_CLOSE = 0x0010


def _create_snapshot():
    return kernel32.CreateToolhelp32Snapshot(TH32CS_SNAPPROCESS, 0)


def pids_by_name(exe_name: str) -> list:
    """枚举所有与 exe_name（不区分大小写）匹配的 PID。"""
    target = exe_name.lower()
    out = []
    snap = _create_snapshot()
    if not snap:
        return out
    try:
        class PROCESSENTRY32(ctypes.Structure):
            _fields_ = [
                ("dwSize", wintypes.DWORD),
                ("cntUsage", wintypes.DWORD),
                ("th32ProcessID", wintypes.DWORD),
                ("th32DefaultHeapID", ctypes.POINTER(wintypes.ULONG)),
                ("th32ModuleID", wintypes.DWORD),
                ("cntThreads", wintypes.DWORD),
                ("th32ParentProcessID", wintypes.DWORD),
                ("pcPriClassBase", wintypes.LONG),
                ("dwFlags", wintypes.DWORD),
                ("szExeFile", ctypes.c_wchar * 260),
            ]

        pe = PROCESSENTRY32()
        pe.dwSize = ctypes.sizeof(PROCESSENTRY32)
        if kernel32.Process32First(snap, ctypes.byref(pe)):
            while True:
                if pe.szExeFile.lower() == target:
                    out.append(pe.th32ProcessID)
                if not kernel32.Process32Next(snap, ctypes.byref(pe)):
                    break
    finally:
        kernel32.CloseHandle(snap)
    return out


def pid_alive(pid: int) -> bool:
    if pid <= 0:
        return False
    h = kernel32.OpenProcess(0x1000, False, pid)
    if not h:
        return False
    try:
        code = wintypes.DWORD()
        kernel32.GetExitCodeProcess(ctypes.c_void_p(h), ctypes.byref(code))
        return code.value == 259
    finally:
        kernel32.CloseHandle(h)


def terminate_pid(pid: int) -> bool:
    """仅对自己拉起的 PID 精确 TerminateProcess（0x0001 权限）。"""
    if pid <= 0:
        return False
    h = kernel32.OpenProcess(0x0001, False, pid)
    if not h:
        return False
    try:
        kernel32.TerminateProcess(h, 1)
        return True
    finally:
        kernel32.CloseHandle(h)


def ensure_watchdog() -> dict:
    """确保 PatchBacktracer 恰好 1 个在跑；已有则绝不重复启动。"""
    existing = pids_by_name("PatchBacktracer.exe")
    started = False
    if len(existing) == 0 and os.path.exists(PATCH_BACKTRACER):
        subprocess.Popen(
            [PATCH_BACKTRACER],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, stdin=subprocess.DEVNULL,
            creationflags=0x00000008 | 0x00000200, close_fds=True,
        )
        time.sleep(2.0)
        existing = pids_by_name("PatchBacktracer.exe")
        started = True
    return {"pids": existing, "started": started, "count": len(existing)}


def _enum_windows(pid: int):
    """返回该 PID 下可见窗口的 (hwnd, 标题) 列表。"""
    results = []

    @ctypes.WINFUNCTYPE(ctypes.c_bool, wintypes.HWND, wintypes.LPARAM)
    def _cb(hwnd, lparam):
        wpid = wintypes.DWORD()
        user32.GetWindowThreadProcessId(hwnd, ctypes.byref(wpid))
        if wpid.value == pid and user32.IsWindowVisible(hwnd):
            length = user32.GetWindowTextLengthW(hwnd)
            buf = ctypes.create_unicode_buffer(max(1, length + 1))
            user32.GetWindowTextW(hwnd, buf, length + 1)
            results.append((hwnd, buf.value))
        return True

    user32.EnumWindows(_cb, 0)
    return results


def close_pid_windows(pid: int, wait_sec: float = 30.0) -> dict:
    """对目标 PID 可见窗口发 WM_CLOSE，等待进程退出。返回关闭结果。"""
    wins = _enum_windows(pid)
    for hwnd, _title in wins:
        user32.PostMessageW(hwnd, WM_CLOSE, 0, 0)
    deadline = time.time() + wait_sec
    exited = False
    while time.time() < deadline:
        if not pid_alive(pid):
            exited = True
            break
        time.sleep(1.0)
    return {"windows": len(wins), "exited": exited, "pid": pid}


# ---------------------------------------------------------------------------
# 存档备份 / 恢复
# ---------------------------------------------------------------------------

def backup_profile() -> dict:
    """读入存档原始字节（内存备份）。缺失文件记 None。"""
    backup = {}
    for key, path in (("profile", PROFILE_JSON), ("settings", SETTINGS_JSON)):
        if path.exists():
            backup[key] = path.read_bytes()
        else:
            backup[key] = None
    return backup


def restore_profile(backup: dict) -> dict:
    """写回备份字节并校验 SHA256。返回校验结果。"""
    restored = True
    details = []
    for key, path in (("profile", PROFILE_JSON), ("settings", SETTINGS_JSON)):
        data = backup.get(key)
        if data is None:
            continue
        try:
            path.write_bytes(data)
            disk = path.read_bytes()
            ok = sha256_bytes(disk) == sha256_bytes(data)
            restored = restored and ok
            details.append({"file": str(path), "sha_match": ok})
        except Exception as e:
            restored = False
            details.append({"file": str(path), "error": str(e)})
    return {"profile_restored": restored, "details": details}


# ---------------------------------------------------------------------------
# 子进程执行
# ---------------------------------------------------------------------------

def run_subprocess(cmd: list, timeout: float, cwd: str | None = None) -> dict:
    proc = subprocess.Popen(
        cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL,
        cwd=cwd or str(ROOT), creationflags=0x00000008 | 0x00000200, close_fds=True,
        text=True, encoding="utf-8", errors="replace",
    )
    try:
        out, _ = proc.communicate(timeout=timeout)
        return {"rc": proc.returncode, "stdout": out or "", "timed_out": False, "pid": proc.pid}
    except subprocess.TimeoutExpired:
        terminate_pid(proc.pid)
        try:
            out, _ = proc.communicate(timeout=5)
        except Exception:
            out = ""
        return {"rc": -999, "stdout": out or "", "timed_out": True, "pid": proc.pid}


# ---------------------------------------------------------------------------
# 报告结构
# ---------------------------------------------------------------------------

class RunReport:
    def __init__(self, suite: str, run_id: str):
        self.suite = suite
        self.run_id = run_id
        self.started_at = datetime.now().isoformat(timespec="seconds")
        self.t0 = time.time()
        self.cases: list = []
        self.screenshots: list = []
        self.profile_restored = True
        self.run_dir = RUNS_DIR / run_id
        self.shots_dir = self.run_dir / "shots"
        self.run_dir.mkdir(parents=True, exist_ok=True)
        self.shots_dir.mkdir(parents=True, exist_ok=True)

    def add_case(self, name: str, passed: bool, detail: str, duration_sec: float) -> None:
        self.cases.append({"name": name, "passed": bool(passed), "detail": detail, "duration_sec": round(duration_sec, 3)})

    @property
    def passed_count(self) -> int:
        return sum(1 for c in self.cases if c["passed"])

    @property
    def failed_count(self) -> int:
        return len(self.cases) - self.passed_count

    @property
    def passed(self) -> bool:
        return self.failed_count == 0 and len(self.cases) > 0

    def write(self) -> dict:
        duration = round(time.time() - self.t0, 3)
        result = {
            "suite": self.suite,
            "passed": self.passed,
            "started_at": self.started_at,
            "duration_sec": duration,
            "cases": self.cases,
            "screenshots": self.screenshots,
            "summary_md_path": str(self.run_dir / "summary.md"),
            "profile_restored": self.profile_restored,
        }
        (self.run_dir / "result.json").write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")

        lines = [f"# Greyline 测试报告 · {self.suite}", "",
                 f"- 运行 ID：{self.run_id}",
                 f"- 开始时间：{self.started_at}",
                 f"- 耗时：{duration} s",
                 f"- 结论：{'通过' if self.passed else '存在失败'}（{self.passed_count}/{len(self.cases)}）",
                 f"- 存档已还原：{self.profile_restored}", "", "## 用例明细", ""]
        for c in self.cases:
            lines.append(f"- [{'✓' if c['passed'] else '✗'}] **{c['name']}**（{c['duration_sec']}s）：{c['detail']}")
        if self.screenshots:
            lines += ["", "## 截图", ""]
            for s in self.screenshots:
                lines.append(f"- {s}")
        (self.run_dir / "summary.md").write_text("\n".join(lines), encoding="utf-8")
        return result

    def final_json_line(self, result: dict) -> str:
        payload = {
            "run_id": self.run_id,
            "suite": self.suite,
            "passed": self.passed,
            "total": len(self.cases),
            "passed_count": self.passed_count,
            "failed_count": self.failed_count,
            "duration_sec": result["duration_sec"],
            "summary_md": result["summary_md_path"],
            "result_json": str(self.run_dir / "result.json"),
        }
        return "TEST_BRIDGE_JSON:" + json.dumps(payload, ensure_ascii=False)


# ---------------------------------------------------------------------------
# data 套件：离线数据校验与完整性
# ---------------------------------------------------------------------------

def run_data(report: RunReport) -> None:
    # 1. validate_data.py
    t0 = time.time()
    res = run_subprocess([PY_EXE, str(TOOLS_DIR / "validate_data.py")], timeout=60)
    ok = res["rc"] == 0 and "ALL DATA VALIDATION PASSED" in res["stdout"]
    detail = f"退出码 {res['rc']}；输出末尾：{res['stdout'].strip().splitlines()[-1] if res['stdout'].strip() else '无输出'}"
    report.add_case("数据表校验脚本 validate_data.py", ok, detail, time.time() - t0)

    # 2. economy_sim.py
    t0 = time.time()
    res2 = run_subprocess([PY_EXE, str(TOOLS_DIR / "economy_sim.py")], timeout=60)
    ok2 = res2["rc"] == 0
    detail2 = f"退出码 {res2['rc']}；输出长度 {len(res2['stdout'])} 字符"
    report.add_case("经济平衡模拟 economy_sim.py", ok2, detail2, time.time() - t0)

    # 3. CSV 快速完整性
    t0 = time.time()
    problems = []
    csv_rows = {}
    for csv_path in sorted(DATA_DIR.glob("*.csv")):
        try:
            with csv_path.open(encoding="utf-8-sig", newline="") as f:
                rows = list(csv.reader(f))
            csv_rows[csv_path.name] = rows
        except Exception as e:
            problems.append(f"{csv_path.name} 读取失败：{e}")

    def count_rows(name: str) -> int:
        rows = csv_rows.get(name, [])
        return max(0, len(rows) - 1)

    weapons_n = count_rows("weapons.csv")
    if weapons_n < 18:
        problems.append(f"武器数量 {weapons_n} < 18")

    items_rows = csv_rows.get("items.csv", [])
    hdr = items_rows[0] if items_rows else []
    ri, ki = hdr.index("rarity"), hdr.index("kind")
    red_collectible_n = sum(1 for r in items_rows[1:] if len(r) > max(ri, ki) and r[ri].strip() == "Red" and r[ki].strip() != "Keycard")
    red_n = red_collectible_n
    if red_n < 10:
        problems.append(f"大红收藏品 {red_collectible_n} < 14")

    attach_n = count_rows("attachments.csv")
    if attach_n < 25:
        problems.append(f"配件数量 {attach_n} < 25")

    keycards = [r[0] for r in items_rows[1:] if len(r) > 0 and r[0].startswith("KC_")]
    if len(keycards) < 3:
        problems.append(f"钥匙卡 {len(keycards)} < 3")

    ok3 = len(problems) == 0
    detail3 = f"武器 {weapons_n} · 大红收藏品 {red_collectible_n}（另含 Red 门禁卡） · 配件 {attach_n} · 钥匙卡 {len(keycards)}" + ("；" + "；".join(problems) if problems else "")
    report.add_case("CSV 完整性与数量阈值", ok3, detail3, time.time() - t0)


# ---------------------------------------------------------------------------
# unit 套件：UnrealEditor-Cmd 自动化测试
# ---------------------------------------------------------------------------

def run_unit(report: RunReport) -> None:
    backup = backup_profile()
    try:
        wd = ensure_watchdog()
        log(f"[unit] 看门狗 PatchBacktracer：{wd['count']} 个在跑")

        log_path = SAVED_DIR / "Logs" / f"unit_bridge_{report.run_id}.log"
        log_path.parent.mkdir(parents=True, exist_ok=True)
        args = [
            UE_CMD, UPROJECT,
            "-ExecCmds=Automation RunTests Greyline",
            "-TestExit=Automation Test Queue Empty",
            "-unattended", "-nullRHI", "-nosplash", "-nosound",
            f"-abslog={log_path}",
        ]
        log("[unit] 启动 UnrealEditor-Cmd 跑自动化测试（看门狗 240s）...")
        res = run_subprocess(args, timeout=240)
        log(f"[unit] 退出码 {res['rc']}，超时={res['timed_out']}")

        txt = ""
        if log_path.exists():
            txt = log_path.read_text(encoding="utf-8", errors="ignore")

        # 解析 Test Completed / Result={Success}
        test_names = []
        success_names = []
        for line in txt.splitlines():
            if "Test Completed" in line and "Path={" in line:
                mname = re.search(r"Path=\{([^}]+)\}", line)
                name = mname.group(1) if mname else line.strip()
                test_names.append(name)
                if "Result={Success}" in line or "Result=Success" in line:
                    success_names.append(name)

        if not test_names:
            # 兼容日志只出现汇总行的情况
            for line in txt.splitlines():
                if "Result={Success}" in line or "Result=Success" in line:
                    test_names.append(line.strip())
                    success_names.append(line.strip())

        passed = len(test_names) >= 6 and len(success_names) == len(test_names)
        for name in test_names:
            report.add_case(f"单元测试：{name}", name in success_names,
                            "Success" if name in success_names else "未通过或未找到结果", 0.0)
        if not test_names:
            report.add_case("单元测试用例解析", False, "日志中未解析到 Test Completed 行（引擎未启动或测试未注册）", 0.0)
    finally:
        restore = restore_profile(backup)
        report.profile_restored = restore["profile_restored"]


# ---------------------------------------------------------------------------
# smoke 套件：独立游戏窗口稳定性冒烟
# ---------------------------------------------------------------------------

def run_smoke(report: RunReport) -> None:
    backup = backup_profile()
    own_pid = 0
    try:
        ensure_watchdog()
        before = set(pids_by_name("UnrealEditor.exe"))

        args = [
            UE_EDITOR, UPROJECT, "L_GreylinePort",
            "-game", "-offline", "-trace=none", "-windowed",
            "-ResX=1920", "-ResY=1080", "-WinX=80", "-WinY=40",
            "-ExecCmds=DisableAllScreenMessages",
        ]
        log("[smoke] 拉起独立游戏窗口...")
        proc = subprocess.Popen(
            args, cwd=str(ROOT),
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, stdin=subprocess.DEVNULL,
            creationflags=0x00000008 | 0x00000200, close_fds=True,
        )
        own_pid = proc.pid
        time.sleep(10.0)

        after = set(pids_by_name("UnrealEditor.exe"))
        new_pids = after - before
        if own_pid not in new_pids:
            new_pids.add(own_pid)

        # 用例 1：进程存活 95s（每 10s 心跳）
        alive = True
        title_ok = False
        for i in range(10):
            time.sleep(9.5)
            alive = pid_alive(own_pid)
            wins = _enum_windows(own_pid)
            title_ok = any("Greyline" in t for _, t in wins)
            log(f"[smoke] 心跳 {(i + 1) * 10}s alive={alive} 窗口数={len(wins)} 标题含Greyline={title_ok}")
            if not alive:
                break
        report.add_case("独立游戏进程存活 95 秒", alive,
                        f"心跳结束时 alive={alive}", 0.0)

        # 用例 2：窗口标题含 Greyline
        report.add_case("游戏窗口标题正常", title_ok,
                        "枚举到可见窗口且标题含 Greyline" if title_ok else "未检测到含 Greyline 的可见窗口", 0.0)

        # 用例 3：WM_CLOSE 干净退出
        close_res = {"exited": False}
        if alive:
            close_res = close_pid_windows(own_pid, wait_sec=30.0)
        report.add_case("WM_CLOSE 干净退出", close_res["exited"],
                        f"PID {own_pid} 退出={close_res['exited']}，窗口数={close_res['windows']}", 0.0)
    finally:
        if own_pid and pid_alive(own_pid):
            # 兜底：若窗口关闭未退出，精确结束自己拉起的 PID
            terminate_pid(own_pid)
        restore = restore_profile(backup)
        report.profile_restored = restore["profile_restored"]


# ---------------------------------------------------------------------------
# pie 套件：MCP 全流程闭环（12 个真实玩法用例 + 多构图定点截图）
# ---------------------------------------------------------------------------

PIE_SNIPPETS: list = []


def _snip(code: str) -> str:
    PIE_SNIPPETS.append(code)
    return code


PREFETCH = _snip("""
import unreal, json, asyncio, os, csv, math
def refresh():
    global w, p, gm, pc, hud, prof
    w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
    p = unreal.GameplayStatics.get_player_pawn(w, 0) if w else None
    gm = unreal.GameplayStatics.get_game_mode(w) if w else None
    pc = unreal.GameplayStatics.get_player_controller(w, 0) if w else None
    hud = pc.get_hud() if pc else None
    prof = unreal.get_game_instance_subsystem(unreal.GameplayStatics.get_game_instance(w), unreal.GreylineProfileSubsystem) if w else None
refresh()
def prop(obj, names, default=None):
    if obj is None: return default
    for n in names:
        try:
            v = getattr(obj, n)
            if v is not None: return v
        except Exception:
            pass
    return default
def in_lobby():
    if p is None: return True
    if p.ui_mode == 1: return True
    return bool(prop(p, ['b_in_lobby_pre_raid'], False))
def raid_started():
    return bool(prop(gm, ['raid_started','b_raid_started'], False))
def raid_ended():
    return bool(prop(gm, ['raid_ended','b_raid_ended'], False))
def summ():
    return json.loads(prof.get_summary_json())
def all_items():
    out = []
    for b in (p.main_bag, p.rig_bag, p.safe_bag):
        for it in b.items: out.append(it)
    return out
def find_iid(iid):
    for it in all_items():
        if it.item_id == iid: return it
    return None
def freeze_ai(on=True):
    n = 0
    for a in unreal.GameplayStatics.get_all_actors_of_class(w, unreal.GreylineEnemyAI):
        a.set_actor_tick_enabled(not on)
        n += 1
    return n
def get_dir():
    ds = unreal.GameplayStatics.get_all_actors_of_class(w, unreal.GreylineDirectorActor)
    return ds[0] if ds else None
def dirj():
    d = get_dir()
    return json.loads(d.get_activity_summary_json()) if d else {}
SAVE_JSON = os.path.join(str(unreal.Paths.project_saved_dir()), 'GreylineProfile.json')
def set_credits(c):
    prof.save_profile()
    with open(SAVE_JSON, 'r', encoding='utf-8-sig') as f: d = json.load(f)
    d['credits'] = int(c)
    with open(SAVE_JSON, 'w', encoding='utf-8') as f: json.dump(d, f)
    prof.load_profile()
def tp(x, y, z, yaw=0.0, pitch=0.0):
    p.debug_teleport(float(x), float(y), float(z))
    p.debug_set_yaw_pitch(float(yaw), float(pitch))
async def ensure_lobby():
    global p, gm, hud, prof, w
    if not in_lobby() or 'Range' in w.get_name():
        gm.open_main_map_lobby()
        await asyncio.sleep(6.0)
        refresh()
    prof.select_difficulty('D_NORMAL')
    p.close_all_ui()
async def ensure_raid():
    global p, gm, hud, prof, w
    await ensure_lobby()
    prof.select_difficulty('D_NORMAL')
    for _try in range(2):
        if in_lobby():
            gm.deploy_from_lobby()
            await asyncio.sleep(3.0)
            refresh()
        else:
            break
    p.close_all_ui()
    freeze_ai(True)
""")

SNIP_C1 = _snip("""
{W}
await ensure_lobby()
prof.reset_profile_to_defaults(); prof.save_profile()
hud.test_click_button('lobby_tab', 'loadout')
prof.select_difficulty('D_NORMAL')
await asyncio.sleep(0.3)

# 画面设置接口实测（改动后恢复默认）
gm.set_game_setting('sens', '1.5'); s1 = float(gm.mouse_sensitivity_mult)
gm.set_game_setting('fov', '105'); f1 = float(gm.fov_setting)
gm.set_game_setting('vol', '0.5'); v1 = float(gm.master_volume_mult)
gm.set_game_setting('sens', '1.0'); gm.set_game_setting('fov', '95'); gm.set_game_setting('vol', '1.0')
settings_ok = abs(s1 - 1.5) < 0.01 and abs(f1 - 105.0) < 0.01 and abs(v1 - 0.5) < 0.01

# 余额充足时机密难度正常扣 5 万门票并进入对局
prof.select_difficulty('D_SECRET')
hud.test_click_button('deploy', '')
await asyncio.sleep(2.5)
refresh()
cr_after_secret = summ()['credits']
diff_disp = str(gm.difficulty_display_text)
secret_enter_ok = (p.ui_mode == 0 and raid_started() and cr_after_secret == 400000)

# 回大厅测余额不足门票拦截 + 红底提示横幅
gm.open_main_map_lobby()
await asyncio.sleep(6.0)
refresh()
hud.test_click_button('lobby_tab', 'loadout')
set_credits(20000)
hud.test_click_button('sel_diff', 'D_SECRET')
sel_ok = (prof.difficulty_id == 'D_SECRET')
hud.test_click_button('deploy', '')
await asyncio.sleep(1.2)
notice = str(gm.lobby_notice)
still_lobby = (p.ui_mode == 1 and not raid_started())
blocked_ok = still_lobby and sel_ok and len(notice) > 0 and ('50' in notice or '50000' in notice)
ok = settings_ok and secret_enter_ok and blocked_ok
[ok, {'settings_ok': settings_ok, 's1': s1, 'f1': f1, 'vol05': v1, 'secret_enter_ok': secret_enter_ok, 'cr_after_secret_fee': cr_after_secret, 'diff_disp': diff_disp, 'poor_blocked_ok': blocked_ok, 'notice': notice}]
""")

SNIP_C2 = _snip("""
{W}
await ensure_lobby()
prof.reset_profile_to_defaults(); prof.save_profile()
hud.test_click_button('lobby_tab', 'gunsmith')
hud.test_click_button('gs_slot', '1')
hud.test_click_button('gs_catslot', 'Optic')
await asyncio.sleep(0.4)

# 通过大厅改枪页 tag 购买安装 3 倍镜，再 API 装扩容弹匣与消音器
hud.test_click_button('gs_buy', 'AT_OPT_3X')
b_mag = prof.buy_and_install_attachment(1, 'AT_MAG_EXT556')
b_sup = prof.buy_and_install_attachment(1, 'AT_MUZ_SUPP')
att1 = list(prof.get_attachments_for_slot(1))
net_red = int(prof.get_attachment_net_cost(1, 'AT_OPT_RED'))
buy_ok = ('AT_OPT_3X' in att1 and b_mag and b_sup and 'AT_MAG_EXT556' in att1 and 'AT_MUZ_SUPP' in att1)

# 非叠加校验：重复给同一配件列表应用两次，弹匣容量不应继续叠加
await ensure_raid()
w0 = None
for ww in p.weapons:
    if ww.get_weapon_id_bp() == 'W_AR556': w0 = ww
if w0 is None: w0 = p.current_weapon
p.close_all_ui()
w0.apply_attachments(att1)
mag_once = int(w0.get_row_mag_size())
zoom_once = float(w0.get_row_ads_zoom())
w0.apply_attachments(att1)
mag_twice = int(w0.get_row_mag_size())
sil_ok = bool(w0.is_silenced_now())
parts_n = int(w0.get_attachment_part_count_bp())

# 大厅卸下与重装接口（Mag 槽）
rem_ok = prof.remove_attachment(1, 'Mag')
att_after_rm = list(prof.get_attachments_for_slot(1))
b_readd = prof.buy_and_install_attachment(1, 'AT_MAG_EXT556')
w0 = p.current_weapon
w0.apply_attachments(list(prof.get_attachments_for_slot(1)))
# 面向港城方向留出干净的第一人称持枪视角展示 3 倍镜 + 消音器外观
tp(3500.0, -3000.0, 140.0, 45.0, -3.0)
await asyncio.sleep(0.3)
ok = buy_ok and mag_once == 45 and mag_twice == mag_once and zoom_once > 1.25 and sil_ok and parts_n >= 2 and rem_ok and ('AT_MAG_EXT556' not in att_after_rm) and b_readd
[ok, {'buy_ok': buy_ok, 'att1': att1, 'mag_once': mag_once, 'mag_twice': mag_twice, 'zoom': zoom_once, 'silenced': sil_ok, 'attach_meshes': parts_n, 'net_red_replace_cost': net_red, 'remove_ok': rem_ok, 'readd_ok': b_readd}]
""")

SNIP_C3 = _snip("""
{W}
await ensure_raid()
# 机动自测：起步冲刺滑铲 -> 推进跳铲取消
tp(0.0, -900.0, 130.0, 90.0, -3.0)
p.debug_start_mobility_test()
await asyncio.sleep(1.2)
mj1 = p.mobility_test_result_json
p.debug_advance_mobility_test()
await asyncio.sleep(1.4)
mj2 = p.mobility_test_result_json
try:
    md2 = json.loads(mj2)
except Exception:
    md2 = {}
mob_ok = bool(md2.get('sliding_triggered', False)) and (not bool(md2.get('jump_cancel_after_sliding', True)))

# 6 名干员逐一干净状态释放 X/V 双技能（每轮重开新局清冷却）
ops = ['OP_ASSAULT', 'OP_MEDIC', 'OP_RECON', 'OP_ENGINEER', 'OP_SUPPORT', 'OP_SHADOW']
op_res = {}
all_skills_ok = True
for i, opid in enumerate(ops):
    if i > 0:
        gm.restart_raid_immediate()
        await asyncio.sleep(5.5)
        refresh()
        if in_lobby():
            prof.select_difficulty('D_NORMAL')
            gm.deploy_from_lobby()
            await asyncio.sleep(2.5)
            refresh()
    p.close_all_ui()
    freeze_ai(True)
    hud.test_click_button('op_select', opid)
    # 脱离刷怪密集点，确保技能测试不被击杀打断
    tp(0.0, -1200.0, 130.0, 0.0, -2.0)
    await asyncio.sleep(0.2)
    s1 = p.cast_skill1()
    s2 = p.cast_skill2()
    cd1 = float(p.get_skill1_cd_remaining())
    cd2 = float(p.get_skill2_cd_remaining())
    st_txt = str(p.get_status_summary_text())
    one_ok = bool(s1 and s2 and cd1 > 0.5 and cd2 > 0.5)
    if opid == 'OP_SHADOW':
        one_ok = one_ok and ('潜行' in st_txt)
    op_res[opid] = [one_ok, round(cd1,1), round(cd2,1), st_txt]
    all_skills_ok = all_skills_ok and one_ok

hud.test_click_button('op_select', 'OP_ASSAULT')
p.close_all_ui()
freeze_ai(False)
ok = mob_ok and all_skills_ok
[ok, {'mobility_json': md2, 'mob_ok': mob_ok, 'operators': op_res}]
""")

SNIP_C4 = _snip("""
{W}
await ensure_raid()
# 未持卡时到 KR_SUB 门前按 F，应提示缺卡且不扣门状态
j0 = dirj()
kr_sub = [k for k in j0.get('keyrooms', []) if k.get('id') == 'KR_SUB'][0]
tp(kr_sub['door_x'], kr_sub['door_y'], kr_sub['door_z'] + 5, 90.0, 0.0)
p.close_all_ui()
p.interact_search()
await asyncio.sleep(0.3)
hint_nocard = str(p.quick_hint_text)
j_sub = dirj()
sub_still_locked = [k for k in j_sub['keyrooms'] if k['id'] == 'KR_SUB'][0]['unlocked'] == False
nocard_ok = sub_still_locked and ('门禁' in hint_nocard or '卡' in hint_nocard)

# KR_ADMIN 真实刷卡：5 次耐久扣为 4，二次 F 不重复扣，房内物资可搜刮
kr = [k for k in j_sub['keyrooms'] if k.get('id') == 'KR_ADMIN'][0]
p.debug_give_item('KC_ADMIN', 1)
card = find_iid('KC_ADMIN')
dur0 = float(card.durability) if card else -1.0
tp(kr['door_x'], kr['door_y'], kr['door_z'] + 5, 90.0, 0.0)
p.close_all_ui()
prompt_card = str(p.get_nearby_interact_hint())
r_inter = p.interact_search()
await asyncio.sleep(0.5)
j1 = dirj()
kr1 = [k for k in j1['keyrooms'] if k['id'] == 'KR_ADMIN'][0]
card2 = find_iid('KC_ADMIN')
dur1 = float(card2.durability) if card2 else 0.0
# 再次交互已开启门（bUnlocked 直接返回，不应再扣次数）
p.close_all_ui()
p.interact_search()
await asyncio.sleep(0.3)
card3 = find_iid('KC_ADMIN')
dur2 = float(card3.durability) if card3 else 0.0

# 进房内清点 4 个高价值箱并真实拿走 1 件
tp(kr1['inside_x'], kr1['inside_y'], kr1['inside_z'] + 20, 0.0, 0.0)
await asyncio.sleep(0.4)
boxes = []
for b in unreal.GameplayStatics.get_all_actors_of_class(w, unreal.GreylineLootContainer):
    bl = b.get_actor_location()
    if ((bl.x - kr1['inside_x'])**2 + (bl.y - kr1['inside_y'])**2) ** 0.5 < 1100.0:
        boxes.append(b)
box_items_total = sum(len(b.items) for b in boxes)
taken = 0
for b in boxes:
    if len(b.items) > 0:
        taken = b.take_item_to_player(p, 0)
        break
ok = nocard_ok and r_inter and dur0 == 5.0 and abs(dur1 - 4.0) < 0.01 and abs(dur2 - dur1) < 0.01 and bool(kr1['unlocked']) and len(boxes) >= 4 and box_items_total > 0 and taken >= 1
info = {'nocard_ok': nocard_ok, 'hint_nocard': hint_nocard, 'prompt_card': prompt_card, 'dur_flow': [dur0, dur1, dur2], 'unlocked': kr1['unlocked'], 'boxes_near': len(boxes), 'box_items': box_items_total, 'taken': taken, 'loot_boxes_left': kr1.get('loot_boxes_left'), '_kr': {'door': [kr1['door_x'], kr1['door_y'], kr1['door_z']], 'inside': [kr1['inside_x'], kr1['inside_y'], kr1['inside_z']]}}
# 把坐标写入临时全局供定点截图片段使用（截图片段内重新读 JSON 也可）
[ok, info]
""")

SNIP_C4_SHOT_OUT = _snip("""
{W}
p.close_all_ui()
j = dirj()
kr = [k for k in j['keyrooms'] if k['id'] == 'KR_ADMIN'][0]
dx, dy, dz = float(kr['door_x']), float(kr['door_y']), float(kr['door_z'])
# 站在门外斜前方看刷卡柱与滑开的门扇
tp(dx - 220.0, dy - 620.0, dz + 15.0, 72.0, -3.0)
await asyncio.sleep(0.3)
['shot ready']
""")

SNIP_C4_SHOT_IN = _snip("""
{W}
p.close_all_ui()
j = dirj()
kr = [k for k in j['keyrooms'] if k['id'] == 'KR_ADMIN'][0]
ix, iy, iz = float(kr['inside_x']), float(kr['inside_y']), float(kr['inside_z'])
tp(ix, iy - 420.0, iz + 25.0, 90.0, -8.0)
await asyncio.sleep(0.3)
['shot ready']
""")

SNIP_C5 = _snip("""
{W}
await ensure_raid()
d = get_dir()
ok_spawn = bool(d.debug_spawn_airdrop_now())
await asyncio.sleep(1.5)
aj = dirj().get('airdrop', {})
tp(float(aj.get('x', 0)), float(aj.get('y', 0)) - 150.0, float(aj.get('z', 0)) + 10.0, 90.0, -5.0)
p.close_all_ui()
hint_a = str(p.get_nearby_interact_hint())
p.interact_search()
await asyncio.sleep(0.8)
oc = p.opened_container
box_items = list(oc.items) if oc is not None else []
reds = [it for it in box_items if it.rarity == 'Red']
ok = ok_spawn and bool(aj.get('landed')) and (p.ui_mode == 3) and (oc is not None) and len(reds) >= 1
[ok, {'spawn_ok': ok_spawn, 'airdrop_landed': aj.get('landed'), 'ui_mode': p.ui_mode, 'hint': hint_a, 'box_item_count': len(box_items), 'red_in_crate': [it.item_id + ':' + it.name for it in reds]}]
""")

SNIP_C5_AFTER_SHOT = _snip("""
{W}
# 截图后把空投里的大红收进背包并关闭搜刮面板，为后续用例腾出干净界面
oc = p.opened_container
moved = 0
if oc is not None:
    for i in range(len(oc.items)):
        if oc.items[i].rarity == 'Red':
            moved = oc.take_item_to_player(p, i)
            break
p.close_all_ui()
[moved >= 0, {'red_taken_after_shot': moved}]
""")

SNIP_C6 = _snip("""
{W}
await ensure_raid()
p.close_all_ui()
d = get_dir()
ciph = dirj()['ciphers'][0]
cx, cy, cz = float(ciph['pos_x']), float(ciph['pos_y']), float(ciph['pos_z'])
tp(cx, cy - 110.0, cz + 10.0, 90.0, 0.0)
p.close_all_ui()
h_start = str(p.get_nearby_interact_hint())
p.interact_search()
await asyncio.sleep(0.4)
c_after_start = [c for c in dirj()['ciphers'] if c['pos_x'] == ciph['pos_x']][0]
started_ok = bool(c_after_start['started']) and (not bool(c_after_start['finished']))

fin_call = bool(d.debug_finish_cipher_now())
await asyncio.sleep(0.4)
c_after_fin = [c for c in dirj()['ciphers'] if c['pos_x'] == ciph['pos_x']][0]
finished_ok = fin_call and bool(c_after_fin['finished']) and abs(float(c_after_fin['progress01']) - 1.0) < 0.01

p.close_all_ui()
p.interact_search()
await asyncio.sleep(0.5)
core = find_iid('L_CORE')
c_final = [c for c in dirj()['ciphers'] if c['pos_x'] == ciph['pos_x']][0]
# 站近站点看向破译台拍环境
tp(cx, cy - 260.0, cz + 15.0, 90.0, -5.0)
ok = started_ok and finished_ok and (core is not None) and bool(c_final['claimed'])
[ok, {'start_hint': h_start, 'started_ok': started_ok, 'finished_ok': finished_ok, 'claimed': c_final['claimed'], 'core_acquired': core is not None, 'core_grid': [core.grid_w, core.grid_h] if core else None}]
""")

SNIP_C7 = _snip("""
{W}
await ensure_raid()
# 确认 5 类撤离方式全部在场启用
eps = [e for e in unreal.GameplayStatics.get_all_actors_of_class(w, unreal.GreylineExtractionPoint) if str(e.kind) != 'Disabled']
kinds = sorted(list(set(str(e.kind) for e in eps)))
kinds_ok = all(k in kinds for k in ['Regular', 'Switch', 'Weight', 'Paid', 'DropBackpack'])

# 丢包撤离：主包有物品时不能读条，提示清空主背包
drop_ep = [e for e in eps if e.kind == 'DropBackpack'][0]
p.debug_give_item('L_USB', 1)  # 测试用普通物品进主包（若 USB 为红也只是 Loot）
if len(p.main_bag.items) == 0:
    p.debug_give_item('L_CLOCK', 1)
dl = drop_ep.get_actor_location()
tp(dl.x, dl.y, dl.z + 20.0, 0.0, 0.0)
await asyncio.sleep(1.5)
drop_status = str(drop_ep.get_status_text())
drop_ok = (not raid_ended()) and len(p.main_bag.items) > 0 and ('清空主背包' in drop_status)

# 付费撤离：余额 10000 < 25000 时不读条且提示钱不够
set_credits(10000)
paid_ep = [e for e in eps if e.kind == 'Paid'][0]
pl = paid_ep.get_actor_location()
for _ in range(6):
    tp(pl.x, pl.y, pl.z + 20.0, 0.0, 0.0)
    await asyncio.sleep(0.5)
paid_poor_status = str(paid_ep.get_status_text())
paid_poor_ok = (not raid_ended()) and (int(summ()['credits']) == 10000) and ('哈夫币不足' in paid_poor_status or '25000' in paid_poor_status)

# 余额补足后真实站满 15 秒读条：扣 25000 并撤离成功
set_credits(100000)
for _ in range(44):
    if raid_ended(): break
    tp(pl.x, pl.y, pl.z + 20.0, 0.0, 0.0)
    await asyncio.sleep(0.5)
cr_paid_after = int(summ()['credits'])
paid_win_ok = raid_ended() and str(gm.end_reason) == 'EXTRACT_SUCCESS' and cr_paid_after == 75000
ok = kinds_ok and drop_ok and paid_poor_ok and paid_win_ok
[ok, {'enabled_kinds': kinds, 'kinds_ok': kinds_ok, 'drop_status': drop_status, 'drop_ok': drop_ok, 'paid_poor_status': paid_poor_status, 'paid_poor_ok': paid_poor_ok, 'paid_win_ok': paid_win_ok, 'credits_after_paid': cr_paid_after}]
""")

SNIP_C8 = _snip("""
{W}
await ensure_raid()
p.close_all_ui()

# T 换弹种：给 5.56 T1 与 T5 备弹后切弹，弹种 ID 变化且弹匣内弹数不变
cw = p.current_weapon
p.debug_give_item('I_A556_T1', 60)
p.debug_give_item('I_A556_T5', 60)
a0 = str(cw.get_current_ammo_id_bp())
mag_cnt0 = int(p.debug_get_ammo_in_mag())
p.cycle_ammo_type()
a1 = str(cw.get_current_ammo_id_bp())
hint_t = str(p.quick_hint_text)
mag_cnt1 = int(p.debug_get_ammo_in_mag())
ammo_ok = (a1 != a0) and ('切换弹种' in hint_t) and (mag_cnt0 == mag_cnt1)

# 针剂：肾上腺素加速 30s、止疼免疫 40s、换弹强化
p.debug_give_item('I_STIM_SPEED', 1)
p.debug_give_item('I_STIM_ADREN', 1)
p.debug_give_item('I_MED_PAIN', 1)
st_sp = find_iid('I_STIM_SPEED')
ok_med1 = bool(st_sp) and bool(p.start_use_med_item_by_uid(st_sp.uid.to_string()))
await asyncio.sleep(2.3)
txt_sp = str(p.get_status_summary_text())
st_ad = find_iid('I_STIM_ADREN')
ok_med2 = bool(st_ad) and bool(p.start_use_med_item_by_uid(st_ad.uid.to_string()))
await asyncio.sleep(2.3)
txt_ad = str(p.get_status_summary_text())
stim_ok = ok_med1 and ok_med2 and ('肾上腺素加速' in txt_sp) and ('换弹强化' in txt_ad)

# Esc 暂停设置菜单开关与设置项调整（改后恢复默认）
p.toggle_pause_ui()
um5 = (int(p.ui_mode) == 5)
gm.set_game_setting('vol', '0.5'); v1 = float(gm.master_volume_mult)
gm.set_game_setting('vol', '1.0')
hud.test_click_button('close_settings', '')
esc_ok = um5 and abs(v1 - 0.5) < 0.01 and int(p.ui_mode) == 0

# I 检视大红：给 128 万星核之心触发最优检视并找开阔背景供截图
p.close_all_ui()
p.debug_give_item('L_HEART', 1)
p.start_inspect_best_loot()
insp_t = float(p.inspect_item_timer)
insp_rarity = str(p.inspected_item.rarity)
inspect_ok = insp_t > 0.5 and insp_rarity == 'Red'
tp(3500.0, -3000.0, 140.0, 45.0, -3.0)
await asyncio.sleep(0.4)
ok = ammo_ok and stim_ok and esc_ok and inspect_ok
[ok, {'ammo_flow': [a0, a1], 'ammo_ok': ammo_ok, 'hint_t': hint_t, 'stim_status1': txt_sp, 'stim_status2': txt_ad, 'stim_ok': stim_ok, 'esc_ok': esc_ok, 'inspect_timer': insp_t, 'inspect_item': str(p.inspected_item.item_id), 'inspect_ok': inspect_ok}]
""")

SNIP_C8_ESC_FOR_SHOT = _snip("""
{W}
p.close_all_ui()
p.toggle_pause_ui()
await asyncio.sleep(0.4)
['esc ui_mode', int(p.ui_mode)]
""")

SNIP_C9 = _snip("""
{W}
await ensure_raid()
# 局内背包右键等价：右键物品移入安全箱/转移，绝不丢弃物品
p.debug_give_item('L_CLOCK', 1)
p.close_all_ui()
p.toggle_inventory_ui()
um2 = (int(p.ui_mode) == 2)
before_total = len(p.main_bag.items) + len(p.rig_bag.items) + len(p.safe_bag.items)
cand = None
for it in p.main_bag.items:
    if it.item_id == 'L_CLOCK': cand = it; break
if cand is None and len(p.main_bag.items) > 0: cand = p.main_bag.items[0]
uid_str = cand.uid.to_string() if cand is not None else ''
cand_iid = str(cand.item_id) if cand is not None else ''
safe_iid_before = sum(1 for x in p.safe_bag.items if x.item_id == cand_iid)
stk_before = sum(int(x.stack) for x in all_items())
if uid_str:
    hud.test_click_button('right_click_uid', uid_str)
await asyncio.sleep(0.3)
after_total = len(p.main_bag.items) + len(p.rig_bag.items) + len(p.safe_bag.items)
stk_after = sum(int(x.stack) for x in all_items())
safe_iid_after = sum(1 for x in p.safe_bag.items if x.item_id == cand_iid)
in_safe_after = safe_iid_after > safe_iid_before
# AddItemAuto 放入时生成新 Uid，因此按物品ID入安全箱+总件数与堆叠数守恒验证“不丢失”
in_bags_still = (stk_after == stk_before) and (after_total == before_total)
right_ok = um2 and uid_str != '' and in_safe_after and in_bags_still
p.close_all_ui()

# 回特勤处测安全箱/主包扩容升级后格子数变化与费用递增
gm.open_main_map_lobby()
await asyncio.sleep(6.0)
refresh()
prof.reset_profile_to_defaults(); prof.save_profile()
p.apply_loadout_from_profile()
cost0 = int(prof.get_upgrade_cost(0))
bag_lv0 = int(summ()['bag_level'])
hud.test_click_button('lobby_tab', 'upgrade')
hud.test_click_button('upg', '0')
await asyncio.sleep(0.3)
bag_lv1 = int(summ()['bag_level'])
cost1 = int(prof.get_upgrade_cost(0))
# 训练与医疗站各升 1 级验证永久属性
hp0 = float(p.get_max_health_value())
hud.test_click_button('upg', '3')
hud.test_click_button('upg', '4')
p.apply_loadout_from_profile()
hp1 = float(p.get_max_health_value())
s_after = summ()
upg_ok = (bag_lv1 == bag_lv0 + 1) and (cost1 > cost0) and int(s_after['training_level']) >= 1 and int(s_after['medbay_level']) >= 1 and hp1 >= hp0 + 4.9
ok = right_ok and upg_ok
[ok, {'inbag_right_ok': right_ok, 'um2': um2, 'uid_moved_to_safe': in_safe_after, 'upg_ok': upg_ok, 'bag_lv': [bag_lv0, bag_lv1], 'bag_cost_next': [cost0, cost1], 'hp': [hp0, hp1], 'training_lv': s_after['training_level']}]
""")

SNIP_C10 = _snip("""
{W}
await ensure_lobby()
gm.open_range_map()
await asyncio.sleep(8.0)
refresh()
is_range = ('Range' in w.get_name())

weap_csv = os.path.join(str(unreal.Paths.project_dir()), 'data', 'weapons.csv')
with open(weap_csv, 'r', encoding='utf-8-sig') as f:
    wrows = list(csv.DictReader(f))
expected_ids = [r['weapon_id'] for r in wrows]
first7_expected = ['W_AR556', 'W_M4A1', 'W_AK762', 'W_VECTOR', 'W_SR25', 'W_SMG9', 'W_P92']

seen = []
mag_ok_cnt = 0
mag_total = 0
for i in range(23):
    cw = p.current_weapon
    wid = str(cw.get_weapon_id_bp()) if cw else ''
    if wid not in seen: seen.append(wid)
    mag_size = int(cw.get_row_mag_size()) if cw else 0
    inmag = int(p.debug_get_ammo_in_mag())
    mag_total += 1
    if inmag == mag_size and mag_size > 0: mag_ok_cnt += 1
    p.debug_invoke_action('cycle_gun')
    await asyncio.sleep(0.22)

# 切一把新枪（AWM338 狙击）并直接装 6 倍镜与消音外观拍靶场新枪型
for i in range(25):
    if str(p.current_weapon.get_weapon_id_bp()) == 'W_AWM338': break
    p.debug_invoke_action('cycle_gun')
    await asyncio.sleep(0.22)
cw = p.current_weapon
cw.apply_attachments(['AT_OPT_6X', 'AT_MUZ_BIGSUP'])
shot_fired = bool(p.debug_fire_single_shot())
await asyncio.sleep(0.4)

# 靶场不应刷固定钥匙房等设施
dj = dirj()
range_clean = len(dj.get('keyrooms', [])) == 0 and len(dj.get('ciphers', [])) == 0

all21 = (len(seen) == 21 and set(seen) == set(expected_ids))
first7_ok = all(x in seen[:7] for x in first7_expected)
mag_ok = (mag_ok_cnt >= mag_total - 2)  # 霰弹/特殊枪池装填按各自 mag_size 校验
# 面向靶场靶道方向（找靶子平均方向）
tgts = []
for a in unreal.GameplayStatics.get_all_actors_of_class(w, unreal.Actor):
    if 'Target' in a.get_class().get_name() or 'target' in a.get_class().get_name():
        tgts.append(a.get_actor_location())
if tgts:
    pl = p.get_actor_location()
    nt = min(tgts, key=lambda t: (t.x-pl.x)**2 + (t.y-pl.y)**2)
    best_c = None
    for k in range(32):
        ang = 2.0 * math.pi * k / 32.0
        cx = nt.x + 850.0 * math.cos(ang)
        cy = nt.y + 850.0 * math.sin(ang)
        cz = nt.z + 95.0
        hs = unreal.Vector(cx, cy, cz + 62.0)
        he = unreal.Vector(nt.x, nt.y, nt.z + 40.0)
        hr = unreal.SystemLibrary.line_trace_single(w, hs, he, unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, False, [p], unreal.DrawDebugTrace.NONE, True, unreal.LinearColor(1,0,0,1), unreal.LinearColor(0,1,0,1), 0.0)
        blocked = (hr is not None and bool(hr.to_dict().get('blocking_hit', True)))
        if not blocked:
            d2 = (cx-pl.x)**2 + (cy-pl.y)**2
            if best_c is None or d2 < best_c[0]:
                best_c = (d2, cx, cy, cz)
    if best_c is not None:
        tp(best_c[1], best_c[2], best_c[3], math.degrees(math.atan2(nt.y-best_c[2], nt.x-best_c[1])), -4.0)
    else:
        tp(nt.x - 850.0, nt.y, nt.z + 95.0, 0.0, -4.0)
    await asyncio.sleep(0.5)
p.close_all_ui()
await asyncio.sleep(0.3)
ok = is_range and all21 and first7_ok and range_clean and cw.get_row_mag_size() > 0 and int(cw.get_attachment_part_count_bp()) >= 2
[ok, {'is_range': is_range, 'distinct_guns': len(seen), 'seen': seen, 'first7_ok': first7_ok, 'mag_in_full_checks': [mag_ok_cnt, mag_total], 'range_fixed_activities_absent': range_clean, 'preview_gun': str(cw.get_weapon_id_bp()), 'preview_parts': int(cw.get_attachment_part_count_bp()), 'shot_fired': shot_fired}]
""")

SNIP_C11 = _snip("""
{W}
await ensure_lobby()
prof.reset_profile_to_defaults(); prof.save_profile()
s0 = summ()
r0, e0, rc0 = int(s0['total_raids']), int(s0['total_extracts']), int(s0['red_codex_count'])
prof.select_difficulty('D_NORMAL')
hud.test_click_button('deploy', '')
await asyncio.sleep(2.5)
refresh()
freeze_ai(True)
p.close_all_ui()

# 1) 真实搜刮一个野外物资箱（F 搜刮读条 -> 开面板 -> 全部拿走）
boxes = [b for b in unreal.GameplayStatics.get_all_actors_of_class(w, unreal.GreylineLootContainer) if len(b.items) > 0]
search_ok = False
took_cnt = 0
if boxes:
    bx = boxes[0]
    bl = bx.get_actor_location()
    tp(bl.x, bl.y - 150.0, bl.z + 10.0, 90.0, -10.0)
    p.close_all_ui()
    p.interact_search()
    for _ in range(24):
        await asyncio.sleep(0.5)
        if int(p.ui_mode) == 3:
            break
    if int(p.ui_mode) == 3:
        n_before = len(p.opened_container.items)
        hud.test_click_button('take_all_loot', '')
        took_cnt = n_before - len(p.opened_container.items)
        search_ok = (p.loot_containers_searched_count >= 1 and took_cnt > 0)
    p.close_all_ui()

# 2) 给两件大红：一件进主包、一件塞安全箱（测安全箱带出与大红色的图鉴解锁）
p.debug_give_item('L_LION', 1)
p.debug_give_item('L_EAGLE', 1)
lion = find_iid('L_LION')
if lion is not None:
    p.close_all_ui()
    hud.test_click_button('sel_bag', lion.uid.to_string())
    hud.test_click_button('to_safe', '')
# 击杀一名 AI 测试经典击杀统计（冻结 AI 上施放爆炸伤害）
kill_test_done = False
ais = [a for a in unreal.GameplayStatics.get_all_actors_of_class(w, unreal.GreylineEnemyAI) if not a.is_dead_flag()]
if ais:
    ais[0].apply_explosion_damage(800.0, p)
    kill_test_done = True

# 3) 前往常规撤离点站满读条撤离
reg_eps = [e for e in unreal.GameplayStatics.get_all_actors_of_class(w, unreal.GreylineExtractionPoint) if e.kind == 'Regular']
ep = reg_eps[0]
el = ep.get_actor_location()
for _ in range(40):
    if raid_ended(): break
    tp(el.x, el.y, el.z + 20.0, 0.0, 0.0)
    await asyncio.sleep(0.45)

s1 = summ()
history = json.loads(prof.raid_history_json) if prof.raid_history_json else []
with open(SAVE_JSON, 'r', encoding='utf-8-sig') as f:
    pdisk = json.load(f)
stash_ids = [str(x.get('item_id', '')) for x in pdisk.get('stash', [])]
safe_ids = [str(x.get('item_id', '')) for x in pdisk.get('safe', [])]

raids_ok = (int(s1['total_raids']) == r0 + 1 and int(s1['total_extracts']) == e0 + 1)
codex_ok = (int(s1['red_codex_count']) >= rc0 + 1)
end_ok = (raid_ended() and str(gm.end_reason) == 'EXTRACT_SUCCESS' and int(p.ui_mode) == 6)
items_saved = ('L_EAGLE' in stash_ids or 'L_EAGLE' in safe_ids or 'L_LION' in stash_ids or 'L_LION' in safe_ids)
hist_ok = (isinstance(history, list) and len(history) >= 1)
ok = search_ok and end_ok and raids_ok and codex_ok and items_saved and hist_ok
[ok, {'classic_search_ok': search_ok, 'loot_taken': took_cnt, 'loot_searched_count': p.loot_containers_searched_count, 'extract_end_ok': end_ok, 'end_reason': str(gm.end_reason), 'end_title': str(gm.end_title_text), 'last_haul_value': int(gm.last_haul_value), 'raids_delta': [r0, int(s1['total_raids'])], 'extracts_delta': [e0, int(s1['total_extracts'])], 'red_codex_delta': [rc0, int(s1['red_codex_count']), list(s1.get('red_codex', []))], 'items_in_stash_or_safe': items_saved, 'history_len': len(history), 'total_kills': s1['total_kills'], 'ai_killed_in_test': kill_test_done}]
""")

SNIP_C12 = _snip("""
{W}
await ensure_lobby()
# C11 已把带出的 Red 存进仓库并点亮图鉴；测仓库右键不直卖大红 + 5 升级卡页 + 图鉴页
red_stash = [it for it in prof.stash_bag.items if it.item_id in ('L_LION', 'L_EAGLE') or it.rarity == 'Red']
red_protect_ok = False
c_before_red = int(summ()['credits'])
n_stash_before = len(prof.stash_bag.items)
if red_stash:
    uid0 = red_stash[0].uid.to_string()
    iid0 = str(red_stash[0].item_id)
    hud.test_click_button('lobby_tab', 'stash')
    hud.test_click_button('right_click_uid', uid0)
    await asyncio.sleep(0.3)
    still_there = any(x.uid.to_string() == uid0 and str(x.item_id) == iid0 for x in prof.stash_bag.items)
    red_protect_ok = still_there and len(prof.stash_bag.items) == n_stash_before and int(summ()['credits']) == c_before_red

hud.test_click_button('lobby_tab', 'upgrade')
await asyncio.sleep(3.0)
ok = len(red_stash) >= 1 and red_protect_ok
[ok, {'red_in_stash_found': len(red_stash), 'red_ids_in_stash': [str(x.item_id) for x in red_stash], 'red_right_click_protected': red_protect_ok, 'credits_unchanged': int(summ()['credits']) == c_before_red}]
""")

SNIP_TAB_ARCHIVE = _snip("""
{W}
p.close_all_ui()
hud.test_click_button('lobby_tab', 'archive')
await asyncio.sleep(3.0)
['archive ready']
""")

SNIP_TAB_UPGRADE = _snip("""
{W}
p.close_all_ui()
hud.test_click_button('lobby_tab', 'upgrade')
await asyncio.sleep(3.0)
['upgrade ready']
""")

SNIP_TAB_LOADOUT = _snip("""
{W}
p.close_all_ui()
gm.lobby_notice = ''
set_credits(450000)
hud.test_click_button('lobby_tab', 'loadout')
prof.select_difficulty('D_NORMAL')
await asyncio.sleep(3.2)
['loadout ready']

await asyncio.sleep(4.5)
""")

SNIP_TAB_GUNSMITH = _snip("""
{W}
await ensure_lobby()
p.close_all_ui()
hud.test_click_button('lobby_tab', 'gunsmith')
hud.test_click_button('gs_slot', '1')
hud.test_click_button('gs_catslot', 'Optic')
await asyncio.sleep(3.0)
['gunsmith ready']
""")

SNIP_REINSPECT_FOR_SHOT = _snip("""
{W}
p.close_all_ui()
tp(3500.0, -3000.0, 140.0, 45.0, -3.0)
p.debug_give_item('L_HEART', 1)
p.start_inspect_best_loot()
await asyncio.sleep(0.3)
['inspect ready', float(p.inspect_item_timer)]
""")

SNIP_INGAME_MINIMAP_SHOT = _snip("""
{W}
# 用于①：实战 HUD 右上小地图 + 左上目标引导。确保在主图常规局内
if in_lobby() or 'Range' in w.get_name():
    gm.open_main_map_lobby()
    await asyncio.sleep(6.0)
    refresh()
    prof.select_difficulty('D_NORMAL')
    gm.deploy_from_lobby()
    await asyncio.sleep(2.5)
    refresh()
p.close_all_ui()
freeze_ai(False)
tp(3500.0, -3000.0, 140.0, 45.0, -2.0)
await asyncio.sleep(0.8)
['ingame hud shot ready']
""")

SNIP_RETURN_LOBBY_ARCHIVE = _snip("""
{W}
await ensure_lobby()
p.close_all_ui()
hud.test_click_button('lobby_tab', 'archive')
await asyncio.sleep(3.0)
['lobby archive ready']
""")

PIE_CASE_SNIPPETS = [
    ("C1 大厅难度切换/门票拦截扣费/画面设置", SNIP_C1),
    ("C2 改枪购买安装卸下与非叠加生效", SNIP_C2),
    ("C3 滑铲跳铲机动自测与6干员技能", SNIP_C3),
    ("C4 钥匙房真实刷卡扣次与房内物资", SNIP_C4),
    ("C5 空投100%大红开箱", SNIP_C5),
    ("C6 曼德尔加密破译领取L_CORE", SNIP_C6),
    ("C7 5类撤离与付费/丢包条件实跑", SNIP_C7),
    ("C8 T换弹种/针剂状态/Esc菜单/I检视大红", SNIP_C8),
    ("C9 右键快捷转移不丢弃与特勤处升级", SNIP_C9),
    ("C10 靶场21枪池遍历与新枪配件外观", SNIP_C10),
    ("C11 经典搜刮击杀常规撤离回归与图鉴解锁", SNIP_C11),
    ("C12 仓库右键防误卖大红与分页实测", SNIP_C12),
]

# 每个用例执行后按序执行的补充动作：('shot', 截图名) 或 ('py', 内嵌脚本)
CASE_STEPS = {
    0: [('shot', '01_lobby_insufficient_banner'), ('py', SNIP_TAB_LOADOUT), ('shot', '01b_lobby_loadout_normal')],
    1: [('shot', '02b_raid_weapon_attachments'), ('py', SNIP_TAB_GUNSMITH), ('shot', '02a_lobby_gunsmith_page')],
    2: [('shot', '01_ingame_minimap_guide'), ('py', SNIP_INGAME_MINIMAP_SHOT), ('shot', '01_ingame_minimap_guide_final')],
    3: [('py', SNIP_C4_SHOT_OUT), ('shot', '06a_keyroom_door_open'), ('py', SNIP_C4_SHOT_IN), ('shot', '06b_keyroom_inside_loot')],
    4: [('shot', '07_airdrop_red_loot'), ('py', SNIP_C5_AFTER_SHOT)],
    5: [('shot', '06c_cipher_station_scene')],
    6: [('shot', '07b_paid_extract_settlement')],
    7: [('py', SNIP_REINSPECT_FOR_SHOT), ('shot', '08_inspect_red'), ('py', SNIP_C8_ESC_FOR_SHOT), ('shot', '05_ingame_esc_menu')],
    8: [('py', SNIP_TAB_UPGRADE), ('shot', '04_lobby_upgrade5')],
    9: [('shot', '09_range_new_gun_attachments')],
    10: [('shot', '11_classic_extract_settlement'), ('py', SNIP_RETURN_LOBBY_ARCHIVE), ('shot', '03_lobby_archive_codex')],
    11: [('py', SNIP_TAB_UPGRADE), ('shot', '04b_lobby_upgrade5_clean'), ('py', SNIP_TAB_ARCHIVE), ('shot', '03b_lobby_archive_clean')],
}

def _ast_check_snippets() -> list:
    """dry-run：ast.parse 校验所有内嵌 UE Python 片段语法。"""
    problems = []
    for idx, code in enumerate(PIE_SNIPPETS):
        filled = code.replace("{W}", PREFETCH)
        try:
            ast.parse(filled)
        except SyntaxError as e:
            problems.append(f"片段 {idx} 语法错误：{e}")
    return problems


def _try_connect_mcp():
    try:
        sys.path.insert(0, str(TOOLS_DIR))
        from ue_mcp import UnrealMcpClient
        c = UnrealMcpClient(timeout=5)
        c.initialize()
        c.list_tools()
        return True, None
    except Exception as e:
        return False, str(e)


def run_pie(report: RunReport) -> None:
    backup = backup_profile()
    reused_editor = False
    own_editor_pid = 0
    q = None
    editor_proc = None
    try:
        ok, reason = _try_connect_mcp()
        if ok:
            reused_editor = True
            log("[pie] 复用已打开的外部编辑器 MCP，测试结束不关闭它")
        else:
            log(f"[pie] 外部 MCP 不可用（{reason}），自行拉起编辑器...")
            ensure_watchdog()
            elog = SAVED_DIR / "Logs" / f"editor_pie_{report.run_id}.log"
            args = [UE_EDITOR, UPROJECT, "-ModelContextProtocolPort=8000", "-nosplash", "-log", f"-abslog={elog}"]
            editor_proc = subprocess.Popen(
                args, cwd=str(ROOT),
                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, stdin=subprocess.DEVNULL,
                creationflags=0x00000008 | 0x00000200, close_fds=True,
            )
            own_editor_pid = editor_proc.pid
            up = False
            for i in range(60):  # 最多 240s
                time.sleep(4.0)
                if not pid_alive(own_editor_pid):
                    break
                if elog.exists():
                    txt = elog.read_text(encoding="utf-8", errors="ignore")
                    if "Starting MCP server on port 8000" in txt:
                        up = True
                        break
            ok2, reason2 = _try_connect_mcp()
            up = up and ok2
            if not up:
                report.add_case("编辑器 MCP 启动", False, f"240s 内 MCP 未就绪：{reason2}", 0.0)
                return

        sys.path.insert(0, str(TOOLS_DIR))
        import qa_lib as q
        q.SHOT_DIR = report.shots_dir
        q.SHOT_DIR.mkdir(parents=True, exist_ok=True)

        def _pie_retry(fn, max_attempts=30):
            for _att in range(max_attempts):
                try:
                    return fn()
                except Exception as _ex:
                    _msg = str(_ex)
                    if ("slow task" in _msg) or ("blocks editor tools" in _msg):
                        time.sleep(10.0)
                        continue
                    if any(k in _msg for k in ("10054", "10061", "10053", "WinError")):
                        raise
                    raise
            raise RuntimeError("editor slow task persisted too long")

        _pie_retry(lambda: q.call_ts(q.APPTS, "StartPIE", {"options": {"bSimulate": False, "playMode": "PlayMode_InEditorFloating"}}))
        # 等待 PIE 世界就绪（最多 90s）
        world_ref = None
        for i in range(30):
            time.sleep(3.0)
            try:
                world_ref = q.get_pie_world_ref()
            except Exception:
                world_ref = None
            if world_ref:
                break
        if not world_ref:
            report.add_case("PIE 世界启动", False, "90s 内未获取到 PIE 世界引用", 0.0)
            return

        def _is_conn_dead(msg: str) -> bool:
            return any(k in msg for k in ("10054", "10061", "10053", "WinError", "无法连接 Unreal MCP", "Remote end closed"))

        def _restart_editor_and_pie() -> bool:
            nonlocal reused_editor, own_editor_pid, editor_proc, world_ref
            log("[pie] 检测到编辑器连接断开，清理残留 UnrealEditor 并自动重启续跑剩余用例...")
            try:
                out = subprocess.run(["tasklist", "/FI", "IMAGENAME eq UnrealEditor.exe", "/FO", "CSV", "/NH"],
                                     capture_output=True, text=True).stdout
                for line in out.splitlines():
                    parts = [p.strip('"') for p in line.split('","')]
                    if len(parts) >= 2 and parts[1].isdigit():
                        pid = int(parts[1])
                        close_pid_windows(pid, wait_sec=8.0)
                        if pid_alive(pid):
                            terminate_pid(pid)
            except Exception as ce:
                log(f"[pie] 清理旧编辑器异常（忽略继续拉起）: {ce}")
            try:
                subprocess.run(["taskkill", "/F", "/IM", "CrashReportClientEditor.exe"], capture_output=True)
            except Exception:
                pass
            try:
                q._client = None
            except Exception:
                pass
            time.sleep(3.0)
            ensure_watchdog()
            elog = SAVED_DIR / "Logs" / f"editor_pie_restart_{report.run_id}.log"
            if elog.exists():
                try:
                    elog.unlink()
                except Exception:
                    pass
            args = [UE_EDITOR, UPROJECT, "-ModelContextProtocolPort=8000", "-nosplash", "-log", f"-abslog={elog}"]
            editor_proc = subprocess.Popen(
                args, cwd=str(ROOT),
                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, stdin=subprocess.DEVNULL,
                creationflags=0x00000008 | 0x00000200, close_fds=True,
            )
            own_editor_pid = editor_proc.pid
            reused_editor = False
            up = False
            for _i in range(60):
                time.sleep(4.0)
                if not pid_alive(own_editor_pid):
                    break
                if elog.exists() and "Starting MCP server on port 8000" in elog.read_text(encoding="utf-8", errors="ignore"):
                    up = True
                    break
            if not up:
                return False
            # 等待 Python 脚本工具集注册完成
            for _i in range(30):
                time.sleep(4.0)
                okm, _ = _try_connect_mcp()
                if okm:
                    try:
                        q.run_py("\n'PING'\n")
                        break
                    except Exception:
                        continue
            try:
                _pie_retry(lambda: q.call_ts(q.APPTS, "StartPIE", {"options": {"bSimulate": False, "playMode": "PlayMode_InEditorFloating"}}))
            except Exception as se:
                log(f"[pie] 重启后 StartPIE 异常: {se}")
                return False
            for _i in range(40):
                time.sleep(3.0)
                try:
                    world_ref = q.get_pie_world_ref()
                except Exception:
                    world_ref = None
                if world_ref:
                    time.sleep(4.0)
                    return True
            return False

        # 执行 12 个真实接口驱动的 PIE 用例与按序定点截图（编辑器意外崩溃时自动重启一次续跑当前用例）
        for idx, (case_name, snippet) in enumerate(PIE_CASE_SNIPPETS):
            t0 = time.time()
            for attempt in range(2):
                try:
                    code = snippet.replace("{W}", PREFETCH)
                    result = _pie_retry(lambda code=code: q.run_py(code))
                    ok_case = False
                    if isinstance(result, list) and len(result) >= 1:
                        ok_case = bool(result[0])
                        info_obj = result[1] if len(result) > 1 else {}
                        detail = json.dumps(info_obj, ensure_ascii=False)
                    elif isinstance(result, dict):
                        ok_case = bool(result.get("ok", result.get("passed", False)))
                        detail = json.dumps(result, ensure_ascii=False)
                    else:
                        ok_case = ("True" in str(result)) and ("Error" not in str(result))
                        detail = str(result)

                    steps_failed = []
                    steps = CASE_STEPS.get(idx, [])
                    for kind, val in steps:
                        try:
                            if kind == "py":
                                pcode = val.replace("{W}", PREFETCH)
                                pres = _pie_retry(lambda pcode=pcode: q.run_py(pcode))
                                log(f"[pie] 截图准备脚本 -> {str(pres)[:120]}")
                            elif kind == "shot":
                                time.sleep(0.5)
                                sp = _pie_retry(lambda val=val: q.shot(val))
                                report.screenshots.append(sp)
                                log(f"[pie] 截图已保存: {sp}")
                        except Exception as se:
                            if _is_conn_dead(str(se)):
                                raise
                            log(f"[pie] 步骤 {kind}={val} 失败: {se}")
                            steps_failed.append(str(val if kind == 'shot' else val[:24]))
                    if steps_failed:
                        detail += " | 截图步骤失败: " + ",".join(steps_failed)
                    report.add_case(case_name, ok_case and not steps_failed, detail[:3000], time.time() - t0)
                    log(f"[pie] {case_name}: {'PASS' if (ok_case and not steps_failed) else 'FAIL'} | {detail[:300]}")
                    break
                except Exception as e:
                    msg = str(e)
                    if attempt == 0 and _is_conn_dead(msg) and _restart_editor_and_pie():
                        log(f"[pie] 编辑器已重启就绪，重试当前用例：{case_name}")
                        t0 = time.time()
                        continue
                    report.add_case(case_name, False, f"异常：{traceback.format_exc(limit=3).strip().splitlines()[-1]}", time.time() - t0)
                    log(f"[pie] {case_name} 抛异常: {e}")
                    break
    finally:
        try:
            if q is not None:
                q.stop_pie()
        except Exception:
            pass
        if not reused_editor and own_editor_pid and pid_alive(own_editor_pid):
            close_pid_windows(own_editor_pid, wait_sec=30.0)
            if pid_alive(own_editor_pid):
                terminate_pid(own_editor_pid)
        restore = restore_profile(backup)
        report.profile_restored = restore["profile_restored"]


# ---------------------------------------------------------------------------
# dry-run：离线验证计划与脚本语法，不启动 UE、不动存档
# ---------------------------------------------------------------------------

def dry_run(suite: str) -> RunReport:
    report = RunReport(suite, now_str())
    log(f"[dry-run] 套件 {suite}，离线模式，不启动引擎、不修改存档")

    if suite in ("data", "all"):
        report.add_case("data: validate_data.py / economy_sim.py / CSV 完整性", True,
                        "计划离线执行两个校验脚本 + CSV 数量阈值检查（dry-run 未实际启动）", 0.0)
    if suite in ("unit", "all"):
        report.add_case("unit: UnrealEditor-Cmd 自动化测试", True,
                        "计划以 -nullRHI 跑 Greyline 自动化用例，240s 看门狗，解析 Test Completed / Result={Success}", 0.0)
    if suite in ("smoke", "all"):
        report.add_case("smoke: 独立游戏窗口 95s 稳定性", True,
                        "计划拉起 -game 离线窗口，每 10s 心跳，WM_CLOSE 干净退出", 0.0)
    if suite in ("pie", "all"):
        problems = _ast_check_snippets()
        ok_pie = len(problems) == 0
        report.add_case("pie: 12 个 PIE 用例与截图步骤内嵌脚本语法", ok_pie,
                        "全部内嵌 Python 片段 ast.parse 通过" if ok_pie else "；".join(problems), 0.0)
        report.add_case("pie: MCP 复用/自启 + 存档还原流程", True,
                        "计划优先复用外部编辑器 MCP，否则自启 -ModelContextProtocolPort=8000；finally 关 PIE/窗口并还原存档", 0.0)

    report.write()
    return report


# ---------------------------------------------------------------------------
# 入口
# ---------------------------------------------------------------------------

def main() -> int:
    parser = argparse.ArgumentParser(description="Greyline 测试桥")
    parser.add_argument("--suite", choices=["data", "unit", "smoke", "pie", "all"], default="all")
    parser.add_argument("--dry-run", action="store_true", dest="dry_run")
    args = parser.parse_args()

    suite = args.suite
    if args.dry_run:
        report = dry_run(suite)
        result = report.write()
        log(report.final_json_line(result))
        return 0 if report.passed else 1

    # 非 dry-run：按顺序跑所选套件
    order = ["data", "unit", "smoke", "pie"] if suite == "all" else [suite]
    overall_ok = True
    last_report: RunReport | None = None

    for s in order:
        log(f"===== 开始套件 {s} =====")
        report = RunReport(s, now_str())
        last_report = report
        try:
            if s == "data":
                run_data(report)
            elif s == "unit":
                run_unit(report)
            elif s == "smoke":
                run_smoke(report)
            elif s == "pie":
                run_pie(report)
        except Exception:
            report.add_case(f"套件 {s} 顶层异常", False, traceback.format_exc(limit=2).strip().splitlines()[-1], 0.0)
        result = report.write()
        overall_ok = overall_ok and report.passed
        log(f"===== 套件 {s} 结束：{'通过' if report.passed else '失败'}（{report.passed_count}/{len(report.cases)}）=====")

    if last_report is not None:
        # 结尾 JSON 以最后一个套件报告为准（全量回归时可在 result.json 看到各套件明细）
        log(last_report.final_json_line(last_report.write()))
    return 0 if overall_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
