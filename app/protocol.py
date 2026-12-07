"""Decode game-protocol.md v1 frames without deriving gameplay state."""
from dataclasses import dataclass
import re


@dataclass(frozen=True)
class State:
    event: str
    phase: str
    score: int
    turns: int
    achieved: bool
    can_undo: bool
    seed: int
    rng: int
    moves: str
    spawned: tuple[int, ...]
    board: tuple[int, ...]


@dataclass(frozen=True)
class Rejection:
    code: str


EVENTS = {"CURRENT", "STARTED", "RESTARTED", "MOVED", "UNCHANGED", "BLOCKED",
          "UNDONE", "NO_UNDO", "CONTINUED"}


def number(text):
    if not (text.isascii() and text.isdecimal()):
        raise ValueError("整数格式错误")
    return int(text)


def boolean(text):
    if text not in ("true", "false"):
        raise ValueError("布尔字段格式错误")
    return text == "true"


def parse(line):
    fields = line.split(" ")
    if len(fields) == 2 and fields[0] == "ERR" and re.fullmatch("[A-Z_]+", fields[1]):
        return Rejection(fields[1])
    if len(fields) != 12 or fields[0] != "STATE":
        raise ValueError("应答缺少完整的 STATE 或 ERR 帧")
    _, event, phase, score, turns, achieved, undo, seed, rng, moves, spawned, board = fields
    if event not in EVENTS or phase not in {"IDLE", "PLAY", "WON", "LOST"}:
        raise ValueError("未知的事件或阶段")
    if moves != "-" and (not moves or not re.fullmatch("L?R?U?D?", moves)):
        raise ValueError("方向字段格式错误")
    indices = () if spawned == "-" else tuple(map(number, spawned.split(",")))
    cells = tuple(map(number, board.split(",")))
    if len(cells) != 16 or len(indices) > 2 or any(i >= 16 for i in indices):
        raise ValueError("棋盘或新块索引格式错误")
    return State(event, phase, number(score), number(turns), boolean(achieved),
                 boolean(undo), number(seed), number(rng), moves, indices, cells)
