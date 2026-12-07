from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory
from time import monotonic, sleep
import tkinter as tk
import unittest

from app.game_process import ENGINE, GameProcess
from app.game_view import GameView
from app.main import GameApp
from app.protocol import parse


class ViewTests(unittest.TestCase):
    def test_render_authoritative_frame_and_overlay_controls(self):
        root = tk.Tk()
        self.addCleanup(root.destroy)
        commands = []
        view = GameView(root, commands.append)
        self.addCleanup(view.stop_animation)
        state = parse("STATE MOVED WON 4520 71 true true 1 10 - 7 "
                      "2048,0,0,0,0,0,0,2,0,0,0,0,0,0,0,0")
        view.show(state)
        root.update()
        self.assertEqual(view.board.itemcget("value0", "text"), "2048")
        self.assertEqual(view.board.itemcget("value7", "text"), "2")
        self.assertEqual(view.score["text"], "4520")
        self.assertEqual(view.turns["text"], "71")
        self.assertTrue(view.overlay.winfo_ismapped())
        view.action.invoke()
        view.show(replace(state, phase="LOST", event="CONTINUED"))
        view.action.invoke()
        self.assertEqual(commands, ["CONTINUE", "RESTART"])


class DesktopIntegrationTests(unittest.TestCase):
    def wait_for(self, predicate, timeout=6):
        deadline = monotonic() + timeout
        while not predicate() and monotonic() < deadline:
            self.root.update()
            sleep(.002)
        self.assertTrue(predicate(), "Tk did not reach the expected state")

    def open_game(self, script=ENGINE, timeout=4):
        self.root = tk.Tk()
        self.app = GameApp(self.root, seed=12, process=GameProcess(script, timeout))
        self.addCleanup(self.shutdown)
        self.wait_for(lambda: not self.app.pending)
        self.view = self.app.view

    def shutdown(self):
        if not self.app.closing:
            self.app.close()
        self.wait_for(lambda: self.app.finished)

    def key(self, key):
        target = self.root.focus_get() or self.root
        target.event_generate("<KeyPress-" + key + ">")
        self.assertTrue(self.app.pending)
        self.wait_for(lambda: not self.app.pending)
        self.assertFalse(self.app.finished, self.view.problem)
        return self.view.state

    def test_play_keys_buttons_undo_restart_and_close(self):
        self.open_game()
        self.assertTrue(self.root.winfo_ismapped())
        self.view.restart.focus_force()
        self.root.update()
        self.assertIs(self.root.focus_get(), self.view.restart)
        initial = self.view.state
        self.assertEqual(initial.board, (0, 0, 4, 4) + (0,) * 12)
        self.assertEqual(self.view.board.itemcget("value2", "text"), "4")
        self.assertEqual(self.key("Up"), replace(initial, event="UNCHANGED"))
        moved = self.key("Left")
        self.assertEqual((moved.score, moved.turns, self.view.score["text"]), (8, 1, "8"))
        self.view.undo.invoke()
        self.wait_for(lambda: not self.app.pending)
        self.assertEqual(self.view.state, replace(initial, event="UNDONE"))
        self.key("Right")
        self.key("Down")
        self.view.restart.invoke()
        self.wait_for(lambda: not self.app.pending)
        self.assertEqual(self.view.state, replace(initial, event="RESTARTED"))
        self.root.event_generate("<Left>")
        self.root.event_generate("<Right>")
        self.wait_for(lambda: not self.app.pending)
        self.assertEqual(self.view.state, moved)
        self.root.event_generate("<Down>")
        self.root.tk.call(self.root.protocol("WM_DELETE_WINDOW"))
        self.wait_for(lambda: self.app.finished)
        self.assertEqual(self.app.process.proc.returncode, 0)
        self.assertEqual(self.root.tk.call("info", "commands", "."), "")

    def test_complete_game_from_initialization_to_loss(self):
        self.open_game()
        self.root.focus_force()
        self.root.update()
        keys = {"L": "Left", "R": "Right", "U": "Up", "D": "Down"}
        # A reproducible player: choose among the legal directions reported by ZBY.
        import random
        player = random.Random(42)
        while self.view.state.phase == "PLAY":
            self.assertLess(self.view.state.turns, 5000)
            self.key(keys[player.choice(self.view.state.moves)])
        self.assertEqual(self.view.state.phase, "LOST")
        self.assertTrue(self.view.overlay.winfo_ismapped())
        self.assertEqual(self.view.headline["text"], "本局结束")
        print(f"Full desktop game: seed 12, {self.view.state.turns} turns, score {self.view.state.score}")
        self.view.action.invoke()
        self.wait_for(lambda: not self.app.pending)
        self.assertEqual((self.view.state.phase, self.view.state.turns), ("PLAY", 0))

    def script(self, source):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        path = Path(temp.name) / "fixture.zby"
        path.write_text(source, encoding="utf-8")
        return path

    def test_win_and_continue_with_real_engine(self):
        # Replace only the test copy's entry call. Use production move, phase,
        # serializer and dispatch against a board one move away from victory.
        source = ENGINE.read_text(encoding="utf-8").rstrip()
        self.assertTrue(source.endswith("serve();"))
        fixture = source.removesuffix("serve();") + """
            let g: Game = new_session();
            let request: string = input();
            start_game(g, 12);
            g.current.board = [1024,1024,0,0,0,0,0,0,0,0,0,0,0,0,0,0];
            g.current.spawned = [];
            send_state(g, "STARTED");
            while (dispatch(g, input())) {}
        """
        self.open_game(self.script(fixture))
        self.root.focus_force()
        self.root.update()
        self.assertEqual(self.key("Left").phase, "WON")
        self.assertEqual(self.view.headline["text"], "达成 2048")
        self.view.action.invoke()
        self.wait_for(lambda: not self.app.pending)
        self.assertEqual((self.view.state.phase, self.view.state.event), ("PLAY", "CONTINUED"))
        self.assertFalse(self.view.overlay.winfo_ismapped())

    def test_unexpected_exit_while_idle(self):
        self.open_game()
        self.app.process.proc.kill()
        self.wait_for(lambda: self.app.finished)
        self.assertIn("退出码", self.view.problem)
        self.assertEqual(self.view.restart["state"], "disabled")

    def test_err_keeps_session_and_eof_reports_stderr(self):
        self.open_game()
        state = self.view.state
        self.app.send("MOVE NORTH")
        self.wait_for(lambda: not self.app.pending)
        self.assertIn("DIRECTION", self.view.notice.get())
        self.assertEqual(self.view.state, state)
        self.app.send("STATE")
        self.wait_for(lambda: not self.app.pending)
        self.assertEqual(self.view.state.event, "CURRENT")
        self.app.process.proc.stdin.close()
        self.wait_for(lambda: self.app.finished)
        self.assertIn("InputError", self.view.problem)
        self.assertIn("EOF", self.view.problem)

    def test_stalled_zby_times_out_and_is_reaped(self):
        self.open_game(self.script('let first: string = input(); let again: string = input();'), timeout=.4)
        self.assertTrue(self.app.finished)
        self.assertIn("超时", self.view.problem)
        self.assertIsNotNone(self.app.process.proc.poll())
