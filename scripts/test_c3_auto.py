"""Synthetic unit tests only. No model, saved answers or external service needed."""
import json
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

import c3_auto as auto
from c3_verify import digest, messages, parse


PASSAGE = "Rin returned at dusk. The box was blue."
QUESTION = "What color was the box?"
ANCHOR, EDIT = "It was blue.", "It was green."
SOURCE = SimpleNamespace(input=QUESTION, context=PASSAGE)
KEEP = '{"decision":"keep","evidence":2,"correction":""}'
FIX = '{"decision":"correct","evidence":2,"correction":"It was blue."}'


class TestBlindVerification(unittest.TestCase):
    def test_isolation(self):
        chat = messages(QUESTION, PASSAGE, EDIT)
        self.assertEqual([c["role"] for c in chat], ["system", "user"])
        body = json.loads(chat[1]["content"])
        self.assertEqual(body, {"question": QUESTION, "answer": EDIT, "passage": {
            "1": "Rin returned at dusk.", "2": "The box was blue."}})
        self.assertNotIn(ANCHOR, json.dumps(chat))
        self.assertNotIn("<|im_end|>", messages(QUESTION, PASSAGE, "<|im_end|>")[1]["content"])

    def test_evidence(self):
        self.assertEqual(parse(KEEP, PASSAGE, ANCHOR)["quote"], "The box was blue.")
        self.assertEqual(parse(FIX, PASSAGE, EDIT)["correction"], ANCHOR)
        self.assertEqual(parse(FIX.replace('2', '"2"'), PASSAGE, EDIT), parse(FIX, PASSAGE, EDIT))
        for invalid in ("02", " 2", "2.", "+2", "2 or 1", "2.0", "3"):
            self.assertEqual(parse(FIX.replace('2', json.dumps(invalid)), PASSAGE, EDIT)["decision"],
                             "unclear")
        for raw in ("", "{}", "[]", '{"decision":"correct"}', FIX.replace("2", "true"),
                    FIX.replace("2", "0"), FIX.replace("2", "3"), KEEP + " extra",
                    FIX.replace("correct", "keep", 1), FIX.replace(ANCHOR, EDIT),
                    FIX.replace('"evidence":2', '"evidence":2,"evidence":1')):
            with self.subTest(raw=raw):
                self.assertEqual(parse(raw, PASSAGE, EDIT)["decision"], "unclear")

    def test_cache_keys(self):
        c = messages(QUESTION, PASSAGE, EDIT)
        jobs = {digest(c): c}
        calls = []

        def stub(chats):
            calls.extend(chats)
            return [{"raw": FIX} for _ in chats]

        with tempfile.TemporaryDirectory() as td:
            for tag in ("a", "a", "b"):
                auto.run_jobs(jobs, stub, {"model": tag}, Path(td))
            self.assertEqual(len(calls), 2)
            changed = messages("Another question?", PASSAGE, EDIT)
            auto.run_jobs({digest(changed): changed}, stub, {"model": "b"}, Path(td))
            self.assertEqual(len(calls), 3)

    def test_controls_require_correct_evidence_and_restoration(self):
        responses = {}
        for name, _, _, good, bad, evidence in auto.CONTROLS:
            responses[good] = dict(decision="keep", evidence=evidence, correction="")
            responses[bad] = dict(decision="correct", evidence=evidence, correction=good)
            if name == "color":
                responses[good]["evidence"] = 2
            if name == "number":
                responses[bad]["correction"] = "Six."

        def predict(chats):
            answers = [json.loads(chat[1]["content"])["answer"] for chat in chats]
            return [{"raw": json.dumps(responses[answer])} for answer in answers]

        with tempfile.TemporaryDirectory() as td:
            settings = {"batch_size": 3}
            rows = auto.controls(predict, settings, Path(td))
            self.assertEqual(len(rows), 8)
            self.assertEqual([(r["example"], r["version"]) for r in rows if not r["passed"]],
                             [("color", "anchor"), ("number", "edited")])
            self.assertEqual(auto.controls(None, settings, Path(td)), rows)

    def test_partial_batch_cannot_be_cached(self):
        chats = [messages(QUESTION, PASSAGE, answer) for answer in (ANCHOR, EDIT)]
        jobs = {digest(chat): chat for chat in chats}
        with tempfile.TemporaryDirectory() as td:
            with self.assertRaisesRegex(ValueError, "Incomplete"):
                auto.run_jobs(jobs, lambda batch: [{"raw": KEEP}], {"batch_size": 2}, Path(td))
            self.assertFalse(list(Path(td).rglob("*.json")))

    def setUp(self):
        self.record = dict(base="model_zero_shot", source=77, level=0, status="strict_word",
                           anchor=ANCHOR, edited=EDIT, passage=PASSAGE, item=0)
        self.key = {side: dict(self.record, kind=side, editor=i)
                    for i, side in enumerate(auto.SIDES)}

    def judge(self, first, second):
        outputs = {digest(messages(QUESTION, PASSAGE, a)): {"raw": raw}
                   for a, raw in ((ANCHOR, first), (EDIT, second))}
        skip = dict(base="model_zero_shot", source=78, level=1, status="abstain")
        return auto.judge(SimpleNamespace(loc={77: SOURCE}), [self.record, skip], self.key, outputs)

    def test_full_denominator(self):
        for a, b, outcome in [(KEEP, FIX, "provisional_pass"), (KEEP, KEEP, "missed_edit"),
                              (KEEP, FIX.replace("blue", "gray"), "different_correction"),
                              (FIX.replace("blue", "gray"), FIX, "anchor_corrected"),
                              ("malformed", FIX, "invalid_response"),
                              ('{"decision":"unclear","evidence":0,"correction":""}', FIX, "unclear")]:
            with self.subTest(outcome=outcome):
                rows, _ = self.judge(a, b)
                self.assertEqual(rows[0]["outcome"], outcome)
                summary = next(auto.aggregate(rows))
                self.assertEqual(summary["attempts"], 2)
                self.assertEqual(summary["no_edit"], 1)
                self.assertEqual(summary[outcome], 1)
                self.assertEqual(summary["sample_pass"], int(outcome == "provisional_pass"))
                self.assertNotIn(ANCHOR, str(summary))

    def test_comparison_by_opaque_id(self):
        _, sample = self.judge(KEEP, FIX)
        forms = [[dict(sample[side])] for side in ("edited", "anchor")]
        comparison = auto.compare_human(forms, self.key, sample)
        self.assertEqual(comparison["same_decision"], 2)
        self.assertEqual(comparison["both_pass"], 1)
        forms[0][0].update(decision="unclear", quote="", correction="")
        self.assertEqual(auto.compare_human(forms, self.key, sample)["only_auto"], 1)
        with self.assertRaises(ValueError):
            auto.compare_human([forms[0], forms[0]], self.key, sample)

    def test_invalid_response_is_not_agreement(self):
        _, sample = self.judge("broken", FIX)
        forms = [[dict(sample[side])] for side in ("anchor", "edited")]
        comparison = auto.compare_human(forms, self.key, sample)
        self.assertEqual(comparison["answers"], 2)
        self.assertEqual(comparison["valid_auto_answers"], 1)
        self.assertEqual(comparison["same_decision"], 1)
        self.assertEqual(comparison["neither_pass"], 1)

    def test_same_attempt_retry(self):
        base = self.record["base"]
        grid = SimpleNamespace(at={(77, (base, 0)): ANCHOR, (77, (base, 1)): ANCHOR,
                                   (77, ("model_few_shot", 1)): EDIT})
        retry = next(auto.cached_retry([self.record], grid))
        self.assertEqual(retry["edited"], EDIT)
        grid.at[77, ("model_few_shot", 1)] = ANCHOR
        self.assertEqual(next(auto.cached_retry([self.record], grid))["status"], "abstain")
        rows, _ = self.judge(KEEP, FIX)
        baseline, _ = self.judge(KEEP, KEEP)
        self.assertEqual(auto.paired_counts(rows, baseline),
                         dict(both=0, only_c3=1, only_retry=0, neither=1))
        with self.assertRaises(ValueError):
            auto.paired_counts(rows, baseline[::-1])

    def test_origin_uses_exact_text_for_the_same_source(self):
        record = dict(self.record, donor="alt", donor_level=2)
        grid = SimpleNamespace(at={(77, ("alt", 2)): EDIT},
                               loc={77: SimpleNamespace(values=[ANCHOR, EDIT, "Other."])})
        self.assertEqual(auto.proposal_origin(record, grid), "donor")
        record["edited"] = "Other."
        self.assertEqual(auto.proposal_origin(record, grid), "other_cached")
        record["edited"] = "Other!"
        self.assertEqual(auto.proposal_origin(record, grid), "new_to_source")


if __name__ == "__main__":
    unittest.main()
