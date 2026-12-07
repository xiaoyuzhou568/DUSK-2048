"""Launch with python -m app.main from the repository root."""
from queue import Empty
import secrets
import tkinter as tk

from .game_process import GameProcess
from .game_view import GameView
from .protocol import Rejection


KEYS = {"left": "LEFT", "a": "LEFT", "right": "RIGHT", "d": "RIGHT",
        "up": "UP", "w": "UP", "down": "DOWN", "s": "DOWN"}


class GameApp:
    def __init__(self, root, seed=None, process=None):
        self.root = root
        self.view = GameView(root, self.send)
        self.process = process if process is not None else GameProcess()
        self.pending = False
        self.closing = False
        self.finished = False
        root.protocol("WM_DELETE_WINDOW", self.close)
        root.bind("<KeyPress>", self.key)
        root.after_idle(root.focus_set)
        if seed is None:
            seed = secrets.randbelow(2147483646) + 1
        self.send(f"INIT {seed}")
        self.root.after(10, self.poll)

    def key(self, event):
        direction = KEYS.get(event.keysym.lower())
        if direction:
            if self.view.state and self.view.state.phase == "PLAY":
                self.send("MOVE " + direction)
            return "break"

    def send(self, command):
        if self.pending or self.finished or self.closing:
            return
        self.pending = True
        self.view.enable(False)
        self.process.send(command)

    def poll(self):
        try:
            while True:
                kind, value = self.process.events.get_nowait()
                if kind == "closed":
                    self.finished = True
                    self.pending = False
                    if self.closing:
                        self.root.destroy()
                    else:
                        self.view.error(value or "游戏引擎已退出")
                    return
                self.pending = False
                if not self.closing:
                    if isinstance(value, Rejection):
                        self.view.notice.set("指令未执行 · " + value.code)
                    else:
                        self.view.show(value)
                    self.view.enable(True)
        except Empty:
            pass
        self.root.after(10, self.poll)

    def close(self):
        if self.finished:
            self.root.destroy()
        elif not self.closing:
            self.closing = True
            self.view.stop_animation()
            self.view.enable(False)
            self.process.send("QUIT")


def main():
    root = tk.Tk()
    GameApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
