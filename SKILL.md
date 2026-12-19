---
name: ai-dev-setup
description: "AI 开发环境一键配置与体检技能（ai-dev-setup，当前支持 Windows 10/11，后续扩展 macOS）：自动探测多盘/单盘与台式/笔记本拓扑，一键配置 20+ 编译缓存离系统盘与 PYTHONPYCACHEPREFIX 零脏件源码树、0.36ms localhost 快路、酷睿大小核后台编译解锁、国内高速镜像、Git 并发防锁、AI 客户端减负与可选 --with-hardware 硬件联调套件。"
disable-model-invocation: true
---

# AI 开发环境一键配置（`ai-dev-setup`）

本技能用于将新装机或日常在用的开发电脑在 **15 分钟内无损调优至 95+ 分满血开发状态**（零第三方 Python 依赖，支持幂等重跑与一键回退；`v1.0` 已全量适配 **Windows 10 / 11**，`macOS` 适配规划中）。

底层原理与手工还原命令见 [references/windows-deep-tuning-guide.md](references/windows-deep-tuning-guide.md)。

## 一、核心解决的 6 大开发痛点（Windows 10 / 11）

1. **系统盘慢性爆满与源码树满地 `__pycache__`**：自动识别大容量非 C 数据盘建立 `<DataDrive>:\DevTools`（单 C 盘笔记本自动回退 `C:\DevTools`），将 `pip / uv / conda / npm / pnpm / yarn / go / GOTMPDIR / playwright` 等 20+ 缓存集中外置并打免索引标（`0x2000`）；启用 `PYTHONPYCACHEPREFIX` 与 `RUFF_CACHE_DIR`，**既享 100% 字节码加速，又让所有 Git 仓库永远 0 `__pycache__` 脏文件**。
2. **访问 `localhost` 偶发硬等 2 秒（`2045ms → 0.36ms`）**：Windows `dnsapi.dll` 内置解析 `localhost` 绕过 `hosts` 并优先撞 IPv6 `::1`；通过单条 RFC 6724 前缀优先级调整（`::1/128 -> 30 < IPv4 35`）实现毫秒级直连，同时 **100% 保留公网 IPv6（`::/0 = 40`）**。
3. **12/13/14 代酷睿异构 CPU 后台无窗编译被压进慢速小核（E-Core）**：无电池台式机插电下将短突发调度设为「首选高性能大核」（空闲仍保 5% 省电）；带电池笔记本自动保留合盖与电池安全休眠。
4. **多工作树 / 多 AI Agent 并行操作 Git 互锁与弹窗卡死**：全局配置 `gc.auto=0`、`maintenance.auto=false`、`GIT_TERMINAL_PROMPT=0`、`GCM_INTERACTIVE=never`、`feature.manyFiles=true` 及 `pip / uv / conda / npm / go` 国内高速镜像（海外网络可加 `--skip-cn-mirrors` 跳过），并用系统内置 `csc.exe` 生成原生 `python3.exe` 垫片终结微软商店 `9009` 假入口。
5. **AI 编码客户端隐形上下文减负与浏览器成对核验**：自动备份并关闭 Codex 桌面端默认常开的 5 个重型内置办公插件与静默建议；**若使用 `ego-browser` 技能，自动强校验本机是否已配对安装 Ego 浏览器桌面端（`ego lite`），未装客户端时显式提醒先装浏览器搭配使用**。
6. **模块化嵌入式/手机真机联调（`--with-hardware`）**：按需传入 `--with-hardware` 时，自动增加 `ADB` 单一版本防互踢检查、USB 选择性暂停/根集线器防断电配置与扩展坞 USB Hub 级联串口拓扑诊断。

## 二、Agent 或开发者 3 步执行流程

1. **只读体检摸底（0 系统改动，输出 HTML 体检单）**：
   `python "<技能目录>/scripts/setup_doctor.py" --mode probe --html-out "$env:TEMP\ai-dev-probe.html"`（真机联调加 `--with-hardware`）
2. **一键静默完成用户态调优并生成合并版管理员脚本**：
   `python "<技能目录>/scripts/setup_doctor.py" --mode apply-user --html-out "$env:TEMP\ai-dev-after.html"`（海外网络加 `--skip-cn-mirrors`）
3. **双击 1 次生成的管理员脚本（全程最多 1 次 UAC 确认）**：
   运行输出路径中的 `Apply-DevAdminTuning.cmd`（同目录自动生成原配置备份与一键还原脚本 `Rollback-DevAdminTuning.cmd`），重跑第 1 步确认总分 `>= 95.0` 即可满血开干！
