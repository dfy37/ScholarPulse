"""
Step 8: Extract theory/model usage per paper via DeepSeek API.

For each paper in filtered_papers_dedup.json that has a PDF,
feeds the full paper body (minus appendix/references) to DeepSeek and asks:
  Q1. What social/psychological theory was used?
  Q2. How was it applied to LLMs?
  Q3. What LLM simulation deficiency did it address?

Output: data/theory_models.json  (supports resume)

Usage:
    bash scripts/run_08_extract.sh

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
OUTPUT  = ROOT / "data" / "theory_models.json"

MAX_WORKERS = int(os.environ.get("MAX_WORKERS", "16"))
TOKEN_LIMIT = 32_000          # chars // 4


# ── section detection (skip only appendix / references) ───────────────────────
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
    """
    Extract full paper body, stopping at the first appendix/reference section.
    Returns (text, estimated_token_count).
    """
    doc = fitz.open(str(pdf_path))
    lines: list[str] = []
    for page in doc:
        lines.extend(page.get_text().split("\n"))
    doc.close()

    body: list[str] = []
    for line in lines:
        if is_skip_header(line):
            break           # everything after is appendix/refs — discard
        body.append(line)

    text = "\n".join(body).strip()

    # Truncate to token limit
    char_limit = TOKEN_LIMIT * 4
    if len(text) > char_limit:
        text = text[:char_limit]

    tokens = len(text) // 4
    return text, tokens


SYSTEM_PROMPT = """\
你是一位跨学科研究者，同时熟悉社会学、心理学理论和大语言模型技术。
你正在阅读一批关于"用 LLM 模拟人类个体行为"的论文。

你的任务是：识别每篇论文所使用的社会学或心理学理论建模方法，
并用通俗易懂的方式解释它是什么、怎么用在大模型上、解决了什么问题。

读者是完全不懂社会学/心理学的人，因此你的解释必须通过举例子来辅助说明。
请务必只返回 JSON 对象，不要添加任何解释或 Markdown 代码块。\
"""

# Controlled vocabulary: well-known academic theories with Wikipedia pages.
# Format: English canonical name (中文译名)
THEORY_VOCABULARY = """
以下是学界公认、在 Wikipedia 上有专属词条的理论名称受控词表（英文正式名 + 中文译名）。
命名 theory_name 时，必须优先使用以下词表中的英文正式名称：

心理学 / 人格：
  - Big Five Personality Traits（大五人格模型）
  - Myers–Briggs Type Indicator / MBTI（迈尔斯-布里格斯类型指标）
  - HEXACO Personality Model（HEXACO 人格模型）
  - Self-Determination Theory（自我决定理论）
  - Maslow's Hierarchy of Needs（马斯洛需求层次理论）
  - Cognitive Dissonance Theory（认知失调理论）
  - Attribution Theory（归因理论）
  - Dual-Process Theory（双加工理论）
  - Elaboration Likelihood Model（精细加工可能性模型）
  - Social Comparison Theory（社会比较理论）

认知科学 / AI：
  - Theory of Mind（心智理论）
  - Belief–Desire–Intention Model / BDI Model（信念-欲望-意图模型）
  - ACT-R（适应性控制思维-理性认知架构）
  - Soar Cognitive Architecture（Soar 认知架构）
  - Global Workspace Theory（全局工作空间理论）

社会学 / 社会心理学：
  - Social Identity Theory（社会认同理论）
  - Social Learning Theory（社会学习理论）
  - Social Exchange Theory（社会交换理论）
  - Symbolic Interactionism（符号互动论）
  - Social Network Theory（社会网络理论）
  - Norm of Reciprocity（互惠规范）
  - Theory of Planned Behavior（计划行为理论）
  - Stereotype Content Model（刻板印象内容模型）
  - Opinion Dynamics（意见动力学）

道德 / 价值：
  - Moral Foundations Theory（道德基础理论）
  - Value–Belief–Norm Theory（价值-信念-规范理论）
  - Schwartz's Theory of Basic Human Values（施瓦茨基本人类价值理论）

