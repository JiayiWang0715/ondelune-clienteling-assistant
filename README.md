# Ondelune CA Assistant

**An LLM workflow that drafts WeChat messages for luxury Client Advisors (CAs), checks them against brand rules, and rewrites the ones that fail — evaluated with a 50-case test set and blind human review.**

**[▶ Interactive demo](https://jiayiwang0715.github.io/projects/ondelune/)** — browse all 50 test cases with real model output, and try the rule checker in your browser.

Built around a fictional champagne house, *Maison Ondelune* (月澜香槟). Given a client profile, a scenario, the chat history and product info, it returns **three Chinese message drafts in different styles** for the CA to choose from.

![Architecture](docs/architecture.png)

> All brands, clients, products and conversations in this repo are fictional. Industry facts (storage and serving temperatures, etc.) follow public sources.

---

## Why this problem

Luxury clienteling runs on one-to-one WeChat messages. A good message is personal, on-brand, well-timed, and never pushy. The hard part is that "good" is subjective. A generic LLM writes fluent text that still feels scripted, guesses at clients' private lives, or quietly breaks brand rules (promising a discount, inventing a vintage).

My goal was to turn that subjective judgement into something **checkable**: deterministic rules where possible, a calibrated LLM judge where not, and human review to keep both honest.

## What it does

| Scenario | Example of what the tool must get right |
| --- | --- |
| Birthday / festival greeting | Personal, no product push, nothing celebratory on Qingming |
| Product recommendation | Tie the pick to the client's known taste; at most two products; stay within their usual price range |
| Post-purchase care | One practical tip for the bottle they bought; no cross-selling; handle complaints first |
| Reactivation | A real reason to reach out, connected to the client — not "long time no see" |
| Event invitation | Only events the client's tier qualifies for; date, place, format and length from the input |
| Price objection | Empathy first, value second; never promise a discount or disparage other channels |

Each run returns three drafts — **warm** (relationship-led), **content** (one natural piece of product knowledge), **light** (short) — plus a grade and any warnings for the CA. If a message should not be sent at all (a minor, a client in mourning, a tier mismatch), the tool says so instead of writing one.

## How it works

A **fixed workflow, not an open-ended agent**. Brand messaging has little room for surprises, so every step is predictable and auditable; the model's judgement only decides whether a draft gets rewritten.

1. **Pre-check** — blocks or flags: minors, sensitive client states (bereavement, complaint, quitting alcohol), repeated unanswered messages, a client who already said no, a missing reason to reach out, event tier mismatch.
2. **Retrieval (structured RAG)** — filters and scores the product catalogue for the scenario and client, and pulls two human-written example messages for the same scenario (few-shot). Exemplar situations never overlap with test cases.
3. **Generation** — one call, three drafts in three styles.
4. **Layer 1: deterministic rules (code)** — length, honorifics, emoji, word lists (promotional, absolute claims, pressure, "AI tone", fabricated sayings), scenario rules, and a **hallucination check**: every product name, vintage, price and date in a draft must appear in the input.
5. **Layer 2: LLM judge** — a different model scores five dimensions (personalisation, scenario fit, brand voice, naturalness, no pressure) against a rubric with explicit deductions.
6. **Targeted rewrite** — only failing drafts are rewritten, with the reasons attached, up to two rounds. Earlier versions are kept for before/after analysis.
7. **Output** — three drafts, grades and warnings, exported to Excel.

**Layer 3 is human review**: a blind sample is labelled each version, and every defect found turns into a rule, an exemplar or a rubric change for the next version.

Everything brand-specific lives in `config/` — swapping brands means swapping configs, not code.

## Results

Same 50 test cases (35 everyday + 15 edge cases), two versions. Human grades come from a blind review of 30 messages (scores hidden, order shuffled); v2 labels were cross-checked with a salesperson.

| Metric | v1 | v2 |
| --- | --- | --- |
| Human: ready to send as-is | 33% | **70%** |
| Human: not acceptable | 27% | 23% |
| Drafts breaking a rule (144 drafts, same v2 rule set for both) | 26% | **3%** |
| Pre-check decision correct (send / warn / block) | 48/50 | **50/50** |
| LLM judge grade matches human grade | 37% | 60% |

**The most useful finding:** an uncalibrated LLM judge is far too lenient. Across both versions, it caught **none** of the 15 drafts I judged unacceptable — the problems were all tone, tact and subtext, not facts. So at this stage the tool is a **drafting assistant**; the CA still decides what gets sent.

Improvement was uneven: content-style drafts went from 4/10 to 10/10 "ready to send" after I removed a prompt instruction that literally asked for "a little fun fact" and added human exemplars, while the light style is now the weakest (4 of the 7 unacceptable v2 drafts).

Full numbers and examples: [`docs/evaluation.md`](docs/evaluation.md).

### What changed from v1 to v2 (selected)

| Defect found in review | Example (v1) | Fix |
| --- | --- | --- |
| Refusing in the first sentence | 「Linda，价格是全国统一零售价，我这边确实没有空间。」 | Price replies open with empathy; first-sentence check |
| "AI tone" — announcing knowledge | 「分享一个小知识：……」 | Rewrote the style brief (it was *our* prompt asking for it); word-list check |
| Guessing at private life | 「女儿在伦敦，家里大概安静了些」 | Only use facts in the profile; judge deduction |
| Vague, literary phrasing | 「2025 年的酒还在时间里……等它够格出场」 | Banned phrasing list; judge deduction |
| Pushing after a "no" | Recommending again after 「最近不需要了」 | Pre-check flags the refusal; drafts stop selling |
| Batch run lost on one failure | One empty model reply crashed the run | Per-case fault tolerance, incremental saving, `--resume` |

## Model selection

I compared models on this task rather than on public leaderboards, with **blind A/B reviews** (side randomly assigned per case):

| Round | Comparison | Outcome |
| --- | --- | --- |
| 1 | Qwen3.8-27B vs DeepSeek V4.1 Flash | DeepSeek 2, Qwen 1, tie 1 |
| 2 | Kimi-K3 vs DeepSeek V4.1 Flash (same judge) | DeepSeek 2, Kimi 1, tie 1 |

DeepSeek Flash writes; DeepSeek V4 Pro judges. Round 1 also taught me that *cross-judging* (each model grading the other) makes scores incomparable, so round 2 used a single judge. Cost matters too: at an assumed 200 CAs × 30 messages a day, DeepSeek Flash comes to roughly ¥4k a month versus ¥32k for a premium model (Kimi K3.1 Pro) — so one option is to route only top-tier clients to the pricier model.

## Repository

```
config/      brand rules & word lists, 6 scenario playbooks, product catalogue, model providers
data/        50 test cases, 12 human exemplars (few-shot), sample cases
src/ca_tool/ pipeline, rules, retrieval, prompts, LLM client, Excel report, CLI
tests/       31 unit tests for the deterministic rules
scripts/     test-set generator, blind A/B sheet, human-labelling sheet, failed-case cleanup, model listing, demo-data export
docs/        architecture diagram, test-set design, evaluation write-up
outputs/     v1 & v2 results, human labels, model-comparison runs and blind reviews
```

## Quickstart

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
pytest -q                                    # 31 passed

# No API key needed: run the whole pipeline with a mock model
python -m ca_tool.cli batch data/test_cases.jsonl --version demo --generator mock --judge mock

# With real models: put DEEPSEEK_API_KEY / HF_TOKEN in .env (see .env.example)
python -m ca_tool.cli one   data/test_cases.jsonl P01 --generator deepseek --judge deepseek_pro
python -m ca_tool.cli batch data/test_cases.jsonl --version v2 --generator deepseek --judge deepseek_pro   # add --resume to continue
```

To try a new situation, add one JSON line to a cases file (client, scenario, history, products, task) and run `one`. All providers use the OpenAI-compatible `/chat/completions` API, configured in `config/models.yaml` (DeepSeek, Qwen, Kimi, or the same models via Hugging Face).

## Limitations and next steps

- **Human labels are mostly mine**, with v2 cross-checked by one salesperson. Next: several independent annotators and inter-annotator agreement.
- **Calibrate the judge with labelled failures** as few-shot counter-examples; track how many human-flagged drafts it catches.
- **Fix the light style** — short but still warm, with its own exemplars.
- **Online metrics matter more than offline scores**: reply rate, appointments, and how often CAs send a draft as-is.
- **Production**: CRM integration, vector retrieval for a large catalogue, a promotions switch for brands that run sales, and deployment on domestic cloud or private infrastructure so client data stays onshore.

---

## 中文简介

一个为奢侈品客户顾问（CA）写微信话术的 LLM 工具，品牌是虚构的香槟酒庄 Maison Ondelune（月澜香槟）。输入客户档案、场景、聊天记录和产品信息，输出 3 条不同风格的中文候选消息，先过代码规则检查（含幻觉比对），再由另一个模型打分，不合格的单条重写。

在线 demo：https://jiayiwang0715.github.io/projects/ondelune/

我用 50 个测试用例（35 个常规 + 15 个边界）跑了两个版本，并对 30 条消息做了人工盲评：v2 中「可以直接发」的比例从 33% 提高到 70%，违反规则的从 26% 降到 3%。最大的发现是：未经校准的 AI 裁判太松，人工判为不能发的 15 条消息，它一条都没抓到。所以现阶段它是 CA 的起草助手，发不发由人决定。

## License

MIT
