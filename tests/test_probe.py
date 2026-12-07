import queue
import subprocess
import threading
import time
import tkinter as tk
import unittest

from probe.window import Probe, launch


class ProtocolTests(unittest.TestCase):
    def setUp(self):
        self.proc = launch(subprocess.PIPE)
        self.addCleanup(self.cleanup_process)

    def cleanup_process(self):
        if self.proc.poll() is None:
            self.proc.kill()
        self.proc.wait(timeout=5)
        for stream in (self.proc.stdin, self.proc.stdout, self.proc.stderr):
            stream.close()

    def test_repeated_live_requests(self):
        lines = queue.Queue()
        def read_lines():
            for line in self.proc.stdout:
                lines.put(line)
        reader = threading.Thread(target=read_lines, daemon=True)
        reader.start()
        for request, expected in [(b"PING", b"PONG"), (b"STATUS", b"READY")] * 20 + [
            (b"", b"ERR UNKNOWN"), (b"ping", b"ERR UNKNOWN"), (b"QUIT", b"BYE")
        ]:
            self.proc.stdin.write(request + b"\n")
            self.proc.stdin.flush()
            self.assertEqual(lines.get(timeout=3), expected + b"\n")
            if request != b"QUIT":
                self.assertIsNone(self.proc.poll())
        self.assertEqual(self.proc.wait(timeout=3), 0)
        reader.join(timeout=3)
        self.assertFalse(reader.is_alive())
        self.assertTrue(lines.empty())
        self.assertEqual(self.proc.stderr.read(), b"")

    def test_unexpected_eof(self):
        stdout, stderr = self.proc.communicate(b"PING\r\n", timeout=5)
        self.assertEqual(stdout, b"PONG\n")
        self.assertEqual(self.proc.returncode, 1)
        self.assertIn(b"InputError", stderr)
        self.assertIn(b"EOF", stderr)


class WindowTests(unittest.TestCase):
    def setUp(self):
        self.root = tk.Tk()
        self.app = Probe(self.root)
        self.addCleanup(self.cleanup_window)
        self.root.update()

    def cleanup_window(self):
        if not self.app.finished:
            self.app.proc.kill()
            self.until(lambda: self.app.finished)
        if not self.app.closing:
            self.root.destroy()

    def until(self, condition):
        deadline = time.monotonic() + 6
        while not condition() and time.monotonic() < deadline:
            self.root.update()
            time.sleep(0.01)
        self.assertTrue(condition())

    def window_close(self):
        self.root.tk.call(self.root.protocol("WM_DELETE_WINDOW"))

    def test_buttons_and_window_close(self):
        self.assertTrue(self.root.winfo_ismapped())
        for request, reply in [("PING", "PONG"), ("STATUS", "READY")]:
            self.app.buttons[request].invoke()
            self.until(lambda: self.app.status.get() == reply)
        self.app.buttons["PING"].invoke()
        self.window_close()
        self.until(lambda: self.app.finished)
        self.assertEqual(self.app.status.get(), "BYE")
        self.assertEqual(self.app.proc.returncode, 0)
        self.assertEqual(self.root.tk.call("info", "commands", "."), "")

    def test_child_failure_in_window(self):
        self.app.proc.stdin.close()
        self.until(lambda: self.app.finished)
        self.assertIn("InputError", self.app.status.get())
        self.assertIn("(1)", self.app.status.get())
        self.assertTrue(self.app.buttons["PING"].instate(["disabled"]))
