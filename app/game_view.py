"""Tk presentation. All tile values, scores and phases come from State."""
import tkinter as tk
from time import monotonic


from .theme import BG, SURFACE, PANEL, CELL, EDGE, INK, MUTED, GOLD, LIGHT, DARK, UI, TILES, mix, draw_sky


def rounded(canvas, x, y, right, bottom, radius, color, **options):
    r = radius
    points = (x+r,y, right-r,y, right,y, right,y+r, right,bottom-r, right,bottom,
              right-r,bottom, x+r,bottom, x,bottom, x,bottom-r, x,y+r, x,y, x+r,y)
    return canvas.create_polygon(points, smooth=True, splinesteps=14, fill=color, **options)


def control(parent, label, action, primary=False):
    bg, hover, pressed = (GOLD, LIGHT, "#daa359") if primary else (PANEL, "#304961", "#192e45")
    fg = DARK if primary else INK
    button = tk.Button(parent, text=label, command=action, font=(UI, 10, "bold"),
                       bg=bg, fg=fg, activebackground=pressed, activeforeground=fg,
                       disabledforeground="#808a9a", relief="flat", overrelief="flat",
                       borderwidth=1, highlightthickness=1, highlightbackground=bg,
                       highlightcolor=GOLD, takefocus=True, padx=12, pady=6,
                       cursor="hand2")
    button.bind("<Enter>", lambda _: button.configure(bg=hover) if button["state"] != "disabled" else None)
    button.bind("<Leave>", lambda _: button.configure(bg=bg))
    button.bind("<ButtonPress-1>", lambda _: button.configure(bg=pressed) if button["state"] != "disabled" else None)
    button.bind("<ButtonRelease-1>", lambda e: button.configure(
        bg=hover if 0 <= e.x < button.winfo_width() and 0 <= e.y < button.winfo_height() else bg))
    return button


