"""Tk presentation. All tile values, scores and phases come from State."""
import tkinter as tk
from time import monotonic


BG = "#111a2b"
PANEL = "#223149"
CELL = "#314158"
INK = "#fbecdb"
MUTED = "#bcc6d3"
GOLD = "#ffbe78"
DARK = "#302332"
UI = "Microsoft YaHei UI"
TILES = {2: "#f4e7cf", 4: "#f4cca4", 8: "#ffab70", 16: "#ff916b",
         32: "#e6806a", 64: "#ad4652", 128: "#f5cf71", 256: "#edb35b",
         512: "#efbd76", 1024: "#ffad53", 2048: "#ffdf73"}


def rounded(canvas, x, y, right, bottom, radius, color, **options):
    r = radius
    points = (x+r,y, right-r,y, right,y, right,y+r, right,bottom-r, right,bottom,
              right-r,bottom, x+r,bottom, x,bottom, x,bottom-r, x,y+r, x,y, x+r,y)
    return canvas.create_polygon(points, smooth=True, splinesteps=14, fill=color, **options)


def control(parent, label, action, primary=False):
    bg, hover = (GOLD, "#ffcf9d") if primary else (PANEL, "#374961")
    fg = DARK if primary else INK
    button = tk.Button(parent, text=label, command=action, font=(UI, 10, "bold"),
                       bg=bg, fg=fg, activebackground=hover, activeforeground=fg,
                       disabledforeground="#808a9a", relief="flat", overrelief="flat",
                       borderwidth=0, highlightthickness=0, padx=16, pady=8,
                       cursor="hand2")
    button.bind("<Enter>", lambda _: button.configure(bg=hover))
    button.bind("<Leave>", lambda _: button.configure(bg=bg))
    return button


