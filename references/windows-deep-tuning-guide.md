# Windows 10/11 深度研发调优底层原理速查（透明可审计 · 可随时回滚）

本页公开说明 `setup_doctor.py` 修改的每一项系统参数背后的操作系统原理与精确还原命令。

## 1. 为什么 `netsh interface ipv6 set prefixpolicy ::1/128 30 0` 能把 `localhost` 从 2045ms 降到 0.36ms？
- 在 Windows 10/11 中，系统 DNS 客户端（`dnsapi.dll`）对主机名 `localhost` 走内部快速解析，不读取 `C:\Windows\System32\drivers\etc\hosts`，而是同时返回 `[::1, 127.0.0.1]` 并依据 RFC 6724 前缀策略表排序。
- Windows 默认表中 `::1/128` 优先级为 `50`，IPv4 映射地址 `::ffff:0:0/96` 优先级为 `35`，公网 IPv6 `::/0` 为 `40`。当本地开发服务仅绑定 `127.0.0.1` 时，客户端首选连接 `::1` 会遭遇约 2 秒的 TCP SYN 重试超时后才回退 `127.0.0.1`。
- 将 `::1/128` 优先级设为 `30`（`< 35`）后，`localhost` 首选 `127.0.0.1`（约 `0.3~1ms`），而公网 IPv6 `::/0` 仍保持 `40 > 35` 完全不受影响，显式访问 `[::1]` 亦正常工作。
- **一键还原原厂默认**：管理员终端执行 `netsh interface ipv6 set prefixpolicy ::1/128 50 0`。

## 2. 为什么用 `PYTHONPYCACHEPREFIX` 而不是 `PYTHONDONTWRITEBYTECODE=1`？
- `PYTHONDONTWRITEBYTECODE=1` 会彻底禁用 `.pyc` 字节码缓存，拖慢大型 Python 项目和 `pytest` 的每次启动导入速度。
- Python 3.8+ 原生支持的 `PYTHONPYCACHEPREFIX=<Cache>\pycache` 会把编译好的 `.pyc` 镜像树集中存放到统一缓存盘，**既享受 100% 字节码加速，又让所有业务 Git 仓库保持绝对干净（0 `__pycache__` 目录）**。

## 3. 为什么多路 AI 助手并发写代码必须设 `git config --global gc.auto 0`？
- 当多个终端或 AI Worker 同时在同一仓库的不同 `git worktree` 提交/拉取时，Git 默认后台自动触发的 `git gc --auto` 会争抢仓库级锁并留下 `.git/gc.log` 阻塞后续操作。关闭随机触发、改在空闲时段执行 `git maintenance run --task=commit-graph --task=loose-objects` 更稳更快。

## 4. TCP 动态端口池隔离（`49152..65535`）与 `TcpTimedWaitDelay=30`
- 部分老旧代理/加速器工具会在 `HKLM\SYSTEM\CurrentControlSet\Services\Tcpip\Parameters` 写入 `MaxUserPort=15000`，导致系统临时出站端口落入 `1024..15000`，冷不防抢占 `3000 / 5173 / 5432 / 8000 / 8080` 本地开发服务端口。清理该旧键并锁定 IANA 标准动态范围 `49152..65535` + `30s` `TIME_WAIT` 回收可根治 `Address already in use` 幽灵报错。

## 5. `ego-browser` 技能配对说明
- `ego-browser` 自动化技能依赖 **Ego 浏览器桌面端（`ego lite`）** 提供的独立 TaskSpace 与用户态上下文支持；使用该技能前须先安装 Ego 浏览器客户端，脚本会自动检测两端配对状态。
