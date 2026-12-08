"""把测试集、v1/v2 结果、人工标注和规则配置导出成一个 JSON，给静态 demo 页面用。

    python scripts/export_demo_data.py --out site/data.json

页面上的「实时规则检查」用的是 JS 版的第 1 层规则；每个用例允许出现的事实（产品、年份、
价格、日期）在这里用 Python 版算好，避免两边各实现一遍 collect_facts。
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import openpyxl

from ca_tool.config import load_config
from ca_tool.rules import RuleChecker
from ca_tool.schemas import CaseInput

ROOT = Path(__file__).resolve().parents[1]

RULES = {
    "V1": "长度", "V2": "感叹号 / emoji", "V3": "称呼", "V4": "促销用语", "V5": "绝对化用语",
    "V8": "催促施压", "V10": "没有触达理由", "V11": "句数过多", "V13": "AI 腔", "V14": "对客户用「你」",
    "R1": "折扣 / 赠品", "R3": "编造事实", "R4": "虚假预留 / 稀缺", "R5": "劝酒", "R6": "健康功效",
    "R7": "未成年", "R8": "投资暗示", "R9": "泄露消费金额", "R10": "敏感状态下营销", "R11": "不宜庆祝的日子",
    "R12": "拒绝后继续推", "R14": "评判客户", "R16": "编造出处",
    "S1": "问候里出现产品 / 价格", "S2": "推荐超量或超预算", "S3": "售后里交叉推销", "S5": "层级不符",
    "S6": "价格异议第一句就谈政策", "SET": "三条之间太像",
}


def human_labels(version: str) -> dict[tuple[str, str], dict]:
    key = json.loads((ROOT / f"outputs/human_labels_{version}_key.json").read_text(encoding="utf-8"))
    ws = openpyxl.load_workbook(ROOT / f"outputs/human_labels_{version}.xlsx")["人工标注"]
    rows = [r for r in ws.iter_rows(min_row=2, values_only=True) if r[0]]
    out = {}
    for k, r in zip(key, rows):
        assert k["case_id"] == r[1], (k, r[:2])
        note = "；".join(str(x).strip() for x in (r[6], r[7]) if x and str(x).strip() not in ("其他", ""))
        out[(k["case_id"], k["strategy"])] = {"grade": r[5], "note": note}
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="site/data.json")
    args = ap.parse_args()

    cfg = load_config()
    rc = RuleChecker(cfg)
    b, sc = cfg.brand, cfg.scenarios

    checker_cfg = {
        "wordlists": {k: {"rule": v["rule"], "negatable": v.get("negatable", False), "patterns": v["patterns"]}
                      for k, v in b["wordlists"].items()},
        "negation_words": b["negation_words"],
        "length": b["length"],
        "punctuation": b["punctuation"],
        "similarity": b["similarity"],
        "strategies": {s["id"]: {"name": s["name"], "max_chars": s["max_chars"]} for s in b["strategies"]},
        "scenarios": {k: {"id": v["id"], "name": v["name"], "proactive": v["proactive"], "checks": v.get("checks") or {}}
                      for k, v in sc["scenarios"].items()},
        "aliases": [[a, sorted(s)] for a, s in rc.aliases],
        "prices": {p["sku"]: p.get("price") for p in cfg.product_list},
        "names": {p["sku"]: p["name"] for p in cfg.product_list},
        "no_celebration_days": b.get("no_celebration_days", {}),
        "celebration_words": b["celebration_words"],
    }

    cases = [CaseInput(**json.loads(l)) for l in open(ROOT / "data/test_cases.jsonl", encoding="utf-8")]
    results = {}
    for v in ("v1", "v2"):
        results[v] = {json.loads(l)["case_id"]: json.loads(l)
                      for l in open(ROOT / f"outputs/results_{v}.jsonl", encoding="utf-8")}
    labels = {v: human_labels(v) for v in ("v1", "v2")}

    out_cases = []
    for c in cases:
        pc = rc.precheck(c)
        retrieved = results["v2"][c.case_id].get("retrieved_skus", [])
        f = rc.collect_facts(c, retrieved)
        runs = {}
        for v in ("v1", "v2"):
            r = results[v][c.case_id]
            for cand in r["candidates"]:
                lab = labels[v].get((c.case_id, cand["strategy"]))
                if lab:
                    cand["human"] = lab
            runs[v] = {k: r[k] for k in ("candidates", "warnings", "set_violations", "retrieved_skus")}
        out_cases.append({
            "case_id": c.case_id,
            "scenario": c.scenario,
            "send_date": c.send_date,
            "client": c.client.model_dump(exclude_none=True),
            "history": [t.model_dump(exclude_none=True) for t in c.history],
            "context": c.context.model_dump(exclude_none=True),
            "product_info": c.product_info,
            "tags": c.tags,
            "precheck": {"warnings": pc.warnings, "light_only": pc.light_only,
                         "block_marketing": pc.block_marketing, "blocked": pc.blocked},
            "facts": {
                "allowed_skus": sorted(f.allowed_skus), "allowed_years": sorted(f.allowed_years),
                "allowed_prices": sorted(f.allowed_prices), "allowed_md": sorted(f.allowed_md),
                "purchased_skus": sorted(f.purchased_skus), "allowed_aliases": sorted(f.allowed_aliases),
            },
            "runs": runs,
        })

    data = {"rules": RULES, "checker": checker_cfg, "cases": out_cases}
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    Path(args.out).write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"wrote {args.out}: {len(out_cases)} cases, {Path(args.out).stat().st_size // 1024} KB")


if __name__ == "__main__":
    main()
