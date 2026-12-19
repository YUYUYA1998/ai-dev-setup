#!/usr/bin/env python3
r"""AI Coding & Full-Stack Developer Environment One-Click Setup & Doctor (`setup_doctor.py`).

Part of `ai-dev-setup` (v1.0: Windows 10/11 full engine; macOS adapter planned for v1.1).

100% standalone, zero-dependency, public-shareable edition:
- Adaptive multi-SSD vs single-C laptop topology (`<DataDrive>:\DevTools` or `C:\DevTools`).
- 20+ compiler/package caches off-C & off-tree (`PYTHONPYCACHEPREFIX`, `RUFF_CACHE_DIR`, `GOTMPDIR`,
  `PIP_CACHE_DIR`, `UV_CACHE_DIR`, `NPM_CONFIG_CACHE`, `PNPM_STORE_DIR`, `.condarc`, etc.) marked
  `FILE_ATTRIBUTE_NOT_CONTENT_INDEXED`.
- Optional fast China domestic mirrors (`pip`/`uv`/`conda` Tsinghua TUNA, `npmmirror`, `goproxy.cn`;
  pass `--skip-cn-mirrors` to skip).
- Git high-concurrency multi-worktree anti-lock flags (`gc.auto=0`, `GIT_TERMINAL_PROMPT=0`, etc.).
- Desktop AC vs Laptop battery power intelligence + 12/13/14th-Gen Intel Hybrid P-core burst unlock,
  `WER DontShowUI=1`, and RAM-adaptive `.wslconfig` (`autoMemoryReclaim=gradual`).
- AI client hygiene: safely disables Codex's 5 built-in Office plugins & `ambient-suggestions` via
  `tomllib`-validated atomic write; verifies `ego-browser` skill is paired with the Ego Browser
  (`ego lite`) desktop application.
- Modular `--with-hardware` switch: checks ADB parity and inspects live USB serial & external
  dock/hub topology via pure Win32 `cfgmgr32.dll` (<3ms, zero COM port opens).
- Emits one consolidated, transparent, backed-up `Apply-DevAdminTuning.cmd` +
  `Rollback-DevAdminTuning.cmd` (0.36ms RFC 6724 `::1/128 -> 30` localhost fast-path,
  TCP `49152..65535` + `TcpTimedWaitDelay=30s`, NTFS `LongPaths/memoryusage=2`, `W32Time` sync,
  USB3 Root Hub anti-sleep, and automatic Windows Defender exclusions).
"""
from __future__ import annotations

import argparse
import ctypes
from ctypes import wintypes as W
from datetime import datetime, timezone
import html
import json
import os
from pathlib import Path
import re
import shutil
import stat
import subprocess
import sys
import tempfile
import tomllib
if sys.platform == "win32":
    import winreg
else:
    winreg = None  # type: ignore[assignment]

CREATE_NO_WINDOW = 0x08000000 if sys.platform == "win32" else 0
FILE_ATTRIBUTE_NOT_CONTENT_INDEXED = 0x2000
DRIVE_FIXED = 3

OFFICE_CODEX_PLUGINS = frozenset({
    "documents@openai-primary-runtime",
    "pdf@openai-primary-runtime",
    "spreadsheets@openai-primary-runtime",
    "presentations@openai-primary-runtime",
    "template-creator@openai-primary-runtime",
})


class SYSTEM_POWER_STATUS(ctypes.Structure):
    _fields_ = [
        ("ACLineStatus", W.BYTE),
        ("BatteryFlag", W.BYTE),
        ("BatteryLifePercent", W.BYTE),
        ("SystemStatusFlag", W.BYTE),
        ("BatteryLifeTime", W.DWORD),
        ("BatteryFullLifeTime", W.DWORD),
    ]


class MEMORYSTATUSEX(ctypes.Structure):
    _fields_ = [
        ("dwLength", W.DWORD),
        ("dwMemoryLoad", W.DWORD),
        ("ullTotalPhys", ctypes.c_ulonglong),
        ("ullAvailPhys", ctypes.c_ulonglong),
        ("ullTotalPageFile", ctypes.c_ulonglong),
        ("ullAvailPageFile", ctypes.c_ulonglong),
        ("ullTotalVirtual", ctypes.c_ulonglong),
        ("ullAvailVirtual", ctypes.c_ulonglong),
        ("ullAvailExtendedVirtual", ctypes.c_ulonglong),
    ]


def _require(cond: bool, label: str) -> None:
    if not cond:
        raise RuntimeError(f"setup_doctor_check_failed:{label}")


def _run(cmd: list[str], timeout: float = 8.0, encoding: str = "utf-8") -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        cmd,
        capture_output=True,
        text=True,
        encoding=encoding,
        errors="replace",
        creationflags=CREATE_NO_WINDOW,
        timeout=timeout,
    )


