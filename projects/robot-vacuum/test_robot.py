"""Çalıştırma: python -m unittest -v test_robot.py"""
import itertools
import json
import tempfile
import unittest
from collections import deque
from pathlib import Path
from robot_supurge import RobotModel


class RobotTests(unittest.TestCase):
    def finish(self, model):
        initial_dirty = sum(model.dirty)
        for _ in range(2 * model.n * model.n + 1):
            if model.done:
                break
            before = model.pos
            event = model.step()
            if event['eylem'] != 'OTOMATİK TEMİZLİK':
                self.assertIn((model.pos, event['eylem']), list(model.neighbors(before)))
                self.assertEqual(event['once']['odalar'], event['sonra']['odalar'])
            else:
                self.assertEqual(before, model.pos)
            self.assertEqual(event['sonra'], model.snapshot())
        self.assertTrue(model.done)
        self.assertEqual(model.cleaned, initial_dirty)
        self.assertIsNone(model.step())

    def test_every_small_layout_and_start(self):
        for n in range(1, 8):
            for bits in itertools.product([False, True], repeat=n):
                for pos in range(n):
                    m = RobotModel(n)
                    m.dirty = list(bits)
                    m.initial = list(bits)
                    m.pos = pos
                    self.finish(m)

    def test_non_square_and_large(self):
        for n in (8, 10, 13, 25, 99, 400):
            self.finish(RobotModel(n, mode='kirli'))
            self.finish(RobotModel(n, seed=19))

    def test_four_directions_and_no_row_wrap(self):
        m = RobotModel(9, columns=3)
        self.assertEqual(set(m.neighbors(4)), {(1, 'YUKARI'), (7, 'AŞAĞI'), (5, 'SAĞ'), (3, 'SOL')})
        self.assertNotIn(3, [p for p, _ in m.neighbors(2)])
        for target, action in [(1, 'YUKARI'), (7, 'AŞAĞI'), (5, 'SAĞ'), (3, 'SOL')]:
            m = RobotModel(9, columns=3, mode='temiz')
            m.pos = 4
            m.dirty[target] = True
            self.assertEqual(m.step()['eylem'], action)

    def test_plan_is_shortest_to_any_dirty_room(self):
        for seed in range(30):
            m = RobotModel(17, seed=seed)
            m.pos = 8
            m.dirty[8] = False
            queue = deque([(8, 0)])
            seen = {8}
            distance = None
            while queue:
                p, d = queue.popleft()
                if m.dirty[p]:
                    distance = d
                    break
                for q, _ in m.neighbors(p):
                    if q not in seen:
                        seen.add(q)
                        queue.append((q, d + 1))
            m.make_plan()
            self.assertEqual(len(m.plan), distance or 0)

    def test_clean_start_and_input(self):
        m = RobotModel(5, mode='temiz')
        self.assertIsNone(m.step())
        self.assertEqual(m.moves, 0)
        for n in (0, -2, 401, 2.5, '5', True):
            with self.assertRaises(ValueError):
                RobotModel(n)

    def test_repeatable_and_export(self):
        self.assertEqual(RobotModel(20, seed=7).dirty, RobotModel(20, seed=7).dirty)
        m = RobotModel(5, mode='kirli')
        self.finish(m)
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'log.json'
            m.export(path)
            data = json.loads(path.read_text(encoding='utf-8'))
            self.assertTrue(data['ozet']['hedef_tamamlandi'])
            self.assertEqual(len(data['kayitlar']), m.moves + m.cleaned + 1)
            m.export(Path(directory) / 'log.csv')


if __name__ == '__main__':
    unittest.main()
