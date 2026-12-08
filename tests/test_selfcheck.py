# 独立自测：不依赖 mcp 包，纯标准库即可运行
import json
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import yue_correction
import yue_store


class TestCorrection(unittest.TestCase):
    def test_basic_suggest(self):
        s, m = yue_correction.suggest("我覺得不適合")
        self.assertTrue(any(x["final"] == "唔啱" for x in s))
        self.assertIn("【不適合→唔啱】", m)

    def test_longest_first(self):
        s, _ = yue_correction.suggest("不適合")
        self.assertFalse([x for x in s if x["asr"] in ("是",)])

    def test_apply(self):
        s, _ = yue_correction.suggest("你們很多")
        self.assertEqual(yue_correction.apply_suggestions("你們很多", s), "你哋好多")

    def test_empty(self):
        s, m = yue_correction.suggest("")
        self.assertEqual(s, [])
        self.assertEqual(m, "")

    def test_table_integrity(self):
        for mand, yue, risk, note in yue_correction.TABLE:
            self.assertTrue(mand)
            self.assertIn(risk, ("low", "high"))
            self.assertTrue(note)


class TestStore(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = os.path.join(self.tmp.name, "t.jsonl")
        self.good = {"clip_id": "c1", "audio_path": "a.wav", "lang": "yue",
                     "asr_draft": "看唔到", "asr_confidence": 0.6,
                     "final_text": "睇唔到", "diff_marks": [{"type": "wrong_char"}],
                     "source": "self"}

    def tearDown(self):
        self.tmp.cleanup()

    def test_ingest_ok(self):
        n, cer, rej = yue_store.ingest([dict(self.good)], corpus_path=self.path)
        self.assertEqual(n, 1)
        self.assertEqual(rej, [])

    def test_reject_dup(self):
        yue_store.ingest([dict(self.good)], corpus_path=self.path)
        n, cer, rej = yue_store.ingest([dict(self.good)], corpus_path=self.path)
        self.assertEqual(n, 0)
        self.assertTrue(rej)

    def test_reject_missing_field(self):
        bad = dict(self.good); bad["clip_id"] = "c2"; del bad["final_text"]
        n, cer, rej = yue_store.ingest([bad], corpus_path=self.path)
        self.assertEqual(n, 0)
        self.assertIn("final_text", rej[0][2])

    def test_reject_bad_source(self):
        bad = dict(self.good); bad["clip_id"] = "c3"; bad["source"] = "nc-dataset"
        n, cer, rej = yue_store.ingest([bad], corpus_path=self.path)
        self.assertEqual(n, 0)

    def test_stats(self):
        yue_store.ingest([dict(self.good)], corpus_path=self.path)
        st = yue_store.stats(self.path)
        self.assertEqual(st["clips"], 1)
        self.assertEqual(st["by_source"], {"self": 1})

    def test_sample_corpus_loads(self):
        sample = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                              "examples", "cantonese_corpus.sample.jsonl")
        with open(sample, encoding="utf-8") as f:
            records = [json.loads(l) for l in f if l.strip()]
        self.assertEqual(len(records), 10)
        for r in records:
            self.assertEqual(yue_store.validate_record(r), [])


if __name__ == "__main__":
    unittest.main()
