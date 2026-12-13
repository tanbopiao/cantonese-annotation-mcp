#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""cantonese-annotation-mcp — 粤语语音标注 MCP 服务

把粤语标注产线的三件核心能力以 MCP 工具形式对外暴露，供任意 MCP 客户端
（Claude、Cursor 等）调用：

    yue_draft        机器初稿：音频 → 带置信度的粤语转写初稿（需装 asr 扩展）
    yue_suggest      正字建议：初稿里的「书面化」逐处标出，给出粤语正字建议
    yue_ingest       校对入库：校对稿入库，字段校验＋初稿差异率自检
    yue_corpus_stats 语料盘点：语料条数、来源分布、平均置信度、总字数
    selftest         自测：词表、入库校验、统计全量自检

启动配置（stdio）：
    {
      "mcpServers": {
        "cantonese-annotation-mcp": {
          "command": "python3",
          "args": ["-m", "cantonese_annotation_mcp"],
          "env": { "YUE_CORPUS_PATH": "/path/to/cantonese_corpus.jsonl" }
        }
      }
    }

初稿引擎配方（实测关键点）：
    faster-whisper 不支持 language="yue"（会空稿/英文幻觉）；
    用 language="zh" + 粤语提示词「以下係粵語口語逐字轉寫：」。
    ASR 扩展：pip install "cantonese-annotation-mcp[asr]"（含 av<14 兼容 pin）。
"""
import json
import os
import tempfile
import time

from mcp.server.fastmcp import FastMCP

import yue_correction
import yue_numbers
import yue_store

mcp = FastMCP("cantonese-annotation-mcp")

_MODEL = None
_MODEL_SIZE = None


def _get_model(size):
    """懒加载 faster-whisper 模型（进程内缓存）。"""
    global _MODEL, _MODEL_SIZE
    if _MODEL is not None and _MODEL_SIZE == size:
        return _MODEL
    try:
        from faster_whisper import WhisperModel
    except ImportError:
        raise RuntimeError(
            "未安装初稿引擎扩展。请执行: pip install \"cantonese-annotation-mcp[asr]\" "
            "(含 faster-whisper 与 av<14 兼容 pin)")
    _MODEL = WhisperModel(size, device="cpu", compute_type="int8")
    _MODEL_SIZE = size
    return _MODEL


@mcp.tool()
def yue_draft(audio_path: str, model_size: str = "medium") -> str:
    """机器初稿：把一段粤语音频转成带置信度的文字初稿。

    返回 JSON：draft(初稿文本) / confidence(0-1) / priority(低于0.6为1，建议优先人工)
    / transcribe_sec(耗时)。模型首次加载需数十秒，之后进程内复用。
    需要安装 asr 扩展：pip install "cantonese-annotation-mcp[asr]"
    """
    if not os.path.exists(audio_path):
        return json.dumps({"error": "音频文件不存在: %s" % audio_path}, ensure_ascii=False)
    t0 = time.time()
    try:
        model = _get_model(model_size)
    except RuntimeError as e:
        return json.dumps({"error": str(e)}, ensure_ascii=False)
    segments, info = model.transcribe(
        audio_path, language="zh", beam_size=5,
        initial_prompt="以下係粵語口語逐字轉寫：")
    seg_list = list(segments)
    if seg_list:
        draft = "".join(s.text.strip() for s in seg_list)
        avg_lp = sum(s.avg_logprob for s in seg_list) / len(seg_list)
        conf = round(min(max(pow(2.718281828, avg_lp), 0.0), 1.0), 3)
    else:
        draft, conf = "", 0.0
    return json.dumps({
        "draft": draft,
        "confidence": conf,
        "priority": 1 if conf < 0.6 else 0,
        "lang": "yue",
        "transcribe_sec": round(time.time() - t0, 2),
    }, ensure_ascii=False)


@mcp.tool()
def yue_suggest(text: str, apply: bool = False) -> str:
    """正字建议：找出初稿里的「书面化」位置，给出粤语正字替换建议。

    text: ASR 初稿文本。apply=false（默认）只标记不改动，返回建议清单和
    【原字→建议字】标记文本；apply=true 直接应用全部建议（高风险条目也会换，
    建议仅用于粗稿，正式稿以人工校对为准）。
    """
    suggestions, marked = yue_correction.suggest(text)
    out = {"suggestions": suggestions, "marked_text": marked, "applied": None}
    if apply:
        out["applied"] = yue_correction.apply_suggestions(text, suggestions)
    return json.dumps(out, ensure_ascii=False)


@mcp.tool()
def yue_normalize(text: str) -> str:
    """数字写法归一：把初稿里的阿拉伯数字转成汉字读法。

    text: ASR 初稿文本。年份（4位+年）按位读（2026年→二〇二六年），
    数量按数值读（20→二十、100→一百）；英文字母相邻的数字不动（MP3 保留）。
    返回归一后文本。用于校对前统一口径，避免「20 vs 廿」这类非真实差异。
    """
    return json.dumps({"normalized": yue_numbers.canonical(text)}, ensure_ascii=False)


@mcp.tool()
def yue_ingest(records: list, corpus_path: str = "", source: str = "") -> str:
    """校对入库：把校对完成的音字对照批量写入语料库。

    records: 记录列表，每条需含 clip_id / audio_path / lang / asr_draft /
    asr_confidence / final_text / diff_marks / source 八个字段。
    corpus_path 缺省用环境变量 YUE_CORPUS_PATH 或当前目录 cantonese_corpus.jsonl。
    source 可选 public/external/self，指定后覆盖记录里的 source。
    任何一条不合法则整批拒绝（宁缺毋滥）。返回入库条数与初稿差异率自检。
    """
    path = corpus_path or yue_store.default_corpus_path()
    n, cer, rejects = yue_store.ingest(records, corpus_path=path, source=source or None)
    return json.dumps({
        "ingested": n,
        "draft_diff_rate": round(cer, 4) if n else None,
        "diff_rate_note": "差异标记数/校对稿总字数（含正字与书面化修正）" if n else "",
        "rejected": [{"index": i, "clip_id": cid, "reason": r} for i, cid, r in rejects],
    }, ensure_ascii=False)


@mcp.tool()
def yue_corpus_stats(corpus_path: str = "") -> str:
    """语料盘点：语料条数、来源分布、平均置信度、总字数。"""
    st = yue_store.stats(corpus_path or None)
    if st is None:
        return json.dumps({"error": "语料文件不存在", "path": yue_store.default_corpus_path()},
                          ensure_ascii=False)
    return json.dumps(st, ensure_ascii=False)


@mcp.tool()
def selftest() -> str:
    """自测：正字词表、替换逻辑、数字归一、入库校验、统计全量自检，返回逐项结果。"""
    ok1, f1 = yue_correction.selftest()
    ok3, f3 = yue_numbers.selftest()
    with tempfile.TemporaryDirectory() as td:
        ok2, f2 = yue_store.selftest(td)
    total, fails = ok1 + ok2 + ok3, f1 + f2 + f3
    return json.dumps({
        "pass": total,
        "total": 21,
        "ok": not fails,
        "failures": fails,
    }, ensure_ascii=False)


def main():
    mcp.run()


if __name__ == "__main__":
    main()
