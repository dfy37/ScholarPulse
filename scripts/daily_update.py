"""
Daily incremental update: detect new authors and new papers, filter relevance,
download PDFs, run analysis scripts, update data/state.json.

Usage:
    python scripts/daily_update.py [--author NAME] [--force] [--no-analysis]

Options:
    --author NAME   Process only this author (by name)
    --force         Re-check even authors checked today
    --no-analysis   Skip running 07/08/09 analysis scripts
"""

import argparse
import json
import logging
import os
import re
import subprocess
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import date
from pathlib import Path

import requests
from openai import OpenAI

# ---------------------------------------------------------------------------
# Paths
# ---------------------------------------------------------------------------
ROOT          = Path(__file__).parent.parent
AUTHOR_LIST   = ROOT / "data" / "author_list.json"
STATE_FILE    = ROOT / "data" / "state.json"
FILTERED      = ROOT / "data" / "filtered_papers_dedup.json"
PROGRESS_IDS  = ROOT / "data" / "progress" / "author_ids.json"
PROGRESS_RAW  = ROOT / "data" / "progress" / "raw_papers.json"
PDF_DIR       = ROOT / "data" / "papers"
LOG_DIR       = ROOT / "data" / "logs"

# ---------------------------------------------------------------------------
# Semantic Scholar API
# ---------------------------------------------------------------------------
S2_AUTHOR_SEARCH = "https://api.semanticscholar.org/graph/v1/author/search"
S2_AUTHOR_PAPERS = "https://api.semanticscholar.org/graph/v1/author/{}/papers"
S2_FIELDS = (
    "paperId,title,year,venue,publicationDate,abstract,citationCount,"
    "externalIds,authors,tldr,openAccessPdf"
)

S2_HEADERS: dict = {}
_s2_key = os.environ.get("S2_API_KEY", "")
if _s2_key:
    S2_HEADERS["x-api-key"] = _s2_key
S2_SLEEP = 2.0 if not _s2_key else 0.15

# ---------------------------------------------------------------------------
# vLLM
# ---------------------------------------------------------------------------
VLLM_BASE_URL = os.environ.get("VLLM_BASE_URL", "http://localhost:8000/v1")
VLLM_MODEL    = os.environ.get("VLLM_MODEL", "qwen3_5-122b-a10b")
VLLM_WORKERS  = 8

# ---------------------------------------------------------------------------
# Institution → S2 affiliation keyword (from 02_resolve_author_ids.py)
# ---------------------------------------------------------------------------
INST_KEYWORDS = {
    "Stanford": "Stanford",
    "Tsinghua FIB": "Tsinghua",
    "Tsinghua SEM": "Tsinghua",
    "Fudan": "Fudan",
    "NUS": "Singapore",
    "RUC": "Renmin",
    "CMU": "Carnegie Mellon",
    "Princeton": "Princeton",
    "UIUC": "Illinois",
    "Duke": "Duke",
    "MIT": "MIT",
    "Georgia Tech / Microsoft / Olin": "Georgia",
    "Oxford": "Oxford",
    "Cambridge": "Cambridge",
    "CUHK / CUHK-Shenzhen": "Chinese University",
    "HKUST / HKUST(GZ)": "Hong Kong University of Science",
    "University of Washington": "Washington",
    "SJTU": "Shanghai Jiao Tong",
    "PKU": "Peking",
    "NTU": "Nanyang",
    "ZJU": "Zhejiang",
    "HKU": "Hong Kong",
}

