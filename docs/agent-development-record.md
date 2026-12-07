# DUSK 2048 开发记录

## 2026-12-07 · 第一轮 · 建立项目基线

用户任务见 [启动提示词](prompts/001-project-start.md)，保留正文及列表，合并多余空行。本轮的验收对象是持续通信和窗口生命周期。

1. 用 `Get-ChildItem -Force` 确认新目录只有 reference，`git rev-parse --show-toplevel` 报告不在 Git 仓库。读取两份参考文件，按指南先确认契约、后用真实解释器验收。语法采用 V0.2；诊断采用 V0.3。
2. 用 `git init -b main` 建立独立仓库，随后检查 `git branch --show-current`、`git status --short --branch`、`git diff --cached --stat`。初始分支 main，无提交，只有 reference 未跟踪。
3. 用 `python -V`、Tkinter 导入和 Tcl patchlevel 查询得到 Python 3.13.3、Tcl 8.6.15、Tk 8.6。Git 2.56.0.windows.2。此时还没有运行窗口。
4. 检查原仓库 pyproject.toml、src/zby 入口和内置函数。设置子进程搜索路径指向原仓库 src 后，`python -B -P -m zby --help` 成功显示 V0.3 CLI。-B 防止生成字节码。对原仓库的 Git -C 查询受权限限制；读取 HEAD 得到 feature/v04-ai-repair-benchmark，尝试直接读取 refs/heads/main 未找到。
5. 原实现 print 写换行；有参数的 input 会主动刷新。计划先测逐行返回是否早于退出，再选定刷新方式。协议使用 UTF-8 行和大小写敏感命令；stderr 单独保留。后续以 Tk 事件循环验证按钮、关闭和子进程回收。
6. 新增本记录、提示词存档和 Python 缓存忽略规则，将原有参考文档纳入基线。

## 第一轮 · 验证管道、选择启动参数

1. 首次暂存因 .git/index.lock 写权限被拒；首次提权审核超时。按五个具体文件重试暂存成功。原解释器 HEAD 对应的本地分支引用读数为 e2c8c3d878bd285b73c13043cc010b2ea849e5bd。
2. 创建 probe/peer.zby。循环调用无提示的 input()，用字符串比较决定响应；QUIT 在 print 后 break。空命令与未知命令均有一条应答。
3. 在 PowerShell 通过 here-string 管道至 `python -`，使用 subprocess.Popen 分别执行 `python -B -m zby probe/peer.zby` 和 `python -B -u -m zby probe/peer.zby`。在两个子环境都移除 PYTHONUNBUFFERED，设置 PYTHONPATH 指向解释器 src。父进程写入 PING 和 LF 后 flush，用读线程和队列等待 2 秒，再发送 QUIT。

| 子进程 | 发 QUIT 之前 | 发 QUIT 之后 | stderr / 退出码 |
| --- | --- | --- | --- |
| 默认缓冲 | 2 秒未收到行，poll() 为 None | 收到 PONG LF、BYE LF | 空 / 0 |
| 加 -u | 收到 PONG LF，poll() 为 None | 收到 BYE LF | 空 / 0 |

4. 两组完整输出均符合规范 §10.2。逐行输出与管道的刷新时机是两个条件，故原型启动固定使用 -u。基线暂存差异检查通过，提交 96913c1，仅包含两个参考文档、提示词、记录、忽略规则。

## 第一轮 · 窗口与验收

1. 创建 probe/window.py。单个 ZBY 进程贯穿整次窗口会话，Python 只负责传输和显示。后台线程读 stdout 并投递队列，Tk 用 after 收取。stderr 单独写临时文件，避免两条输出管道互相阻塞。普通请求应答前禁用指令按钮；关闭允许在请求在途时追加 QUIT；3 秒响应期限用于处理卡住的子进程。
2. 创建 tests/test_probe.py，从公开协议独立定义期望。以下两条命令分别运行，测试驱动均退出 0，unittest 在 stderr 输出 OK；协议子进程的流由断言分别核对。

