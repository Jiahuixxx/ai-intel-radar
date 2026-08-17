# 定时运行

流水线是幂等的（去重台账 + 运行锁），适合定时增量跑。定时任务里设 `AIR_OPEN=0` 禁止自动弹浏览器。

> ⚠️ 用户级定时任务在**登录/开机**状态才触发；关机时段错过的**不自动补跑**（systemd `Persistent=true` 例外）。需要时手动 `bash run.sh`。
> 别设太密——`claude -p` 端点被密集重跑会降级（见 `operations.md`）。**每周 3 次或每日 1 次**通常足够。

## 三种方式对比

| 方式 | 平台 | 补跑错过任务 | 备注 |
|---|---|---|---|
| launchd | macOS | 否 | 系统原生；睡眠中到点、唤醒后可能延迟补一次 |
| cron | Linux | 否 | 最简单；注意 PATH 极简 |
| systemd timer | Linux | **是**（`Persistent=true`） | 最可控，推荐 |

---

## macOS —— launchd

> 现成模板：`template/optional/com.user.ai-intel-radar.plist`（主流水线）与 `...-weekly.plist`（周报）。
> 把 `__RUN_SH__`/`__RUN_WEEKLY_SH__`/`__DIR__` 换成绝对路径，cp 到 `~/Library/LaunchAgents/` 再 `launchctl load` 即可。

或手写，存成 `~/Library/LaunchAgents/com.user.ai-intel-radar.plist`，改掉 `<项目路径>`：

```xml
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
  <key>Label</key><string>com.user.ai-intel-radar</string>
  <key>ProgramArguments</key>
  <array>
    <string>/bin/bash</string>
    <string><项目路径>/run.sh</string>
  </array>
  <key>EnvironmentVariables</key>
  <dict>
    <key>AIR_OPEN</key><string>0</string>
    <key>PATH</key><string>/usr/local/bin:/opt/homebrew/bin:/usr/bin:/bin</string>
  </dict>
  <!-- 周一/三/五 09:00；每日就用单个 dict 只留 Hour/Minute -->
  <key>StartCalendarInterval</key>
  <array>
    <dict><key>Weekday</key><integer>1</integer><key>Hour</key><integer>9</integer><key>Minute</key><integer>0</integer></dict>
    <dict><key>Weekday</key><integer>3</integer><key>Hour</key><integer>9</integer><key>Minute</key><integer>0</integer></dict>
    <dict><key>Weekday</key><integer>5</integer><key>Hour</key><integer>9</integer><key>Minute</key><integer>0</integer></dict>
  </array>
  <key>StandardOutPath</key><string><项目路径>/data/logs/launchd.out.log</string>
  <key>StandardErrorPath</key><string><项目路径>/data/logs/launchd.err.log</string>
</dict></plist>
```

```bash
launchctl load  ~/Library/LaunchAgents/com.user.ai-intel-radar.plist   # 启用
launchctl start com.user.ai-intel-radar                                # 立即手动触发一次
launchctl list | grep ai-intel-radar                                   # 左列=上次退出码,0=正常
launchctl unload ~/Library/LaunchAgents/com.user.ai-intel-radar.plist  # 停用/改时间前先 unload
```

> Weekday：0=周日,1=周一,…,6=周六。改时间后需 `unload` 再 `load`。

---

## Linux —— cron

```bash
crontab -e
# 周一/三/五 09:00 跑（AIR_OPEN=0 禁止弹窗；重定向日志）
0 9 * * 1,3,5 AIR_OPEN=0 /bin/bash /项目路径/run.sh >> /项目路径/data/logs/cron.log 2>&1
```

> cron 的 PATH 极简，`run.sh` 已在内部补 `PATH`；若 `claude`/`python3` 仍找不到，在 crontab 顶部加 `PATH=...` 或在 run.sh 里写死绝对路径。

---

## Linux —— systemd timer（更可控，支持 Persistent 补跑）

`~/.config/systemd/user/ai-intel-radar.service`：
```ini
[Service]
Type=oneshot
Environment=AIR_OPEN=0
WorkingDirectory=/项目路径
ExecStart=/bin/bash /项目路径/run.sh
```

`~/.config/systemd/user/ai-intel-radar.timer`：
```ini
[Timer]
OnCalendar=Mon,Wed,Fri 09:00
Persistent=true      # 关机错过的下次开机补跑一次
[Install]
WantedBy=timers.target
```

```bash
systemctl --user enable --now ai-intel-radar.timer
systemctl --user list-timers | grep ai-intel-radar
```

---

## Windows —— 任务计划程序（Task Scheduler）

`run.sh` 是 bash 脚本，Windows 上需经 **WSL** 或 **Git Bash** 执行；再用「任务计划程序」每天触发。

**方式 A：WSL（推荐，和 Linux 完全一致）**
- 装好 WSL，在 WSL 里备好 `python3`（以及 `claude` CLI，或改用 API 引擎）；
- 要么直接用 WSL 内的 cron / systemd（见上文 Linux 两节），要么用 Windows 侧每天调一次：
  ```bat
  schtasks /Create /SC DAILY /ST 09:00 /TN ai-intel-radar ^
    /TR "wsl -e bash -lc 'cd ~/my-radar && AIR_OPEN=0 bash run.sh'"
  ```

**方式 B：Git Bash**
- 装 [Git for Windows]，写个 `run.bat`：
  ```bat
  @echo off
  "C:\Program Files\Git\bin\bash.exe" -lc "cd /c/Users/<你>/my-radar && AIR_OPEN=0 bash run.sh"
  ```
- 命令行注册每天 09:00：
  ```bat
  schtasks /Create /SC DAILY /ST 09:00 /TN ai-intel-radar /TR "C:\path\to\run.bat"
  ```
  （或用「任务计划程序」GUI：创建基本任务 → 触发器每天 → 操作=启动 `run.bat`。）

**注意**
- `claude` CLI 必须在对应 shell 的 PATH 里；不想折腾就把 `config.ENGINE="anthropic_api"` + `.env` 填 `ANTHROPIC_API_KEY`，摘要走纯 API、无需 CLI。
- 勾选任务属性里的「**不管用户是否登录都运行**」+「唤醒计算机运行此任务」更稳（否则关机/未登录会错过，与 launchd/cron 同理）。
- 周报同理：另建一个每周五 14:00 的任务指向 `run_weekly.sh`。

---

## 周报（独立定时）

周报是独立脚本 `run_weekly.sh`（汇总一周洞察 → claude 合成 → 按 `PUSH_PROVIDER` 推送），另配一个定时即可，例如**每周五 14:00**：

- launchd：再建一个 `com.user.ai-intel-radar-weekly.plist`，`ProgramArguments` 指向 `run_weekly.sh`，`StartCalendarInterval` 用 `Weekday 5 / Hour 14`。
- cron：`0 14 * * 5 AIR_OPEN=0 /bin/bash /项目路径/run_weekly.sh >> /项目路径/data/logs/weekly_cron.log 2>&1`
- systemd：再加一对 `ai-intel-radar-weekly.service/.timer`，`OnCalendar=Fri 14:00`。

> 主流水线（`run.sh`）与周报（`run_weekly.sh`）各自独立，互不影响；周报只读日洞察、不写看板。