# ---------------------------------------------------------------------------
# LLM relevance filter prompts (from 05_filter_relevance.py)
# ---------------------------------------------------------------------------
SYSTEM_PROMPT = """\
你是一位社会科学文献筛选助手。你的任务是判断论文是否属于以下核心主题：

"LLM（大语言模型）被用于模拟个体的心理、行为、态度、偏好、人格或决策，
并应用于心理学、社会科学、管理学、经济学、政治学或传播学的实验、调查、
情景任务、博弈或政策评估场景。"

## 判断步骤（按顺序执行）

第一步：论文是否包含社科/心理学实验场景，或研究 AI/LLM 的社会智能？
- 包括：心理学实验、问卷调查、行为经济学博弈、社会偏见测量、舆论/态度研究、政策评估、组织行为实验等。
- 也包括：social learning、social intelligence、社会性行为涌现、多智能体协作/竞争中的个体行为建模。
- 若完全没有上述内容，直接判 D，无需进入第二步。

第二步：LLM 是否模拟了个体而非纯粹的群体/系统？
- "个体模拟"包括：测试单个 LLM 在社科实验中的表现（等同于模拟单个被试）、用 LLM 扮演具体人格/人口属性/角色、用 LLM 预测个体的态度/偏好/决策。
- benchmark 形式本身不影响判断，只要它在测量 LLM 个体的社科相关能力或偏见。

## 相关性等级

- A：论文直接研究 LLM 个体模拟在社科/心理实验中的应用或评估（含合成被试、问卷预测、实验复现）；
     或提出以社科实验作为核心机制的工具/框架（如用经典社科实验测量/控制 agent 的认知偏差、人格、态度）。
- B：论文以社科实验或社会偏见评估为主要场景，LLM 作为个体被测试或模拟，但个体模拟不是唯一贡献；
     或论文研究 AI/LLM agent 的 social learning、social intelligence，涉及个体在多智能体环境中的社会行为建模（合作、竞争、社会性技能习得等）。
- C：方法或平台与个体模拟相关，但社科实验仅作为举例或次要应用，不是核心机制。
- D：以下情况之一即判 D：
  · 没有社科/心理学实验场景（纯 AI 训练、纯工程框架、纯 NLP/CV 任务）；
  · 仅做宏观系统/群体模拟，无个体层面验证或社科理论框架；
  · LLM 只是辅助工具，核心是其他非社科任务。

## 典型边界示例

- 用 LLM 模拟人类反馈来训练模型（如 RLHF 框架）→ D（目的是训练 AI，不是社科实验）
- 用 benchmark 测量 LLM 的社会偏见、跨文化差异、道德判断 → B（有社科实验场景 + 个体 LLM 被测）
- 用 LLM 扮演调查问卷受访者并与真实数据对比 → A
- 用经典社科实验作为核心测量机制来控制/评估 agent 的认知偏差或行为的工具 → A（社科实验是核心，不是举例）
- 多智能体环境中研究 agent 社会性行为（social learning、隐性合作、社会智能涌现）→ B
- 纯粹的 agent 框架论文，没有人类行为、社科实验或社会智能建模 → D

请务必只返回 JSON 对象，不要添加任何解释。\
"""

USER_TEMPLATE = """\
请判断以下论文的相关性，返回一个 JSON 对象：

{{
  "relevance": "A"/"B"/"C"/"D",
  "reason": "一句话说明判断依据（英文或中文均可）"
}}

标题：{title}
摘要：{abstract}
"""

# ---------------------------------------------------------------------------
# Logging setup
# ---------------------------------------------------------------------------
logger = logging.getLogger("daily_update")


def setup_logging():
    LOG_DIR.mkdir(parents=True, exist_ok=True)
    log_file = LOG_DIR / f"update_{date.today().isoformat()}.log"
    fmt = "%(asctime)s %(levelname)s %(message)s"
    logging.basicConfig(
        level=logging.INFO,
        format=fmt,
        handlers=[
            logging.StreamHandler(sys.stdout),
            logging.FileHandler(log_file, encoding="utf-8"),
        ],
    )


# ---------------------------------------------------------------------------
# State management
# ---------------------------------------------------------------------------

