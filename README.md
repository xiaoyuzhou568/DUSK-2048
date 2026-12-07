# DUSK 2048 · 暮色 2048

《程序设计基础》课程工程。用方向键移动方块，合成 2048 后可继续挑战。桌面窗口通过标准流驱动独立的 ZBY 游戏引擎。

## 启动桌面游戏

在项目根目录运行

```powershell
python -m app.main
```

本机验证环境为 Windows、Python 3.13.3、Tk 8.6。需要图形桌面和带 Tkinter 的 Python；游戏运行仅使用 Python 标准库。默认使用 `D:\ZBY-Programming-Language\src` 下的解释器。若解释器位于其他位置，先在同一个 PowerShell 设置仓库根目录，例如 `$env:ZBY_ROOT = 'E:\ZBY-Programming-Language'`。

方向键或 WASD 移动。撤销可回到上一步并恢复随机游标。重新开始使用本局种子重玩；重新启动应用会选取新的开局种子。胜利后可继续，死局后可撤销或重新开始。窗口关闭会向同一个 ZBY 进程发送 QUIT。

![After Sunset 暮色之后，种子 12，第 12 个有效步，36 分](docs/after-sunset-desktop.png)

上图与第三阶段截图使用相同的窗口尺寸和按键序列。新块短暂放大，得分时分数旁显示本步增量。终局操作来自 ZBY 返回的阶段。[第三阶段对照图](docs/dusk-2048-desktop.png) · [达成 2048](docs/after-sunset-win.png) · [本局结束](docs/after-sunset-loss.png)

## 运行游戏核心

从项目根目录打开 PowerShell，执行以下命令。启动后逐行输入 `INIT 1`、`MOVE LEFT`、`STATE`、`UNDO`、`QUIT` 即可演示。

```powershell
$env:PYTHONPATH = 'D:\ZBY-Programming-Language\src'
python -B -u -m zby game/dusk2048.zby
```

游戏源码见 [dusk2048.zby](game/dusk2048.zby)，请求、状态字段与错误码见[游戏协议](docs/game-protocol.md)。全套测试命令见下方「复测」，仅运行核心测试可使用 `python -m unittest discover -s tests -p test_game.py -v`。

## 第一阶段通信窗口

在项目根目录的 PowerShell 中执行以下命令。

```powershell
python probe/window.py
```

点击 PING 显示 PONG，点击 STATUS 显示 READY。可交替多次操作。点击退出或标题栏关闭按钮，窗口发送 QUIT，等待子进程退出并回收资源。进程意外退出时，界面显示退出码和可用诊断。

已验证 Windows、Python 3.13.3、Tk 8.6。窗口通过标准库启动解释器，默认读取 D:\ZBY-Programming-Language\src。更换机器时，可在启动前设置 `$env:ZBY_ROOT` 为解释器仓库根目录。子进程使用与窗口相同的 Python。

## 单独运行解释器

```powershell
$env:PYTHONPATH = 'D:\ZBY-Programming-Language\src'
python -B -u -m zby probe/peer.zby
```

输入大写命令并回车。每条请求和响应均为一行 UTF-8，以 LF 结束。未知指令和空行收到 ERR UNKNOWN，可继续通信。QUIT 收到 BYE 后正常退出。EOF 属于异常关闭。stdout 只承载响应，stderr 承载诊断。-B 禁写解释器字节码，-u 使 stdout 在管道模式下即时可读。

## 复测

```powershell
python -m unittest discover -s tests -v
```

窗口测试需要可用的图形桌面，会短暂打开并自动关闭真实窗口。可追加 `-k ProtocolTests` 或 `-k WindowTests` 分组运行。测试等待逐条应答；父进程在接收前保持输入管道打开。

第三阶段也可以在上面的命令后追加 `-k GuiProtocolTests` 验证解析器、`-k ViewTests` 验证 Tk 绘制与按钮，或 `-k DesktopIntegrationTests` 验证窗口到真实解释器的完整交互。整局测试从 INIT 走到 LOST；胜利测试仅在临时脚本中设置近胜棋盘，经正式移动与协议函数触发 WON 和 CONTINUED。

[开发记录](docs/agent-development-record.md) · [第一轮提示词](docs/prompts/001-project-start.md) · [语言规范](reference/language-spec.md) · [Agent 指南](reference/agent-guide.md)

第四阶段的 5 项专项检查可用 `python -m unittest discover -s tests -p test_visual_polish.py -v` 运行，覆盖窗口缩放、按钮反馈、终局显示和动画期间的真实键盘交互。
