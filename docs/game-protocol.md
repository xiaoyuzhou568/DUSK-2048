# DUSK 2048 游戏行协议（第 1 版）

每个进程持有一个会话。没有启动横幅。客户端写入一条 UTF-8 请求、一个 LF，刷新并读取一行应答，再发下一条。输入同时接受 CRLF。解释器用 `-u` 启动，stdout 只有协议，stderr 单独捕获。请求区分大小写，以 ASCII 空格分词，可有连续或首尾空格。每行最多 64 个 Unicode 码点（行结束符除外）。

| 输入 | 行为或事件 |
| --- | --- |
| STATE | 返回 CURRENT，未初始化时阶段为 IDLE。 |
| INIT n | 以种子 n 开始或替换会话，事件 STARTED。接受 1–10 个 ASCII 数字，数值须在 1..2147483646，允许前导零。 |
| MOVE LEFT / MOVE RIGHT / MOVE UP / MOVE DOWN | 有效移动返回 MOVED。棋盘没有变化返回 UNCHANGED；在 WON 或 LOST 返回 BLOCKED。 |
| UNDO | 撤销最近的有效移动，返回 UNDONE。没有快照时返回 NO_UNDO。 |
| CONTINUE | 从 WON 恢复，返回 CONTINUED。如果获胜的棋盘已无路可走，直接进入 LOST。在其他已初始化阶段返回 BLOCKED。 |
| RESTART | 使用当前初始种子重新开局，清空分数、步数、达标标志和撤销历史，返回 RESTARTED。换种子用 INIT。 |
| QUIT | 回复 BYE，退出码 0。 |

状态应答包含 12 个以单个 ASCII 空格分隔的字段。

```text
STATE event phase score turns achieved canUndo seed rng moves spawned board
```

- phase 取 IDLE、PLAY、WON、LOST。第一次达到 2048 时优先进入 WON；继续后 achieved 仍为 true，同局后续移动不再重复弹出胜利。
- score 是合并所得数字之和。turns 是当前局面的有效移动数。两个布尔字段使用小写 true/false。
- seed 是本局初始种子，rng 是当前内部游标。IDLE 使用占位值 1。游戏进程拥有随机数状态，客户端只读。
- moves 是可执行方向，按 LRUD 顺序列出对应首字母；其余阶段为短横线。spawned 是生成当前局面时的新方块索引，初始两个、有效移动一个、IDLE 为短横线。查询和无效操作均保留原值。客户端据 event 决定是否播放动画。
- board 是逗号分隔的 16 个十进制整数，按行优先，左上为 0 号，右下为 15 号；数值 0 代表空格。撤销恢复完整的移动前局面，包括随机游标，重做同方向可复现相同新块。
- 错误应答为 `ERR code`，保留局面和连接。TOO_LONG、EMPTY、UNKNOWN、ARITY、SEED、DIRECTION 分别表示超长、空指令、未知命令、参数数量、非法种子、非法方向。初始化前的合法 MOVE、UNDO、CONTINUE、RESTART 返回 NOT_STARTED。EOF 和无法解码的字节遵循解释器 InputError 语义，正常关闭用 QUIT。