def load_or_init_state() -> dict:
    if STATE_FILE.exists():
        state = json.loads(STATE_FILE.read_text(encoding="utf-8"))
        logger.info(f"Loaded state: {len(state.get('authors', {}))} authors tracked")
        return state

    logger.info("state.json not found — initialising from progress files")

    # name → authorId
    id_map: dict[str, str] = {}
    if PROGRESS_IDS.exists():
        for entry in json.loads(PROGRESS_IDS.read_text(encoding="utf-8")):
            aid = entry.get("authorId")
            if aid:
                id_map[entry["name"]] = aid

    # authorName → set of known paperIds
    name_papers: dict[str, set] = {}
    if PROGRESS_RAW.exists():
        for paper in json.loads(PROGRESS_RAW.read_text(encoding="utf-8")):
            pid = paper.get("paperId", "")
            for aname in (paper.get("fetched_for_authors") or []):
                name_papers.setdefault(aname, set()).add(pid)

    authors_state: dict = {}
    for name, aid in id_map.items():
        known = list(name_papers.get(name, set()))
        authors_state[aid] = {
            "name": name,
            "institution": "",
            "known_paper_ids": known,
            "last_checked": None,
        }

    state = {"authors": authors_state, "last_run": None}
    save_state(state)
    logger.info(f"Initialised state with {len(authors_state)} authors")
    return state


def save_state(state: dict):
    state["last_run"] = date.today().isoformat()
    tmp = STATE_FILE.with_suffix(".json.tmp")
    STATE_FILE.parent.mkdir(parents=True, exist_ok=True)
    tmp.write_text(json.dumps(state, ensure_ascii=False, indent=2), encoding="utf-8")
    tmp.rename(STATE_FILE)


# ---------------------------------------------------------------------------
# dedup_key (identical to 04_deduplicate.py)
# ---------------------------------------------------------------------------

def make_dedup_key(paper: dict) -> str:
    ids = paper.get("externalIds") or {}
    if ids.get("DOI"):
        return f"doi:{ids['DOI'].lower()}"
    if ids.get("ArXiv"):
        return f"arxiv:{ids['ArXiv'].lower()}"
    if paper.get("title"):
        norm = re.sub(r"[^\w\s]", "", paper["title"].lower())
        norm = re.sub(r"\s+", " ", norm).strip()
        return f"title:{norm}"
    return f"s2:{paper.get('paperId', '')}"


# ---------------------------------------------------------------------------
# Semantic Scholar helpers
# ---------------------------------------------------------------------------

def s2_get(url: str, params: dict) -> dict:
    for attempt in range(4):
        try:
            resp = requests.get(url, params=params, headers=S2_HEADERS, timeout=20)
            if resp.status_code == 429:
                wait = 60 * (attempt + 1)
                logger.warning(f"S2 rate-limited — sleeping {wait}s")
                time.sleep(wait)
                continue
            resp.raise_for_status()
            return resp.json()
        except requests.exceptions.HTTPError:
            if attempt == 3:
                raise
        except Exception as e:
            if attempt == 3:
                raise
            logger.warning(f"S2 request error ({e}), retrying…")
            time.sleep(5)
    raise RuntimeError("s2_get: max retries exceeded")


def _normalize(s: str) -> str:
    return re.sub(r"\s+", " ", s.lower().strip())


def search_author_s2(name: str, institution: str) -> str | None:
    inst_kw = INST_KEYWORDS.get(institution, "")
    query = f"{name} {inst_kw}".strip() if inst_kw else name
    fields = "authorId,name,affiliations,paperCount"
    params = {"query": query, "fields": fields, "limit": 5}

    data = s2_get(S2_AUTHOR_SEARCH, params).get("data", [])
    if not data and inst_kw:
        params["query"] = name
        data = s2_get(S2_AUTHOR_SEARCH, params).get("data", [])
    if not data:
        logger.warning(f"No S2 results for '{name}'")
        return None

    scored = []
    for c in data:
        if not isinstance(c, dict):
            continue
        affils = []
        for a in (c.get("affiliations") or []):
            affils.append(a.get("name", "") if isinstance(a, dict) else a)
        score = 0
        if inst_kw and any(inst_kw.lower() in af.lower() for af in affils):
            score += 10
        if _normalize(c.get("name", "")) == _normalize(name):
            score += 5
        score += min((c.get("paperCount") or 0) / 100, 3)
        scored.append((score, c))

    scored.sort(key=lambda x: x[0], reverse=True)
    best_score, best = scored[0]
    second_score = scored[1][0] if len(scored) > 1 else 0

    if best_score > second_score + 2:
        aid = best.get("authorId")
        logger.info(f"  Resolved '{name}' → {aid}  ({best.get('name')})")
        return aid

    logger.warning(
        f"Ambiguous S2 match for '{name}' "
        f"(best={best_score:.1f} vs second={second_score:.1f}) — skipping"
    )
    return None


