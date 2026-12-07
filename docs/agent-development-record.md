# DUSK 2048 开发记录

## 2026-12-07 · 第一轮 · 建立项目基线

用户任务见 [启动提示词](prompts/001-project-start.md)，保留正文及列表，合并多余空行。本轮的验收对象是持续通信和窗口生命周期。

1. 用 `Get-ChildItem -Force` 确认新目录只有 reference，`git rev-parse --show-toplevel` 报告不在 Git 仓库。读取两份参考文件，按指南先确认契约、后用真实解释器验收。语法采用 V0.2；诊断采用 V0.3。
2. 用 `git init -b main` 建立独立仓库，随后检查 `git branch --show-current`、`git status --short --branch`、`git diff --cached --stat`。初始分支 main，无提交，只有 reference 未跟踪。
3. 用 `python -V`、Tkinter 导入和 Tcl patchlevel 查询得到 Python 3.13.3、Tcl 8.6.15、Tk 8.6。Git 2.56.0.windows.2。此时还没有运行窗口。
4. 检查原仓库 pyproject.toml、src/zby 入口和内置函数。设置子进程搜索路径指向原仓库 src 后，`python -B -P -m zby --help` 成功显示 V0.3 CLI。-B 防止生成字节码。对原仓库的 Git -C 查询受权限限制；读取 HEAD 得到 feature/v04-ai-repair-benchmark，尝试直接读取 refs/heads/main 未找到。
5. 原实现 print 写换行；有参数的 input 会主动刷新。计划先测逐行返回是否早于退出，再选定刷新方式。协议使用 UTF-8 行和大小写敏感命令；stderr 单独保留。后续以 Tk 事件循环验证按钮、关闭和子进程回收。
6. 新增本记录、提示词存档和 Python 缓存忽略规则，将原有参考文档纳入基线。
