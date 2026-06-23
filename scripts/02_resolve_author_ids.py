"""Step 2: Resolve author IDs with OpenAlex."""
import json
import re
import time
from pathlib import Path
import requests

ROOT = Path(__file__).parent.parent
INPUT = ROOT / "data" / "author_list.json"
OUTPUT = ROOT / "data" / "progress" / "author_ids.json"
API = "https://api.openalex.org/authors"
SLEEP = 0.15

INST_KEYWORDS = {
    "Stanford": "Stanford", "Tsinghua FIB": "Tsinghua", "Tsinghua SEM": "Tsinghua",
    "Fudan": "Fudan", "NUS": "Singapore", "RUC": "Renmin", "CMU": "Carnegie Mellon",
    "Princeton": "Princeton", "UIUC": "Illinois", "Duke": "Duke", "MIT": "MIT",
    "Georgia Tech / Microsoft / Olin": "Georgia", "Oxford": "Oxford", "Cambridge": "Cambridge",
    "CUHK / CUHK-Shenzhen": "Chinese University", "HKUST / HKUST(GZ)": "Hong Kong University of Science",
    "University of Washington": "Washington", "SJTU": "Shanghai Jiao Tong", "PKU": "Peking",
    "NTU": "Nanyang", "ZJU": "Zhejiang", "HKU": "Hong Kong",
}

def norm(s): return re.sub(r"[^a-z0-9]", "", (s or "").lower())

def get_json(params):
    for attempt in range(5):
        r=requests.get(API, params=params, timeout=30)
        if r.status_code == 429:
            time.sleep(2 ** attempt); continue
        r.raise_for_status(); return r.json()
    raise RuntimeError("OpenAlex rate limit retries exhausted")

def institutions(c):
    return sorted({x.get("display_name", "") for x in (c.get("last_known_institutions") or []) if x.get("display_name")})

def topic_bonus(c):
    text = " ".join(
        ((t.get("field") or {}).get("display_name", "") + " " + t.get("display_name", ""))
        for t in (c.get("topics") or [])[:5]
    ).lower()
    return 4 if any(k in text for k in ("computer science", "artificial intelligence", "machine learning", "social science")) else 0

def merge_author_ids(primary, resolved_ids, manual_ids):
    if isinstance(manual_ids, str):
        manual_ids = [manual_ids]
    seen = set()
    ids = []
    for aid in [primary, *(resolved_ids or []), *(manual_ids or [])]:
        if aid and aid not in seen:
            ids.append(aid); seen.add(aid)
    return ids

def resolve(author):
    name=author["name"]; inst=author.get("institution", ""); kw=INST_KEYWORDS.get(inst, inst)
    data=get_json({"search": name, "per-page": 25}).get("results", [])
    scored=[]
    for c in data:
        aff=institutions(c); score=0
        if norm(c.get("display_name")) == norm(name): score += 8
        if any(norm(name) == norm(raw) for raw in (c.get("raw_author_names") or [])): score += 5
        if kw and any(kw.lower() in x.lower() for x in aff): score += 12
        score += topic_bonus(c)
        score += min((c.get("cited_by_count") or 0) / 10000, 2)
        scored.append((score,c,aff))
    scored.sort(key=lambda x:x[0], reverse=True)
    candidates=[{"authorId": c["id"].rsplit("/",1)[-1], "name":c.get("display_name"), "affiliations":aff, "works_count":c.get("works_count"), "score":round(score,2)} for score,c,aff in scored[:5]]
    if not scored: return {"authorId":None,"authorIds":[],"ambiguous":True,"candidates":[]}
    score,best,aff=scored[0]; second=scored[1][0] if len(scored)>1 else -1
    confident = score >= 8 and (score >= 15 or score-second > 2)
    author_id = best["id"].rsplit("/",1)[-1] if confident else None
    return {"authorId":author_id, "authorIds":[author_id] if author_id else [], "source":"openalex", "openalex_name":best.get("display_name"), "ambiguous":not confident, "candidates":candidates}

def main():
    authors=json.loads(INPUT.read_text(encoding="utf-8")); results=[]
    for i,a in enumerate(authors,1):
        print(f"[{i}/{len(authors)}] {a['name']} ({a.get('institution','')})", flush=True)
        try: out=resolve(a)
        except Exception as e: out={"authorId":None,"authorIds":[],"source":"openalex","ambiguous":True,"candidates":[],"note":str(e)}
        out["authorIds"] = merge_author_ids(out.get("authorId"), out.get("authorIds"), a.get("authorIds") or a.get("extraAuthorIds"))
        if not out.get("authorId") and out["authorIds"]:
            out["authorId"] = out["authorIds"][0]
        results.append({**a,**out})
        print(f"  -> {out.get('authorId')} ambiguous={out.get('ambiguous')}", flush=True)
        time.sleep(SLEEP)
    OUTPUT.parent.mkdir(parents=True,exist_ok=True); OUTPUT.write_text(json.dumps(results,ensure_ascii=False,indent=2),encoding="utf-8")
    print(f"Done: resolved={sum(bool(x.get('authorId')) for x in results)} ambiguous={sum(bool(x.get('ambiguous')) for x in results)}")
if __name__ == "__main__": main()