def fetch_author_papers_s2(author_id: str, limit: int = 200) -> list[dict]:
    url = S2_AUTHOR_PAPERS.format(author_id)
    papers: list[dict] = []
    offset = 0
    page_size = min(limit, 100)

    while len(papers) < limit:
        data = s2_get(url, {"fields": S2_FIELDS, "limit": page_size, "offset": offset})
        batch = data.get("data", [])
        papers.extend(batch)
        if len(batch) < page_size or not data.get("next"):
            break
        offset += page_size
        time.sleep(S2_SLEEP)

    return papers[:limit]


# ---------------------------------------------------------------------------
# Relevance filter (inline, same logic as 05_filter_relevance.py)
# ---------------------------------------------------------------------------

def _make_vllm_client() -> OpenAI:
    return OpenAI(base_url=VLLM_BASE_URL, api_key="dummy")


def _call_llm(client: OpenAI, paper: dict) -> dict:
    title = paper.get("title") or "(no title)"
    abstract = paper.get("abstract") or (paper.get("tldr") or {}).get("text") or "(no abstract)"
    user_msg = USER_TEMPLATE.format(title=title, abstract=abstract)

    response = client.chat.completions.create(
        model=VLLM_MODEL,
        max_tokens=38192,
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": user_msg},
        ],
        extra_body={"chat_template_kwargs": {"enable_thinking": True}},
    )
    raw = response.choices[0].message.content.strip()
    matches = list(re.finditer(r"\{[^{}]*\}", raw, re.DOTALL))
    if not matches:
        raise ValueError(f"No JSON in LLM response: {raw[:200]}")
    return json.loads(matches[-1].group())


def filter_relevance_batch(papers: list[dict]) -> list[dict]:
    if not papers:
        return []
    client = _make_vllm_client()
    passed: list[dict] = []
    lock = threading.Lock()

    def _classify(paper):
        return paper, _call_llm(client, paper)

    with ThreadPoolExecutor(max_workers=VLLM_WORKERS) as executor:
        futures = {executor.submit(_classify, p): p for p in papers}
        for future in as_completed(futures):
            paper = futures[future]
            title = paper.get("title", "")[:70]
            try:
                _, judgment = future.result()
            except Exception as e:
                logger.error(f"LLM error [{title}]: {e}")
                continue
            relevance = judgment.get("relevance", "D")
            reason = judgment.get("reason", "")
            logger.info(f"  {relevance}  {title}  |  {reason}")
            if relevance in ("A", "B"):
                enriched = dict(paper)
                enriched["relevance"] = relevance
                enriched["relevance_reason"] = reason
                with lock:
                    passed.append(enriched)

    return passed


# ---------------------------------------------------------------------------
# PDF download (inline, same logic as 06_download_pdfs.py)
# ---------------------------------------------------------------------------

_PDF_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (X11; Linux x86_64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/124.0 Safari/537.36"
    )
}


def _safe_name(title: str) -> str:
    name = re.sub(r"[^\w\s-]", "", title)
    name = re.sub(r"\s+", "_", name.strip())
    return name[:80]


