# 每日增量更新流程设计

## 1. 目标

在已有论文池（68 篇已分析）的基础上，每天自动检查：

1. **新论文**：已在列表中的作者是否发表了新论文，若相关则补充入库并完成三项分析；
2. **新作者**：`author_list.json` 中是否新增了作者，若有则对该作者完整跑一遍 Steps 2–9。

作者名单（`author_list.json`）由用户离线维护，本流程只读不写。

---

## 2. 部署架构：两机分离

网站内容（HTML）是纯静态文件，不需要任何后端计算。因此将**计算**和**展示**分离到两台机器上：

```
┌─────────────────────────────────────────┐        rsync        ┌─────────────────────────────┐
│         本地 GPU 服务器（计算侧）         │ ─────────────────▶  │     公网 VPS（展示侧）        │
│                                         │   仅推送 HTML 文件   │                             │
│  - daily_update.py（每天凌晨定时跑）     │                     │  - nginx 静态文件服务         │
│  - 本地 vLLM：Step 5 相关性过滤（免费）  │                     │  - 对外暴露 80/443 端口       │
│  - DeepSeek API：Steps 7/8/9 分析       │                     │  - 不做任何计算               │
│  - 发飞书 Webhook / 邮件通知             │                     │  - $5/月 1核1G VPS 即可      │
└─────────────────────────────────────────┘                     └─────────────────────────────┘
```

**为什么这样分离**：

| 问题 | 解法 |
|------|------|
| 本地服务器无公网 IP | 只推送静态文件到公网 VPS，计算留本地 |
| 公网 VPS 无 GPU | VPS 只跑 nginx，不做任何 LLM 调用 |
| Step 5 依赖本地 vLLM | 计算全程在本地服务器，模型不动 |
| 费用 | VPS 仅需最低配；API 日增量费用 < $0.05/天 |

---

## 3. 更新流程总览

```
每天凌晨 2 点，本地服务器运行 daily_update.py
         │
         ▼
读取 data/author_list.json（用户离线维护）
         │
         ▼
读取 data/state.json（上次运行状态）
         │
    ┌────┴────────────────────────────────────┐
    │ 检测新作者                               │
    │ （在 author_list 但不在 state.authors）  │
    └────┬────────────────────────────────────┘
         │ 有新作者
         ▼
  [全量流程] Steps 2→3→4→5→6→7→8→9
  为该作者从零抓取论文，过滤、下载、分析
         │
    ┌────┴────────────────────────────────────┐
    │ 检测已有作者的新论文                     │
    │ （对每位已追踪作者查询近期新论文）        │
    └────┬────────────────────────────────────┘
         │ 有新论文
         ▼
  相关性过滤（Step 5，调用本地 vLLM）
         │ 通过 A/B 级
         ▼
  下载 PDF（Step 6 逻辑）
         │
         ▼
  三项分析（Steps 7/8/9，调用 DeepSeek API，append 到 JSON）
         │
         ▼
更新 data/state.json
重新生成三个 HTML
         │
         ▼
  rsync HTML 文件 → 公网 VPS
         │
         ▼
  发送飞书 / 邮件通知（含本次更新摘要）
```

---

## 4. 数据文件结构

### 3.1 输入（只读）

```
data/author_list.json          # 用户离线维护，每次启动时读取
```

格式与现有 `representative_authors.json` 相同：

```json
[
  { "name": "Joon Sung Park",   "institution": "Stanford" },
  { "name": "Christopher Bail", "institution": "Duke" }
]
```

### 3.2 状态文件（读写）

```
data/state.json
```

```json
{
  "last_run": "2026-06-03",
  "authors": {
    "2109220988": {
      "name": "Joon Sung Park",
      "institution": "Stanford",
      "last_checked": "2026-06-03",
      "known_paper_ids": ["abc123", "def456", "..."]
    }
  }
}
```

字段说明：

| 字段 | 说明 |
|------|------|
| `last_run` | 上次成功运行的日期（ISO 格式） |
| `authors[authorId].known_paper_ids` | 已见过的所有 Semantic Scholar `paperId`，无论是否相关 |
| `authors[authorId].last_checked` | 该作者上次查询日期 |

**设计决策**：`known_paper_ids` 存储所有已见论文（含不相关的），避免重复请求 LLM 过滤同一篇论文。