| 命令 | 实测结果 |
| --- | --- |
| `python -m unittest discover -s tests -v -k ProtocolTests` | 2 项通过，0.340 秒。同一进程连续 20 组 PING/STATUS，各得 PONG/READY，再发空行和小写 ping，各得 ERR UNKNOWN；QUIT 得 BYE，退出 0、stderr 为空。另开进程写 PING CRLF 后关闭 stdin，stdout 精确为 PONG LF，stderr 含 InputError 和 EOF，退出 1。 |
| `python -m unittest discover -s tests -v -k WindowTests` | 2 项通过，0.803 秒。Tk 窗口已映射，实际调用按钮得到应答，在途 PING 后调用标题栏注册的关闭回调，最终标签 BYE、进程退出 0、根窗口销毁。另一窗口触发子进程 EOF 后显示诊断与退出码，指令按钮禁用。 |

3. 单独复核异常路径，执行 `python -c "from probe.window import launch; from subprocess import PIPE; p=launch(PIPE); out,err=p.communicate(b'PING\r\n',timeout=5); print(repr(out)); print(err.decode()); print(p.returncode)"`。初次宿主终端展示中文乱码，设置 `$env:PYTHONIOENCODING='utf-8'` 后重跑，诊断为 `peer.zby:2:27: InputError: 输入流已结束（EOF）`，包含源码和位置标记。子进程行为一致。
4. 创建 README.md，记录窗口命令、直接解释器命令、环境变量、行协议和复测方法。技术验收完成，课程用户审核待进行。当前 peer.zby 共 13 个非空物理行，属于探针；最终游戏的 200 行有效代码验收留在后续阶段。现有 3 秒期限只在本机短命令上验证，完整游戏的状态大小和响应耗时尚待测量。

## 第二轮 · 用户审核通过，开始游戏核心

提示词见 [第二轮原文](prompts/002-game-core.md)。修改前执行 git branch --show-current、git status --short --branch、git diff --cached --stat、git log -4 --oneline；main 干净，基线 65764a0。复核参考指南以及规范 §4–10。
计划使用行优先的一维 int[]、结构体快照、按方向读取行列的共用合并函数。固定种子驱动 ZBY 整数伪随机序列。先直接调用规则函数核对边界，再接入标准流和独立测试。正式协议无需提供注入棋盘的调试指令。

### 规则实现与首次解释执行

新增 game/dusk2048.zby。Position 保存行优先棋盘、分数、有效步数、阶段、达标标志和随机游标。Game 保留初始种子和至多一个旧 Position。ZBY 结构体/数组共享引用，移动先 clone 当前局面，仅在变化时提交候选局面。读写行共用面向目标边的坐标映射，略过 0，每次消费一个数或一对相等数；新值累加到分数。胜利暂停优先于死局，继续时重新判断可移动性。
随机数采用 Park–Miller 16807，先从行优先空位表抽位置，再十选一生成 4，其余生成 2；拒绝末端不完整区间以避免模偏差。未移动时不调用随机函数。
在 PowerShell 设 PYTHONPATH 后用 here-string 输入 python -，临时文件拼接正式源码与调用，执行 python -B -u -m zby <临时 smoke.zby>。种子 1 初始非零位置为 6、8，各为 2。直接压缩 [2,2,2,2] 和 [0,2,2,4] 两行分别得到 [4,4,0,0]，两个 changed 都为 true，合计 12 分，stderr 空。此步仅验收规则函数，协议入口待接入。

### 接入正式通信协议

在 game/dusk2048.zby 接入行协议，新增 docs/game-protocol.md，更新 README.md。没有使用模块导入、异常捕获、字符串切片或 JSON。按码点分词，对数字逐位校验，拒绝非法种子后仍可继续接收命令。选择 RESTART 重放本局种子，INIT 可换种子。首版交互经 INIT 1、MOVE LEFT、UNDO、MOVE LEFT、STATE、QUIT 验证，两次移动局面和 rng 完全相同。
为使 GUI 直接绘制可操作方向及新块，状态帧增加合法方向和新块索引；将死局检测复用为按方向可滑动性检查。再次在设置 PYTHONPATH 后执行 `'STATE','INIT 1','MOVE LEFT','UNDO','MOVE LEFT','INIT 12','QUIT' | python -B -u -m zby game/dusk2048.zby`，退出 0，stderr 空。种子 1 开局 moves=LRUD、spawned=6,8；左移新块位置 6、rng=470211272；撤销恢复 rng=984943658；种子 12 开局产生两个 4，位于索引 3、2。协议字段与诊断见协议文档。