def download_pdf(paper: dict) -> Path | None:
    PDF_DIR.mkdir(parents=True, exist_ok=True)
    arxiv = (paper.get("externalIds") or {}).get("ArXiv", "")
    direct = (paper.get("openAccessPdf") or {}).get("url", "")

    if direct:
        fname = f"{arxiv}.pdf" if arxiv else f"{_safe_name(paper.get('title', 'noname'))}.pdf"
        url = direct
    elif arxiv:
        url = f"https://arxiv.org/pdf/{arxiv}"
        fname = f"{arxiv}.pdf"
    else:
        return None

    dest = PDF_DIR / fname
    if dest.exists() and dest.stat().st_size > 10_000:
        return dest

    try:
        r = requests.get(url, headers=_PDF_HEADERS, timeout=30,
                         allow_redirects=True, stream=True)
        r.raise_for_status()
        ct = r.headers.get("Content-Type", "")
        if "pdf" not in ct and "octet-stream" not in ct:
            logger.warning(f"PDF bad content-type for {fname}: {ct[:60]}")
            return None
        data = b"".join(r.iter_content(chunk_size=65536))
        if len(data) < 10_000:
            logger.warning(f"PDF too small for {fname}: {len(data)} bytes")
            return None
        dest.write_bytes(data)
        logger.info(f"  PDF saved: {fname}")
        return dest
    except Exception as e:
        logger.warning(f"  PDF download failed for {fname}: {e}")
        return None


# ---------------------------------------------------------------------------
# Append new papers to filtered_papers_dedup.json
# ---------------------------------------------------------------------------

def append_to_filtered(new_papers: list[dict]):
    if not new_papers:
        return
    existing: list[dict] = []
    if FILTERED.exists():
        existing = json.loads(FILTERED.read_text(encoding="utf-8"))
    existing.extend(new_papers)
    FILTERED.write_text(json.dumps(existing, ensure_ascii=False, indent=2), encoding="utf-8")
    logger.info(f"Appended {len(new_papers)} papers → filtered_papers_dedup.json (total {len(existing)})")


# ---------------------------------------------------------------------------
# Core per-author logic
# ---------------------------------------------------------------------------

def process_new_author(author: dict, state: dict) -> int:
    name = author["name"]
    institution = author.get("institution", "")
    logger.info(f"=== New author: {name} ({institution}) ===")

    author_id = search_author_s2(name, institution)
    if not author_id:
        logger.warning(f"Could not resolve S2 ID for '{name}' — skipping")
        return 0

    # Avoid duplicate tracking (race condition on re-run)
    if author_id in state["authors"]:
        logger.info(f"  {name} already in state as {author_id}, treating as existing")
        return check_existing_author(author_id, state["authors"][author_id], state)

    time.sleep(S2_SLEEP)
    papers = fetch_author_papers_s2(author_id, limit=200)
    logger.info(f"  Fetched {len(papers)} papers from S2")

    # Dedup against what we already have
    existing_keys: set[str] = set()
    if FILTERED.exists():
        for p in json.loads(FILTERED.read_text(encoding="utf-8")):
            existing_keys.add(p.get("dedup_key", make_dedup_key(p)))

    novel = []
    for p in papers:
        key = make_dedup_key(p)
        if key not in existing_keys:
            p["dedup_key"] = key
            novel.append(p)

    logger.info(f"  {len(novel)} papers not yet in filtered pool")

    if novel:
        relevant = filter_relevance_batch(novel)
        for p in relevant:
            download_pdf(p)
            time.sleep(0.5)
        append_to_filtered(relevant)
        added = len(relevant)
    else:
        added = 0

    all_paper_ids = [p.get("paperId", "") for p in papers if p.get("paperId")]
    state["authors"][author_id] = {
        "name": name,
        "institution": institution,
        "known_paper_ids": all_paper_ids,
        "last_checked": date.today().isoformat(),
    }
    logger.info(f"  Added {added} relevant papers for new author '{name}'")
    return added


