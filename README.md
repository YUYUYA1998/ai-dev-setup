# AI 开发环境一键配置（`ai-dev-setup`）

**15 分钟把一台全新（或系统盘总红、偶发卡顿）的电脑，无损调优为 95+ 分的大厂级 AI 编程与全栈开发工作站。**

- **零第三方依赖**：100% Python 3.10+ 标准库 + 系统原生 API，单文件透明可审计
- **双栖开箱即用**：既可下载压缩包**双击 `.cmd` 零命令运行**，也可放入 **Claude Code / Codex / Cursor / Antigravity** 作为零常驻 Token 的按需 Skill 一句话驱动
- **硬件拓扑自适应**：自动识别多盘台式机 vs 单盘轻薄笔记本、Intel 12/13/14 代大小核 vs AMD Ryzen、系统自带防护 vs 第三方杀软
- **安全可回滚**：用户态全静默幂等配置；需管理员权限项合并生成唯一 1 个 `Apply-DevAdminTuning.cmd`，同目录自动备份并配齐一键还原脚本 `Rollback-DevAdminTuning.cmd`
- **跨平台规划**：`v1.0` 已全量支持 **Windows 10 / 11（64 位）**；**macOS（Apple Silicon / Intel）** 适配规划于 `v1.1` 推出

---

## 核心解决哪些隐形开发痛点？（Windows 10 / 11）

| 常见暗坑 | 底层真实根因 | `ai-dev-setup` 的一键解法 |
| --- | --- | --- |
| **访问 `localhost` 偶发硬等 2 秒** | Windows `dnsapi.dll` 在内核内部解析 `localhost`，**完全无视 `hosts` 文件**，按 RFC 6724 默认先连 `::1`（优先级 `50 > IPv4 35`），遇仅监听 `127.0.0.1` 的本地服务就罚站 2045ms 超时才回退 | 单条 RFC 6724 前缀调整 `::1/128 -> 30`，实测回环建连从 **`2045ms` 降至 `0.36ms`**，同时 **100% 保留公网 IPv6 上网（`::/0 = 40`）** |
| **C 盘慢性爆满 + Git 仓库满地 `__pycache__`** | 各语言包管理器默认把几十 GB 缓存塞进 `C:\Users\<你>\AppData`；`PYTHONDONTWRITEBYTECODE=1` 虽不生脏文件却牺牲导入速度 | 自动选大容量非 C 数据盘建 `<DataDrive>:\DevTools\Cache`（单盘本自动回退 `C:\DevTools`），迁出 `pip / uv / conda / npm / pnpm / yarn / go / GOTMPDIR / playwright` 等 20+ 缓存并打 `0x2000` 免搜索索引标；用 `PYTHONPYCACHEPREFIX` **既享 100% 字节码提速，又让所有源码仓永远 0 `__pycache__`** |
| **12/13/14 代酷睿后台编译慢如蜗牛** | 无前台窗口（`CREATE_NO_WINDOW`）的后台打包与单测进程在平衡模式默认策略下易被系统赶去慢速 E-Core 小核排队 | 自动通过 `GetSystemPowerStatus` 识别机型：无电池台式机插电下解锁短突发首选大核（空闲仍保 5% 省电）；**带电池笔记本 100% 保留合盖与电池安全休眠** |
| **本地 `3000/5173/5432/8080` 端口莫名被占** | 老旧代理/加速器曾在注册表写死 `MaxUserPort=15000`，导致系统临时出站端口闯入开发端口段 | 清除异常旧键，恢复 IANA 官方动态端口池 `49152..65535` + `TcpTimedWaitDelay=30s`，并配齐 `WER DontShowUI=1` 防后台测试崩溃弹窗卡死流水线 |
| **多 AI Agent 并发跑 Git 互锁 / 输 `python3` 弹应用商店** | 多 `git worktree` 并发提交触发后台随机 `git gc --auto` 争锁；`WindowsApps\python3.exe` 空壳报 `Exit 9009` | 全局设 `gc.auto=0`、`GIT_TERMINAL_PROMPT=0`、`feature.manyFiles=true` 及自适应 `.wslconfig`（`autoMemoryReclaim=gradual`）；用系统内置 `csc.exe` 自动生成 `5 KB` 原生 `~/.local/bin/python3.exe` 转发垫片 |
| **AI 客户端隐形上下文暗税与浏览器技能悬空** | Codex 桌面端默认开启 5 个重型内置办公插件白吃上下文；装了 `ego-browser` 技能却没装浏览器本体 | 用 `tomllib` 校验备份后关闭 Codex 5 个办公插件与静默建议；**自动强校验 `ego-browser` 技能必须配对已安装的 Ego 浏览器桌面端（`ego lite`）** |