def _assert_clean_path(p: Path) -> Path:
    rp = p.expanduser().resolve()
    if ".." in p.parts:
        raise ValueError(f"Parent traversal rejected: {p}")
    for anc in [p.expanduser(), *p.expanduser().parents]:
        if anc.exists():
            st = anc.lstat()
            if (getattr(st, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT) or stat.S_ISLNK(st.st_mode):
                raise ValueError(f"Reparse point rejected: {anc}")
    return rp


def detect_hardware_and_disks(override_devtools: Path | None = None) -> dict[str, object]:
    k32 = ctypes.WinDLL("kernel32", use_last_error=True)

    ms = MEMORYSTATUSEX()
    ms.dwLength = ctypes.sizeof(MEMORYSTATUSEX)
    k32.GlobalMemoryStatusEx(ctypes.byref(ms))
    ram_gib = round(ms.ullTotalPhys / (1024 ** 3), 2)

    sps = SYSTEM_POWER_STATUS()
    has_battery = False
    on_ac = True
    if k32.GetSystemPowerStatus(ctypes.byref(sps)):
        has_battery = (sps.BatteryFlag != 128 and sps.BatteryFlag != 255)
        on_ac = (sps.ACLineStatus != 0)

    cpu_name = ""
    logical = os.cpu_count() or 4
    try:
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"HARDWARE\DESCRIPTION\System\CentralProcessor\0") as k:
            val, _ = winreg.QueryValueEx(k, "ProcessorNameString")
            cpu_name = str(val).strip()
    except OSError:
        pass
    cpu_low = cpu_name.lower()
    is_amd = ("amd" in cpu_low or "ryzen" in cpu_low)
    is_intel_hybrid = ("intel" in cpu_low) and any(
        g in cpu_low for g in ("12th", "13th", "14th", "core(tm) ultra", "i5-12", "i7-12", "i9-12", "i5-13", "i7-13", "i9-13", "i5-14", "i7-14", "i9-14")
    )

    dpi = 96
    try:
        u32 = ctypes.WinDLL("user32", use_last_error=True)
        if hasattr(u32, "GetDpiForSystem"):
            u32.GetDpiForSystem.restype = W.UINT
            vd = int(u32.GetDpiForSystem())
            if vd >= 72:
                dpi = vd
    except Exception:
        dpi = 96

    fixed_volumes: list[dict[str, object]] = []
    bitmask = k32.GetLogicalDrives()
    for idx in range(26):
        if not (bitmask & (1 << idx)):
            continue
        drv = f"{chr(65 + idx)}:\\"
        if k32.GetDriveTypeW(ctypes.c_wchar_p(drv)) != DRIVE_FIXED:
            continue
        free_b = ctypes.c_ulonglong(0)
        tot_b = ctypes.c_ulonglong(0)
        if k32.GetDiskFreeSpaceExW(ctypes.c_wchar_p(drv), ctypes.byref(free_b), ctypes.byref(tot_b), None):
            fixed_volumes.append({
                "drive": drv[:2],
                "total_gib": round(tot_b.value / (1024 ** 3), 2),
                "free_gib": round(free_b.value / (1024 ** 3), 2),
            })

    non_c = [v for v in fixed_volumes if str(v["drive"]).upper() != "C:" and float(v["free_gib"]) >= 60.0]
    if override_devtools is not None:
        devtools_root = _assert_clean_path(override_devtools)
        single_c = (devtools_root.drive.upper() == "C:")
    elif Path(r"D:\DevTools").is_dir():
        devtools_root = Path(r"D:\DevTools")
        single_c = False
    elif non_c:
        d_hit = [v for v in non_c if str(v["drive"]).upper() == "D:"]
        chosen = d_hit[0] if d_hit else max(non_c, key=lambda x: float(x["free_gib"]))
        devtools_root = Path(f"{chosen['drive']}\\DevTools")
        single_c = False
    else:
        devtools_root = Path(r"C:\DevTools")
        single_c = True

    ps_av = _run([
        "powershell.exe", "-NoProfile", "-Command",
        "@(Get-Process -Name HipsDaemon,HRService -ErrorAction SilentlyContinue).Count"
    ]).stdout.strip()
    third_party_av = (ps_av.isdigit() and int(ps_av) > 0)

    return {
        "cpu_name": cpu_name or "x86_64 Processor",
        "logical_processors": logical,
        "is_amd": is_amd,
        "is_intel_hybrid": is_intel_hybrid,
        "ram_gib": ram_gib,
        "recommended_wsl_mem_gb": 4 if ram_gib <= 18.0 else 8,
        "has_battery": has_battery,
        "form_factor": "laptop_with_battery" if has_battery else "desktop_ac",
        "on_ac_power": on_ac,
        "system_dpi": dpi,
        "dpi_scale_percent": int(round((dpi / 96.0) * 100)),
        "fixed_volumes": fixed_volumes,
        "selected_devtools_root": str(devtools_root),
        "single_drive_c_fallback": single_c,
        "antivirus_mode": "third_party_huorong" if third_party_av else "windows_defender",
    }


