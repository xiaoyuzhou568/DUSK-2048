"""One persistent interpreter; all blocking operations belong to worker threads."""
from pathlib import Path
from queue import Empty, Queue
import subprocess
from tempfile import TemporaryFile
from threading import Thread

from probe.window import launch
from .protocol import parse


ENGINE = Path(__file__).resolve().parents[1] / "game" / "dusk2048.zby"


class GameProcess:
    def __init__(self, script=ENGINE, timeout=4):
        self.script = script
        self.timeout = timeout
        self.commands = Queue()
        self.events = Queue()
        self.proc = None
        self.worker = Thread(target=self.run, daemon=True)
        self.worker.start()

    def send(self, command):
        self.commands.put(command)

    def exchange(self, proc, lines):
        while True:
            try:
                command = self.commands.get(timeout=0.03)
            except Empty:
                if not lines.empty() or proc.poll() is not None:
                    raise RuntimeError("解释器意外退出或发送了额外的应答")
                continue
            proc.stdin.write(command.encode("ascii") + b"\n")
            proc.stdin.flush()
            try:
                raw = lines.get(timeout=self.timeout)
            except Empty:
                raise TimeoutError("等待解释器应答超时") from None
            if not raw:
                raise EOFError("解释器提前关闭了输出流")
            if not raw.endswith(b"\n"):
                raise ValueError("解释器返回了不完整的行")
            line = raw[:-1].decode("utf-8")
            if command == "QUIT":
                if line != "BYE":
                    raise ValueError("退出指令未收到 BYE")
                if proc.wait(timeout=self.timeout) != 0:
                    raise RuntimeError("解释器异常退出")
                return
            self.events.put(("reply", parse(line)))

    def run(self):
        problem = ""
        try:
            with TemporaryFile() as errors:
                proc = self.proc = launch(errors, self.script)
                lines = Queue()
                def read():
                    try:
                        for line in proc.stdout:
                            lines.put(line)
                    finally:
                        lines.put(b"")
                reader = Thread(target=read, daemon=True)
                reader.start()
                try:
                    self.exchange(proc, lines)
                except (ValueError, RuntimeError, OSError, EOFError, subprocess.TimeoutExpired) as exc:
                    problem = str(exc)
                finally:
                    if proc.poll() is None:
                        proc.kill()
                    proc.wait()
                    reader.join()
                    proc.stdout.close()
                    try:
                        proc.stdin.close()
                    except OSError:
                        pass
                if problem:
                    errors.seek(0)
                    detail = errors.read(2048).decode("utf-8", errors="replace").strip()
                    problem = f"{problem}（退出码 {proc.returncode}）\n{detail}".strip()
        except OSError as exc:
            problem = str(exc)
        finally:
            self.events.put(("closed", problem))
