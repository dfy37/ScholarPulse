"""
Step 7: Extract per-paper research problem summaries from downloaded PDFs.

For each paper in filtered_papers_dedup.json that has a PDF in data/papers/,
extracts Abstract + Introduction + Conclusion/Discussion/Limitations sections,
then calls DeepSeek API to generate a detailed narrative summary of the
paper's core research problem and findings w.r.t. LLM individual simulation.

Uses the campus-hosted ds-v4-pro OpenAI-compatible API.
Set INF_API_KEY in the environment or .env.

Usage:
    cd <project_root>
    unset ALL_PROXY
    export NO_PROXY=localhost,127.0.0.1
    python scripts/07_extract_research_problems.py

Output: data/research_problems.json  (supports resume)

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
OUTPUT  = ROOT / "data" / "research_problems.json"

MAX_WORKERS = int(os.environ.get("MAX_WORKERS", "16"))
TOKEN_LIMIT = 20_000
CHARS_PER_TOKEN = 4  # rough approximation, no network download needed


def count_tokens(text: str) -> int:
    return len(text) // CHARS_PER_TOKEN


def truncate_to_tokens(text: str, limit: int) -> str:
    return text[: limit * CHARS_PER_TOKEN]


# ── section classification ──────────────────────────────────────────────────────
TAKE_SECTIONS = frozenset({
    "abstract", "introduction", "intro",
    "conclusion", "conclusions",
    "discussion", "discussions",
    "limitation", "limitations",
    "related work", "related works",
    "background",
    "future work", "future directions",
    "broader impact", "broader impacts",
    "ethical consideration", "ethical considerations",
    "ethics", "ethics statement",
    "societal impact", "social impact",
    "summary", "overview",
    "concluding remarks",
})

SKIP_SECTIONS = frozenset({
    "method", "methods", "methodology",
    "approach", "approaches",
    "experiment", "experiments",
    "evaluation", "evaluations",
    "result", "results",
    "analysis", "analyses",
    "dataset", "datasets", "data collection",
    "implementation", "implementation details",
    "setup", "experimental setup",
    "appendix", "appendices",
    "acknowledgment", "acknowledgments",
    "acknowledgement", "acknowledgements",
    "references", "bibliography",
    "supplementary", "supplemental",
    "ablation", "ablation study",
    "baseline", "baselines",
    "training details", "model details",
    "annotation", "annotations",
    "proof", "theorem",
    "related work and background",
})

# Words that, when found in a short compound header, force take-state
TAKE_TRIGGER_WORDS = {"limitation", "limitations", "conclusion", "conclusions",
                      "discussion", "discussions"}


def classify_line(line: str) -> str | None:
    """Return 'take', 'skip', or None if not a recognised section header."""
    s = line.strip()
    if len(s) < 2 or len(s) > 75:
        return None
    if s[0].islower():
        return None
    # Skip lines that are obviously not headings
    if any(c in s for c in ["?", "!", ";", "(", ")"]):
        return None

    # Remove leading section numbering: "1.", "2.1", "A.", "B.2", "LM " etc.
    norm = re.sub(r"^[\dA-Z]+[\.\d\s]+", "", s).lower().strip().rstrip(".:")

    if norm in TAKE_SECTIONS:
        return "take"
    if norm in SKIP_SECTIONS:
        return "skip"

    # Compound headers containing a take-trigger word (e.g. "Risks and Limitations")
    if len(s) <= 55:
        words = set(re.findall(r"\b\w+\b", norm))
        if words & TAKE_TRIGGER_WORDS:
            return "take"

    return None


# ── PDF text extraction ─────────────────────────────────────────────────────────
def extract_pdf_text(pdf_path: Path) -> tuple[str, int]:
    """
    Extract take-sections from a PDF.
    Returns (extracted_text, token_count).
    """
    doc = fitz.open(str(pdf_path))
    full_text = "\n".join(page.get_text() for page in doc)
    doc.close()

    lines = full_text.split("\n")

    # Segment into sections
    sections: list[tuple[str, str, list[str]]] = []  # (header, state, lines)
    current_header = "preamble"
    current_state  = "take"
    current_lines: list[str] = []

    for line in lines:
        cls = classify_line(line)
        if cls is not None:
            if current_lines:
                sections.append((current_header, current_state, current_lines))
            current_header = line.strip()
            current_state  = cls
            current_lines  = [line]
        else:
            current_lines.append(line)

    if current_lines:
        sections.append((current_header, current_state, current_lines))

    # Collect take-sections, priority order for truncation:
    # 1. abstract  2. introduction  3. conclusion/limitations/discussion  4. rest
    priority_order = ["abstract", "introduction", "intro",
                      "conclusion", "conclusions", "limitation", "limitations",
                      "discussion", "discussions",
                      "future work", "broader impact", "ethics",
                      "related work", "background", "preamble"]

    def section_priority(header: str) -> int:
        h = header.lower()
        for i, kw in enumerate(priority_order):
            if kw in h:
                return i
        return len(priority_order)

    take_sections = [(h, "\n".join(ls))
                     for h, st, ls in sections if st == "take"]
    take_sections.sort(key=lambda x: section_priority(x[0]))

    # Build text, truncate to token limit
    parts: list[str] = []
    total_tokens = 0
    for header, text in take_sections:
        chunk = f"[{header}]\n{text.strip()}\n"
        chunk_tokens = count_tokens(chunk)
        if total_tokens + chunk_tokens > TOKEN_LIMIT:
            remaining = TOKEN_LIMIT - total_tokens
            if remaining > 200:
                parts.append(truncate_to_tokens(chunk, remaining))

            break
        parts.append(chunk)
        total_tokens += chunk_tokens

    result = "\n\n".join(parts)
    return result, min(total_tokens, TOKEN_LIMIT)


SYSTEM_PROMPT = """\
你是一位研究"大语言模型个体模拟"的学者，正在阅读一批相关论文，目的是理解：
当 LLM 被用来模拟人类个体在心理学或社会科学实验中的行为、态度、决策时，
这些论文识别了哪些核心研究问题和局限。

