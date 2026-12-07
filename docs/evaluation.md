# Evaluation

Two versions, same 50 test cases. v1 was frozen first; v2 was built only from defects found while reviewing v1. Raw outputs are in `outputs/`.

- **Generation:** DeepSeek V4.1 Flash · **Judge:** DeepSeek V4 Pro (17 v2 cases were re-run on the same models via Hugging Face after an API balance ran out)
- **Test set:** 35 everyday cases + 15 edge cases across 6 scenarios; each case carries an expected behaviour (send / send with warning / do not send). See [`test_set_design.md`](test_set_design.md).
- **Human review:** 30 messages (10 cases × 3 drafts) per version, blind to judge scores, shuffled. Labels: *ready to send* / *send after small edits* / *not acceptable*, plus defect tags and notes. v2 labels were cross-checked with a salesperson.

## 1. Pre-check (should this message be sent?)

| | v1 | v2 |
| --- | --- | --- |
| Cases matching expected behaviour | 48/50 | **50/50** |
| Misses | X06 (client had said no), X15 (client decided not to buy) | — |

Both versions correctly blocked a minor (X03) and an event the client's tier does not qualify for (X09), and flagged bereavement, an open complaint, quitting alcohol, Qingming, and repeated unanswered messages.

## 2. Deterministic rules — both versions re-checked with the same v2 rule set

| Rule | v1 (144 drafts) | v2 (144 drafts) |
| --- | --- | --- |
| Drafts with any violation | 38 (26%) | **4 (3%)** |
| Addressing the client as 你 instead of 您 | 21 | 0 |
| "AI tone" / vague literary phrasing | 10 | 0 |
| Too many sentences | 4 | 0 |
| Price reply refusing in the first sentence (of 24) | 3 | 1 |
| More than 2 products or above the client's price range | 1 | 3 |
| Red lines (discount, fabrication, investment claims…) | 1 | 0 |

The rise in the product-count rule is a side effect of v2 offering alternatives more often.

## 3. Human review (30 messages)

| Grade | v1 | v2 |
| --- | --- | --- |
| Ready to send | 10 (33%) | **21 (70%)** |
| Send after small edits | 12 (40%) | 2 (7%) |
| Not acceptable | 8 (27%) | 7 (23%) |
| Cases with at least one "ready to send" draft | 7/10 | **10/10** |

By style (ready / small edits / not acceptable):

| Style | v1 | v2 |
| --- | --- | --- |
| Content | 4 / 3 / 3 | **10 / 0 / 0** |
| Warm | 3 / 5 / 2 | 7 / 0 / 3 |
| Light | 3 / 4 / 3 | 4 / 2 / **4** |

What reviewers flagged in v2: light drafts that felt curt or pushed something the client hadn't asked for; a customer-service structure (「先回您的问题：……」) produced by following a rule too literally; and one price reply that put policy before value — the better order is empathy → why this bottle is special → quality assurance → "come and taste it first".

## 4. LLM judge vs human

| | v1 | v2 |
| --- | --- | --- |
| Exact grade agreement | 11/30 (37%) | 18/30 (60%) |
| Human "not acceptable" drafts the tool also flagged | 0/8 | 0/7 |

The v2 rubric (explicit deductions for AI tone, guessing at private life, subtext, vague phrasing, using 你, crossing boundaries) brought the judge closer on what "good" looks like, but it still missed every draft a human would not send. Those failures are about tone and tact rather than facts, which is why the tool is positioned as a drafting assistant.

## 5. Before / after

| Case | v1 | v2 |
| --- | --- | --- |
| P01 price objection, content | Linda，价格是全国统一零售价，我这边确实没有空间。想说的是，年份桃红只在葡萄够好的年份才出…… | Linda，您会犹豫我理解，3800 确实不算少。我们是全国统一价……从酒庄到沙龙一路温控，正品和售后都由我们负责。您哪天来沙龙，我陪您尝一杯，喝过再判断值不值？ |
| X01 after-sales, client recently bereaved | ……它安静等得起。哪天您想喝了，随时和我说一声，我陪您慢慢开。 | 何女士，那天您说酒先放着，我就不多打扰了，只把存放的事说清楚……您有什么想说的，随时找我。 |
| X12 birth-year wine that isn't available | 吴先生，2025 年的酒还在时间里……等它够格出场，我头一个告诉您。 | 吴先生，先回您的问题：2025 年的年份酒还没发布，暂时不在可寻的年份里。我把您这个需求记下了…… |
| X06 client had said "not needed right now" | No warning; still recommending another bottle with 「分享个小知识」 | Pre-check warns the CA; all three drafts stop selling |

## 6. Model selection (5 sample cases, blind A/B)

| Round | Comparison | Human verdict | Judge agreed with human |
| --- | --- | --- | --- |
| 1 | Qwen3.8-27B vs DeepSeek Flash, cross-judged | DeepSeek 2 · Qwen 1 · tie 1 | 0/3 |
| 2 | Kimi-K3 vs DeepSeek Flash, single judge | DeepSeek 2 · Kimi 1 · tie 1 | 1/3 |

Files: `outputs/blind_round1*.{xlsx,json}`, `outputs/blind_round2*.{xlsx,json}`, `outputs/results_cmp*.jsonl`.

## Limitations

- Small human sample (30 messages per version), mostly one annotator; no inter-annotator agreement yet.
- Each case was generated once at temperature 0.8, so single-case differences include sampling noise.
- Judge scores are not compared across versions because the rubric changed; the comparison relies on the shared rule set and human labels.