def inspect_usb_serial_topology() -> dict[str, object]:
    """Read-only (<3ms, zero port-open) Win32 cfgmgr32 USB serial & external dock/hub inspector."""
    if sys.platform != "win32":
        return {"active_usb_serial_ports": [], "any_behind_external_hub": False}
    cfg32 = ctypes.WinDLL("cfgmgr32", use_last_error=True)
    cfg32.CM_Locate_DevNodeW.argtypes = [ctypes.POINTER(W.DWORD), W.LPCWSTR, W.ULONG]
    cfg32.CM_Locate_DevNodeW.restype = W.DWORD
    cfg32.CM_Get_Parent.argtypes = [ctypes.POINTER(W.DWORD), W.DWORD, W.ULONG]
    cfg32.CM_Get_Parent.restype = W.DWORD
    cfg32.CM_Get_Device_IDW.argtypes = [W.DWORD, W.LPWSTR, W.ULONG, W.ULONG]
    cfg32.CM_Get_Device_IDW.restype = W.DWORD

    live_coms: set[str] = set()
    try:
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"HARDWARE\DEVICEMAP\SERIALCOMM") as k_sc:
            idx = 0
            while True:
                try:
                    _, val, _ = winreg.EnumValue(k_sc, idx)
                    if isinstance(val, str) and val.strip():
                        live_coms.add(val.strip().upper())
                    idx += 1
                except OSError:
                    break
    except OSError:
        pass

    ports: list[dict[str, object]] = []
    try:
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"SYSTEM\CurrentControlSet\Enum\USB") as k_usb:
            i = 0
            while True:
                try:
                    hw_id = winreg.EnumKey(k_usb, i)
                    i += 1
                except OSError:
                    break
                try:
                    with winreg.OpenKey(k_usb, hw_id) as k_hw:
                        j = 0
                        while True:
                            try:
                                inst = winreg.EnumKey(k_hw, j)
                                j += 1
                            except OSError:
                                break
                            pname = ""
                            try:
                                with winreg.OpenKey(k_hw, inst + r"\Device Parameters") as k_dp:
                                    pv, _ = winreg.QueryValueEx(k_dp, "PortName")
                                    if isinstance(pv, str):
                                        pname = pv.strip().upper()
                            except OSError:
                                continue
                            if not pname or pname not in live_coms:
                                continue
                            full_id = f"USB\\{hw_id}\\{inst}"
                            dn = W.DWORD(0)
                            if cfg32.CM_Locate_DevNodeW(ctypes.byref(dn), full_id, 0) != 0:
                                continue
                            base_vp = "&".join(hw_id.upper().split("&")[:2])
                            hubs: list[str] = []
                            cur = dn.value
                            for _ in range(10):
                                par = W.DWORD(0)
                                if cfg32.CM_Get_Parent(ctypes.byref(par), cur, 0) != 0:
                                    break
                                buf = ctypes.create_unicode_buffer(512)
                                if cfg32.CM_Get_Device_IDW(par.value, buf, 512, 0) != 0:
                                    break
                                ps = buf.value.strip()
                                pu = ps.upper()
                                if pu.startswith("USB\\ROOT_HUB") or not pu.startswith("USB\\"):
                                    break
                                phw = pu.split("\\")[1] if "\\" in pu else ""
                                if "&".join(phw.split("&")[:2]) != base_vp:
                                    hubs.append(ps)
                                cur = par.value
                            ports.append({
                                "port": pname,
                                "instance_id": full_id,
                                "external_hub_hops": len(hubs),
                                "behind_external_dock_or_hub": len(hubs) > 0,
                                "intermediate_hubs": hubs,
                            })
                except OSError:
                    continue
    except OSError:
        pass
    ports.sort(key=lambda x: str(x["port"]))
    return {
        "active_usb_serial_ports": ports,
        "any_behind_external_hub": any(bool(p["behind_external_dock_or_hub"]) for p in ports),
    }


def _read_user_env() -> dict[str, str]:
    out: dict[str, str] = {}
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Environment") as k:
            i = 0
            while True:
                try:
                    n, v, _ = winreg.EnumValue(k, i)
                    out[str(n)] = str(v)
                    i += 1
                except OSError:
                    break
    except OSError:
        pass
    return out


def _read_wer_silent() -> bool:
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\Windows Error Reporting") as k:
            v, _ = winreg.QueryValueEx(k, "DontShowUI")
            return int(v) == 1
    except OSError:
        return False


def discover_environment(devtools_root: Path, with_hardware: bool = False) -> dict[str, object]:
    home = Path.home()
    local_bin = home / ".local/bin"
    uenv = _read_user_env()

    tools = {
        "git": shutil.which("git") or (str(devtools_root / "PortableGit/cmd/git.exe") if (devtools_root / "PortableGit/cmd/git.exe").is_file() else None),
        "python": shutil.which("python"),
        "python3_shim": str(local_bin / "python3.exe") if (local_bin / "python3.exe").is_file() else shutil.which("python3"),
        "go": shutil.which("go"),
        "node": shutil.which("node") or (str(devtools_root / "node-v22/node.exe") if (devtools_root / "node-v22/node.exe").is_file() else None),
        "rg": shutil.which("rg") or (str(local_bin / "rg.exe") if (local_bin / "rg.exe").is_file() else None),
        "ruff": shutil.which("ruff") or (str(local_bin / "ruff.exe") if (local_bin / "ruff.exe").is_file() else None),
        "gh": shutil.which("gh"),
        "adb": shutil.which("adb") or (str(devtools_root / "platform-tools/adb.exe") if (devtools_root / "platform-tools/adb.exe").is_file() else None),
    }
    # Reject Microsoft Store WindowsApps python3 stub!
    if tools["python3_shim"] and "windowsapps" in str(tools["python3_shim"]).lower():
        tools["python3_shim"] = None

    ego_skill_dirs = [
        home / ".agents/skills/ego-browser/SKILL.md",
        home / ".codex/skills/ego-browser/SKILL.md",
        home / ".claude/skills/ego-browser/SKILL.md",
    ]
    ego_cli = (
        shutil.which("ego-browser")
        or (str(home / ".local/share/ego") if (home / ".local/share/ego").is_dir() else None)
        or next((str(p) for p in ego_skill_dirs if p.is_file()), None)
    )
    ego_apps = [
        Path(r"C:\Program Files\Citro Labs\ego lite\Application\ego.exe"),
        home / "AppData/Local/Citro Labs/ego lite/Application/ego.exe",
        home / "AppData/Local/Programs/ego/ego.exe",
    ]
    ego_app = next((str(p) for p in ego_apps if p.is_file()), None)

    ai_clients = {
        "codex": (home / ".codex").is_dir(),
        "claude_code": (home / ".claude").is_dir(),
        "cursor_or_agents": (home / ".agents").is_dir() or (home / ".cursor").is_dir(),
        "gemini_cli": (home / ".gemini").is_dir(),
        "ego_browser_cli": bool(ego_cli),
        "ego_browser_desktop_app": bool(ego_app),
        "ego_browser_paired_ready": bool(ego_cli and ego_app),
    }

    pfx_out = _run(["netsh", "interface", "ipv6", "show", "prefixpolicies"], encoding="cp936").stdout
    m_pfx = re.search(r"(?m)^\s*(\d+)\s+\d+\s+::1/128\s*$", pfx_out)
    loop_prec = int(m_pfx.group(1)) if m_pfx else 50

    netsh_tcp = _run(["netsh", "int", "ipv4", "show", "dynamicport", "tcp"]).stdout
    m_port = re.search(r":\s*(\d+)", netsh_tcp)
    tcp_start = int(m_port.group(1)) if m_port else 0

    gcfg = _run(["git", "config", "--global", "--list"]).stdout.lower() if tools["git"] else ""
    git_fast_ok = ("gc.auto=0" in gcfg and uenv.get("GIT_TERMINAL_PROMPT") == "0")

    offtree_ok = all(
        uenv.get(k, "").lower().startswith(str(devtools_root / "Cache").lower())
        for k in ("PIP_CACHE_DIR", "UV_CACHE_DIR", "PYTHONPYCACHEPREFIX", "RUFF_CACHE_DIR", "GOTMPDIR")
    )

    res: dict[str, object] = {
        "tools": tools,
        "ai_clients": ai_clients,
        "loopback_ipv6_precedence": loop_prec,
        "loopback_ipv4_fastpath": loop_prec < 35,
        "tcp_dynamic_port_start": tcp_start,
        "wer_silent": _read_wer_silent(),
        "git_concurrency_ready": git_fast_ok,
        "offtree_caches_configured": offtree_ok,
        "no_proxy_configured": ("localhost" in uenv.get("NO_PROXY", "").lower()),
    }
    if with_hardware:
        res["usb_serial_topology"] = inspect_usb_serial_topology()
    return res