---

## 快速上手（3 种用法任选）

### 方法 1：下载 Release 压缩包，双击即用（零命令）

1. 在本仓库右侧 **Releases** 下载最新的 **`ai-dev-setup-v1.0.zip`** 并完整解压（包内自带详细的 [`QUICKSTART-使用说明.md`](QUICKSTART-使用说明.md)）。
2. 双击 **`1-只读体检-Probe.cmd`**：0 系统改动，秒出并打开当前电脑的 HTML 可视化体检单。
3. 双击 **`2-一键优化-ApplyUser.cmd`**：自动配齐全部用户态环境，并在 `admin-tuning\` 文件夹下生成合并版管理员脚本。
4. 进入 `admin-tuning\` 双击一次 **`Apply-DevAdminTuning.cmd`** 点「是」，再跑一次体检确认 **`>= 95.0 / 100`** 即可满血开干！（如需还原回环优先级，双击同目录 `Rollback-DevAdminTuning.cmd` 即可。）

### 方法 2：装进 AI 编程助手当 Skill 一句话驱动

将本仓库克隆或解压到对应 AI 助手的 `skills` 目录：

| AI 客户端 | 放置目录路径 |
| --- | --- |
| **OpenAI Codex** | `%USERPROFILE%\.codex\skills\ai-dev-setup` |
| **Claude Code** | `%USERPROFILE%\.claude\skills\ai-dev-setup` |
| **Cursor / Antigravity** | `%USERPROFILE%\.agents\skills\ai-dev-setup` |

然后在对话框里直接说：
> **`用 ai-dev-setup 帮我先只读体检这台电脑，再一键优化开发环境`**

> **注意**：若同时配合 `ego-browser` 网页自动化技能使用，请先安装 **Ego 浏览器桌面端（`ego lite`）**，脚本会自动核验技能与浏览器客户端是否配对就绪。

### 方法 3：Python 命令行直跑（支持硬件开发档与海外网络档）

```powershell
# 1. 纯只读体检（0 改动，输出 HTML 报告）
python scripts\setup_doctor.py --mode probe --html-out report.html

# 2. 标准全栈开发一键优化（默认自动配置清华 TUNA / npmmirror / goproxy.cn 国内高速镜像）
python scripts\setup_doctor.py --mode apply-user --html-out report-after.html

# 3. 嵌入式串口(ESP32/STM32) + Android 真机开发者：追加 --with-hardware
#    额外开启 ADB 单一版本核验与纯 Win32 cfgmgr32 扩展坞 USB Hub 级联拓扑诊断（<3ms，不打开/占用任何 COM 口）
python scripts\setup_doctor.py --mode apply-user --with-hardware --html-out report-hw.html

# 4. 海外网络环境（跳过国内镜像源配置）：追加 --skip-cn-mirrors
python scripts\setup_doctor.py --mode apply-user --skip-cn-mirrors --html-out report-intl.html
```

---

## 目录结构与透明审计

```text
ai-dev-setup/
├── QUICKSTART-使用说明.md                # 解压即看的零门槛 3 分钟分步指南
├── 1-只读体检-Probe.cmd                  # Windows 双击只读体检启动器（0 系统改动）
├── 2-一键优化-ApplyUser.cmd              # Windows 双击用户态调优 + 生成管理员脚本启动器
├── README.md                             # 项目主页与痛点对照总览
├── SKILL.md                              # AI 编程助手 Skill 标准定义（日常 0 常驻 Token）
├── scripts/
│   └── setup_doctor.py                   # 核心零依赖体检与调优引擎（支持 python -O --self-test）
├── references/
│   └── windows-deep-tuning-guide.md      # Windows 内核参数原理与手工还原命令速查
└── LICENSE                               # MIT 开源许可证
```

底层原理与手工回滚命令详单请参阅：[references/windows-deep-tuning-guide.md](references/windows-deep-tuning-guide.md)。

---

## 配套姐妹项目

- **[`ai-dev-backup`](https://github.com/YUYUYA1998/ai-dev-backup)** — 面向一人公司 / 独立开发者 / AI 玩家的**极省空间、可秒级回滚**轻量备份套件 + 标准 AI Agent Skill（Restic 加密块级去重、GFS 7日/4周/12月封顶留存、含密钥扫描门禁的 Git 私库安全同步、满 30 天冷备已核自动瘦身）。配完开发环境后直接装上它，一键守住代码与重要数据底线。
