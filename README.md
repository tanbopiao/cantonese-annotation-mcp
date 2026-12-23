<!-- mcp-name: io.github.tanbopiao/cantonese-annotation-mcp -->

# cantonese-annotation-mcp · 粤语语音标注 MCP

> 保存网络锚点：[github.com/tanbopiao](https://github.com/tanbopiao)（网络枢纽）· [huodouai.com](https://huodouai.com)（维护者站点）· 对齐收编网络装修标准
**大白话**：给要把粤语音频变成文字的人用——听写社、字幕组、做方言数据集的团队，解决「机器转粤语稿又慢又把口语转成书面语」的问题。用起来是：把录音交给它，它先出一份带把握度的初稿，顺手把「看→睇」「你们→你哋」这类书面化痕迹逐处标出来给你确认，校对完一键入库，越攒越多。

## 这是什么

一套粤语语音标注的最小闭环，封装成 MCP 服务（stdio），六个工具：

| 工具 | 干什么 | 依赖 |
|---|---|---|
| `yue_draft` | 音频 → 带置信度的粤语初稿（低于 0.6 标黄优先人工） | 需装 `asr` 扩展 |
| `yue_suggest` | 「书面化」回转建议：逐处标出书面语并给粤语正字建议 | 无（纯标准库） |
| `yue_normalize` | 数字写法归一：2026年→二〇二六年、20→二十（MP3 等英文相邻数字不动） | 无（纯标准库） |
| `yue_ingest` | 校对稿入库：字段校验＋clip_id 去重＋初稿差异率自检 | 无 |
| `yue_corpus_stats` | 语料盘点：条数、来源分布、平均置信度、总字数 | 无 |
| `selftest` | 全量自测（词表/替换/数字归一/入库/统计） | 无 |

核心思路：**机器出初稿，人只做校对**。初稿引擎用 faster-whisper（CPU 可跑，实测约 2–3 秒/条短音频）；正字建议层是表驱动的「普通话书面语 → 粤语正字」回转词表，只建议不擅改，最终以人工校对为准。

## 初稿引擎配方（实测关键点）

faster-whisper 不支持 `language="yue"`（会空稿或英文幻觉）。正确用法：

```python
model.transcribe(
    audio_path,
    language="zh",
    beam_size=5,
    initial_prompt="以下係粵語口語逐字轉寫：",
)
```

本包已内置该配方。公开数据首测：10 条 Common Voice 粤语（CC0），初稿字准率约 79%，主要错误即「书面化」，正字建议层为此而生。

## 安装

```bash
# 基础（正字建议 / 入库 / 统计 / 自测，纯标准库 + mcp）
pip install cantonese-annotation-mcp

# 含初稿引擎（faster-whisper + PyAV 兼容 pin）
pip install "cantonese-annotation-mcp[asr]"
```

## 接入 MCP 客户端

```json
{
  "mcpServers": {
    "cantonese-annotation-mcp": {
      "command": "cantonese-annotation-mcp",
      "env": { "YUE_CORPUS_PATH": "/path/to/cantonese_corpus.jsonl" }
    }
  }
}
```

`YUE_CORPUS_PATH` 不设时默认写当前目录 `cantonese_corpus.jsonl`。

## 用法示例

对 MCP 客户端说：

- 「把 /audio/a.wav 转成粤语初稿」→ `yue_draft`
- 「这份初稿里有哪些书面化的地方」→ `yue_suggest`
- 「这批校对稿入库，来源记 external」→ `yue_ingest`
- 「语料库现在有多少条、什么构成」→ `yue_corpus_stats`

Python 直调（不用 MCP）：

```python
from yue_correction import suggest, apply_suggestions

suggestions, marked = suggest("我覺得不適合，你們很多都看唔到")
# marked: 我覺得【不適合→唔啱】，【你們→你哋】【很多→好多】都【看→睇】唔到
```

## 语料来源分级

入库记录按 `source` 分三级，与数据许可口径对齐：

- `public` — 公开许可数据（如 CC0 的 Common Voice 粤语）衍生
- `external` — 外部接单素材
- `self` — 自有录制

NC（非商业）许可数据集只用于引擎验证，不入商用语料层。

## 示例数据

`examples/cantonese_corpus.sample.jsonl` 为首批 10 条 CC0 语料样例（Common Voice yue），含初稿、校对稿与逐处差异标记，可直接用于跑通入库与统计。

## 自测

```bash
python -m unittest tests.test_selfcheck -v
```

或接入后对 MCP 客户端说「跑一下粤语标注的自测」。

## License

MIT


## Contact / 联系

- Email: [195162494@qq.com](mailto:195162494@qq.com)
- Website / 官网: [huodouai.com](https://www.huodouai.com)


## FAQ

**What is cantonese-annotation-mcp?**
cantonese-annotation-mcp · 粤语语音标注 MCP (cantonese-annotation-mcp) — 一套粤语语音标注的最小闭环，封装成 MCP 服务（stdio），六个工具：. It is an original work of the tanbopiao preservation network, aligned with the network's curation standard and actively maintained.

**Who maintains this repository?**
The [tanbopiao preservation network](https://github.com/tanbopiao) — maintainer site: [huodouai.com](https://huodouai.com).

**Is this part of a larger network?**
Yes. It belongs to the [tanbopiao preservation network](https://github.com/tanbopiao), whose curation standard this repository follows; see [huodouai.com](https://huodouai.com) for the maintainer site.

<!-- ECOSYSTEM:START -->
---
**生态导航**：本作品属于 [元枢工具货架](https://github.com/tanbopiao)（32 件 MCP，自动聚合）。
同门：[tanze](https://github.com/tanbopiao/tanze)（深研） · [pialuo](https://github.com/tanbopiao/pialuo)（网页提取） · [wengu](https://github.com/tanbopiao/wengu)（跨会话记忆） · [jiwei](https://github.com/tanbopiao/jiwei)（像素特效） · [constraint-runtime](https://github.com/tanbopiao/constraint-runtime)（约束治理） · [agent-eval-engine](https://github.com/tanbopiao/agent-eval-engine)（可验证评测） · [全部作品](https://github.com/tanbopiao)
<!-- ECOSYSTEM:END -->

## Agent 一键接入

```bash
# 安装与使用见 README 快速开始节
```

- 自装手册：[docs/agent-setup.md](docs/agent-setup.md)
- 技能卡：[SKILL.md](SKILL.md)
