import unittest

from app.protocol import Rejection, parse


FRAME = ("STATE STARTED PLAY 0 0 false false 12 1081905661 LRD 3,2 "
         "0,0,4,4,0,0,0,0,0,0,0,0,0,0,0,0")


class GuiProtocolTests(unittest.TestCase):
    def test_full_frame(self):
        state = parse(FRAME)
        self.assertEqual(state.spawned, (3, 2))
        self.assertEqual(state.board, (0, 0, 4, 4) + (0,) * 12)
        self.assertFalse(state.can_undo)
        self.assertEqual((state.moves, state.rng), ("LRD", 1081905661))

    def test_error_reply(self):
        self.assertEqual(parse("ERR NOT_STARTED"), Rejection("NOT_STARTED"))

    def test_invalid_frames(self):
        for frame in [FRAME[:-2], FRAME.replace("3,2 ", "16 "), FRAME.replace("false", "0"),
                      FRAME.replace("LRD", "RLD"), FRAME + " x", "BYE", "ERR "]:
            with self.subTest(frame=frame), self.assertRaises(ValueError):
                parse(frame)