### 3.3 主数据文件（append-only）

| 文件 | 说明 |
|------|------|
| `data/filtered_papers_dedup.json` | 相关论文主表，新论文 append 进去 |
| `data/research_problems.json` | Step 7 输出，append |
| `data/theory_models.json` | Step 8 输出，append |
| `data/algorithms.json` | Step 9 输出，append |

各分析脚本已实现 `dedup_key` 去重跳过逻辑，天然支持 append。

---

## 5. 脚本设计

### 5.1 入口脚本

```
scripts/daily_update.py
```

主逻辑（顺序执行，不并发作者间）：

```python
def main():
    author_list = load_author_list()          # data/author_list.json
    state       = load_state()                # data/state.json

    # ── 1. 检测新作者 ─────────────────────────────────────────────
    new_authors = detect_new_authors(author_list, state)
    for author in new_authors:
        run_full_pipeline(author, state)      # Steps 2→9
        update_state(state, author)

    # ── 2. 检测已有作者的新论文 ───────────────────────────────────
    for author_id, author_info in state["authors"].items():
        new_papers = fetch_new_papers(author_id, author_info)
        if not new_papers:
            continue
        relevant   = filter_relevance(new_papers)
        if not relevant:
            mark_seen(state, author_id, new_papers)
            continue
        downloaded = download_pdfs(relevant)
        run_analysis(downloaded)              # Steps 7/8/9 各自 append
        mark_seen(state, author_id, new_papers)

    # ── 3. 收尾 ───────────────────────────────────────────────────
    save_state(state)
    regenerate_htmls()
    sync_to_vps()             # rsync HTML → 公网 VPS
    send_notification(report) # 飞书 Webhook + 邮件
```

### 5.2 运行脚本

```
scripts/run_daily_update.sh
```

```bash
#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_DIR="$(dirname "$SCRIPT_DIR")"
cd "$PROJECT_DIR"

unset ALL_PROXY 2>/dev/null || true
export HTTP_PROXY=http://127.0.0.1:23380
export HTTPS_PROXY=http://127.0.0.1:23380
export http_proxy=http://127.0.0.1:23380
export https_proxy=http://127.0.0.1:23380
export NO_PROXY=localhost,127.0.0.1
export PYTHONUNBUFFERED=1

python3 -u scripts/daily_update.py "$@"
```

---

## 6. 各模块详细设计

### 6.1 新作者检测

```python
def detect_new_authors(author_list, state):
    tracked_names = {info["name"] for info in state["authors"].values()}
    return [a for a in author_list if a["name"] not in tracked_names]
```

**注意**：以 `name` 为匹配键（与用户维护方式一致），而非 `authorId`（新作者初始没有 ID）。

### 6.2 新作者全量流程（run_full_pipeline）

复用现有脚本逻辑，顺序调用：

```
1. resolve_author_id(author)        # 复用 02_resolve_author_ids 逻辑
2. fetch_author_papers(author_id)   # 复用 03_fetch_author_papers 逻辑
3. deduplicate_and_merge()          # 与现有论文池合并去重
4. filter_relevance(new_papers)     # 复用 05_filter_relevance 逻辑
5. download_pdfs(relevant)          # 复用 06_download_pdfs 逻辑
6. run_step7/8/9(relevant)          # append 到现有三个 JSON
```

所有已见 `paperId` 写入 `state.authors[new_id].known_paper_ids`。

### 6.3 已有作者新论文检测（fetch_new_papers）

```
GET https://api.semanticscholar.org/graph/v1/author/{authorId}/papers
    ?fields=paperId,title,year,publicationDate,abstract,
            citationCount,externalIds,authors,tldr,openAccessPdf
    &limit=20
    &sort=publicationDate:desc
```

只取最新 20 篇（对日常更新已足够），过滤掉 `known_paper_ids` 中已有的，剩余即为新论文。

**为什么不用日期过滤**：Semantic Scholar 的 `publicationDate` 字段有延迟入库的情况，取最新 20 篇并用 `known_paper_ids` 去重更可靠。

### 6.4 相关性过滤（复用 Step 5）

与现有 `05_filter_relevance.py` 完全相同的 prompt 和判断逻辑，在 `daily_update.py` 内以函数形式调用（不重复文件）。