def check_existing_author(author_id: str, author_info: dict, state: dict) -> int:
    name = author_info.get("name", author_id)
    logger.info(f"--- Checking existing author: {name} ({author_id}) ---")

    known_ids: set[str] = set(author_info.get("known_paper_ids") or [])

    time.sleep(S2_SLEEP)
    recent = fetch_author_papers_s2(author_id, limit=20)

    novel = [p for p in recent if p.get("paperId") and p["paperId"] not in known_ids]
    logger.info(f"  {len(novel)} new paper(s) since last check")

    # Always mark all recent papers as known and update last_checked
    for p in recent:
        if p.get("paperId"):
            known_ids.add(p["paperId"])
    author_info["known_paper_ids"] = list(known_ids)
    author_info["last_checked"] = date.today().isoformat()

    if not novel:
        return 0

    # Dedup against existing pool
    existing_keys: set[str] = set()
    if FILTERED.exists():
        for p in json.loads(FILTERED.read_text(encoding="utf-8")):
            existing_keys.add(p.get("dedup_key", make_dedup_key(p)))

    truly_novel = []
    for p in novel:
        key = make_dedup_key(p)
        if key not in existing_keys:
            p["dedup_key"] = key
            truly_novel.append(p)

    if not truly_novel:
        logger.info("  All new papers already in filtered pool (other authors)")
        return 0

    relevant = filter_relevance_batch(truly_novel)
    for p in relevant:
        download_pdf(p)
        time.sleep(0.5)
    append_to_filtered(relevant)
    logger.info(f"  Added {len(relevant)} relevant papers for '{name}'")
    return len(relevant)


# ---------------------------------------------------------------------------
# Analysis scripts
# ---------------------------------------------------------------------------

def run_analysis_scripts():
    scripts = [
        "07_extract_research_problems.py",
        "08_extract_theory_models.py",
        "09_extract_algorithms.py",
    ]
    for script in scripts:
        path = ROOT / "scripts" / script
        logger.info(f"Running {script}…")
        result = subprocess.run(
            [sys.executable, "-u", str(path)],
            env={**os.environ, "PYTHONUNBUFFERED": "1"},
            check=False,
        )
        if result.returncode != 0:
            logger.warning(f"{script} exited with code {result.returncode}")


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def parse_args():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--author", metavar="NAME", help="Process only this author by name")
    p.add_argument("--force", action="store_true",
                   help="Re-check even authors already checked today")
    p.add_argument("--no-analysis", dest="no_analysis", action="store_true",
                   help="Skip 07/08/09 analysis scripts")
    return p.parse_args()


def main():
    args = parse_args()
    setup_logging()
    today = date.today().isoformat()

    # Load author list (fall back to progress file if missing)
    if AUTHOR_LIST.exists():
        author_list: list[dict] = json.loads(AUTHOR_LIST.read_text(encoding="utf-8"))
    else:
        fallback = ROOT / "data" / "progress" / "representative_authors.json"
        logger.warning(f"author_list.json not found, using {fallback}")
        author_list = json.loads(fallback.read_text(encoding="utf-8"))

    state = load_or_init_state()
    tracked_names = {info["name"] for info in state["authors"].values()}

    total_added = 0

    # 1. New authors — full pipeline
    new_authors = [a for a in author_list if a["name"] not in tracked_names]
    if new_authors:
        logger.info(f"Found {len(new_authors)} new author(s) to process")
    for author in new_authors:
        if args.author and author["name"] != args.author:
            continue
        n = process_new_author(author, state)
        total_added += n
        save_state(state)  # persist after each author in case of crash

    # 2. Existing authors — incremental check
    for aid, info in list(state["authors"].items()):
        if args.author and info.get("name") != args.author:
            continue
        if not args.force and info.get("last_checked") == today:
            logger.info(f"Skipping {info.get('name')} (already checked today)")
            continue
        n = check_existing_author(aid, info, state)
        total_added += n
        save_state(state)

    # 3. Analysis scripts
    if total_added > 0 and not args.no_analysis:
        logger.info(f"{total_added} new paper(s) added — running analysis scripts")
        run_analysis_scripts()
    elif total_added == 0:
        logger.info("No new papers — skipping analysis scripts")

    # 4. Final state save
    save_state(state)
    pool_size = len(json.loads(FILTERED.read_text(encoding="utf-8"))) if FILTERED.exists() else 0
    logger.info(f"Done. Added {total_added} paper(s). Pool size: {pool_size}")


if __name__ == "__main__":
    main()
