#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""yue_store — 粤语语料入库与统计（纯标准库）

校对完成的音字对照入库：字段完整性校验、clip_id 唯一性、来源分级，
并给出「初稿差异率」自检（差异标记数 / 校对稿总字数）。

来源分级（与数据许可口径对齐）：
- public   公开许可数据（如 CC0 语料）衍生
- external 外部接单素材
- self     自有录制
"""

import json
import os

REQUIRED = ["clip_id", "audio_path", "lang", "asr_draft", "asr_confidence",
            "final_text", "diff_marks", "source"]
SOURCES = ("public", "external", "self")


def default_corpus_path():
    return os.environ.get("YUE_CORPUS_PATH") or os.path.join(
        os.getcwd(), "cantonese_corpus.jsonl")


def load_ids(corpus_path):
    """读取现有语料的 clip_id 集合。文件不存在返回空集合。"""
    seen = set()
    if os.path.exists(corpus_path):
        with open(corpus_path, encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if line:
                    seen.add(json.loads(line)["clip_id"])
    return seen


def validate_record(r):
    """校验单条记录。返回错误清单（空清单=通过）。"""
    errs = []
    if not isinstance(r, dict):
        return ["记录不是 JSON 对象"]
    missing = [k for k in REQUIRED if k not in r]
    if missing:
        errs.append("缺字段 %s" % missing)
    if r.get("clip_id") in (None, ""):
        errs.append("clip_id 为空")
    if r.get("final_text") is None:
        errs.append("未校对就入库（final_text 为 null）")
    if r.get("source") not in SOURCES:
        errs.append("source 必须是 %s 之一" % (SOURCES,))
    conf = r.get("asr_confidence")
    if not isinstance(conf, (int, float)) or not (0 <= conf <= 1):
        errs.append("asr_confidence 应为 0-1 数值")
    if not isinstance(r.get("diff_marks"), list):
        errs.append("diff_marks 应为列表")
    return errs


def ingest(records, corpus_path=None, source=None):
    """批量入库。返回 (入库条数, 初稿差异率, 拒绝清单)。

    拒绝清单为 (行号/clip_id, 原因)；任何一条被拒则整批不入库（宁缺毋滥）。
    """
    corpus_path = corpus_path or default_corpus_path()
    seen = load_ids(corpus_path)
    rejects = []
    for i, r in enumerate(records):
        errs = validate_record(r)
        if r.get("clip_id") in seen:
            errs.append("clip_id 重复: %s" % r.get("clip_id"))
        for e in errs:
            rejects.append((i, r.get("clip_id", "?"), e))
    if rejects:
        return 0, 0.0, rejects
    n_chars, n_diff = 0, 0
    os.makedirs(os.path.dirname(os.path.abspath(corpus_path)), exist_ok=True)
    with open(corpus_path, "a", encoding="utf-8") as f:
        for r in records:
            if source:
                r["source"] = source
            seen.add(r["clip_id"])
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
            if r.get("final_text"):
                n_chars += len(r["final_text"])
                n_diff += len(r.get("diff_marks", []))
    cer = n_diff / max(n_chars, 1)
    return len(records), cer, []


def stats(corpus_path=None):
    """语料统计。返回汇总字典；文件不存在返回 None。"""
    corpus_path = corpus_path or default_corpus_path()
    if not os.path.exists(corpus_path):
        return None
    by_source, confs, chars, clips = {}, [], 0, 0
    with open(corpus_path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            r = json.loads(line)
            clips += 1
            by_source[r.get("source", "?")] = by_source.get(r.get("source", "?"), 0) + 1
            if isinstance(r.get("asr_confidence"), (int, float)):
                confs.append(r["asr_confidence"])
            if r.get("final_text"):
                chars += len(r["final_text"])
    return {
        "clips": clips,
        "by_source": by_source,
        "avg_confidence": round(sum(confs) / len(confs), 3) if confs else None,
        "total_chars": chars,
        "path": corpus_path,
    }


def selftest(tmpdir):
    """入库与统计自检。tmpdir 为临时目录路径。返回 (通过数, 失败清单)。"""
    import tempfile
    ok, fails = 0, []
    path = os.path.join(tmpdir, "t.jsonl")

    good = {"clip_id": "c1", "audio_path": "a.wav", "lang": "yue",
            "asr_draft": "看唔到", "asr_confidence": 0.6,
            "final_text": "睇唔到", "diff_marks": [{"type": "wrong_char"}],
            "source": "self"}
    # 1) 正常入库
    n, cer, rej = ingest([dict(good)], corpus_path=path)
    if n == 1 and not rej:
        ok += 1
    else:
        fails.append("ingest: %s %s" % (n, rej))
    # 2) 重复 clip_id 被拒
    n, cer, rej = ingest([dict(good)], corpus_path=path)
    if n == 0 and rej:
        ok += 1
    else:
        fails.append("dup: %s %s" % (n, rej))
    # 3) 缺字段被拒
    bad = dict(good); bad["clip_id"] = "c2"; del bad["final_text"]
    n, cer, rej = ingest([bad], corpus_path=path)
    if n == 0 and rej and "final_text" in rej[0][2]:
        ok += 1
    else:
        fails.append("missing: %s" % rej)
    # 4) 非法 source 被拒
    bad = dict(good); bad["clip_id"] = "c3"; bad["source"] = "nc-dataset"
    n, cer, rej = ingest([bad], corpus_path=path)
    if n == 0 and rej:
        ok += 1
    else:
        fails.append("source: %s" % rej)
    # 5) 统计
    st = stats(path)
    if st and st["clips"] == 1 and st["by_source"] == {"self": 1}:
        ok += 1
    else:
        fails.append("stats: %s" % st)
    return ok, fails
