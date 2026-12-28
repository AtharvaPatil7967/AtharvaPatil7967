from unittest import TestCase
from unittest.mock import patch
from scripts.calculate_statistics import language_bytes, distribution
from scripts.fetch_github_statistics import connection, repositories, sizes


def page(field, data, count, cursor=None):
    return {field: data, "totalCount": count,
            "pageInfo": {"hasNextPage": bool(cursor), "endCursor": cursor}}


def repo(name, **overrides):
    data = dict(id=name, name=name, isPrivate=False, isMirror=False, isTemplate=False,
                isArchived=False, isFork=False, stargazerCount=1, forkCount=2,
                languages=dict(page("edges", [{"size": 3, "node": {"name": "C"}}], 1), totalSize=3))
    return {**data, **overrides}


class LanguageTests(TestCase):
    def test_distribution(self):
        self.assertEqual(distribution({}), [])
        self.assertEqual(distribution({"Python": 0}), [])
        sizes_by_language = language_bytes([{"C": 40, "Python": 50}, {"Python": 9, "Go": 1}])
        self.assertEqual(distribution(sizes_by_language),
                         [("Python", 59, 59), ("C", 40, 40), ("Go", 1, 1)])
        rows = distribution({str(i): i for i in range(1, 10)})
        self.assertEqual(rows[-1][:2], ("Other", 10))
        self.assertAlmostEqual(sum(p for _, _, p in rows), 100)
        self.assertEqual(distribution({"C": 1000, "Go": 1})[-1][:2], ("Other", 1))
        with self.assertRaises(ValueError):
            language_bytes([{"bad": -1}])

    @patch("scripts.fetch_github_statistics.graphql")
    def test_paginated_owned_repositories(self, api):
        first = page("nodes", [repo("a"), repo("b", isFork=True)], 5, "step")
        last = page("nodes", [repo("c", isArchived=True), repo("d", isMirror=True),
                              repo("e", isTemplate=True)], 5)
        api.side_effect = [{"user": {"repositories": p}} for p in (first, last)]
        result = repositories(3, 2)
        self.assertEqual(api.call_args.kwargs["cursor"], "step")
        self.assertEqual((result.repositories, result.stars, result.forks), (5, 5, 10))
        self.assertEqual(result.languages, {"C": 3})

    @patch("scripts.fetch_github_statistics.graphql")
    def test_paginated_languages(self, api):
        a = repo("a")
        first = a["languages"]
        first.update(totalCount=2, totalSize=10, pageInfo={"hasNextPage": True, "endCursor": "page2"})
        second = page("edges", [{"size": 7, "node": {"name": "Python"}}], 2)
        api.return_value = {"node": {"languages": second}}
        self.assertEqual(sizes(a), {"C": 3, "Python": 7})
        first["totalSize"] = 11
        with self.assertRaises(ValueError):
            sizes(a)

    def test_stalled_or_partial_page(self):
        for p in (page("nodes", [1], 2, "loop"), page("nodes", [1], 2)):
            with self.assertRaises(ValueError):
                list(connection(p, lambda _: p, "nodes"))

    @patch("scripts.fetch_github_statistics.graphql")
    def test_reject_private(self, api):
        api.return_value = {"user": {"repositories": page("nodes", [repo("a", isPrivate=True)], 1)}}
        with self.assertRaises(ValueError):
            repositories(0, 0)