你的阅读视角始终围绕一个中心命题：
  "LLM 能否可靠地替代真实人类被试参与社科/心理学实验？"

你需要为每篇论文写出一段精致的叙述性总结，读者是这个领域的研究者。
总结应让读者一眼看懂：该论文围绕上述命题发现了什么问题、做了什么检验、得出了什么结论。\
"""

USER_TEMPLATE = """\
请阅读以下论文内容，写出关于该论文"研究问题与发现"的叙述性总结。

论文信息：
- 标题：{title}
- 年份：{year}
- 引用数：{citations}
- 相关性注释（供参考）：{relevance_reason}

论文内容（Abstract + Introduction + Conclusion/Discussion/Limitations）：
====
{extracted_text}
====

写作要求：
1. 开门见山说明该论文的核心研究问题，用一句话点出它在"LLM 替代人类被试"这条主线上的具体切入点。
2. 详细说明论文识别或研究的关键局限/挑战：
   - 是什么场景或任务触发了这个问题？
   - LLM 的具体表现是什么？和真实人类相比差在哪里？
   - 如果有量化结果，直接引用数值（效应量、准确率、对比差距等）。
   - 如果论文做了多个子任务或子实验，分别说明各自的发现差异。
3. 如果论文提出了解决方案，说明方案是什么，以及它缓解了多少问题。
4. 如果论文涉及伦理、隐私、可复现性或应用边界，用 1–2 句点明。
5. 最后用一句话概括该论文对"LLM 能否替代真实被试"这一命题的核心贡献或结论。