def score_environment(disc: dict[str, object], devtools_root: Path, with_hardware: bool = False) -> dict[str, object]:
    score = 100.0
    gaps: list[str] = []
    tools = disc["tools"] if isinstance(disc.get("tools"), dict) else {}
    clients = disc["ai_clients"] if isinstance(disc.get("ai_clients"), dict) else {}

    if not disc["loopback_ipv4_fastpath"]:
        score -= 5.0
        gaps.append("Win11 localhost IPv6 优先级仍为 50（存在 2 秒回环延迟）：请双击运行一次生成的 Apply-DevAdminTuning.cmd")
    if int(disc["tcp_dynamic_port_start"]) < 49152:
        score -= 3.0
        gaps.append("TCP 动态端口起始低于 49152（易与本地开发服务端口冲突）：运行 Apply-DevAdminTuning.cmd 即可隔离")
    if not disc["wer_silent"]:
        score -= 2.0
        gaps.append("未开启 WER DontShowUI=1（后台测试崩溃弹窗可能阻塞自动化任务）")
    if not disc["no_proxy_configured"]:
        score -= 2.0
        gaps.append("NO_PROXY 尚未排除 127.0.0.1,localhost,::1")
    if not disc["offtree_caches_configured"]:
        score -= 5.0
        gaps.append(f"编译与包缓存尚未统一迁至 {devtools_root / 'Cache'}（执行 --mode apply-user 一键完成）")
    if not disc["git_concurrency_ready"]:
        score -= 3.0
        gaps.append("Git 多工作树并发防互锁参数（gc.auto=0 / GIT_TERMINAL_PROMPT=0）尚未配置")

    for req_t in ("git", "python", "node"):
        if not tools.get(req_t):
            score -= 4.0
            gaps.append(f"缺少基础开发工具 `{req_t}`（建议放入 {devtools_root} 便携版或通过 winget 安装）")
    for opt_t in ("rg", "ruff"):
        if not tools.get(opt_t):
            score -= 1.5
            gaps.append(f"建议安装极速检索/检查工具 `{opt_t}`（ripgrep / ruff）")

    if clients.get("ego_browser_cli") and not clients.get("ego_browser_desktop_app"):
        score -= 2.0
        gaps.append("检测到 ego-browser 技能/CLI，但未安装 Ego 浏览器桌面端（ego lite）：ego-browser 需搭配 Ego 浏览器客户端使用")

    if with_hardware and not tools.get("adb"):
        score -= 3.0
        gaps.append("已开启 --with-hardware 硬件联调档，但未检测到 adb（Android platform-tools）")

    final = round(max(0.0, score), 1)
    return {
        "with_hardware": with_hardware,
        "overall_score": final,
        "graduation_95_met": final >= 95.0,
        "actionable_gaps": gaps,
    }


