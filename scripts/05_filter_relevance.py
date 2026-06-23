"""
Step 5: Filter deduplicated_papers.json for relevance using the campus-hosted
DeepSeek V4 Pro API shared by Steps 7-9.

Each paper is classified individually (one LLM call per paper) using its full
title and abstract. Papers related to AI for social science are written to
filtered_papers.json; unrelated papers are discarded.

Usage:
    python 05_filter_relevance.py

Environment variables:
    ANALYSIS_BASE_URL        optional campus API override
    ANALYSIS_MODEL           optional model override, default ds-v4-pro
    INF_API_KEY              campus API key (also read from .env)
    FILTER_FORCE_RECLASSIFY  set to 1 to ignore old output and rerun all papers
"""

import json
import os
import re
import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

from tqdm import tqdm

from analysis_api import (
    load_analysis_config,
    make_analysis_client,
)

MAX_WORKERS = int(os.environ.get("MAX_WORKERS", "4"))

ROOT = Path(__file__).parent.parent
ENV = ROOT / ".env"
INPUT = Path(os.environ.get(
    "FILTER_INPUT", ROOT / "data" / "progress" / "deduplicated_papers.json"
))
OUTPUT = Path(os.environ.get(
    "FILTER_OUTPUT", ROOT / "data" / "filtered_papers_dedup.json"
))

DECISIONS = Path(os.environ.get(
    "FILTER_DECISIONS", ROOT / "data" / "progress" / "filter_decisions.jsonl"
))
FORCE_RECLASSIFY = os.environ.get("FILTER_FORCE_RECLASSIFY", "0") == "1"

SYSTEM_PROMPT = """\
你是一位负责构建“AI for Social Science”宽口径论文库的文献筛选助手。

你的任务是判断一篇论文是否与人工智能和社会科学的交叉研究存在实质联系。
筛选应当宽松：只要论文的核心问题、主要方法、评测场景或重要应用与社会科学、
人类社会行为或社会系统有关，就应保留。不要要求论文必须使用 LLM，也不要要求
必须同时包含个体模拟和社会科学实验。

## 应当保留的范围

以下任一方向成立，即返回 keep=true：

- AI for Social Science / Computational Social Science：使用 AI、机器学习、NLP、
  大语言模型、智能体或数据挖掘研究社会科学问题。
- 社会模拟：社会系统、社会网络、舆论传播、信息扩散、城市、经济、政治、
  组织、市场、公共政策、治理或群体行为模拟。
- 个体模拟：模拟人的心理、人格、身份、认知、信念、态度、偏好、情绪、
  决策、行为或社会关系。
- 合成被试与实验研究：使用 AI 参与、复现、预测或辅助心理学、社会学、
  经济学、管理学、政治学、传播学等领域的实验、调查、访谈或问卷研究。
- 社会智能：social intelligence、social learning、Theory of Mind、社会推理、
  道德判断、文化理解、社会规范、偏见、公平、信任、合作、竞争、谈判、
  说服或人际互动。
- 社会计算与多智能体系统：当研究关注社会互动、协作、竞争、社会涌现、
  群体动力学、人机社会或真实社会应用时保留。
- AI 对社会的影响：算法与平台对人、组织、社区、舆论、文化、制度、
  不平等、公共利益、安全或治理的影响，以及相关评估和干预。
- 面向社会科学研究的 AI 方法、数据集、benchmark、平台或基础设施。

## 应当过滤的范围

只有在论文与上述方向没有实质联系时，才返回 keep=false，例如：

- 纯粹研究模型架构、训练加速、压缩、推理效率、代码生成、数学推理、
  视觉识别、机器人控制等技术问题，且没有社会科学问题或社会行为场景。
- 普通工具型 agent、软件工程 agent 或任务规划框架，且不研究社会互动、
  人类行为、社会系统或社会影响。

## 判断原则

- 采用高召回率策略：边界论文、跨学科论文和潜在相关论文应优先保留。
- 社会科学应用可以是论文的核心贡献，也可以是重要评测或应用场景。
- 宏观社会模拟、群体模拟和社会网络研究同样应当保留，不需要个体层面验证。
- 只根据标题和摘要能够确认完全无关时，才过滤。

请务必只返回 JSON 对象，不要添加任何解释。\
"""

USER_TEMPLATE = """\
请判断以下论文的相关性，返回一个 JSON 对象：

{{
  "keep": true/false,
  "reason": "一句话说明保留或过滤的依据（英文或中文均可）"
}}

标题：{title}
摘要：{abstract}
"""


def get_abstract(paper: dict) -> str:
    abstract = paper.get("abstract") or ""
    if not abstract:
        tldr = paper.get("tldr") or {}
        abstract = tldr.get("text") or "(no abstract)"
    return abstract


