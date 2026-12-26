import unittest

from compare import compare, design


def rating(same="YES", mapping="ABCD"):
    return {"Same item": same, **dict(zip(("EN A", "EN B", "EN C", "EN D"), mapping))}


class Checks(unittest.TestCase):
    key = dict(action="relabel", original_en="A", original_target="B",
               proposed_en="C", observed_change="B->D", verdict="correct")

    def test_permutation_and_old_key(self):
        pair = [rating(mapping="BADC")] * 2
        self.assertEqual(compare(self.key, pair), "support")
        self.assertEqual(compare(dict(self.key, original_target="A"), pair), "wrong_key")
        self.assertEqual(compare(dict(self.key, observed_change="B->C"), pair), "wrong_key")

    def test_missing_and_disputed_mappings(self):
        valid = rating(mapping="BADC")
        missing = dict(valid, **{"EN C": "NONE"})
        self.assertEqual(compare(self.key, [missing, missing]), "unclear")
        self.assertEqual(compare(self.key, [valid, missing]), "split")
        self.assertEqual(compare(self.key, [rating("NO")] * 2), "changed_meaning")
        self.assertEqual(compare(self.key, [rating("UNSURE")] * 2), "unclear")
        self.assertEqual(compare(self.key, [valid, rating(mapping="BCDA")]), "split")

    def test_drops_and_skip_candidates(self):
        key = dict(self.key, proposed_en="DROP", action="drop", observed_change="drop")
        pair = [rating(mapping="BADC")] * 2
        self.assertEqual(compare(key, pair), "support")
        self.assertEqual(compare(dict(key, observed_change=""), pair), "wrong_key")
        self.assertEqual(compare(dict(key, observed_change="", verdict="skipped"), pair), "support")

    def test_source_keys(self):
        key = dict(uid="example", proposed="B", published="A")
        for a, b, expected in [("A", "A", "published"), ("B", "B", "support"),
                               ("B", "UNSURE", "split"), ("C", "C", "other"),
                               ("UNSURE", "UNSURE", "unclear")]:
            self.assertEqual(compare(key, [{"Answer": a}, {"Answer": b}]), expected)

    def test_design(self):
        sample = design("ERRATA-20261213-01")
        self.assertEqual(len(sample), 138)
        self.assertEqual(sum(g.startswith("W5/") for g, *_ in sample.values()), 28)
        self.assertEqual(sum("/skip_" in g for g, *_ in sample.values()), 27)


if __name__ == "__main__":
    unittest.main()