只有 `relevance == "A"` 或 `"B"` 的论文进入后续流程。

过滤结果（含不相关的）全部写入 `state.known_paper_ids`，避免下次重复过滤。

### 6.5 PDF 下载

复用 `06_download_pdfs.py` 逻辑：
- 优先 `openAccessPdf.url`
- 其次 `arxiv.org/pdf/{arxiv_id}`
- 失败则记录警告，跳过后续分析步骤（Step 7/8/9 遇到无 PDF 的论文也会自动跳过）

### 6.6 三项分析（append 模式）

直接调用现有三个脚本（或其核心函数），它们已经实现：
- 读取 `filtered_papers_dedup.json` 确定待处理论文
- 用 `dedup_key` 跳过已在输出 JSON 中的论文
- 结果 append 写入输出 JSON

**因此只需**：
1. 将新论文 append 到 `filtered_papers_dedup.json`
2. 触发 `08_extract_theory_models.py` 和 `09_extract_algorithms.py`（它们会自动只处理新增的）

Step 7（research_problems）同理。

### 6.7 HTML 重新生成

运行结束后调用三个 HTML 生成脚本（或内联生成逻辑），更新：
- `data/research_problems.html`
- `data/theory_models.html`
- `data/algorithms.html`

`survey_overview.html` 使用 iframe，无需重新生成。

### 6.8 rsync 同步到公网 VPS

```python
def sync_to_vps():
    """将最新 HTML 文件推送到公网 VPS，供外网访问。"""
    import subprocess
    html_files = [
        "data/research_problems.html",
        "data/theory_models.html",
        "data/algorithms.html",
        "data/survey_overview.html",
    ]
    # VPS 连接信息从 .env 或环境变量读取
    vps_user = os.environ.get("VPS_USER", "ubuntu")
    vps_host = os.environ.get("VPS_HOST", "")
    vps_path = os.environ.get("VPS_PATH", "/var/www/survey/")

    if not vps_host:
        log("VPS_HOST not set, skipping sync")
        return

    cmd = ["rsync", "-az", "--no-perms"] + html_files + [f"{vps_user}@{vps_host}:{vps_path}"]
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        log(f"rsync failed: {result.stderr}")
    else:
        log(f"rsync OK → {vps_host}:{vps_path}")
```

**前提配置**：
1. 本地服务器生成 SSH 密钥对：`ssh-keygen -t ed25519 -f ~/.ssh/vps_survey`
2. 公钥写入 VPS 的 `~/.ssh/authorized_keys`
3. `~/.ssh/config` 中配置别名，固定使用该密钥（避免交互式密码）
4. VPS 上 nginx 配置：

```nginx
server {
    listen 80;
    server_name your-domain.com;
    root /var/www/survey;
    index survey_overview.html;
    location / {
        try_files $uri $uri/ =404;
    }
}
```

### 6.9 通知模块（飞书 Webhook + 邮件）

通知在 `daily_update.py` 末尾发送，内容包含本次运行摘要。

#### 飞书 Webhook

飞书机器人 Webhook 是一个 HTTPS POST 接口，无需 SDK，直接调用：

```python
def send_feishu(webhook_url: str, report: dict):
    """
    report 结构：
    {
        "new_authors": ["张三"],
        "new_papers_total": 5,
        "new_papers_relevant": 2,
        "papers_added": [
            {"title": "...", "author": "...", "relevance": "A"}
        ],
        "errors": [],
        "total_pool_size": 70,
        "run_date": "2026-06-04"
    }
    """
    if report["new_papers_relevant"] == 0 and not report["new_authors"]:
        # 没有新内容，发简短消息
        text = f"📄 {report['run_date']} 论文池更新：无新论文入库（已检查全部作者）"
    else:
        lines = [f"📄 **{report['run_date']} 论文池更新**"]
        if report["new_authors"]:
            lines.append(f"🆕 新增作者：{', '.join(report['new_authors'])}")
        if report["new_papers_relevant"]:
            lines.append(f"✅ 新入库论文：{report['new_papers_relevant']} 篇")
            for p in report["papers_added"]:
                lines.append(f"  • [{p['relevance']}] {p['title']}（{p['author']}）")
        if report["errors"]:
            lines.append(f"⚠️ 错误：{len(report['errors'])} 条，详见日志")
        lines.append(f"📊 论文池总量：{report['total_pool_size']} 篇")
        text = "\n".join(lines)

    payload = {
        "msg_type": "text",
        "content": {"text": text}
    }
    import httpx
    resp = httpx.post(webhook_url, json=payload, timeout=10)
    resp.raise_for_status()
```