### 独立测试与第二阶段验收

新增 tests/test_game.py。常规交互直接运行发布入口，保留 stdin 打开逐条核对响应。罕见局面的夹具在临时文件中保留整份正式源码，先以 QUIT 结束默认会话，再附加 ZBY 赋值和同一 dispatch 调用。预期为固定棋盘、分数、阶段和协议字段，Python 仅对返回值进行解析与断言。比如种子 1 的前四个随机状态是 16807、282475249、1622650073、984943658；前两次选空位的零基序号分别为 6、7，第二次跳过已占的索引 6，故实际落在 8。
首次执行 `python -m unittest discover -s tests -p test_game.py -v`，9 项中 8 项通过、1 项失败。测试以 [2,2,2,2] 起步，第一次左移形成 [4,4,0,0]，第二次左移实际合法，得到 MOVED、分数 16；原测试错误期待 UNCHANGED。修正夹具为 [0,4,8,0] 加三行空格，压紧后的不同数值不能再向左移动；保留对整个快照与随机游标的断言。运行 `python -m unittest discover -s tests -v -k invalid_move_preserves_snapshot_and_rng`，1 项通过，0.351 秒。
增加拒绝采样末端边界测试，使用模逆计算使第一次抽样必落在舍弃区间的种子 739806647。运行 `python -m unittest discover -s tests -v`：全部 14 项通过，3.038 秒，退出 0。10 项游戏核心覆盖四方向、穿过空格、单/多次合并、禁止连锁、计分、无效移动、整帧协议、非法指令、初始化和固定种子生成 2/4、重置和撤销重放、胜利继续、死局及胜利与死局同一步的优先级。保留的 4 项第一阶段测试包括真实 Tk 窗口。成功的游戏解释器调用均断言 stderr 为空。既有窗口、探针和原测试文件未改动。

#### 正式源码计数

只读取 game/dusk2048.zby，实测 357 个物理行，203 个含可执行语句或控制条件的有效行。下列 PowerShell 排除空白、整行注释、函数/结构体头、字段声明、纯右括号及单独的 else 分隔行。当前文件没有多行表达式延续行。带类型与初值的 let 以及有条件的 else if 均计入。

```powershell
$lines = Get-Content -Encoding utf8 game/dusk2048.zby
$skip = '^\s*(?:$|//|fn |struct |\}\s*$|\} else \{\s*$|\w+: [^;]+;\s*$)'
$lines.Count
($lines | Where-Object { $_ -notmatch $skip }).Count
```

阶段验收对象为可独立执行的 ZBY 游戏核心；已提交规则和协议两个开发节点，再单独提交测试材料。当前种子由调用方明确提供，撤销深度为一步，进程退出结束会话。正式 GUI 等待用户审核后再开发。

## 第三轮 · 整合 Tk 游戏窗口

用户已审核第二阶段。[第三轮提示词](prompts/003-gui-integration.md) 保留正文并合并多余空行。开始前检查 git branch --show-current、git rev-parse HEAD、git status --short --branch、git diff --cached --stat、git log -5 --oneline 和 rg --files。main 干净，HEAD bb80de3；e83b9cf、59b30fa、bb80de3 及指定三份核心文件均在。逐项审阅 probe/window.py 和 docs/game-protocol.md。运行 python -m unittest discover -s tests -v，原有 14 项通过，3.011 秒。
计划提取探针的 launch 为可指定脚本的共享启动函数，沿用独立 stderr、后台读 stdout 和 Tk 消费队列。正式窗口把启动、写入、超时和进程回收也移到后台。主线程仅允许一个在途操作，收到回包才接受下一次输入。用已有 spawned 位置播放新块动画，用分数变化高亮分数；胜负完全取自 phase。

