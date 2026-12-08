#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""yue_numbers — 数字写法归一（纯标准库）

粤语 ASR 初稿常把数字转成阿拉伯数字（2026、20、100），而校对参考稿多用
汉字数字（二〇二六、二十、一百）。本模块提供双向口径归一：

- arabic_to_chinese(text)：把文本中的阿拉伯数字转成汉字读法。
  年份（4 位数字 + 年）按位读：2026年 → 二〇二六年；
  数量按数值读：20 → 二十、100 → 一百、1000 → 一千。
  不碰英文字母相邻的数字（MP3、COVID19 保持原样）。
- canonical(text)：归一化口径——阿拉伯数字转汉字，并把 廿/卅/佰/仟
  统一成 二十/三十/百/千，供评测对齐两侧写法。
"""

import re

_DIGITS = "零一二三四五六七八九"
_UNITS = ["", "十", "百", "千"]
_BIG_UNITS = ["", "万", "亿"]


def _int_to_chinese(n: int) -> str:
    """整数 → 汉字读法（0 ≤ n < 1e12）。"""
    if n == 0:
        return "零"
    if n < 10:
        return _DIGITS[n]
    if n == 10:
        return "十"
    if n < 20:
        return "十" + _DIGITS[n % 10]
    # 按万/亿分段
    sections = []
    while n:
        sections.append(n % 10000)
        n //= 10000
    out = []
    for i in range(len(sections) - 1, -1, -1):
        v = sections[i]
        if v == 0:
            if out and not out[-1].endswith("零") and i > 0:
                out.append("零")
            continue
        seg = ""
        for pos in (3, 2, 1):
            d = v // (10 ** pos) % 10
            if d:
                seg += _DIGITS[d] + _UNITS[pos]
            elif seg and not seg.endswith("零") and v % (10 ** pos):
                seg += "零"
        seg += _DIGITS[v % 10] if v % 10 else ""
        if i < len(sections) - 1:
            seg += _BIG_UNITS[i]
        out.append(seg)
    text = "".join(out)
    # 清理多余零
    text = re.sub(r"零+", "零", text).rstrip("零")
    return text


def _year_reading(digits: str) -> str:
    return "".join("〇" if d == "0" else _DIGITS[int(d)] for d in digits)


_ARABIC_RE = re.compile(r"(?<![0-9a-zA-Z])([0-9]+)(?![0-9a-zA-Z])")


def arabic_to_chinese(text: str) -> str:
    """把文本中的独立阿拉伯数字转成汉字读法。"""
    if not text:
        return text

    def _sub(m):
        s = m.group(1)
        # 年份：4 位数字后跟「年」按位读
        if len(s) == 4 and text[m.end():m.end() + 1] == "年":
            return _year_reading(s)
        return _int_to_chinese(int(s))

    return _ARABIC_RE.sub(_sub, text)


_SIMPLIFY = [("廿", "二十"), ("卅", "三十"), ("佰", "百"), ("仟", "千")]


def canonical(text: str) -> str:
    """评测口径归一：阿拉伯数字转汉字，廿/卅/佰/仟展开。"""
    if not text:
        return text
    out = arabic_to_chinese(text)
    for a, b in _SIMPLIFY:
        out = out.replace(a, b)
    return out


def selftest():
    ok, fails = 0, []
    cases = [
        ("2026年12月8號", "二〇二六年十二月八號"),
        ("大約20度", "大約二十度"),
        ("100條句子", "一百條句子"),
        ("擴到1000條", "擴到一千條"),
        ("MP3音樂", "MP3音樂"),
        ("第3名", "第三名"),
        ("10個人", "十個人"),
        ("14歲", "十四歲"),
        ("101間", "一百零一間"),
        ("廿分鐘", "二十分鐘"),
    ]
    for src, want in cases:
        got = canonical(src)
        if got == want:
            ok += 1
        else:
            fails.append(f"{src}: got {got}, want {want}")
    # 空串安全
    if canonical("") == "":
        ok += 1
    else:
        fails.append("empty")
    return ok, fails


if __name__ == "__main__":
    n, f = selftest()
    print(f"{n} passed, fails: {f}")
