"""
Step 9: Extract algorithm/method usage per paper via DeepSeek API.

For each paper in filtered_papers_dedup.json that has a PDF,
feeds the full paper body (minus appendix/references) to DeepSeek and asks:
  Q1. What algorithmic approach was used? Parametric or non-parametric?
      Single-agent or multi-agent?
  Q2. How was it specifically implemented? (with concrete examples)

Output: data/algorithms.json  (supports resume)

Usage:
    bash scripts/run_09_extract.sh

Environment variables:
    MAX_WORKERS   parallel threads (default 16)
"""

import json
import os
import re
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

from tqdm import tqdm

from analysis_api import campus_thinking_body, load_analysis_config, make_analysis_client

sys.path.insert(0, "/usr/local/lib/python3.10/dist-packages")
import fitz  # PyMuPDF

# ── paths ──────────────────────────────────────────────────────────────────────
ROOT    = Path(__file__).parent.parent
ENV     = ROOT / ".env"
INPUT   = ROOT / "data" / "filtered_papers_dedup.json"
PDF_DIR = ROOT / "data" / "papers"
OUTPUT  = ROOT / "data" / "algorithms.json"

MAX_WORKERS = int(os.environ.get("MAX_WORKERS", "16"))
TOKEN_LIMIT = 32_000   # chars // 4


# ── PDF extraction (identical to step 8) ──────────────────────────────────────
SKIP_SECTIONS = frozenset({
    "appendix", "appendices",
    "references", "bibliography",
    "acknowledgment", "acknowledgments",
    "acknowledgement", "acknowledgements",
    "supplementary", "supplemental",
    "supplementary materials", "supplementary material",
})


def is_skip_header(line: str) -> bool:
    s = line.strip()
    if len(s) < 2 or len(s) > 75:
        return False
    if s[0].islower():
        return False
    if any(c in s for c in [",", "?", "!", ";"]):
        return False
    norm = re.sub(r"^[\dA-Z]+[\.\d\s]+", "", s).lower().strip().rstrip(".:")
    return norm in SKIP_SECTIONS


def extract_body(pdf_path: Path) -> tuple[str, int]:
    doc = fitz.open(str(pdf_path))
    lines: list[str] = []
    for page in doc:
        lines.extend(page.get_text().split("\n"))
    doc.close()

    body: list[str] = []
    for line in lines:
        if is_skip_header(line):
            break
        body.append(line)

    text = "\n".join(body).strip()
    char_limit = TOKEN_LIMIT * 4
    if len(text) > char_limit:
        text = text[:char_limit]
    return text, len(text) // 4


# ── prompts ────────────────────────────────────────────────────────────────────
SYSTEM_PROMPT = """\
你是一位熟悉大语言模型工程方法的研究者，同时了解社会科学实验设计。
你正在阅读一批关于"用 LLM 模拟人类个体行为"的论文。

你的任务是：识别每篇论文所使用的工程算法方法，
判断其是参数型还是非参数型，是单智能体还是多智能体，
并用通俗易懂的方式（附例子）解释具体实现。

读者是不了解 LLM 工程细节的人，解释时需要举具体例子。
请务必只返回 JSON 对象，不要添加任何解释或 Markdown 代码块。\
"""

