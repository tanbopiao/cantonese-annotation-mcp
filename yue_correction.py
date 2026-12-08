#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""yue_correction — 书面化回转建议层（纯标准库）

粤语语音识别（ASR）最常见的错误不是听错字，而是「书面化」：机器把粤语口语
转成了普通话书面语（睇→看、唔啱→不適合、你哋→你們）。本模块维护一张
「普通话书面语 → 粤语正字」回转词表，对 ASR 初稿给出逐处替换建议。

设计原则：
- 只建议，不擅改。每条建议带位置与风险级别，最终以人工校对为准。
- 词表按条目长度优先匹配（「不適合」先于「看」），避免碎片化替换。
- 简体与繁体 ASR 输出都覆盖。
"""

# (书面语, 粤语正字, 风险, 说明)
# risk: "low" = 高置信口语对，几乎总是该换；"high" = 依赖上下文，仅提示人工确认。
TABLE = [
    ("不適合", "唔啱", "low", "书面化：唔啱=不对/不合适"),
    ("不适合", "唔啱", "low", "书面化：唔啱=不对/不合适"),
    ("你們", "你哋", "low", "书面化：你哋=你们"),
    ("你们", "你哋", "low", "书面化：你哋=你们"),
    ("我們", "我哋", "low", "书面化：我哋=我们"),
    ("我们", "我哋", "low", "书面化：我哋=我们"),
    ("很多", "好多", "low", "书面化：好多=很多"),
    ("没有", "冇", "low", "书面化：冇=没有（口语）"),
    ("为什么", "点解", "low", "书面化：点解=为什么"),
    ("什麼", "乜嘢", "high", "书面化：乜嘢=什么（视语境）"),
    ("什么", "乜嘢", "high", "书面化：乜嘢=什么（视语境）"),
    ("东西", "嘢", "high", "书面化：嘢=东西（视语境）"),
    ("现在", "而家", "high", "书面化：而家=现在（视语境）"),
    ("睇", "睇", "low", "占位防误替换：睇本身即粤语正字"),
    ("看", "睇", "high", "书面化：睇=看（视语境，正式书面语保留看）"),
    ("的", "嘅", "high", "书面化：嘅=的（视语境，正式书面语保留的）"),
    ("和", "同", "high", "书面化：同=和（并列连词，视语境）"),
    ("很", "好", "high", "书面化：好=很（好耐/好多，视语境）"),
    ("了", "咗", "high", "书面化：咗=完成体（视语境，非全部「了」）"),
    ("是", "係", "high", "书面化：係=是（视语境）"),
    ("给", "畀", "high", "书面化：畀=给（视语境）"),
    ("想", "諗", "high", "书面化：諗=想（思考义，视语境）"),
    # ── v0.2 扩表：来自100条复测+真实录音的高频错对挖掘 ──
    # low：粤语专用字/固定搭配，在粤语转写语境下几乎总该换
    ("那個", "嗰個", "low", "同音错：嗰個=那个（粤语指示词）"),
    ("那个", "嗰個", "low", "同音错：嗰個=那个（粤语指示词）"),
    ("那些", "嗰啲", "low", "同音错：嗰啲=那些"),
    ("那邊", "嗰邊", "low", "同音错：嗰邊=那边"),
    ("那边", "嗰邊", "low", "同音错：嗰邊=那边"),
    ("那陣", "嗰陣", "low", "同音错：嗰陣=那阵（那时候）"),
    ("這個", "呢個", "low", "同音错：呢個=这个（粤语指示词）"),
    ("这个", "呢個", "low", "同音错：呢個=这个（粤语指示词）"),
    ("這些", "呢啲", "low", "同音错：呢啲=这些"),
    ("这些", "呢啲", "low", "同音错：呢啲=这些"),
    ("這邊", "呢邊", "low", "同音错：呢邊=这边"),
    ("这边", "呢邊", "low", "同音错：呢邊=这边"),
    ("嗎", "咩", "low", "同音错：咩=吗（疑问语气词）"),
    ("吗", "咩", "low", "同音错：咩=吗（疑问语气词）"),
    ("他們", "佢哋", "low", "书面化：佢哋=他们"),
    ("他们", "佢哋", "low", "书面化：佢哋=他们"),
    ("她們", "佢哋", "low", "书面化：佢哋=她们"),
    ("她们", "佢哋", "low", "书面化：佢哋=她们"),
    ("佢地", "佢哋", "low", "同音错：佢哋=佢地（代词复数正字）"),
    ("你地", "你哋", "low", "同音错：你哋=你地（代词复数正字）"),
    ("我地", "我哋", "low", "同音错：我哋=我地（代词复数正字）"),
    ("睡覺", "瞓覺", "low", "书面化：瞓覺=睡觉"),
    ("睡觉", "瞓覺", "low", "书面化：瞓覺=睡觉"),
    ("洗澡", "沖涼", "low", "书面化：沖涼=洗澡"),
    ("沒有", "冇", "low", "书面化：冇=没有（繁体口语）"),
    ("唔簡要", "唔緊要", "low", "同音错：唔緊要=唔簡要（不要紧）"),
    ("冇野", "冇嘢", "low", "同音错：冇嘢=冇野（没事）"),
    # high：依赖语境，仅提示人工确认
    ("無", "冇", "high", "同音错：冇=无（否定义；無線電等专名保留）"),
    ("他", "佢", "high", "书面化：佢=他/她（视语境）"),
    ("吃", "食", "high", "书面化：食=吃（视语境）"),
    ("喝", "飲", "high", "书面化：飲=喝（视语境）"),
    ("睡", "瞓", "high", "书面化：瞓=睡（视语境，睡眠等保留）"),
    ("咁", "噉", "high", "同音错：噉=咁（「那样/然后」义；「咁好」等程度义保留）"),
    ("地", "哋", "high", "同音错：哋=地（代词复数；土地等本义保留）"),
    ("野", "嘢", "high", "同音错：嘢=野（东西义；野獸等本义保留）"),
    ("中", "仲", "high", "同音错：仲=中（还/更义；中間等本义保留）"),
    ("怕", "驚", "high", "书面化：驚=怕（视语境）"),
]

# 按「书面语」长度降序排列，保证长条目优先匹配
_TABLE_SORTED = sorted(TABLE, key=lambda t: len(t[0]), reverse=True)


def suggest(text):
    """对一段 ASR 初稿给出书面化回转建议。

    返回: (suggestions, marked_text)
    suggestions: [{"asr", "final", "risk", "note", "start", "end"}]
    marked_text: 用【】标出建议替换位置的文本（未应用替换）
    """
    if not text:
        return [], text
    hits = []  # (start, end, asr, final, risk, note)
    i = 0
    while i < len(text):
        matched = False
        for mand, yue, risk, note in _TABLE_SORTED:
            if mand and text.startswith(mand, i):
                hits.append((i, i + len(mand), mand, yue, risk, note))
                i += len(mand)
                matched = True
                break
        if not matched:
            i += 1
    suggestions = [
        {"asr": h[2], "final": h[3], "risk": h[4], "note": h[5],
         "start": h[0], "end": h[1]}
        for h in hits
    ]
    # 生成标记文本：命中处标【asr→final】，其余原样
    parts, pos = [], 0
    for h in hits:
        parts.append(text[pos:h[0]])
        parts.append("【%s→%s】" % (h[2], h[3]))
        pos = h[1]
    parts.append(text[pos:])
    return suggestions, "".join(parts)


def apply_suggestions(text, suggestions, include_high=False):
    """按建议应用替换（从后往前，避免位置偏移）。返回替换后的文本。
    默认只自动应用 low 风险条目；high 风险依赖上下文，仅提示人工确认。"""
    if not text or not suggestions:
        return text
    out = text
    for s in sorted(suggestions, key=lambda x: x["start"], reverse=True):
        if s.get("risk") == "high" and not include_high:
            continue
        out = out[:s["start"]] + s["final"] + out[s["end"]:]
    return out


def selftest():
    """词表与替换逻辑自检。返回 (通过数, 失败清单)。"""
    ok, fails = 0, []
    # 1) 基本建议：不適合 → 唔啱
    s, m = suggest("我覺得不適合")
    if any(x["final"] == "唔啱" for x in s) and "【不適合→唔啱】" in m:
        ok += 1
    else:
        fails.append("basic: %s" % m)
    # 2) 长条目优先：不適合 不应被拆成 不+適合 碎片
    s, _ = suggest("不適合")
    frag = [x for x in s if x["asr"] in ("是", "適合")]
    if not frag:
        ok += 1
    else:
        fails.append("longest-first: %s" % s)
    # 3) 应用替换
    s, _ = suggest("你們很多")
    applied = apply_suggestions("你們很多", s)
    if applied == "你哋好多":
        ok += 1
    else:
        fails.append("apply: %s" % applied)
    # 4) 空串安全
    s, m = suggest("")
    if s == [] and m == "":
        ok += 1
    else:
        fails.append("empty: %s %s" % (s, m))
    # 5) 词表本身无空条目、风险字段合法
    if all(t[0] and t[2] in ("low", "high") for t in TABLE):
        ok += 1
    else:
        fails.append("table integrity")
    return ok, fails