写作风格：
- 使用流畅的中文学术叙述，写成连续段落，不用要点列表。
- 总长度 400–700 字。
- 专注于这篇论文自身的发现，不要复述 motivation 背景或文献综述。
- 直接进入实质内容，不要用"该论文认为……""本文指出……"这类句式开头。\
"""


def call_api(client, model: str, paper: dict, extracted_text: str) -> str:
    user_msg = USER_TEMPLATE.format(
        title          = paper.get("title", ""),
        year           = paper.get("year", "N/A"),
        citations      = paper.get("citationCount") or paper.get("citations", 0),
        relevance_reason = paper.get("relevance_reason", ""),
        extracted_text = extracted_text,
    )
    resp = client.chat.completions.create(
        model    = model,
        messages = [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user",   "content": user_msg},
        ],
        extra_body=campus_thinking_body(),
        max_tokens=16384,
    )
    return resp.choices[0].message.content.strip()


# ── PDF filename lookup ─────────────────────────────────────────────────────────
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
    # arXiv DOI embedded (10.48550/arXiv.XXXX.XXXXX)
    if doi and "10.48550/arxiv." in doi.lower():
        parts = doi.rsplit(".", 2)
        if len(parts) == 3:
            candidates.append(PDF_DIR / f"{parts[1]}.{parts[2]}.pdf")
    candidates.append(PDF_DIR / f"{safe_name(paper.get('title', ''))}.pdf")

    for p in candidates:
        if p.exists():
            return p
    return None


# ── main ───────────────────────────────────────────────────────────────────────
def process_paper(paper: dict, client, model: str) -> dict | None:
    pdf_path = find_pdf(paper)
    if pdf_path is None:
        return None  # no PDF, skip silently

    try:
        extracted_text, token_count = extract_pdf_text(pdf_path)
    except Exception as e:
        return {"error": f"PDF extraction failed: {e}"}

    for attempt in range(3):
        try:
            summary = call_api(client, model, paper, extracted_text)
            break
        except Exception as e:
            err_msg = str(e)
            if attempt < 2:
                delay = 30 * (attempt + 1)
                tqdm.write(f"  retrying in {delay}s: {err_msg[:80]}")
                time.sleep(delay)
            else:
                return {"error": f"API error: {err_msg[:120]}"}

    return {
        "analysis_model":   model,
        "dedup_key":       paper.get("dedup_key", ""),
        "title":           paper.get("title", ""),
        "year":            paper.get("year"),
        "citations":       paper.get("citationCount") or paper.get("citations", 0),
        "relevance":       paper.get("relevance", ""),
        "relevance_reason": paper.get("relevance_reason", ""),
        "summary":         summary,
        "pdf_file":        pdf_path.name,
        "text_tokens":     token_count,
    }


def main():
    cfg    = load_analysis_config(ENV)
    model  = cfg["model"]
    client = make_analysis_client(cfg)
    print(f"Analysis API: model={model} base_url={cfg['base_url']}")

    papers = json.loads(INPUT.read_text(encoding="utf-8"))

    # Load already-done keys for resume
    if OUTPUT.exists():
        previous = json.loads(OUTPUT.read_text(encoding="utf-8"))
        done = [r for r in previous if "error" not in r]
        done_keys = {r["dedup_key"] for r in done}
        done_titles = {normalized_title(r.get("title", "")) for r in done}
        print(f"Resuming: {len(done_keys)} already done")
    else:
        done = []
        done_keys = set()
        done_titles = set()

    # Filter to papers with PDFs that haven't been processed
    pending = []
    no_pdf  = 0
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

    print(f"Total papers: {len(papers)} | "
          f"Already done: {len(done_keys)} | "
          f"No PDF (skipped): {no_pdf} | "
          f"Pending: {len(pending)}")

    results  = list(done)
    lock     = threading.Lock()
    ok = err = 0
    in_flight: dict[str, str] = {}   # dedup_key → short title

    bar = tqdm(
        total       = len(pending),
        desc        = "extracting",
        unit        = "paper",
        dynamic_ncols = True,
        bar_format  = "{l_bar}{bar}| {n_fmt}/{total_fmt} [{elapsed}<{remaining}, {rate_fmt}]{postfix}",
    )

    def _process(paper):
        key   = paper.get("dedup_key", "")
        title = paper.get("title", "")[:50]
        with lock:
            in_flight[key] = title
            bar.set_postfix_str(
                f"ok={ok} err={err} | flying={len(in_flight)} | {title}"
            )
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
                    pass  # no PDF, already skipped in pending filter
                elif "error" in result:
                    err += 1
                    tqdm.write(f"  ERR  {title}\n       {result['error']}")
                    result["dedup_key"] = key
                    result["title"]     = title
                    results.append(result)
                else:
                    ok += 1
                    tqdm.write(
                        f"  ✓  [{result['text_tokens']:>5}tok]  {title}"
                    )
                    results.append(result)

                bar.set_postfix_str(
                    f"ok={ok} err={err} | flying={len(in_flight)}"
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
