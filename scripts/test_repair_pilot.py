"""Checks for the private decks created by scripts/repair_pilot.py. No real votes."""
import json
import unittest
from collections import Counter

import pandas as pd

from repair_pilot import OUT, propose, tally


class RepairTest(unittest.TestCase):
    def test_one_answer_or_abstain(self):
        row = dict(status="unresolved", original="Lisbon", source=3, base="m_zero_shot", level=1)
        grid = pd.DataFrame({("m_few_shot", 2): ["Madrid"]}, index=[3])
        self.assertEqual(propose(row, grid), ("Lisbon", "Madrid"))
        for same in ("Lisbon", " Lisbon ", " "):
            grid.iloc[0, 0] = same
            self.assertIsNone(propose(row, grid))

    def test_private_files(self):
        keys = json.loads((OUT / "private-key.json").read_text())
        self.assertFalse(set(keys[0]) & set(keys[1]))
        decks, reviews = [], []
        for number, key in enumerate(keys, 1):
            html = (OUT / f"reader-{number}.html").read_text(encoding="utf-8")
            cards, _ = json.JSONDecoder().raw_decode(html.split("const cards=", 1)[1])
            self.assertEqual(len(cards), 36)
            self.assertEqual(len({c["context"] for c in cards}), 36)
            self.assertEqual(len({c["input"] for c in cards}), 36)
            self.assertEqual(set(key), {c["id"] for c in cards})
            self.assertEqual(set(Counter((v["arm"], v["base"]) for v in key.values()).values()), {2})
            ordered, votes = {}, []
            for c in cards:
                self.assertEqual(set(c), {"id", "context", "input", "reference", "pair"})
                k = key[c["id"]]
                pair = c["pair"][::-1] if k["swap"] else c["pair"]
                self.assertNotEqual(pair[0].strip(), pair[1].strip())
                ordered[k["index"]] = (c["context"], c["input"], pair)
                votes.append(dict(id=c["id"], choice="AB"[k["swap"]]))
            decks.append(ordered)
            reviews.append(votes)
        self.assertEqual(*decks)
        self.assertTrue((tally(reviews[::-1], keys).outcome == "intended").all())
        with self.assertRaises(ValueError):
            tally([reviews[0]] * 2, keys)
        with self.assertRaises(ValueError):
            tally([reviews[0][1:], reviews[1]], keys)
        reviews[0][0]["choice"] = "unclear"
        self.assertEqual((tally(reviews, keys).outcome == "disagree").sum(), 1)
        reviews[0][0]["choice"] = "invalid"
        with self.assertRaises(ValueError):
            tally(reviews, keys)


if __name__ == "__main__":
    unittest.main()