class GameView:
    def __init__(self, root, send):
        self.root = root
        self.send = send
        self.state = None
        self.problem = ""
        self.animation = None
        self.start_time = 0
        self.flash_score = False
        root.title("DUSK 2048 · 暮色 2048")
        root.configure(bg=BG)
        w = min(780, root.winfo_screenwidth() - 50)
        h = min(840, root.winfo_screenheight() - 100)
        root.geometry(f"{w}x{h}")
        root.minsize(min(450, w), min(550, h))
        shell = tk.Frame(root, bg=BG)
        shell.pack(fill="both", expand=True, padx=24, pady=(16, 12))
        self.banner = tk.Canvas(shell, height=105, bg=BG, highlightthickness=0)
        self.banner.pack(fill="x")
        self.banner.bind("<Configure>", self.paint_banner)
        toolbar = tk.Frame(shell, bg=BG)
        toolbar.pack(fill="x", pady=(12, 8))
        self.score = self.metric(toolbar, "分数")
        self.turns = self.metric(toolbar, "有效步数")
        self.restart = control(toolbar, "重新开始", lambda: send("RESTART"))
        self.restart.pack(side="right")
        self.undo = control(toolbar, "撤销", lambda: send("UNDO"))
        self.undo.pack(side="right", padx=(0, 8))
        self.board = tk.Canvas(shell, bg=BG, highlightthickness=0)
        self.board.pack(fill="both", expand=True)
        self.board.bind("<Configure>", lambda _: self.paint_board())
        self.notice = tk.StringVar(value="正在连接 ZBY…")
        footer = tk.Frame(shell, bg=BG)
        footer.pack(fill="x", pady=(8, 0))
        tk.Label(footer, text="↑ ↓ ← →  /  WASD 移动", bg=BG, fg=MUTED,
                 font=(UI, 10)).pack(side="left")
        tk.Label(footer, textvariable=self.notice, bg=BG, fg=GOLD,
                 font=(UI, 10)).pack(side="right")
        self.overlay = tk.Frame(self.board, bg=PANEL, padx=18, pady=16,
                                highlightthickness=1, highlightbackground=GOLD)
        self.headline = tk.Label(self.overlay, bg=PANEL, fg=GOLD, font=(UI, 21, "bold"))
        self.headline.pack()
        self.detail = tk.Label(self.overlay, bg=PANEL, fg=INK, font=(UI, 10),
                               wraplength=300, justify="center")
        self.detail.pack(pady=(4, 8))
        self.action = control(self.overlay, "", self.overlay_action, True)

    def metric(self, parent, title):
        frame = tk.Frame(parent, bg=BG)
        frame.pack(side="left", padx=(0, 24))
        tk.Label(frame, text=title, bg=BG, fg=MUTED, font=(UI, 9)).pack(anchor="w")
        label = tk.Label(frame, text="—", bg=BG, fg=INK, font=("Segoe UI", 21, "bold"))
        label.pack(anchor="w")
        return label

    def paint_banner(self, event):
        c, w, h = self.banner, event.width, event.height
        c.delete("all")
        # Twilight print: a striped sun behind two silhouettes.
        for i in range(h):
            t = i / h
            color = "#%02x%02x%02x" % (int(34+31*t), int(45+3*t), int(72+5*t))
            c.create_line(0,i,w,i,fill=color)
        sun = w * .78
        c.create_oval(sun-32,15,sun+32,79, fill=GOLD, outline="")
        for i in (51,59,68):
            c.create_rectangle(sun-34,i,sun+34,i+2,fill="#40304d",outline="")
        c.create_polygon(0,h, w*.45,h*.82, w*.61,h*.68, w*.69,h*.75, w*.84,h*.53,
                         w,h*.79, w,h, fill="#594658", outline="")
        c.create_polygon(0,h, w*.58,h*.96, w*.73,h*.82, w*.83,h*.89, w,h*.7,
                         w,h, fill="#293346", outline="")
        c.create_text(20,39,text="DUSK 2048",anchor="w",fill=INK,font=("Segoe UI",32,"bold"))
        c.create_text(22,79,text="暮色之间，合而为一",anchor="w",fill="#f6c5a3",font=(UI,11))

    def overlay_action(self):
        self.send("CONTINUE" if self.state.phase == "WON" else "RESTART")

    def enable(self, ready):
        playing = ready and self.state is not None
        for btn, enabled in [(self.restart, playing), (self.action, playing),
                             (self.undo, playing and self.state.can_undo)]:
            btn.configure(state="normal" if enabled else "disabled")

    def show(self, state):
        old = self.state
        self.state = state
        self.score.configure(text=str(state.score))
        self.turns.configure(text=str(state.turns))
        stage = {"PLAY": "游戏中", "WON": "已达成 2048", "LOST": "本局结束"}.get(state.phase, "")
        self.notice.set({"UNCHANGED": "此方向无法移动", "UNDONE": "已撤销一步",
                         "RESTARTED": "已重新开始"}.get(state.event, stage))
        self.overlay.place_forget()
        if state.phase in ("WON", "LOST"):
            won = state.phase == "WON"
            self.headline.configure(text="达成 2048" if won else "本局结束")
            self.detail.configure(text="已合成 2048，可以继续挑战。" if won else "棋盘已满，没有可移动的方向。")
            self.action.configure(text="继续游戏" if won else "重新开始")
            self.action.pack()
            self.overlay.place(relx=.5, rely=.5, anchor="center")
        self.stop_animation()
        if state.event in ("STARTED", "RESTARTED", "MOVED"):
            self.start_time = monotonic()
            self.flash_score = state.event == "MOVED" and old and state.score > old.score
        self.animate()

    def error(self, message):
        self.stop_animation()
        self.problem = message
        self.notice.set("通信中断")
        self.headline.configure(text="无法连接游戏引擎")
        self.detail.configure(text=message[:250])
        self.action.pack_forget()
        self.overlay.place(relx=.5, rely=.5, anchor="center")
        self.enable(False)

    def stop_animation(self):
        if self.animation is not None:
            self.root.after_cancel(self.animation)
            self.animation = None
        self.start_time = 0
        self.flash_score = False

    def animate(self):
        self.animation = None
        progress = min(1, (monotonic() - self.start_time) / .16)
        self.paint_board(progress)
        self.score.configure(fg=GOLD if self.flash_score and progress < 1 else INK)
        if progress < 1:
            self.animation = self.root.after(20, self.animate)

    def paint_board(self, progress=1):
        c = self.board
        c.delete("all")
        w, h = c.winfo_width(), c.winfo_height()
        side = min(w, h) - 4
        if side < 32:
            return
        x, y = (w-side)/2, (h-side)/2
        rounded(c,x,y,x+side,y+side,18,PANEL)
        gap = max(4, side*.018)
        size = (side-5*gap)/4
        for i in range(16):
            left = x + gap + (i % 4)*(size+gap)
            top = y + gap + (i // 4)*(size+gap)
            rounded(c,left,top,left+size,top+size,10,CELL)
            value = self.state.board[i] if self.state else 0
            if value:
                inset = size*.15*(1-progress)**2 if i in self.state.spawned else 0
                rounded(c,left+inset,top+inset,left+size-inset,top+size-inset,10,
                        TILES.get(value, "#705480"))
                font_size = int(min(size*.38, size*1.35/len(str(value))))
                color = INK if value == 64 or value not in TILES else DARK
                c.create_text(left+size/2,top+size/2,text=str(value),fill=color,
                              font=("Segoe UI", -max(8,font_size), "bold"),tags=(f"value{i}",))
