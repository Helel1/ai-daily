# tent_vps

最后核验：2026-12-02

## 当前信息

| 项 | 值 |
|---|---|
| SSH 别名 | `vps_my_tent`（`~/.ssh/config`），用户 `ubuntu`，端口 22 |
| 主机名 | `VM-0-14-ubuntu` |
| 系统 | Ubuntu 26.04 LTS，Python 3.14.4，内存 2GB |
| 时区 | CST（+0800） |
| 已装 | screen 4.9.1、tmux 3.6a、docker、cron |
| sudo | 免密 |
| 到期时间 | 待确认 |
| 服务商 / 区域 | 待确认 |

运行服务：

- Project E 告警自动处理（见下）
- Docker（有 containerd/docker.service，具体容器待确认）

## Project E 告警自动处理

对象：`http://43.163.97.96` 采集平台「运维告警-采集平台」页签。把当前账号负责的未处理告警批量改成「处理中」。

部署路径：`/home/ubuntu/project_e_alerts/`

| 文件 | 作用 |
|---|---|
| `project_e_alerts.py` | 核心逻辑：登录取 token → 拉未处理告警 → PUT 批量标记；可单独跑一轮 |
| `scheduler.py` | 常驻调度器，到点触发，单轮异常不退出 |
| `.env` | `PROJECT_E_USER` / `PROJECT_E_PASS` / `PROJECT_E_CODE`，权限 600 |
| `set_password.py` | 交互改密码写入 `.env`，单引号转义，不回显 |
| `start_screen.sh` / `stop_screen.sh` | screen 会话 `project_e` 的启停（幂等） |
| `run.sh` | 手动跑一轮，加载 `.env` 后追加日志 |
| `README.md` | 目录内运维速查 |
| `logs/app.log` | 日志，超 1MB 轮转为 `app.log.1` |
| `.venv/` | Python venv，requests 2.34.2 + pycryptodome |

运行方式：screen 会话 `project_e` 里跑 `scheduler.py`，每天 **09:30 / 13:30 / 17:30** 各一轮。
crontab 只留一行 `@reboot sleep 60 && ~/project_e_alerts/start_screen.sh`，负责重启后拉起。

凭证：密码只存在于服务器 `.env`（600），本机不保存。改密码用 `.venv/bin/python set_password.py`。

## 已验证的经验

### 接口侧

- **登录用户名是完整邮箱**，不是 `veridia_04`，用后者报 `User does not exist`。
- **邮箱验证码是假的**，`code` 填任意值（`123456`）即可，不要点「发送邮箱验证码」。
- **本站不用 Cookie**，认证靠 `X-Access-Token` 请求头 + `tenant-id: 0`。
- 密码先取 `GET /sandalwood/sys/getEncryptedString` 的 key/iv，再 **AES-CBC / ZeroPadding / Base64** 加密。key/iv 实测固定，但每次仍应重新取。
- 拉列表用 `handleFlag=0` + `serviceType=采集平台`，并加 `superQueryParams`（`principalName like 当前账号`）；不加会返回**所有负责人**的告警。
- 批量标记是 **PUT** `/acquisition-app/autocolletion/batchUpdateWarn`，body 为 JSON 数组；**空数组服务端报 500**，调用前必须保证至少 1 条 id。
- token 的 JWT `exp` 看着只有约 1 分钟，但服务端不严格校验，10 分钟后仍可用；脚本每次运行都重新登录，规避该问题。

### 部署侧

- **官方 PyPI 在该机不通**，`pypi.org` 直连超时；用 `-i https://mirrors.tencent.com/pypi/simple/`（0.8s），阿里云镜像也可但慢（3.2s）。
- `python3-venv` 未预装，`python3 -m venv` 会失败；需先 `sudo apt-get install -y python3-venv`。
- **cron 不读 `~/.bashrc`**，密码必须通过 `.env` + `set -a; . ./.env; set +a` 注入，否则定时任务拿不到。
- `.env` 的值必须用单引号包裹并转义内嵌单引号（`'a'\''b'`）；直接写 `PROJECT_E_PASS=abc$def` 会被 shell 展开成 `abc`，表现为静默登录失败。
- **screen 会话在服务器重启后消失**，必须配 `@reboot` 拉起，否则任务静默停止且无任何通知。已用 `env -i HOME=... PATH=/usr/bin:/bin bash -c ./start_screen.sh` 模拟 cron 极简环境验证可启动。
- `screen -dmS` 在无 tty 环境下可用；`start_screen.sh` 里显式 `export TERM=xterm` 更稳。
- 服务器直连 `43.163.97.96` 正常（200，0.22s），无需代理。

## 待确认

- 服务器服务商、区域、到期时间。
- Docker 里实际跑了哪些容器。
- 「标记处理中」写操作尚未用真实未处理告警验证（2026-12-02 当天 10:45、10:52 两轮均为 0 条）；首次真实验证待 13:30 / 17:30 轮次日志。
- 13:30 / 17:30 是否一定有告警取决于爬虫调度，无法预先判断。

## 来源与相关记录

- 接口文档与原始脚本：企业微信收到的 `接口文档.md`、`自动化脚本.py`（2026-12-02 实测版）
- 相关：[VPS 记录](README.md)
