from dataclasses import replace
from time import monotonic
import tkinter as tk
from tkinter.font import Font
import unittest

from app.game_view import GameView
from app.main import GameApp
from app.protocol import parse
from app.theme import GOLD, LIGHT, MUTED


FRAME = parse("STATE MOVED PLAY 36 12 false true 12 1 LRUD 14 "
              "2,4,8,16,32,64,128,256,512,1024,2048,4096,0,0,2,0")


class VisualPolishTests(unittest.TestCase):
    def setUp(self):
        self.root = tk.Tk()
        self.addCleanup(self.root.destroy)
        self.commands = []
        self.view = GameView(self.root, self.commands.append)
        self.addCleanup(self.view.stop_animation)
        self.view.show(FRAME)
        self.root.update()

    def test_resize_tiles_controls_and_chinese_labels(self):
        board = self.view.board
        for width, height in ((450, 550), (950, 640), (580, 920)):
            with self.subTest(size=(width, height)):
                self.root.geometry(f"{width}x{height}")
                self.root.update()
                self.view.paint_board()
                for i, number in enumerate(FRAME.board):
                    box = board.bbox(f"cell{i}")
                    self.assertLessEqual(abs((box[2]-box[0]) - (box[3]-box[1])), 2)
                    self.assertTrue(0 <= box[0] < box[2] <= board.winfo_width())
                    self.assertTrue(0 <= box[1] < box[3] <= board.winfo_height())
                    if number:
                        text = board.bbox(f"value{i}")
                        self.assertTrue(box[0] < text[0] < text[2] < box[2])
                        self.assertEqual(board.itemcget(f"value{i}", "text"), str(number))
                for button in (self.view.restart, self.view.undo):
                    self.assertGreaterEqual(button.winfo_width(), button.winfo_reqwidth())
                self.assertGreater(self.view.undo.winfo_rootx(),
                                   self.view.turns.winfo_rootx() + self.view.turns.winfo_width())
        self.assertEqual(self.view.turns["text"], "12")
        self.assertEqual(self.view.restart["text"], "重新开始")
        if self.root.tk.call("tk", "windowingsystem") == "win32":
            font = Font(root=self.root, font=self.view.restart["font"])
            self.assertEqual(font.actual("family"), "Microsoft YaHei UI")

    def test_hover_press_release_and_single_command(self):
        button = self.view.restart
        button.event_generate("<Leave>")
        base = button["bg"]
        button.event_generate("<Enter>")
        hover = button["bg"]
        self.assertNotEqual(hover, base)
        button.event_generate("<ButtonPress-1>", x=8, y=8)
        self.assertNotIn(button["bg"], (base, hover))
        button.event_generate("<ButtonRelease-1>", x=8, y=8)
        self.assertEqual(self.commands, ["RESTART"])
        self.assertEqual(button["bg"], hover)
        button.event_generate("<Leave>")
        self.assertEqual(button["bg"], base)

    def test_animation_replaced_by_new_state(self):
        view = self.view
        moved = replace(FRAME, score=44, turns=13)
        view.show(moved)
        self.assertEqual(view.delta["text"], "+8")
        self.assertEqual(view.score["text"], "44")
        view.paint_board(0)
        small = view.board.bbox("tile14")
        view.paint_board(1)
        full = view.board.bbox("tile14")
        self.assertLess(small[2]-small[0], full[2]-full[0])
        self.assertIsNotNone(view.animation)
        view.show(replace(FRAME, event="UNDONE"))
        self.assertIsNone(view.animation)
        self.assertEqual(view.delta["text"], "")
        self.assertEqual(view.score["text"], "36")
        self.assertEqual(view.state.board, FRAME.board)

    def test_endings_have_distinct_treatments(self):
        view = self.view
        view.show(replace(FRAME, phase="WON"))
        self.root.update()
        self.assertEqual(view.headline["fg"], LIGHT)
        self.assertTrue(view.board.find_withtag("aureole"))
        won_face = view.board.itemcget("tile10", "fill")
        view.action.invoke()
        view.show(replace(FRAME, phase="LOST"))
        self.root.update()
        self.assertEqual(view.headline["fg"], MUTED)
        self.assertFalse(view.board.find_withtag("aureole"))
        self.assertNotEqual(won_face, view.board.itemcget("tile10", "fill"))
        view.action.invoke()
        self.assertEqual(self.commands, ["CONTINUE", "RESTART"])


class AnimationIntegrationTests(unittest.TestCase):
    def test_keyboard_during_animation_after_mouse_restart(self):
        root = tk.Tk()
        app = GameApp(root, seed=12)

        def wait(predicate):
            deadline = monotonic() + 6
            while not predicate() and monotonic() < deadline:
                root.update()
            self.assertTrue(predicate())

        try:
            wait(lambda: not app.pending)
            button = app.view.restart
            button.focus_force()
            root.update()
            button.event_generate("<Enter>")
            button.event_generate("<ButtonPress-1>", x=5, y=5)
            button.event_generate("<ButtonRelease-1>", x=5, y=5)
            wait(lambda: not app.pending)
            self.assertEqual(app.view.state.event, "RESTARTED")
            self.assertIsNotNone(app.view.animation)
            button.event_generate("<KeyPress-Left>")
            button.event_generate("<KeyPress-Down>")
            wait(lambda: not app.pending)
            self.assertEqual((app.view.state.score, app.view.state.turns), (8, 1))
            self.assertEqual(app.view.score["fg"], GOLD)
            wait(lambda: app.view.animation is None)
            self.assertEqual(app.view.delta["text"], "")
        finally:
            app.close()
            wait(lambda: app.finished)
        self.assertEqual(app.process.proc.returncode, 0)