ALGO_VOCABULARY = """\
以下是 LLM 个体模拟领域常见算法/方法的受控词表，填写 methods 字段时必须优先使用这些名称：

【非参数方法（不修改模型权重）】
  - Persona Prompting（人格提示）：在 prompt 中设定角色人格、背景、态度
  - Role Prompting（角色提示）：让模型扮演特定身份（职业/年龄/种族等）
  - Demographic Conditioning（人口统计条件化）：通过人口属性（年龄/性别/教育/政治倾向）条件化模型输出
  - Interview-based Agent Construction（访谈式 agent 构建）：用真实个体访谈记录作为 agent 的知识基础
  - Memory Module（记忆模块）：为 agent 添加外部记忆存储，支持跨轮次信息检索
  - Reflection（反思机制）：agent 定期对过去行为进行高层次总结和自我反思
  - Planning（规划机制）：agent 基于目标生成行动计划
  - RAG（Retrieval-Augmented Generation，检索增强生成）：检索外部知识库增强回答
  - Chain-of-Thought Prompting（思维链提示）：引导模型显式推理步骤
  - Multi-agent Interaction（多智能体交互）：多个 LLM 实例相互对话、协作或竞争
  - Environment Simulation（环境模拟）：为 agent 提供可交互的虚拟环境（地图/物品/事件）
  - Survey Prompting（问卷提示）：将社科问卷题目直接呈现给模型作答
  - Scenario Prompting（情景提示）：为模型设定具体社科实验情景（如 Milgram 实验、博弈论游戏）
  - In-context Learning（上下文学习）：通过少量示例在 prompt 中教会模型任务

【参数方法（修改模型权重）】
  - Supervised Fine-tuning（监督微调）：用标注数据全量更新模型权重
  - LoRA（Low-Rank Adaptation，低秩适应）：通过低秩矩阵高效微调
  - Representation Editing（表示编辑）：直接修改模型内部隐层表示
  - Activation Steering / Steering Vector（激活引导 / 引导向量）：推理时向隐层注入方向向量
  - RLHF（Reinforcement Learning from Human Feedback，基于人类反馈的强化学习）
  - Reward Modeling（奖励建模）：训练奖励模型评估输出质量
  - MoE（Mixture of Experts，专家混合）：不同 expert 负责不同人格/角色
  - Contrastive Learning（对比学习）：通过正负样本对齐人格表示

如果论文使用了词表之外的方法，使用其在学术文献中最通用的英文名称，并在括号内附中文译名。\
"""

JSON_SCHEMA = """\
{
  "param_type": "non-parametric 或 parametric 或 both 或 evaluation-only",
  "agent_setup": "single 或 multi 或 both",
  "methods": ["方法名1", "方法名2"],
  "q1_what_algo": "占位符",
  "q2_how_implemented": "占位符"
}\
"""

Q1_INSTRUCTION = (
    "【用了什么算法？】回答要求：\n"
    "(1) 是参数方法还是非参数方法？用一个比喻解释这两者的区别"
    "（例如：非参数方法像是给一个人下达指令，参数方法像是重新训练这个人的思维）。\n"
    "(2) 是 single-agent（一个 LLM 扮演一个人）还是 multi-agent（多个 LLM 互相交互）？"
    "举例说明区别。\n"
    "(3) 具体用了哪些方法？从受控词表中选名称，每个方法用一句话说清楚它是什么。\n"
    "长度 200–350 字。"
)

Q2_INSTRUCTION = (
    "【算法具体怎么做的？】回答要求：\n"
    "(1) 最核心方法的具体实现步骤是什么？\n"
    "(2) 如果是 prompt 方法：给出论文中实际 prompt 的结构或具体示例文字"
    "（哪怕是简化版，也要体现 prompt 的关键内容）；\n"
    "    如果是参数方法：说明训练数据来源、训练目标和模型架构的具体改动。\n"
    "(3) 举一个论文中的具体运行实例，格式为：\n"
    "    输入（给模型看到什么）→ 过程（模型怎么处理）→ 输出（模型输出什么）。\n"
    "长度 250–450 字。"
)


