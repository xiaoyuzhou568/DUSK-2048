"""Fixed examples executed by the original ZBY CLI. No Python gameplay model."""
import os
from pathlib import Path
from queue import Queue
import subprocess
import sys
from tempfile import TemporaryDirectory
from threading import Thread
import unittest


ENGINE = Path(__file__).resolve().parents[1] / "game" / "dusk2048.zby"
SRC = (Path(os.environ.get("ZBY_ROOT", "D:/ZBY-Programming-Language")) / "src").resolve()
INITIAL = "PLAY 0 0 false false 1 984943658 LRUD 6,8 0,0,0,0,0,0,2,0,2,0,0,0,0,0,0,0"
LEFT = "PLAY 0 1 false true 1 470211272 LRUD 6 0,0,0,0,2,0,2,0,2,0,0,0,0,0,0,0"


def cli(script):
    return [sys.executable, "-B", "-u", "-m", "zby", str(script)]


class GameTests(unittest.TestCase):
    def run_script(self, script, commands):
        data = ("\n".join(commands) + "\n").encode()
        result = subprocess.run(cli(script), cwd=SRC, env=dict(os.environ, PYTHONPATH=str(SRC)),
                                input=data, capture_output=True, timeout=10)
        self.assertEqual(result.returncode, 0, result.stderr.decode())
        self.assertEqual(result.stderr, b"")
        self.assertTrue(result.stdout.endswith(b"\n"))
        self.assertNotIn(b"\r", result.stdout)
        return result.stdout.decode().splitlines()

    def fixture(self, body, commands=()):
        # The unmodified production entry point runs and quits first. Extra ZBY
        # statements then exercise rare boards using the very same functions.
        with TemporaryDirectory() as directory:
            script = Path(directory) / "fixture.zby"
            script.write_text(ENGINE.read_text(encoding="utf-8") + "\n" + body, encoding="utf-8")
            first, *lines = self.run_script(script, ["QUIT", *commands])
            self.assertEqual(first, "BYE")
            return lines

    def board_session(self, board, commands):
        body = f"""
            let g: Game = new_session();
            g.current.board = {board};
            g.current.phase = "PLAY";
            while (dispatch(g, input())) {{}}
        """
        lines = self.fixture(body, [*commands, "QUIT"])
        self.assertEqual(lines.pop(), "BYE")
        self.assertEqual(len(lines), len(commands))
        frames = []
        for line in lines:
            fields = line.split()
            self.assertEqual(len(fields), 12)
            self.assertEqual(fields[0], "STATE")
            frames.append(fields)
        return frames

    def test_live_seeded_state_and_replay(self):
        with subprocess.Popen(cli(ENGINE), cwd=SRC, env=dict(os.environ, PYTHONPATH=str(SRC)),
                              stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE) as p:
            lines = Queue()
            def read():
                for line in p.stdout:
                    lines.put(line)
            reader = Thread(target=read, daemon=True)
            reader.start()
            try:
                for command, reply in [
                    ("INIT 1", "STATE STARTED " + INITIAL),
                    ("MOVE LEFT", "STATE MOVED " + LEFT),
                    ("STATE", "STATE CURRENT " + LEFT),
                    ("UNDO", "STATE UNDONE " + INITIAL),
                    ("UNDO", "STATE NO_UNDO " + INITIAL),
                    ("MOVE LEFT", "STATE MOVED " + LEFT),
                    ("RESTART", "STATE RESTARTED " + INITIAL),
                    ("QUIT", "BYE"),
                ]:
                    p.stdin.write(command.encode() + b"\n")
                    p.stdin.flush()
                    self.assertEqual(lines.get(timeout=5), reply.encode() + b"\n")
                self.assertEqual(p.wait(timeout=5), 0)
                reader.join(timeout=2)
                self.assertFalse(reader.is_alive())
                self.assertTrue(lines.empty())
                self.assertEqual(p.stderr.read(), b"")
            finally:
                if p.poll() is None:
                    p.kill()

    def test_protocol_validation_and_idle(self):
        pairs = [
            ("STATE", "STATE CURRENT IDLE 0 0 false false 1 1 - - " + ",".join(["0"] * 16)),
            ("MOVE LEFT", "ERR NOT_STARTED"), ("UNDO", "ERR NOT_STARTED"),
            ("restart", "ERR UNKNOWN"), ("", "ERR EMPTY"), ("   ", "ERR EMPTY"),
            ("MOVE NORTH", "ERR DIRECTION"), ("QUIT extra", "ERR ARITY"),
            ("INIT", "ERR ARITY"), ("X" * 65, "ERR TOO_LONG"),
            ("INIT +1", "ERR SEED"), ("INIT １２", "ERR SEED"), ("INIT 0", "ERR SEED"),
            ("  INIT  0001  ", "STATE STARTED " + INITIAL),
            ("INIT 2147483647", "ERR SEED"), ("INIT 00000000001", "ERR SEED"),
            ("STATE", "STATE CURRENT " + INITIAL), ("QUIT", "BYE")
        ]
        self.assertEqual(self.run_script(ENGINE, [cmd for cmd, _ in pairs]), [r for _, r in pairs])

    def test_seed_boundaries_and_fours(self):
        lines = self.run_script(ENGINE, ["INIT 2147483646", "INIT 12", "QUIT"])
        self.assertTrue(lines[0].startswith("STATE STARTED PLAY 0 0 false false 2147483646 "))
        self.assertEqual(lines[1], "STATE STARTED PLAY 0 0 false false 12 1081905661 LRD 3,2 "
                                   "0,0,4,4,0,0,0,0,0,0,0,0,0,0,0,0")
        self.assertEqual(lines[2], "BYE")

    def test_directional_merges(self):
        original = [2,0,2,2, 2,4,0,2, 0,4,2,0, 2,0,2,2]
        for direction, score, expected in [
            ("LEFT", 8, [4,2,0,0, 2,4,2,0, 4,2,0,0, 4,2,0,0]),
            ("RIGHT", 8, [0,0,2,4, 0,2,4,2, 0,0,4,2, 0,0,2,4]),
            ("UP", 20, [4,8,4,4, 2,0,2,2, 0,0,0,0, 0,0,0,0]),
            ("DOWN", 20, [0,0,0,0, 0,0,0,0, 2,0,2,2, 4,8,4,4]),
        ]:
            with self.subTest(direction=direction):
                frame, = self.board_session(original, ["MOVE " + direction])
                self.assertEqual(frame[1:7], ["MOVED", "PLAY", str(score), "1", "false", "true"])
                board = list(map(int, frame[11].split(",")))
                index = int(frame[10])
                self.assertEqual(expected[index], 0)
                self.assertEqual(board[index], 2)
                board[index] = 0
                self.assertEqual(board, expected)

    def test_multiple_pairs_and_no_chain(self):
        board = [2,2,2,2, 2,2,4,0, 0,0,0,0, 0,0,0,0]
        frame, = self.board_session(board, ["MOVE LEFT"])
        self.assertEqual(frame[3], "12")
        cells = list(map(int, frame[11].split(",")))
        cells[int(frame[10])] = 0
        self.assertEqual(cells, [4,4,0,0, 4,4,0,0, 0,0,0,0, 0,0,0,0])

    def test_invalid_move_preserves_snapshot_and_rng(self):
        # Both initial tiles for seed 12 already touch the top edge.
        lines = self.run_script(ENGINE, ["INIT 12", "MOVE UP", "MOVE LEFT", "STATE", "QUIT"])
        self.assertEqual(lines[1], lines[0].replace("STARTED", "UNCHANGED"))
        self.assertEqual(lines[3], lines[2].replace("MOVED", "CURRENT"))
        frames = self.board_session([0,4,8,0] + [0] * 12, ["MOVE LEFT", "MOVE LEFT", "UNDO"])
        self.assertEqual(frames[1][1:], ["UNCHANGED", *frames[0][2:]])
        self.assertEqual(frames[2][1:9], ["UNDONE", "PLAY", "0", "0", "false", "false", "1", "1"])

    def test_win_continue_and_undo(self):
        board = [1024,1024] + [0] * 14
        won, blocked, continued, again, undone = self.board_session(
            board, ["MOVE LEFT", "MOVE UP", "CONTINUE", "CONTINUE", "UNDO"])
        self.assertEqual(won[1:7], ["MOVED", "WON", "2048", "1", "true", "true"])
        self.assertEqual(blocked[1:], ["BLOCKED", *won[2:]])
        self.assertEqual(continued[1:7], ["CONTINUED", "PLAY", "2048", "1", "true", "true"])
        self.assertEqual(again[1:], ["BLOCKED", *continued[2:]])
        self.assertEqual(undone[11], ",".join(map(str, board)))
        self.assertEqual(undone[1:7], ["UNDONE", "PLAY", "0", "0", "false", "false"])
        frames = self.board_session(board, ["MOVE LEFT", "CONTINUE", "MOVE RIGHT"])
        self.assertEqual(frames[-1][1:3], ["MOVED", "PLAY"])
        self.assertEqual(frames[-1][5], "true")

    def test_last_spawn_loss_and_win_precedence(self):
        for value, phase in [(2, "LOST"), (1024, "WON")]:
            with self.subTest(phase=phase):
                board = [value,value,8,16, 32,16,2,8, 8,2,4,16, 2,4,16,8]
                move, blocked, cont, undo = self.board_session(
                    board, ["MOVE LEFT", "MOVE DOWN", "CONTINUE", "UNDO"])
                self.assertEqual(move[2:5], [phase, str(2 * value), "1"])
                self.assertEqual(move[9:11], ["-", "3"])
                self.assertEqual(move[11].split(",")[:4], [str(2 * value), "8", "16", "2"])
                self.assertEqual(blocked[1:], ["BLOCKED", *move[2:]])
                self.assertEqual(cont[2], "LOST")
                self.assertEqual(undo[2], "PLAY")
                self.assertEqual(undo[11], ",".join(map(str, board)))

    def test_edge_adjacency(self):
        # Equal values across the row wrap or only on a diagonal cannot merge.
        body = """
            print(legal_moves([2,4,8,16, 16,8,4,2, 2,4,8,16, 16,8,4,2]));
            print(legal_moves([2,4,8,16, 2,8,4,2, 8,4,8,16, 16,8,4,2]));
        """
        self.assertEqual(self.fixture(body), ["-", "UD"])

    def test_random_rejection_boundary(self):
        # 739806647 * 16807 is -1 modulo the prime. Its first draw is
        # outside the complete buckets for count=10; the next one is accepted.
        body = """
            let pos: Position = empty_position(739806647);
            print(draw_index(pos, 10), pos.rng);
        """
        self.assertEqual(self.fixture(body), ["9 2147466840"])