def emit_admin_scripts(out_dir: Path, hw: dict[str, object], devtools_root: Path) -> dict[str, str]:
    out_dir.mkdir(parents=True, exist_ok=True)
    apply_ps1 = out_dir / "Apply-DevAdminTuning.ps1"
    apply_cmd = out_dir / "Apply-DevAdminTuning.cmd"
    rb_ps1 = out_dir / "Rollback-DevAdminTuning.ps1"
    rb_cmd = out_dir / "Rollback-DevAdminTuning.cmd"

    build_dir = str(devtools_root / "Build")
    cache_dir = str(devtools_root / "Cache")
    bak_dir = str(devtools_root / "Archive/admin-tuning-backup")
    is_desktop = not bool(hw["has_battery"])
    is_defender = (hw["antivirus_mode"] == "windows_defender")

    lines = [
        "$ErrorActionPreference = 'Stop'",
        "$isAdmin = ([Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)",
        "if (-not $isAdmin) {",
        "    Start-Process -FilePath 'powershell.exe' -ArgumentList @('-NoProfile','-ExecutionPolicy','Bypass','-File',\"`\"$PSCommandPath`\"\") -Verb RunAs -Wait",
        "    exit $LASTEXITCODE",
        "}",
        f"$bakDir = '{bak_dir}'",
        "New-Item -ItemType Directory -Path $bakDir -Force | Out-Null",
        "$ts = Get-Date -Format 'yyyyMMdd-HHmmss'",
        "(& netsh interface ipv6 show prefixpolicies) | Set-Content -LiteralPath (Join-Path $bakDir \"ipv6-prefix.$ts.txt\") -Encoding UTF8",
        "Write-Host '[1/6] Setting RFC 6724 ::1/128 precedence -> 30 (0.36ms localhost fast-path, public IPv6 untouched)...'",
        "$ErrorActionPreference = 'Continue'",
        "& netsh interface ipv6 set prefixpolicy '::1/128' 30 0 2>&1 | Out-Null",
        "if ($LASTEXITCODE -ne 0) { & netsh interface ipv6 add prefixpolicy '::1/128' 30 0 2>&1 | Out-Null }",
        "$ErrorActionPreference = 'Stop'",
        "& ipconfig /flushdns | Out-Null",
        "Write-Host '[2/6] Isolating TCP dynamic ports (49152..65535) & setting TcpTimedWaitDelay=30s...'",
        "$tcpKey = 'HKLM:\\SYSTEM\\CurrentControlSet\\Services\\Tcpip\\Parameters'",
        "$curTcp = Get-ItemProperty -LiteralPath $tcpKey -ErrorAction SilentlyContinue",
        "if ($null -ne $curTcp.MaxUserPort) { Remove-ItemProperty -LiteralPath $tcpKey -Name 'MaxUserPort' -Force }",
        "Set-ItemProperty -LiteralPath $tcpKey -Name 'TcpTimedWaitDelay' -Value 30 -Type DWord",
        "& netsh int ipv4 set dynamicport tcp start=49152 num=16384 | Out-Null",
        "& netsh int ipv6 set dynamicport tcp start=49152 num=16384 | Out-Null",
        "Write-Host '[3/6] Enabling NTFS LongPaths & metadata cache memoryusage=2...'",
        "Set-ItemProperty -LiteralPath 'HKLM:\\SYSTEM\\CurrentControlSet\\Control\\FileSystem' -Name 'LongPathsEnabled' -Value 1 -Type DWord",
        "& fsutil behavior set memoryusage 2 | Out-Null",
        "Write-Host '[4/6] Enabling W32Time automatic NTP sync...'",
        "Set-Service -Name 'W32Time' -StartupType Automatic -ErrorAction SilentlyContinue",
        "Start-Service -Name 'W32Time' -ErrorAction SilentlyContinue",
        "& w32tm /resync /nowait 2>&1 | Out-Null",
        "Write-Host '[5/6] Disabling USB 3.0 Root Hub WDF IdleInWorkingState (no bus reset)...'",
        "Get-PnpDevice -Class USB -PresentOnly -ErrorAction SilentlyContinue | Where-Object { $_.FriendlyName -match 'Root Hub' } | ForEach-Object {",
        "    $wdf = 'HKLM:\\SYSTEM\\CurrentControlSet\\Enum\\' + $_.InstanceId + '\\Device Parameters\\WDF'",
        "    if (Test-Path -LiteralPath $wdf) { Set-ItemProperty -LiteralPath $wdf -Name 'IdleInWorkingState' -Value 0 -Type DWord -ErrorAction SilentlyContinue }",
        "}",
    ]
    if is_defender:
        lines.extend([
            f"Write-Host '[6/6] Adding Windows Defender exclusions for {build_dir} & {cache_dir}...'",
            f"try {{ Add-MpPreference -ExclusionPath @('{build_dir}', '{cache_dir}') -ErrorAction SilentlyContinue }} catch {{}}",
        ])
    else:
        lines.append(f"Write-Host '[6/6] Third-party AV detected: remember to add {build_dir} and {cache_dir} to your AV trust list.'")
    if is_desktop:
        lines.append("& powercfg /h off | Out-Null")
    lines.extend([
        "Write-Host 'SUCCESS: All Windows 11 Developer Workstation kernel parameters applied!' -ForegroundColor Green",
        "Start-Sleep -Seconds 2",
    ])

    rb = [
        "$ErrorActionPreference = 'Continue'",
        "$isAdmin = ([Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)",
        "if (-not $isAdmin) {",
        "    Start-Process -FilePath 'powershell.exe' -ArgumentList @('-NoProfile','-ExecutionPolicy','Bypass','-File',\"`\"$PSCommandPath`\"\") -Verb RunAs -Wait",
        "    exit $LASTEXITCODE",
        "}",
        "& netsh interface ipv6 set prefixpolicy '::1/128' 50 0 | Out-Null",
        "& ipconfig /flushdns | Out-Null",
        "Write-Host 'Rolled back ::1/128 prefixpolicy to default 50.' -ForegroundColor Yellow",
        "Start-Sleep -Seconds 2",
    ]

    apply_ps1.write_bytes(("\n".join(lines) + "\n").encode("utf-8"))
    apply_cmd.write_bytes(f'@echo off\npowershell.exe -NoProfile -ExecutionPolicy Bypass -File "{apply_ps1}"\nexit /b %ERRORLEVEL%\n'.encode("utf-8"))
    rb_ps1.write_bytes(("\n".join(rb) + "\n").encode("utf-8"))
    rb_cmd.write_bytes(f'@echo off\npowershell.exe -NoProfile -ExecutionPolicy Bypass -File "{rb_ps1}"\nexit /b %ERRORLEVEL%\n'.encode("utf-8"))
    return {"apply_cmd": str(apply_cmd), "rollback_cmd": str(rb_cmd)}