def build_user_msg(paper: dict, extracted_text: str) -> str:
    schema_filled = JSON_SCHEMA.replace(
        '"占位符"', '"见下方说明"'
    )
    return (
        "请阅读以下论文正文，识别其使用的工程算法方法并回答两个问题。\n\n"
        "论文信息：\n"
        f"- 标题：{paper.get('title', '')}\n"
        f"- 年份：{paper.get('year', 'N/A')}\n"
        f"- 引用数：{paper.get('citationCount') or paper.get('citations', 0)}\n"
        f"- 相关性注释（供参考）：{paper.get('relevance_reason', '')}\n\n"
        + ALGO_VOCABULARY + "\n\n"
        "论文正文（已去除附录和参考文献）：\n"
        "====\n"
        + extracted_text + "\n"
        "====\n\n"
        "请返回如下 JSON 结构（字段说明见下方）：\n\n"
        "{\n"
        '  "param_type": "non-parametric / parametric / both / evaluation-only",\n'
        '  "agent_setup": "single / multi / both",\n'
        '  "methods": ["从受控词表选取的方法名列表"],\n'
        '  "q1_what_algo": "' + Q1_INSTRUCTION + '",\n'
        '  "q2_how_implemented": "' + Q2_INSTRUCTION + '"\n'
        "}\n\n"
        "重要提醒：\n"
        "- methods 必须从受控词表中选取，或使用学术文献中通用的英文名称。\n"
        "- param_type 和 agent_setup 只能填枚举值，不能自由发挥。\n"
        "- q1 和 q2 都必须有具体例子，不能只写方法名称。\n"
        "- 如果论文只做评测没有方法贡献，param_type 填 evaluation-only，"
        "methods 填评测所用的基线方法名。\n"
        "- 直接用中文回答 q1 和 q2。"
    )


def parse_json(raw: str) -> dict:
    raw = re.sub(r"```(?:json)?\s*", "", raw).strip()
    m = re.search(r"\{.*\}", raw, re.DOTALL)
    if not m:
        raise ValueError(f"No JSON found in response: {raw[:200]}")
    return json.loads(m.group())


def call_api(client, model: str, paper: dict, text: str) -> dict:
    user_msg = build_user_msg(paper, text)
    for attempt in range(3):
        try:
            resp = client.chat.completions.create(
                model    = model,
                messages = [
                    {"role": "system", "content": SYSTEM_PROMPT},
                    {"role": "user",   "content": user_msg},
                ],
                extra_body=campus_thinking_body(),
                max_tokens=16384,
            )
            raw = resp.choices[0].message.content.strip()
            return parse_json(raw)
        except Exception as e:
            msg = str(e)
            if attempt < 2:
                delay = 30 * (attempt + 1)
                tqdm.write(f"  retrying in {delay}s: {msg[:80]}")
                time.sleep(delay)
            else:
                raise


# ── PDF lookup (identical to step 8) ──────────────────────────────────────────
def safe_name(title: str) -> str:
    name = re.sub(r"[^\w\s-]", "", title)
    return re.sub(r"\s+", "_", name.strip())[:80]


def normalized_title(title: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"[^\w\s]", "", title.casefold())).strip()


def find_pdf(paper: dict) -> Path | None:
    arxiv = (paper.get("externalIds") or {}).get("ArXiv", "")
    doi   = (paper.get("externalIds") or {}).get("DOI", "")
    candidates = []
    if arxiv:
        candidates.append(PDF_DIR / f"{arxiv}.pdf")
    if doi and "10.48550/arxiv." in doi.lower():
        parts = doi.rsplit(".", 2)
        if len(parts) == 3:
            candidates.append(PDF_DIR / f"{parts[1]}.{parts[2]}.pdf")
    candidates.append(PDF_DIR / f"{safe_name(paper.get('title', ''))}.pdf")
    for p in candidates:
        if p.exists():
            return p
    return None


