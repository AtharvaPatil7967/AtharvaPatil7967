from itertools import product
from unittest import TestCase
from scripts.snake_pathfinding import plan


class RouteTests(TestCase):
    grid = set(product(range(53), range(7)))

    def verify(self, empty):
        route = plan(empty)
        path = route.points
        self.assertEqual(route, plan(set(reversed(sorted(empty)))))
        self.assertLessEqual(set(path), empty)
        self.assertEqual(len(path), len(set(path)))
        if route.closed:
            self.assertGreaterEqual(len(path), 4)
        for (x, y), (u, v) in zip(path, path[1:] + (path[:1] if route.closed else ())):
            self.assertEqual(abs(x-u)+abs(y-v), 1)
        return route

    def test_full_single_and_islands(self):
        for spaces in (set(), {(1, 2)}, {(1, 1), (2, 2), (8, 1)}):
            self.assertFalse(self.verify(spaces).points)

    def test_empty_and_sparse(self):
        for spaces in (self.grid, self.grid - {(0, 1), (2, 6), (4, 5)}):
            self.assertTrue(self.verify(spaces).closed)

    def test_dense_disconnected_cycle_wins_over_corridor(self):
        square = {(2, 2), (2, 3), (3, 2), (3, 3)}
        route = self.verify(square | {(i, 1) for i in range(10, 30)})
        self.assertEqual(set(route.points), square)
        self.assertTrue(route.closed)

    def test_orthogonal_corridor(self):
        corridor = {(0, 0), (0, 1), (0, 2), (1, 2), (2, 2), (2, 3)}
        route = self.verify(corridor | {(4, 4), (5, 4)})
        self.assertEqual(set(route.points), corridor)
        self.assertFalse(route.closed)

    def test_all_three_by_three_patterns(self):
        points = list(product(range(3), repeat=2))
        for mask in range(512):
            empty = {p for i, p in enumerate(points) if mask & (1 << i)}
            route = self.verify(empty)
            # Independent cycle oracle: strip leaves until the 2-core remains.
            core = empty.copy()
            while core:
                keep = {p for p in core if sum(abs(p[0]-x)+abs(p[1]-y) == 1
                                              for x, y in core) >= 2}
                if core == keep:
                    break
                core = keep
            self.assertEqual(bool(core), route.closed)