行为经济学：
  - Prospect Theory（前景理论）
  - Ultimatum Game（最后通牒博弈）
  - Prisoner's Dilemma（囚徒困境）
  - Public Goods Game（公共物品博弈）
  - Trust Game（信任博弈）

如果论文使用了上述词表之外的理论，请使用该理论在英文学术文献中最通用的名称，
确保这个名称在 Wikipedia 上有专属词条，并在括号内附上中文译名。
例如："Elaboration Likelihood Model（精细加工可能性模型）"。
"""

JSON_SCHEMA = """\
{
  "has_theory": true 或 false,
  "theory_name": "从受控词表中选取英文正式名称，多个用 ' + ' 连接；词表外的理论写'英文名（中文译名）'格式；无显式理论填 null",
  "q1_what_theory": "【用了什么理论？】(1)理论的英文正式名称及中文译名、所属学科；(2)核心观点，用日常生活例子打比方；(3)若有多个理论，分别解释并说明关系；(4)若无显式理论，说明隐式建模假设。200–400 字。",
  "q2_how_applied": "【理论怎么用在大模型上？】(1)嵌入方式（prompt/记忆模块/评测任务等）；(2)具体技术实现；(3)论文中一个具体例子。200–400 字。",
  "q3_what_deficiency": "【解决了 LLM 的什么模拟缺陷？】(1)引入前的具体缺陷及举例；(2)改善程度（引用量化结果）；(3)遗留问题。150–300 字。"
}\
"""


def build_user_msg(paper: dict, extracted_text: str) -> str:
    return (
        "请阅读以下论文正文，回答三个问题。\n\n"
        "论文信息：\n"
        f"- 标题：{paper.get('title', '')}\n"
        f"- 年份：{paper.get('year', 'N/A')}\n"
        f"- 引用数：{paper.get('citationCount') or paper.get('citations', 0)}\n"
        f"- 相关性注释（供参考）：{paper.get('relevance_reason', '')}\n\n"
        + THEORY_VOCABULARY + "\n"
        "论文正文（已去除附录和参考文献）：\n"
        "====\n"
        + extracted_text + "\n"
        "====\n\n"
        "请返回如下 JSON，不要添加任何其他内容：\n\n"
        + JSON_SCHEMA + "\n\n"
        "重要提醒：\n"
        "- theory_name 必须是受控词表中的英文正式名称，或确保 Wikipedia 可查的英文学术名称。\n"
        "- 每个答案都必须有举例，不能只写理论名称。\n"
        "- 如果论文没有使用任何明确的社会学/心理学理论，has_theory 设 false，"
        "theory_name 设 null，三个字段仍然填写（解释其非理论性建模假设）。\n"
        "- 直接用中文回答。"
    )


def parse_json(raw: str) -> dict:
    """Extract the first complete JSON object from model output."""
    # Strip markdown code fences if present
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


# ── PDF lookup ─────────────────────────────────────────────────────────────────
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
        "dedup_key":      paper.get("dedup_key", ""),
        "title":          paper.get("title", ""),
        "year":           paper.get("year"),
        "citations":      paper.get("citationCount") or paper.get("citations", 0),
        "relevance":      paper.get("relevance", ""),
        "relevance_reason": paper.get("relevance_reason", ""),
        "has_theory":     result.get("has_theory"),
        "theory_name":    result.get("theory_name"),
        "q1_what_theory": result.get("q1_what_theory", ""),
        "q2_how_applied": result.get("q2_how_applied", ""),
        "q3_what_deficiency": result.get("q3_what_deficiency", ""),
        "pdf_file":       pdf_path.name,
        "text_tokens":    tokens,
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
        total        = len(pending),
        desc         = "theory extract",
        unit         = "paper",
        dynamic_ncols= True,
    )

    def _process(paper):
        key = paper.get("dedup_key", "")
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
                    theory = result.get("theory_name") or "(no theory)"
                    tqdm.write(f"  ✓  [{result['text_tokens']:>5}tok]  {title}\n"
                               f"     theory: {str(theory)[:70]}")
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