飞书 Webhook URL 从 `.env` 或环境变量 `FEISHU_WEBHOOK` 读取。

#### 邮件通知（SMTP）

```python
def send_email(report: dict):
    import smtplib
    from email.mime.text import MIMEText

    smtp_host   = os.environ.get("SMTP_HOST", "smtp.gmail.com")
    smtp_port   = int(os.environ.get("SMTP_PORT", "587"))
    smtp_user   = os.environ.get("SMTP_USER", "")
    smtp_pass   = os.environ.get("SMTP_PASS", "")
    email_to    = os.environ.get("NOTIFY_EMAIL", "")

    if not (smtp_user and email_to):
        return

    subject = f"[论文池] {report['run_date']} 更新：+{report['new_papers_relevant']} 篇"
    body = build_email_body(report)   # 与飞书内容相同的纯文本版

    msg = MIMEText(body, "plain", "utf-8")
    msg["Subject"] = subject
    msg["From"]    = smtp_user
    msg["To"]      = email_to

    with smtplib.SMTP(smtp_host, smtp_port) as s:
        s.starttls()
        s.login(smtp_user, smtp_pass)
        s.send_message(msg)
```

#### 通知策略

| 场景 | 发送内容 |
|------|---------|
| 有新相关论文入库 | 飞书 + 邮件，含论文列表 |
| 无新论文（日常运行） | 仅飞书，一行简短消息 |
| 有新作者加入并处理完成 | 飞书 + 邮件，含作者名和论文数 |
| 运行出现错误 | 飞书 + 邮件，含错误摘要，提示查看日志 |

---

## 7. 状态初始化

首次运行（`state.json` 不存在）时，需从现有数据构建初始状态：

```python
def init_state_from_existing():
    """
    从现有 author_ids.json 和 filtered_papers_dedup.json 构建初始 state.json，
    将已有所有论文标记为 known，避免重复处理。
    """
    author_ids = load_json("data/author_ids.json")
    existing_papers = load_json("data/filtered_papers_dedup.json")
    raw_papers = load_json("data/raw_papers.json")   # 含不相关的

    # known_paper_ids = 所有原始抓取的 paperId（含不相关）
    known_ids_per_author = group_papers_by_author(raw_papers)

    state = {
        "last_run": today(),
        "authors": {
            a["authorId"]: {
                "name": a["name"],
                "institution": a["institution"],
                "last_checked": today(),
                "known_paper_ids": known_ids_per_author.get(a["authorId"], [])
            }
            for a in author_ids if a.get("authorId")
        }
    }
    save_state(state)
```

此函数只在 `state.json` 不存在时运行一次。

---

## 8. 错误处理与日志

### 8.1 运行日志

每次运行写入 `data/logs/update_YYYY-MM-DD.log`：

```
[2026-06-04 02:00:01] === Daily Update Start ===
[2026-06-04 02:00:02] Loaded 67 tracked authors, 1 new author detected
[2026-06-04 02:00:05] New author: Joon Sung Park (new full pipeline)
[2026-06-04 02:05:12] Checked 66 existing authors
[2026-06-04 02:05:30] New papers found: 3 (2 relevant, 1 filtered out)
[2026-06-04 02:06:45] PDFs downloaded: 2/2
[2026-06-04 02:08:33] Analysis complete: +2 papers added
[2026-06-04 02:08:34] HTML regenerated
[2026-06-04 02:08:34] === Done. Total papers in pool: 70 ===
```

### 8.2 失败恢复

- Semantic Scholar API 超时/限流：单个作者重试 2 次（间隔 60s），失败则跳过该作者，`last_checked` 不更新（下次运行补检）
- DeepSeek API 错误：同现有脚本逻辑，写 `error` 字段，下次运行时会自动重试（已有 `dedup_key` 跳过机制排除成功条目）
- `state.json` 写入失败：写入临时文件 `state.json.tmp` 后 rename，保证原子性

---

## 9. 调度方式