### 正式协议客户端

新增 app/protocol.py、app/game_process.py 和 tests/test_gui_protocol.py。实际复用 probe.window.launch，新增可选脚本参数，默认仍启动探针。应用后台线程串行写入并 flush，stdout 读取线程只投递字节，stderr 写入独立临时文件。解析器检查 12 字段、16 格、索引边界和布尔编码。仅 Tk 消费解析完成的对象。关闭作为 QUIT 请求排在已接受操作之后。
执行 python -m unittest discover -s tests -p test_gui_protocol.py -v，3 项通过；用 python -c 创建 GameProcess，依次发送 INIT 12、QUIT，收到 STARTED、棋盘索引 2/3 为 4、spawned=(3,2)，关闭无错误，退出 0。

### Tk 桌面整合、整局验收与截图

通信层阶段提交 8585efa。新增 app/main.py 和 app/game_view.py。窗口自适应绘制正方形棋盘；顶部以 Canvas 绘制暮色渐变、落日和山形，使用奶油、珊瑚、琥珀阶梯色。数字长度决定字号。新块短暂放大，合并引起的分数变化使计分数字短暂高亮。复用同一后台解释器，Tk 通过 after 消费队列，键盘绑定在顶层；在途期间忽略重复输入。关闭期间排队的 QUIT 会在已接受请求结束后执行。启动时选取合法种子用于 INIT，实际方块全部由 ZBY 产生。
新增 tests/test_desktop.py。首先执行 python -m unittest discover -s tests -p test_desktop.py -v，6 项通过，3.653 秒。种子 12，测试驱动按 ZBY 给出的合法方向发真实 Tk 按键，走完 103 个有效步、976 分，进入 LOST，再从失败界面重新开始。胜利单独采用临时脚本的近胜棋盘，沿用正式引擎移动、胜负和协议函数，验证 WON 界面及按钮回到 CONTINUED / PLAY。
使用本机 Pillow 的 ImageGrab.grab(window=hwnd) 仅截取游戏窗口；检查 780×840 图片，12 步、36 分，棋盘与返回帧一致。补上常态阶段文字「游戏中」，重新截取 [桌面演示](dusk-2048-desktop.png)。捕获工具仅用于生成证据，运行游戏无需 Pillow。更新 README 加入单命令入口、配置、控制、截图和分组测试。单独以 subprocess 启动 python -m app.main，按该进程 PID 找到可见游戏窗口，发送 WM_CLOSE，退出码 0。
检查测试发现，向 root 生成按键不足以直接覆盖“按钮持有焦点”的要求。调整测试使事件发往当前实际焦点控件，并断言重新开始按钮已取得焦点。补充 ERR 后同一会话可查询、意外 EOF 后显示 stderr 的验证。最终执行 python -m unittest discover -s tests -v，24 项全部通过，6.756 秒，退出 0。原有 14 项；新增解析 3 项、纯 Tk 绘制 1 项、Tk 与真实解释器集成 6 项。集成覆盖四方向键、无效移动、计分、撤销、同种重开、连按、在途关闭、整局、胜利继续、意外退出与超时回收。

## 第四轮 · After Sunset 视觉与交互

[第四轮提示词](prompts/004-visual-polish.md)。执行 git branch --show-current、git rev-parse HEAD、git status --short --branch、git diff --cached --stat、git log -5 --oneline：main，003183140d0cd225ff03e7875fed2afb34722078，工作区干净。Windows 桌面执行 python -m unittest discover -s tests -v：24 项通过，6.744 秒，种子 12 的整局为 103 步 / 976 分。第三阶段提交及已归档的[原窗口实拍](dusk-2048-desktop.png)作为基线。
审阅原图：标题条、工具条、棋盘有三条不同的左边线；胜败层共用相同边色；普通与高分块使用相同的表面处理。决定对齐主栏、分开胜败强调、保留大棋盘。协议只有 spawned 位置和总分，没有合并目标索引，因此用分数增量和棋盘边缘的短促高亮提示发生合并。

