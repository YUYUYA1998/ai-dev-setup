# AI 开发环境一键配置（ai-dev-setup）开箱使用说明

欢迎使用 **AI 开发环境一键配置工具包（`ai-dev-setup`）**！
本工具包 **零第三方依赖**（仅需本机装有 Python 3.10+），把实战打磨出的底层编译缓存、毫秒级本地回环、多 Agent Git 防死锁与 AI 编码助手减负浓缩成**双击即用、随时可还原**的一键方案。

- **当前已全量支持**：Windows 10 / Windows 11（64 位，台式机与笔记本自适应）
- **跨平台路线图**：macOS（Apple Silicon / Intel）一键调优适配规划中（`v1.1`）

---

## 前置条件
- 已安装 **Python 3.10 或更高版本**（终端输入 `python --version` 能看到版本号即可；新电脑可用 `winget install Python.Python.3.12` 或从 python.org / Miniconda 安装）。

---

## 方式一：最省心双击运行（不用敲一行命令）

先把压缩包**完整解压**到任意文件夹（不要直接在压缩包预览窗里双击）：

1. **第 1 步（只读体检，0 改动）**：
   双击 **`1-只读体检-Probe.cmd`**。
   只读扫描硬件、磁盘、回环延迟、缓存路径和 AI 客户端，几秒后自动生成并打开可视化报告 `开发环境体检报告.html`。
2. **第 2 步（一键静默配齐用户态参数 + 生成管理员脚本）**：
   双击 **`2-一键优化-ApplyUser.cmd`**。
   自动完成 20+ 编译缓存迁出系统盘、`PYTHONPYCACHEPREFIX` 零 `__pycache__` 源码树、四大国内镜像源、Git 多工作树并发防死锁、WSL2 内存渐进回收护栏与 Codex 内置办公插件减负，并在当前目录 `admin-tuning\` 下生成管理员内核脚本。
3. **第 3 步（点 1 次 UAC“是”，固化 `0.36ms` localhost 快路与内核参数）**：
   进入解压目录下的 **`admin-tuning\`** 文件夹，双击 **`Apply-DevAdminTuning.cmd`**，在系统弹窗点一次 **「是」** 即可（同目录同时生成了原配置备份与一键还原脚本 **`Rollback-DevAdminTuning.cmd`**）。
4. **第 4 步（确认 95+ 分毕业）**：
   再双击一次 **`1-只读体检-Probe.cmd`**，看到报告总分 **`>= 95.0 / 100`** 即大功告成！

---

## 方式二：装进 AI 编程助手当 Skill 一句话驱动（推荐 AI 重度用户）

本文件夹本身就是标准 Agent Skill（已设 `disable-model-invocation: true`，平时 **0 常驻 Token 消耗**，点名时才加载）：

1. 将解压后的整个 **`ai-dev-setup`** 文件夹复制到你常用的 AI 客户端技能目录：
   - **OpenAI Codex**：`%USERPROFILE%\.codex\skills\ai-dev-setup`
   - **Claude Code**：`%USERPROFILE%\.claude\skills\ai-dev-setup`
   - **Cursor / Antigravity**：`%USERPROFILE%\.agents\skills\ai-dev-setup`
2. 直接在对话框里对 AI 说：
   > **`用 ai-dev-setup 帮我先只读体检这台电脑，再一键优化开发环境`**

> **关于 `ego-browser` 浏览器技能的特别提醒**：
> 如果你的 AI 助手同时装了 `ego-browser` 网页自动化技能，**必须提前安装 Ego 浏览器桌面端（`ego lite`）搭配使用**。本工具会自动检测 `ego-browser` 技能与 Ego 浏览器客户端是否已成对安装，避免悬空报错。

---

## 方式三：终端命令行进阶参数（嵌入式真机 / 海外网络 / 指定盘符）

```powershell
# 1. 纯只读体检（0 改动）
python scripts\setup_doctor.py --mode probe --html-out probe.html

# 2. 嵌入式(ESP32/STM32串口) + Android ADB 真机开发者：加 --with-hardware
#    额外检查 ADB 单一版本防互踢，并用原生 Win32 cfgmgr32 诊断扩展坞 USB Hub 串口级联拓扑（不占串口）
python scripts\setup_doctor.py --mode apply-user --with-hardware --html-out after.html

# 3. 海外网络环境（不配置清华 TUNA / npmmirror / goproxy.cn 国内镜像）：加 --skip-cn-mirrors
python scripts\setup_doctor.py --mode apply-user --skip-cn-mirrors --html-out after.html

# 4. 手动指定工具与缓存盘路径（默认自动挑选剩余 >=60GB 的最大非 C 固定盘，单盘笔记本自动回退 C:\DevTools）
python scripts\setup_doctor.py --mode apply-user --devtools-root E:\DevTools --html-out after.html
```

---

## 安全边界与一键还原

每一项底层原理与手工还原命令都公开写在 [`references/windows-deep-tuning-guide.md`](references/windows-deep-tuning-guide.md) 中：
- **不伤公网 IPv6**：`::1/128 -> 30` 仅调整本机回环，公网 IPv6（`::/0 = 40`）完全不受影响；双击 `Rollback-DevAdminTuning.cmd` 秒级恢复默认 `50`。
- **保护笔记本续航与合盖安全**：自动检测电池，带电池笔记本 **100% 保留合盖与电池安全休眠**，绝不强改成永不休眠。
- **改前必备份**：修改 `~/.codex/config.toml` 或内核回环策略前，均自动在 `<DevTools>\Archive\` 保存时间戳备份并做语法强校验。