class GameView:
    def __init__(self, root, send):
        self.root = root
        self.send = send
        self.state = None
        self.problem = ""
        self.animation = None
        self.start_time = 0
        self.gain = 0
        root.title("DUSK 2048 · 暮色 2048")
        root.configure(bg=BG)
        w = min(780, root.winfo_screenwidth() - 50)
        h = min(840, root.winfo_screenheight() - 100)
        root.geometry(f"{w}x{h}")
        root.minsize(min(450, w), min(550, h))
        shell = tk.Frame(root, bg=BG)
        shell.pack(fill="both", expand=True, padx=24, pady=(16, 12))
        self.banner = tk.Canvas(shell, height=84, bg=BG, highlightthickness=0)
        self.banner.pack(fill="x")
        self.banner.bind("<Configure>", lambda e: draw_sky(self.banner, e.width, e.height))
        toolbar = tk.Frame(shell, bg=BG)
        toolbar.pack(fill="x", pady=(12, 8))
        self.score = self.metric(toolbar, "分数")
        self.delta = tk.Label(toolbar, bg=BG, fg=GOLD, font=("Segoe UI", -15, "bold"))
        self.delta.pack(side="left")
        self.turns = self.metric(toolbar, "有效步数")
        self.restart = control(toolbar, "重新开始", lambda: send("RESTART"))
        self.restart.pack(side="right")
        self.undo = control(toolbar, "撤销", lambda: send("UNDO"))
        self.undo.pack(side="right", padx=(0, 8))
        self.board = tk.Canvas(shell, bg=BG, highlightthickness=0)
        self.board.pack(fill="both", expand=True)
        self.notice = tk.StringVar(value="正在连接 ZBY…")
        footer = tk.Frame(shell, bg=BG)
        footer.pack(fill="x", pady=(8, 0))
        for keys in ("↑ ↓ ← →", "W A S D"):
            tk.Label(footer, text=keys, bg=SURFACE, fg=INK, padx=6, pady=2,
                     font=("Segoe UI", -12, "bold")).pack(side="left", padx=(0, 5))
        tk.Label(footer, text="移动", bg=BG, fg=MUTED, font=(UI, 9)).pack(side="left")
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
        self.board.bind("<Configure>", lambda e: self.resize(e, (self.banner, toolbar, footer)))

    def resize(self, event, aligned):
        margin = max(2, (event.width-max(400, event.height))//2 + 2)
        for widget in aligned:
            widget.pack_configure(padx=margin)
        self.paint_board(self.progress())

    def metric(self, parent, title):
        frame = tk.Frame(parent, bg=SURFACE, padx=12, pady=3)
        frame.pack(side="left", padx=(0, 6))
        tk.Label(frame, text=title, bg=SURFACE, fg=MUTED, font=(UI, -12)).pack(anchor="w")
        label = tk.Label(frame, text="—", bg=SURFACE, fg=INK, font=("Segoe UI", -24, "bold"))
        label.pack(anchor="w")
        return label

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
            accent = LIGHT if won else MUTED
            self.overlay.configure(highlightbackground=accent, padx=24, pady=18)
            self.headline.configure(text="达成 2048" if won else "本局结束", fg=accent)
            caption = "可以继续挑战" if won else "没有可移动的方向"
            self.detail.configure(text=f"{caption}\n{state.score} 分   ·   {state.turns} 步")
            self.action.configure(text="继续游戏" if won else "重新开始")
            self.action.pack()
            self.overlay.place(relx=.5, rely=.5, anchor="center")
        self.stop_animation()
        if state.event in ("STARTED", "RESTARTED", "MOVED"):
            self.start_time = monotonic()
            if state.event == "MOVED" and old:
                self.gain = max(0, state.score - old.score)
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
        self.gain = 0
        self.delta.configure(text="")
        self.score.configure(fg=INK)

    def progress(self):
        return min(1, (monotonic() - self.start_time) / .24)

    def animate(self):
        self.animation = None
        progress = self.progress()
        self.paint_board(progress)
        self.score.configure(fg=GOLD if self.gain and progress < 1 else INK)
        self.delta.configure(text=f"+{self.gain}" if self.gain and progress < 1 else "")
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
        # The rim responds to an increase in the authoritative score.
        rim = mix(EDGE, GOLD, (1-progress)**2) if self.gain else EDGE
        rounded(c,x,y,x+side,y+side,18,PANEL,outline=rim,width=1)
        gap = max(4, side*.018)
        size = (side-5*gap)/4
        phase = self.state.phase if self.state else "IDLE"
        shade = {"WON": .32, "LOST": .67}.get(phase, 0)
        for i in range(16):
            left = x + gap + (i % 4)*(size+gap)
            top = y + gap + (i // 4)*(size+gap)
            radius = size * .10
            rounded(c,left,top,left+size,top+size,radius,CELL, tags=(f"cell{i}",))
            value = self.state.board[i] if self.state else 0
            if value:
                reveal = (1-progress)**3 if i in self.state.spawned else 0
                inset = size*.22*reveal
                face, color = TILES.get(value, ("#66537c", INK))
                if shade:
                    amount = .08 if phase == "WON" and value == 2048 else shade
                    face = mix(face, BG, amount)
                    color = mix(color, BG, amount)
                rounded(c,left+inset,top+inset,left+size-inset,top+size-inset,
                        radius, mix(face, LIGHT, .32*reveal), tags=(f"tile{i}",))
                if value >= 128:
                    edge = size*.07 + inset
                    rounded(c,left+edge,top+edge,left+size-edge,top+size-edge,radius*.65,
                            "",outline=mix(face, DARK, .38),width=2 if value == 2048 else 1)
                font_size = int(min(size*.42, size*1.35/len(str(value))) * (1-.24*reveal))
                c.create_text(left+size/2,top+size/2,text=str(value),fill=color,
                              font=("Segoe UI", -max(8,font_size), "bold"),tags=(f"value{i}",))
        if phase == "WON":
            cw = self.overlay.winfo_reqwidth()/2
            ch = self.overlay.winfo_reqheight()/2
            for pad, tone in ((6, "#544b43"), (3, "#a28761")):
                rounded(c,w/2-cw-pad,h/2-ch-pad,w/2+cw+pad,h/2+ch+pad,7,
                        PANEL,outline=tone,tags="aureole")