### 9.1 系统 cron（推荐）

```bash
# 每天凌晨 2 点运行
0 2 * * * cd /inspire/hdd/project/socialsimulation/czxs253130416/Individual_Simulation/is_for_ss_survey && bash scripts/run_daily_update.sh >> data/logs/cron.log 2>&1
```

### 9.2 手动触发

```bash
bash scripts/run_daily_update.sh
```

支持可选参数：

```bash
# 只检查某一位作者（调试用）
bash scripts/run_daily_update.sh --author "Joon Sung Park"

# 跳过 HTML 重新生成（API 调用调试时）
bash scripts/run_daily_update.sh --no-html

# 强制对所有作者重新检查（忽略 last_checked）
bash scripts/run_daily_update.sh --force
```

---

## 10. 文件总览

```
scripts/
  daily_update.py               # 主入口（新增）
  run_daily_update.sh           # bash 包装（新增）
  01_build_author_list.py       # 现有（不变）
  02_resolve_author_ids.py      # 现有（不变，逻辑复用）
  03_fetch_author_papers.py     # 现有（不变，逻辑复用）
  04_deduplicate.py             # 现有（不变）
  05_filter_relevance.py        # 现有（不变，逻辑复用）
  06_download_pdfs.py           # 现有（不变，逻辑复用）
  07_extract_research_problems.py  # 现有（不变，append 模式）
  08_extract_theory_models.py      # 现有（不变，append 模式）
  09_extract_algorithms.py         # 现有（不变，append 模式）

data/
  author_list.json              # 用户离线维护（只读输入）
  state.json                    # 增量状态（新增，由 daily_update.py 维护）
  logs/                         # 运行日志目录（新增）
    update_YYYY-MM-DD.log
    cron.log
  filtered_papers_dedup.json    # append-only（现有）
  research_problems.json        # append-only（现有）
  theory_models.json            # append-only（现有）
  algorithms.json               # append-only（现有）
```

---

## 11. 环境变量配置

所有运行时参数通过环境变量或 `.env` 文件注入，不硬编码：

| 变量 | 说明 | 示例 |
|------|------|------|
| `VPS_USER` | VPS SSH 用户名 | `ubuntu` |
| `VPS_HOST` | VPS IP 或域名 | `1.2.3.4` |
| `VPS_PATH` | VPS 上 HTML 目录 | `/var/www/survey/` |
| `FEISHU_WEBHOOK` | 飞书机器人 Webhook URL | `https://open.feishu.cn/open-apis/bot/v2/hook/xxx` |
| `NOTIFY_EMAIL` | 接收通知的邮箱 | `simon.duan.feiyu@gmail.com` |
| `SMTP_HOST` | SMTP 服务器 | `smtp.gmail.com` |
| `SMTP_PORT` | SMTP 端口 | `587` |
| `SMTP_USER` | SMTP 登录账户 | `xxx@gmail.com` |
| `SMTP_PASS` | SMTP 密码/应用密码 | `xxxx xxxx xxxx xxxx` |

**注意**：飞书和邮件均为可选——两者都不配置时跳过通知，不报错。

---

## 12. 关键设计决策汇总

| 决策 | 原因 |
|------|------|
| 计算与展示两机分离 | 本地服务器无公网 IP；VPS 只需 nginx，不需 GPU |
| Step 5 仍用本地 vLLM | 过滤质量高，且计算留本地无需迁移 |
| rsync 仅推 HTML 文件 | PDF 和 JSON 不对外暴露，减少传输量和安全风险 |
| 飞书/邮件均可选 | 两者都不配置时静默运行，不影响核心流程 |
| `known_paper_ids` 存所有已见（含不相关） | 避免对同一篇论文重复调用相关性 LLM |
| 取最新 20 篇而非按日期过滤 | Semantic Scholar 入库有延迟，日期过滤会漏论文 |
| 新作者全量跑 Steps 2→9 而非只跑增量 | 新作者的历史论文也可能相关，不能只看新论文 |
| 现有 Steps 7/8/9 脚本不修改 | 它们已支持 dedup_key 跳过，append 模式天然兼容 |
| state.json 原子写入（tmp → rename） | 防止运行中断导致状态损坏 |
| 日志按日期分文件 | 方便回溯某天的运行结果，不会无限膨胀 |