# ── worker ─────────────────────────────────────────────────────────────────────
def process_paper(paper: dict, client, model: str) -> dict | None:
    pdf_path = find_pdf(paper)
    if pdf_path is None:
        return None

    try:
        text, tokens = extract_body(pdf_path)
    except Exception as e:
        return {"error": f"PDF error: {e}"}

    try:
        result = call_api(client, model, paper, text)
    except Exception as e:
        return {"error": f"API error: {str(e)[:120]}"}

    return {
        "analysis_model":   model,
        "dedup_key":        paper.get("dedup_key", ""),
        "title":            paper.get("title", ""),
        "year":             paper.get("year"),
        "citations":        paper.get("citationCount") or paper.get("citations", 0),
        "relevance":        paper.get("relevance", ""),
        "relevance_reason": paper.get("relevance_reason", ""),
        "param_type":       result.get("param_type", ""),
        "agent_setup":      result.get("agent_setup", ""),
        "methods":          result.get("methods", []),
        "q1_what_algo":     result.get("q1_what_algo", ""),
        "q2_how_implemented": result.get("q2_how_implemented", ""),
        "pdf_file":         pdf_path.name,
        "text_tokens":      tokens,
    }


# ── main ───────────────────────────────────────────────────────────────────────
def main():
    cfg    = load_analysis_config(ENV)
    model  = cfg["model"]
    client = make_analysis_client(cfg)
    print(f"Analysis API: model={model} base_url={cfg['base_url']}")

    papers = json.loads(INPUT.read_text(encoding="utf-8"))

    if OUTPUT.exists():
        previous = json.loads(OUTPUT.read_text(encoding="utf-8"))
        done = [r for r in previous if "error" not in r]
        done_keys = {r["dedup_key"] for r in done}
        done_titles = {normalized_title(r.get("title", "")) for r in done}
        print(f"Resuming: {len(done_keys)} already done")
    else:
        done, done_keys, done_titles = [], set(), set()

    pending, no_pdf = [], 0
    for p in papers:
        if (
            p.get("dedup_key") in done_keys
            or normalized_title(p.get("title", "")) in done_titles
        ):
            continue
        if find_pdf(p) is None:
            no_pdf += 1
            continue
        pending.append(p)

    print(f"Total: {len(papers)} | Done: {len(done_keys)} | "
          f"No PDF: {no_pdf} | Pending: {len(pending)}")

    results  = list(done)
    lock     = threading.Lock()
    ok = err = 0
    in_flight: dict[str, str] = {}

    bar = tqdm(
        total         = len(pending),
        desc          = "algo extract",
        unit          = "paper",
        dynamic_ncols = True,
    )

    def _process(paper):
        key   = paper.get("dedup_key", "")
        title = paper.get("title", "")[:50]
        with lock:
            in_flight[key] = title
            bar.set_postfix_str(f"ok={ok} err={err} flying={len(in_flight)}")
        result = process_paper(paper, client, model)
        return paper, result

    with ThreadPoolExecutor(max_workers=MAX_WORKERS) as executor:
        futures = {executor.submit(_process, p): p for p in pending}
        for future in as_completed(futures):
            paper, result = future.result()
            key   = paper.get("dedup_key", "")
            title = paper.get("title", "")[:65]

            with lock:
                in_flight.pop(key, None)
                bar.update(1)

                if result is None:
                    pass
                elif "error" in result:
                    err += 1
                    result.setdefault("dedup_key", key)
                    result.setdefault("title", title)
                    results.append(result)
                    tqdm.write(f"  ERR  {title}\n       {result['error']}")
                else:
                    ok += 1
                    methods_str = ", ".join(result.get("methods") or [])[:60]
                    tqdm.write(
                        f"  ✓  [{result['text_tokens']:>5}tok]"
                        f"  [{result['param_type']:>18}|{result['agent_setup']:>6}]"
                        f"  {title}\n"
                        f"     {methods_str}"
                    )
                    results.append(result)

                bar.set_postfix_str(
                    f"ok={ok} err={err} flying={len(in_flight)}"
                    + (f" | {next(iter(in_flight.values()))}" if in_flight else "")
                )

                if (ok + err) % 5 == 0:
                    OUTPUT.write_text(
                        json.dumps(results, ensure_ascii=False, indent=2),
                        encoding="utf-8",
                    )

    bar.close()
    OUTPUT.write_text(
        json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(f"\nDone. ok={ok}  errors={err}  → {OUTPUT}")


if __name__ == "__main__":
    main()