def call_llm(client, model: str, paper: dict) -> dict:
    title = paper.get("title") or "(no title)"
    abstract = get_abstract(paper)
    user_msg = USER_TEMPLATE.format(title=title, abstract=abstract)

    for attempt in range(3):
        try:
            response = client.chat.completions.create(
                model=model,
                max_tokens=512,
                messages=[
                    {"role": "system", "content": SYSTEM_PROMPT},
                    {"role": "user", "content": user_msg},
                ],
                extra_body={"chat_template_kwargs": {"thinking": False}},
            )
            break
        except Exception:
            if attempt == 2:
                raise
            time.sleep(5 * (attempt + 1))

    raw = response.choices[0].message.content.strip()
    # Take the LAST {...} block — thinking content may contain earlier template examples
    matches = list(re.finditer(r"\{[^{}]*\}", raw, re.DOTALL))
    if not matches:
        raise ValueError(f"No JSON object found in response: {raw[:200]}")
    return json.loads(matches[-1].group())


def main():
    cfg = load_analysis_config(ENV)
    model = cfg.get("model")
    client = make_analysis_client(cfg)
    print("Analysis API: model={} base_url={}".format(model, cfg.get("base_url")))

    papers = json.loads(INPUT.read_text(encoding="utf-8"))
    print(f"Input: {len(papers)} papers")

    if FORCE_RECLASSIFY:
        already_done = []
        decisions = {}
        DECISIONS.parent.mkdir(parents=True, exist_ok=True)
        DECISIONS.write_text("", encoding="utf-8")
        print("Force reclassify enabled: ignoring previous filter output")
    else:
        already_done = (
            json.loads(OUTPUT.read_text(encoding="utf-8"))
            if OUTPUT.exists() else []
        )
        decisions = {}
        if DECISIONS.exists():
            for line in DECISIONS.read_text(encoding="utf-8").splitlines():
                if line.strip():
                    item = json.loads(line)
                    decisions[item["dedup_key"]] = item

    paper_by_key = {p.get("dedup_key"): p for p in papers}
    passed_by_key = {p["dedup_key"]: p for p in already_done}
    for key, item in decisions.items():
        if item.get("keep") is True and key not in passed_by_key and key in paper_by_key:
            enriched = dict(paper_by_key[key])
            enriched.update({
                "keep": True,
                "filter_reason": item.get("reason", ""),
                "filter_model": item.get("model", model),
            })
            passed_by_key[key] = enriched

    already_done = list(passed_by_key.values())
    done_keys = set(passed_by_key) | set(decisions)
    print(f"Resuming: {len(done_keys)} decisions ({len(already_done)} kept)")

    pending = [p for p in papers if p.get("dedup_key") not in done_keys]
    print(f"Pending: {len(pending)} papers to classify")

    passed = list(already_done)
    discarded = sum(1 for item in decisions.values() if item.get("keep") is False)
    processed = 0
    lock = threading.Lock()

    bar = tqdm(total=len(pending), desc="filtering", unit="paper", dynamic_ncols=True)

    def _classify(paper):
        return paper, call_llm(client, model, paper)

    with ThreadPoolExecutor(max_workers=MAX_WORKERS) as executor:
        futures = {executor.submit(_classify, p): p for p in pending}
        for future in as_completed(futures):
            paper = futures[future]
            title = paper.get("title", "")
            try:
                _, judgment = future.result()
            except Exception as e:
                tqdm.write(f"  ERROR [{title[:60]}]: {e} — skipping")
                with lock:
                    processed += 1
                    bar.update(1)
                    bar.set_postfix_str(f"kept={len(passed)}  filtered={discarded}")
                continue

            keep = judgment.get("keep", False)
            reason = judgment.get("reason", "")
            decision = "KEEP" if keep is True else "FILTER"
            tqdm.write(f"  {decision}  {title[:70]}\n     {reason}")

            with lock:
                record = {
                    "dedup_key": paper.get("dedup_key"),
                    "keep": keep is True,
                    "reason": reason,
                    "model": model,
                }
                DECISIONS.parent.mkdir(parents=True, exist_ok=True)
                with DECISIONS.open("a", encoding="utf-8") as f:
                    f.write(json.dumps(record, ensure_ascii=False) + "\n")

                if keep is True:
                    enriched = dict(paper)
                    enriched["keep"] = True
                    enriched["filter_reason"] = reason
                    enriched["filter_model"] = model
                    passed.append(enriched)
                else:
                    discarded += 1
                processed += 1
                bar.update(1)
                bar.set_postfix_str(f"kept={len(passed)}  filtered={discarded}")

                if processed % 50 == 0:
                    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
                    OUTPUT.write_text(json.dumps(passed, ensure_ascii=False, indent=2), encoding="utf-8")
                    tqdm.write(f"  [checkpoint] {len(passed)} passed, {discarded} discarded")

    bar.close()
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(json.dumps(passed, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\nDone. {len(passed)} AI-for-social-science papers -> {OUTPUT}")
    print(f"Filtered: {discarded} unrelated papers")


if __name__ == "__main__":
    main()