### 实现与第一次桌面检查

新增 app/theme.py 管理配色、文字对比和 Canvas 山景；app/game_view.py 调整标题、计分卡、键帽提示、控件状态、数字与高值内框。依据棋盘可用尺寸对齐页眉、工具和底栏。新块使用 240ms 缓出缩放与轻微亮度变化；收到更新帧时先取消上一动画。用 ZBY 两个相邻状态的分数差短暂显示 +N、点亮棋盘边，原分数立即显示最终值。分别设置胜利暖金与失败冷灰层。
执行 python -m unittest discover -s tests -p test_desktop.py -v，原有 7 项桌面测试全部通过（3.921 秒）。在真实 Tk 窗口以种子 12 发送 asdw asda wasw；窗口专属 ImageGrab 截到 780×840、12 步、36 分。另以临时近终局夹具向真实解释器发送 MOVE LEFT，各触发 WON / LOST，三次关闭进程均退出 0，字体报告 Microsoft YaHei UI。检查三张图时发现 Windows 的 stipple 遮罩出现高频点阵，遂改成在 Canvas 中把终局方块与文字颜色向深蓝混合，保留获胜 2048 的较高亮度。将 +N 移到分数右侧，并细化落日光晕色阶。

### 视觉验收与提交索引

第一节点 e2e51b0 提交主题、绘制逻辑与提示词。新增 tests/test_visual_polish.py，实际运行 python -m unittest discover -s tests -p test_visual_polish.py -v，5 项通过，1.872 秒。断言覆盖 450×550、950×640、580×920 尺寸下 16 格的正方形边界、数字与按钮是否截断、中文字体、悬停与按压颜色、单击只发送一次、撤销中断旧动画、终局样式与指令。真实客户端在鼠标重新开始后、动画尚未结束时接收左移并忽略在途的第二次按键，得到 8 分 / 1 步，关闭退出 0。
再次检查实际 Windows 窗口截图：[优化前](dusk-2048-desktop.png)、[优化后](after-sunset-desktop.png)、[胜利](after-sunset-win.png)、[失败](after-sunset-loss.png)。两张普通局面的画幅、输入、分数和步数一致。终局截图使用临时近终局数据交由真实 ZBY 移动一次得到，明确用于展示终局。最终截图中可读到中文状态与按钮文字，已确认点阵纹理消失。该截图工具仅在取证时使用。
README 更新实拍与复测方法。最终运行 python -m unittest discover -s tests -v：29 项全部通过（原有 24 + 新增 5），8.468 秒，退出 0。完整游戏仍为 103 步 / 976 分，含胜后继续、异常退出、EOF、超时、关闭回收回归。第二节点为本记录所在的 Git 提交「Verify After Sunset controls, resizing and Windows visuals」，可用 git log --oneline 0031831..HEAD 核对本轮历史。

## 最终交付 · GitHub 公开发布

2026-12-07 21:20（北京时间），通过 `git push -u origin main` 将游戏提交到公开仓库 [xiaoyuzhou568/DUSK-2048](https://github.com/xiaoyuzhou568/DUSK-2048)。发布分支为 `main`，游戏最终提交 SHA 为 `6c62b1fd7068b6e46212b30e61d34cb669a907f4`。
首次推送后，`git ls-remote origin refs/heads/main` 返回相同 SHA。通过 GitHub API 逐一核对，自根提交 `96913c1c388dd90485c18f256605dc54465e42ec` 起的全部 9 个提交 SHA 与顺序均与本地一致。27 个受控文件的路径和 Git blob ID 也全部匹配，包含游戏源码、测试、截图、开发记录和四轮提示词。
本条记录作为独立提交 `docs: record GitHub publication` 保存。可在该提交的检出目录运行 `git rev-parse HEAD` 取得记录提交自身的完整 SHA。
