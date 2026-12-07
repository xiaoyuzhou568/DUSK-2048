"""Run the DUSK 2048 transport probe with a real Tk window."""
import os
from pathlib import Path
from queue import Empty, Queue
import subprocess
import sys
from tempfile import TemporaryFile
from threading import Thread
from time import monotonic
import tkinter as tk
from tkinter import ttk


SCRIPT = Path(__file__).with_name("peer.zby").resolve()


def launch(stderr, script=SCRIPT):
    repo = Path(os.environ.get("ZBY_ROOT", "D:/ZBY-Programming-Language"))
    src = (repo / "src").resolve()
    if not (src / "zby" / "__main__.py").is_file():
        raise FileNotFoundError(f"找不到 ZBY 解释器，请检查 ZBY_ROOT：{src}")
    return subprocess.Popen(
        [sys.executable, "-B", "-u", "-m", "zby", str(script)],
        cwd=src, env=dict(os.environ, PYTHONPATH=str(src)),
        stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=stderr,
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
    )


class Probe:
    def __init__(self, root):
        self.root = root
        root.title("暮色 2048 · 通信测试")
        frame = ttk.Frame(root, padding=20)
        frame.pack(fill="both", expand=True)
        self.status = tk.StringVar(value="请选择一条指令")
        ttk.Label(frame, textvariable=self.status, wraplength=460).pack(pady=12)
        self.buttons = {}
        for command in ("PING", "STATUS"):
            button = ttk.Button(frame, text=command, command=lambda c=command: self.send(c))
            button.pack(side="left", padx=4)
            self.buttons[command] = button
        ttk.Button(frame, text="退出", command=self.close).pack(side="left", padx=4)
        self.events = Queue()
        self.deadline = None
        self.closing = False
        self.finished = False
        self.errors = TemporaryFile()
        try:
            self.proc = launch(self.errors)
        except OSError as exc:
            self.errors.close()
            self.finished = True
            self.set_enabled(False)
            self.status.set(str(exc))
        else:
            self.reader = Thread(target=self.read_output, daemon=True)
            self.reader.start()
            root.after(20, self.poll)
        root.protocol("WM_DELETE_WINDOW", self.close)

    def read_output(self):
        with self.proc.stdout as stream:
            for line in stream:
                self.events.put(line.decode("utf-8", errors="replace").rstrip("\r\n"))
        self.events.put(None)

    def set_enabled(self, enabled):
        for button in self.buttons.values():
            button.configure(state="normal" if enabled else "disabled")

    def send(self, command):
        self.set_enabled(False)
        self.deadline = monotonic() + 3
        try:
            self.proc.stdin.write(command.encode("ascii") + b"\n")
            self.proc.stdin.flush()
        except OSError:
            self.status.set("写入失败，正在等待退出状态")

    def close(self):
        if self.finished:
            self.root.destroy()
        elif not self.closing:
            self.closing = True
            self.send("QUIT")

    def poll(self):
        try:
            while True:
                reply = self.events.get_nowait()
                if reply is None:
                    self.finish()
                    return
                self.status.set(reply)
                if not self.closing:
                    self.deadline = None
                    self.set_enabled(True)
        except Empty:
            pass
        if self.deadline is not None and monotonic() >= self.deadline:
            self.proc.kill()
            self.deadline = None
            self.status.set("响应超时，已终止解释器")
        self.root.after(20, self.poll)

    def finish(self):
        try:
            code = self.proc.wait(timeout=1)
        except subprocess.TimeoutExpired:
            self.proc.kill()
            code = self.proc.wait()
        try:
            self.proc.stdin.close()
        except OSError:
            pass
        self.reader.join()
        self.errors.seek(0)
        diagnostic = self.errors.read().decode("utf-8", errors="replace").strip()
        self.errors.close()
        self.finished = True
        self.set_enabled(False)
        if self.closing:
            self.root.destroy()
        else:
            self.status.set(f"解释器已退出 ({code}) {diagnostic}")


if __name__ == "__main__":
    window = tk.Tk()
    Probe(window)
    window.mainloop()