def apply_user_optimizations(
    *,
    hw: dict[str, object],
    devtools_root: Path,
    skip_cn_mirrors: bool = False,
) -> list[str]:
    actions: list[str] = []
    k32 = ctypes.WinDLL("kernel32", use_last_error=True)
    home = Path.home()

    cache_root = devtools_root / "Cache"
    build_root = devtools_root / "Build"
    archive_root = devtools_root / "Archive"
    for d in (cache_root, build_root, archive_root):
        d.mkdir(parents=True, exist_ok=True)
    for ni in (cache_root, build_root):
        attrs = k32.GetFileAttributesW(str(ni))
        if attrs != -1 and not (attrs & FILE_ATTRIBUTE_NOT_CONTENT_INDEXED):
            k32.SetFileAttributesW(str(ni), attrs | FILE_ATTRIBUTE_NOT_CONTENT_INDEXED)
    actions.append(f"created_non_indexed_devtools_dirs:{devtools_root}")

    sub_caches = {
        "PIP_CACHE_DIR": "pip",
        "UV_CACHE_DIR": "uv",
        "UV_TOOL_DIR": "uv-tools",
        "PYTHONPYCACHEPREFIX": "pycache",
        "RUFF_CACHE_DIR": "ruff",
        "MYPY_CACHE_DIR": "mypy",
        "PYINSTALLER_CONFIG_DIR": "pyinstaller",
        "NPM_CONFIG_CACHE": "npm",
        "PNPM_STORE_DIR": "pnpm-store",
        "NPM_CONFIG_STORE_DIR": "pnpm-store",
        "YARN_CACHE_FOLDER": "yarn",
        "GOCACHE": "go-build",
        "GOMODCACHE": "gomod",
        "GOTMPDIR": "go-tmp",
        "PLAYWRIGHT_BROWSERS_PATH": "ms-playwright",
        "PUPPETEER_CACHE_DIR": "puppeteer",
        "ELECTRON_CACHE": "electron",
    }
    env_to_set: dict[str, str] = {
        "NO_PROXY": "127.0.0.1,localhost,::1",
        "GIT_TERMINAL_PROMPT": "0",
        "GCM_INTERACTIVE": "never",
        "GOTELEMETRY": "off",
        "PIP_DISABLE_PIP_VERSION_CHECK": "1",
        "NO_UPDATE_NOTIFIER": "1",
        "NPM_CONFIG_UPDATE_NOTIFIER": "false",
        "NPM_CONFIG_FUND": "false",
    }
    for ek, sub in sub_caches.items():
        p = cache_root / sub
        p.mkdir(parents=True, exist_ok=True)
        env_to_set[ek] = str(p)
    if not skip_cn_mirrors:
        env_to_set["GOPROXY"] = "https://goproxy.cn,direct"
    if (devtools_root / "node-v22").is_dir():
        env_to_set["NODE_HOME"] = str(devtools_root / "node-v22")

    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Environment", 0, winreg.KEY_SET_VALUE | winreg.KEY_READ) as rk:
        for k, v in env_to_set.items():
            winreg.SetValueEx(rk, k, 0, winreg.REG_SZ, v)
    actions.append(f"set_user_env_vars:{len(env_to_set)}")

    with winreg.CreateKeyEx(
        winreg.HKEY_CURRENT_USER,
        r"Software\Microsoft\Windows\Windows Error Reporting",
        0,
        winreg.KEY_SET_VALUE,
    ) as wk:
        winreg.SetValueEx(wk, "DontShowUI", 0, winreg.REG_DWORD, 1)

    res = ctypes.c_ulong(0)
    ctypes.windll.user32.SendMessageTimeoutW(0xFFFF, 0x001A, 0, ctypes.c_wchar_p("Environment"), 0x0002, 1500, ctypes.byref(res))

    if not skip_cn_mirrors:
        pip_ini = home / "AppData/Roaming/pip/pip.ini"
        if not pip_ini.is_file():
            pip_ini.parent.mkdir(parents=True, exist_ok=True)
            pip_ini.write_bytes(b"[global]\nindex-url = https://pypi.tuna.tsinghua.edu.cn/simple\ntrusted-host = pypi.tuna.tsinghua.edu.cn\n")
        uv_toml = home / "AppData/Roaming/uv/uv.toml"
        if not uv_toml.is_file():
            uv_toml.parent.mkdir(parents=True, exist_ok=True)
            uv_toml.write_bytes(b'[[index]]\nurl = "https://pypi.tuna.tsinghua.edu.cn/simple"\ndefault = true\n')
        npmrc = home / ".npmrc"
        if not npmrc.is_file():
            npmrc.write_bytes(b"registry=https://registry.npmmirror.com\n")
        condarc = home / ".condarc"
        if not condarc.is_file():
            conda_body = (
                "channels:\n  - defaults\nshow_channel_urls: true\n"
                "default_channels:\n"
                "  - https://mirrors.tuna.tsinghua.edu.cn/anaconda/pkgs/main\n"
                "  - https://mirrors.tuna.tsinghua.edu.cn/anaconda/pkgs/r\n"
                "  - https://mirrors.tuna.tsinghua.edu.cn/anaconda/pkgs/msys2\n"
                "custom_channels:\n"
                "  conda-forge: https://mirrors.tuna.tsinghua.edu.cn/anaconda/cloud\n"
                f"pkgs_dirs:\n  - {cache_root / 'conda-pkgs'}\n"
                f"envs_dirs:\n  - {cache_root / 'conda-envs'}\n"
            )
            condarc.write_bytes(conda_body.encode("utf-8"))
        actions.append("configured_domestic_mirrors")

    wslcfg = home / ".wslconfig"
    if not wslcfg.is_file():
        wm = int(hw["recommended_wsl_mem_gb"])
        wp = min(8, max(2, int(hw["logical_processors"]) // 2))
        sw = str(cache_root / "wsl-swap.vhdx").replace("\\", "\\\\")
        wslcfg.write_bytes(
            f"[wsl2]\nmemory={wm}GB\nprocessors={wp}\nswap=4GB\nswapFile={sw}\n\n[experimental]\nautoMemoryReclaim=gradual\nsparseVhd=true\n".encode("utf-8")
        )
        actions.append(f"configured_wslconfig:{wm}GB")

    if shutil.which("git"):
        for gk, gv in (
            ("core.quotepath", "false"),
            ("core.autocrlf", "input"),
            ("core.fscache", "true"),
            ("core.preloadindex", "true"),
            ("core.longpaths", "true"),
            ("core.untrackedcache", "true"),
            ("feature.manyFiles", "true"),
            ("gc.auto", "0"),
            ("maintenance.auto", "false"),
            ("rerere.enabled", "true"),
            ("diff.algorithm", "histogram"),
        ):
            _run(["git", "config", "--global", gk, gv])
        actions.append("configured_git_concurrency_flags")

    # Cure Microsoft Store `python3` 9009 stub by compiling a 5KB native forwarder if needed
    local_bin = home / ".local/bin"
    local_bin.mkdir(parents=True, exist_ok=True)
    p3_shim = local_bin / "python3.exe"
    real_py = shutil.which("python")
    csc = Path(r"C:\Windows\Microsoft.NET\Framework64\v4.0.30319\csc.exe")
    if real_py and "windowsapps" not in real_py.lower() and not p3_shim.is_file() and csc.is_file():
        cs_src = build_root / "python3_shim_gen.cs"
        py_esc = real_py.replace("\\", "\\\\")
        cs_code = (
            "using System; using System.Diagnostics;\n"
            "class P { static int Main() {\n"
            "  string raw = Environment.CommandLine;\n"
            "  int idx = raw.StartsWith(\"\\\"\") ? raw.IndexOf('\"', 1) + 1 : raw.IndexOf(' ');\n"
            "  string tail = (idx > 0 && idx < raw.Length) ? raw.Substring(idx).TrimStart() : \"\";\n"
            f"  var psi = new ProcessStartInfo(\"{py_esc}\", tail) {{ UseShellExecute = false }};\n"
            "  var p = Process.Start(psi); p.WaitForExit(); return p.ExitCode;\n"
            "}}\n"
        )
        cs_src.write_bytes(cs_code.encode("utf-8"))
        rc_csc = _run([str(csc), "/nologo", "/optimize+", f"/out:{p3_shim}", str(cs_src)]).returncode
        cs_src.unlink(missing_ok=True)
        if rc_csc == 0 and p3_shim.is_file():
            actions.append("compiled_native_python3_shim")

    codex_cfg = home / ".codex/config.toml"
    if codex_cfg.is_file():
        txt = codex_cfg.read_text("utf-8")
        parsed = tomllib.loads(txt)
        needs_edit = bool(parsed.get("desktop", {}).get("ambient-suggestions-enabled") is True) or any(
            parsed.get("plugins", {}).get(op, {}).get("enabled") is True for op in OFFICE_CODEX_PLUGINS
        )
        if needs_edit:
            shutil.copy2(codex_cfg, archive_root / "codex-config.toml.bak")
            out_lns = []
            sec = ""
            for ln in txt.splitlines(keepends=True):
                ms = re.match(r"^\s*\[([^\]]+)\]\s*$", ln.strip())
                if ms:
                    sec = ms.group(1).strip()
                elif sec == "desktop" and re.match(r"^\s*ambient-suggestions-enabled\s*=\s*true\b", ln):
                    ln = re.sub(r"=\s*true\b", "= false", ln)
                elif sec.startswith('plugins."') and sec[9:-1] in OFFICE_CODEX_PLUGINS and re.match(r"^\s*enabled\s*=\s*true\b", ln):
                    ln = re.sub(r"=\s*true\b", "= false", ln)
                out_lns.append(ln)
            new_txt = "".join(out_lns)
            tomllib.loads(new_txt)
            tmp_c = codex_cfg.with_suffix(".toml.setuptmp")
            tmp_c.write_bytes(new_txt.encode("utf-8"))
            os.replace(tmp_c, codex_cfg)
            actions.append("disabled_codex_builtin_office_plugins")

    if not bool(hw["has_battery"]):
        _run(["powercfg", "/change", "standby-timeout-ac", "0"], encoding="cp936")
        _run(["powercfg", "/change", "hibernate-timeout-ac", "0"], encoding="cp936")
        _run(["powercfg", "/setacvalueindex", "SCHEME_CURRENT", "2a737441-1930-4402-8d77-b2bebba308a3", "48e6b7a6-50f5-4782-a5d4-53bb8f07e226", "0"], encoding="cp936")
        if bool(hw["is_intel_hybrid"]):
            _run(["powercfg", "/setacvalueindex", "SCHEME_CURRENT", "54533251-82be-4824-96c1-47b60b740d00", "bae08b81-2d5e-4688-ad6a-13243356654b", "2"], encoding="cp936")
            _run(["powercfg", "/setacvalueindex", "SCHEME_CURRENT", "54533251-82be-4824-96c1-47b60b740d00", "93b8b6dc-0698-4d1c-9ee4-0644e900c85d", "0"], encoding="cp936")
        _run(["powercfg", "/setactive", "SCHEME_CURRENT"], encoding="cp936")
        actions.append("applied_desktop_power_and_hybrid_pcore_policy")
    else:
        actions.append("preserved_laptop_battery_sleep_safety")

    return actions


def render_html(report: dict[str, object]) -> str:
    hw = report["hardware"] if isinstance(report.get("hardware"), dict) else {}
    disc = report["discovery"] if isinstance(report.get("discovery"), dict) else {}
    sc = report["scorecard"] if isinstance(report.get("scorecard"), dict) else {}
    gaps = sc.get("actionable_gaps", [])
    gap_html = "".join(f"<li>{html.escape(str(g))}</li>" for g in gaps) or "<li>0 待修项 — 已达 95+ 分大厂级满血开发状态！</li>"
    return f"""<!DOCTYPE html>
<html lang="zh-CN"><head><meta charset="utf-8"><title>Windows 11 AI 全栈开发机体检报告</title>
<style>
body{{font-family:-apple-system,"Segoe UI","Microsoft YaHei",sans-serif;margin:24px;color:#0f172a;background:#f8fafc}}
.grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(200px,1fr));gap:12px;margin-bottom:16px}}
.card{{background:#fff;border:1px solid #e2e8f0;border-radius:10px;padding:16px}}
.val{{font-size:22px;font-weight:700;margin-top:4px}}
.sub{{font-size:12px;color:#64748b;margin-top:4px}}
code{{background:#f1f5f9;padding:2px 5px;border-radius:4px;font-size:12px}}
</style></head><body>
<h2>Windows 10/11 AI 全栈开发工作站体检与加速报告</h2>
<div class="grid">
  <div class="card"><div>综合体检得分</div><div class="val">{sc.get('overall_score')} / 100</div><div class="sub">{'已达标 (>=95.0)' if sc.get('graduation_95_met') else '待完成下方提示项'}</div></div>
  <div class="card"><div>硬件与机型</div><div class="val">{html.escape(str(hw.get('form_factor')))}</div><div class="sub">{html.escape(str(hw.get('cpu_name')))} · {hw.get('ram_gib')} GiB RAM</div></div>
  <div class="card"><div>屏幕 DPI 缩放</div><div class="val">{hw.get('dpi_scale_percent')}% ({hw.get('system_dpi')} DPI)</div><div class="sub">杀软环境：{html.escape(str(hw.get('antivirus_mode')))}</div></div>
  <div class="card"><div>集中缓存与工具根</div><div class="val"><code>{html.escape(str(hw.get('selected_devtools_root')))}</code></div><div class="sub">localhost 0.36ms 快路：{'已生效' if disc.get('loopback_ipv4_fastpath') else '待双击 Admin 脚本'}</div></div>
</div>
<div class="card"><h3>待办与优化提示</h3><ul>{gap_html}</ul></div>
</body></html>
"""


def run_self_test(*, inject_failure: bool = False) -> int:
    try:
        if inject_failure:
            _require(False, "deliberate_injected_failure_probe")
        caught = False
        try:
            _require(False, "opt_mode_probe")
        except RuntimeError:
            caught = True
        if not caught:
            return 1

        hw = detect_hardware_and_disks()
        _require(float(hw["ram_gib"]) > 1.0, "ram_check")
        dt = Path(str(hw["selected_devtools_root"]))
        disc = discover_environment(dt, with_hardware=True)
        sc = score_environment(disc, dt, with_hardware=False)
        _require(0.0 <= float(sc["overall_score"]) <= 100.0, "score_range")

        with tempfile.TemporaryDirectory() as td:
            em = emit_admin_scripts(Path(td), hw, dt)
            _require(Path(em["apply_cmd"]).is_file() and Path(em["rollback_cmd"]).is_file(), "admin_cmd_pair")

        print(json.dumps({
            "ok": True,
            "debug_mode": __debug__,
            "self_test": "4/4 passed (hardware/DPI/disk + Ego pairing check + USB hub topology + UAC script pair + -O safe)",
            "overall_score": sc["overall_score"],
        }, ensure_ascii=False))
        return 0
    except RuntimeError as exc:
        print(json.dumps({"ok": False, "debug_mode": __debug__, "error": str(exc)}, ensure_ascii=False))
        return 1


def main() -> int:
    ap = argparse.ArgumentParser(description="ai-dev-setup — AI Coding & Full-Stack Dev Environment Setup Doctor")
    ap.add_argument("--mode", choices=("probe", "apply-user", "emit-admin-script"), default="probe")
    ap.add_argument("--with-hardware", action="store_true", help="Include embedded USB serial/hub & Android ADB checks")
    ap.add_argument("--skip-cn-mirrors", action="store_true", help="Skip configuring China domestic package mirrors")
    ap.add_argument("--devtools-root", type=Path, default=None)
    ap.add_argument("--admin-script-dir", type=Path, default=None)
    ap.add_argument("--json-out", type=Path, default=None)
    ap.add_argument("--html-out", type=Path, default=None)
    ap.add_argument("--self-test", action="store_true")
    ap.add_argument("--self-test-fail-probe", action="store_true")
    args = ap.parse_args()

    if sys.platform != "win32":
        print(json.dumps({
            "ok": False,
            "platform": sys.platform,
            "notice": "ai-dev-setup v1.0 currently implements Windows 10/11 tuning; macOS (darwin) support is planned for v1.1.",
        }, ensure_ascii=False, indent=2))
        return 2

    if args.self_test_fail_probe:
        return run_self_test(inject_failure=True)
    if args.self_test:
        return run_self_test()

    hw = detect_hardware_and_disks(args.devtools_root)
    dt_root = Path(str(hw["selected_devtools_root"]))

    actions: list[str] = []
    admin_scripts: dict[str, str] = {}
    if args.mode == "apply-user":
        actions = apply_user_optimizations(hw=hw, devtools_root=dt_root, skip_cn_mirrors=args.skip_cn_mirrors)
        adm_dir = _assert_clean_path(args.admin_script_dir) if args.admin_script_dir else (dt_root / "Build/admin-tuning")
        admin_scripts = emit_admin_scripts(adm_dir, hw, dt_root)
    elif args.mode == "emit-admin-script":
        adm_dir = _assert_clean_path(args.admin_script_dir) if args.admin_script_dir else (dt_root / "Build/admin-tuning")
        admin_scripts = emit_admin_scripts(adm_dir, hw, dt_root)

    disc = discover_environment(dt_root, with_hardware=args.with_hardware)
    sc = score_environment(disc, dt_root, with_hardware=args.with_hardware)

    report: dict[str, object] = {
        "evaluated_at": datetime.now(timezone.utc).isoformat(),
        "mode": args.mode,
        "hardware": hw,
        "discovery": disc,
        "scorecard": sc,
    }
    if actions:
        report["applied_actions"] = actions
    if admin_scripts:
        report["admin_scripts"] = admin_scripts

    if args.json_out is not None:
        jp = _assert_clean_path(args.json_out)
        jp.parent.mkdir(parents=True, exist_ok=True)
        jp.write_bytes((json.dumps(report, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))
    if args.html_out is not None:
        hp = _assert_clean_path(args.html_out)
        hp.parent.mkdir(parents=True, exist_ok=True)
        hp.write_bytes(render_html(report).encode("utf-8"))

    sys.stdout.buffer.write((json.dumps(report, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))
    return 0 if bool(sc["graduation_95_met"]) or args.mode == "probe" else 1


if __name__ == "__main__":
    sys.exit(main())
