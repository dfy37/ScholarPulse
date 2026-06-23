# 论文池构造流程：LLM 个体模拟在心理学/社会科学实验中的应用

## 1. 调研目标

本论文池服务于后续综合主题汇报，核心问题是：

> LLM-based individual simulation 如何被用于心理学和社会科学实验？

这里的 individual simulation 指：用 LLM 或 LLM agent 模拟具体个体、被试、受访者、决策者、经济主体、政治行为者、人格画像或态度/信念主体，并在心理学、社会科学、管理学、经济学、政治学、传播学等实验或调查场景中进行应用、评估或方法改进。

论文池不是泛泛收集 LLM agents、ABM、society simulation 或 multi-agent systems。只有当论文明确涉及"个体层面的心理/行为/态度/偏好/人格/决策模拟"，并且与心理学或社会科学实验、调查、情景任务、博弈、政策/舆论评估等场景相关时，才纳入核心候选。

## 2. 研究范围限定

### 2.1 优先纳入

优先纳入以下类型论文：

- Synthetic participants / silicon subjects / simulated respondents。
- LLM 复现心理学、管理学、经济学、政治学、传播学实验。
- LLM 预测调查问卷、public opinion、treatment effects 或 survey responses。
- 基于真实个体访谈、人口属性、社交媒体痕迹、历史行为数据构建 generative agents。
- LLM 模拟个体人格、价值观、信念、偏好、态度、身份、情绪或决策风格。
- LLM 作为实验被试、访谈对象、受访者、经济主体、政治决策者、组织成员。
- 评估 LLM 个体模拟的真实性、一致性、稳定性、偏差、跨文化差异、可重复性、伦理风险。
- 讨论个体模拟所需的心理学或社会学理论模型，例如 Big Five、Theory of Mind、BDI、social identity、attitude theory、value theory、cognitive architecture 等。
- 提出面向个体模拟的技术方法，例如 persona prompting、interview-based agent construction、memory、RAG、multi-agent interaction、fine-tuning、representation editing、steering vector、LoRA、MoE 等。

### 2.2 排除或降权

以下论文原则上不进入核心 top-20，除非它们明确对个体模拟有直接贡献：

- 单纯做宏观 society simulation，但没有个体心理/行为建模或 individual-level validation。
- 单纯做 ABM、城市模拟、交通模拟、经济系统模拟，但个体只是规则节点或匿名 agent。
- 纯 LLM agent architecture、tool use、planning、software engineering agent，没有心理学/社会科学实验应用。
- 纯 multi-agent benchmark，没有 human-subject / survey / social science experiment 关联。
- 纯社交网络传播、舆情扩散或 misinformation diffusion，但没有个体态度、信念、行为验证。
- 纯机器人、embodied agent 或虚拟角色生成，除非明确用于心理/社会实验中的个体行为模拟。
- 只讨论 AI safety / alignment，但不涉及模拟人类个体行为或社会科学实验。

## 3. 检索对象

不做主题检索，只以以下代表人物为入口，拉取其名下全部论文后再做相关性过滤。

- Stanford：Joon Sung Park, Michael Bernstein, Percy Liang, Robb Willer。
- Tsinghua FIB：Yong Li, Chen Gao, Fengli Xu, Nian Li, Xiaochong Lan。
- Tsinghua SEM：Li Ning, Ziyan Cui, Huaikang Zhou。
- Fudan：Zhongyu Wei, Xuanjing Huang, Libo Wu, Baohua Zhou, Shiping Tang。
- NUS：Atreyi Kankanhalli, Dandan Qiao。
- RUC：Xu Chen, Wenbing Huang。
- CMU：Maarten Sap, Tongshuang Sherry Wu, Hao Zhu, Anita Woolley, Motahhare Eslami, Hoda Heidari, Sarah Fox。
- Princeton：Tom Griffiths。
- UIUC：Jiaxuan You。
- Duke：Christopher A. Bail。
- MIT：Jacob Andreas, Marzyeh Ghassemi, John J. Horton, Hang Jiang, Xiajie Zhang, Cynthia Breazeal, Deb Roy, Jad Kabbara。
- Georgia Tech / Microsoft / Olin：Rosa I. Arriaga, Adam Tauman Kalai, Gati Aher。
- Oxford：Michael Wooldridge。
- Cambridge：David Stillwell, Luning Sun, Gregory Serapio-Garcia, Malte Dewies, Lucia A. Reisch。
- CUHK / CUHK-Shenzhen：Chenhao Ma, Zhongxiang Dai, Jingqi Wang, Jiaxu Zhou, Jen-tse Huang。
- HKUST / HKUST(GZ)：Yike Guo, Yuwei Yan。
- University of Washington：Aylin Caliskan, Tadayoshi Kohno, Chirag Shah, Natasha Jaques。
- SJTU：Chen Qian, Gongshen Liu, Zhuosheng Zhang, Tianjie Ju, Weijian Zhang。
- PKU：Song-Chun Zhu, Xun Pang, Yaodong Yang。
- NTU：Stefano V. Albrecht, Dacheng Tao, Yiming Li, Lin Qiu。
- ZJU：Ningyu Zhang, Huajun Chen, Jintian Zhang, Xin Xu。
- HKU：Xiachong Feng, Lingpeng Kong。

## 4. 自动化抓取流程

整体流程分五步，全部落地在 `survey/` 目录下的子目录 `data/` 和 `scripts/`。

```
data/
  representative_authors.json     # Step 1 输出
  author_ids.json                  # Step 2 输出
  raw_papers.json                  # Step 3 输出
  deduplicated_papers.json         # Step 4 输出
  filtered_papers.json             # Step 5 输出（最终交付）

scripts/
  01_build_author_list.py          # Step 1
  02_resolve_author_ids.py         # Step 2
  03_fetch_author_papers.py        # Step 3
  04_deduplicate.py                # Step 4
  05_filter_relevance.py           # Step 5
```

---

### Step 1：构建代表人物列表

**方式**：人工整理，运行 `scripts/01_build_author_list.py` 从第 3 节的文本中生成结构化 JSON。

**输出格式** `data/representative_authors.json`：

```json
[
  {
    "name": "Joon Sung Park",
    "institution": "Stanford"
  },
  {
    "name": "Christopher A. Bail",
    "institution": "Duke"
  }
]
```

---

### Step 2：解析 Semantic Scholar 作者 ID

**脚本**：`scripts/02_resolve_author_ids.py`

**接口**：Semantic Scholar Author Search API

```
GET https://api.semanticscholar.org/graph/v1/author/search
    ?query=<author_name>
    &fields=authorId,name,affiliations,paperCount,citationCount
```

**逻辑**：
1. 遍历 `representative_authors.json`，对每个 `name` 调用接口；
2. 取返回结果的前 3 条候选，按以下规则自动选择最优匹配：
   - institution 字段与已知机构名有字符串重叠的优先；
   - paperCount 最高的次优先；
3. 自动选择置信度低的（无 institution 信息、多个候选分数相近）标记 `"ambiguous": true`，供人工确认；
4. 对标记 `ambiguous` 的作者，脚本在 console 输出候选列表，允许手动在 JSON 中修正 `authorId`。

**输出格式** `data/author_ids.json`：

```json
[
  {
    "name": "Joon Sung Park",
    "institution": "Stanford",
    "priority": "A",
    "authorId": "2109220988",
    "s2_name": "Joon Sung Park",
    "ambiguous": false
  },
  {
    "name": "Xu Chen",
    "institution": "RUC",
    "priority": "A",
    "authorId": null,
    "ambiguous": true,
    "candidates": [
      {"authorId": "xxx", "name": "Xu Chen", "affiliations": ["Renmin University"]},
      {"authorId": "yyy", "name": "Xu Chen", "affiliations": ["University of ..."]},
      {"authorId": "zzz", "name": "Xu Chen", "affiliations": []}
    ]
  }
]
```

**注意**：
- Semantic Scholar API 免费使用无需 key，但有 rate limit（约 100 req/5min）；脚本中加 `time.sleep(1)` 避免触发限制。
- 如有 API key（`S2_API_KEY` 环境变量），速率可提升至 1 req/s。

---

### Step 3：按作者抓取候选论文（两路并行）

直接抓取某位作者的全部论文不现实（部分作者有几百篇）。因此对每位作者分两路各取前 50 篇，合并后形成每人约 100 篇的候选集。

**脚本**：`scripts/03_fetch_author_papers.py`

**接口**：Semantic Scholar Author Papers API，通过 `sort` 参数控制排序。

**路线 A：引用最高的 50 篇**

```
GET https://api.semanticscholar.org/graph/v1/author/{authorId}/papers
    ?fields=paperId,title,year,venue,publicationDate,abstract,
            citationCount,externalIds,authors,tldr
    &limit=50
    &sort=citationCount:desc
```

**路线 B：最新发表的 50 篇**

```
GET https://api.semanticscholar.org/graph/v1/author/{authorId}/papers
    ?fields=paperId,title,year,venue,publicationDate,abstract,
            citationCount,externalIds,authors,tldr
    &limit=50
    &sort=publicationDate:desc
```

**逻辑**：
1. 读取 `author_ids.json`，跳过 `authorId == null` 的条目（需先人工补全 Step 2 的 ambiguous 项）；
2. 对每位作者依次发起路线 A 和路线 B 两次请求；
3. 每篇论文记录 `fetched_for_authors` 字段（同一篇出现在多位作者名下时合并）；
4. 全部写入 `data/raw_papers.json`（含重复，去重在 Step 4 处理）。

**规模估算**：约 65 位作者 × 100 篇 = 6500 条原始记录，去重后预计 2000–4000 篇。

**输出格式** `data/raw_papers.json`（数组，每条一篇论文）：

```json
[
  {
    "paperId": "abc123",
    "title": "Generative Agents: Interactive Simulacra of Human Behavior",
    "year": 2023,
    "venue": "UIST",
    "publicationDate": "2023-10-22",
    "abstract": "...",
    "citationCount": 2100,
    "externalIds": {"DOI": "...", "ArXiv": "2304.03442"},
    "authors": [{"authorId": "...", "name": "Joon Sung Park"}, ...],
    "tldr": {"text": "..."},
    "fetched_for_authors": ["Joon Sung Park", "Michael Bernstein"]
  }
]
```

---

### Step 4：去重与规范化

**脚本**：`scripts/04_deduplicate.py`

**逻辑**：
1. 优先用 `externalIds.DOI` 去重；
2. DOI 缺失时用 `externalIds.ArXiv` 去重；
3. 两者都缺失时，用 title 归一化后（小写、去标点）做字符串完全匹配去重；
4. 同一论文多个来源作者合并到 `fetched_for_authors` 列表；
5. 保留 `citationCount` 最高的版本（arXiv 版通常低于正式发表版）。

**输出**：`data/deduplicated_papers.json`，格式与 `raw_papers.json` 相同但已去重，新增字段 `dedup_key`。

---

### Step 5：相关性过滤（LLM API）

**脚本**：`scripts/05_filter_relevance.py`

**方式**：对每篇论文的 `title + abstract`（或 `title + tldr` 如无 abstract）调用 LLM API 做分类判断。

**模型**：默认使用 `claude-haiku-4-5-20251001`（快、便宜），可通过环境变量 `FILTER_MODEL` 覆盖。需要设置 `ANTHROPIC_API_KEY`。

**Prompt 设计**：

```
你是一位社会科学文献筛选助手。请根据以下论文的标题和摘要，判断它是否属于
"LLM 用于个体心理/行为/态度/偏好/人格/决策模拟，并应用于心理学或社会科学
实验、调查、情景任务、博弈或政策评估场景"。

标题：{title}
摘要：{abstract}

请用 JSON 格式返回：
{
  "individual_level": true/false,     // 是否明确模拟个体
  "social_science_context": true/false, // 是否有心理/社科实验场景
  "llm_based": true/false,            // 是否以 LLM 为核心
  "relevance": "A"/"B"/"C"/"D",       // A=直接相关 B=方法相关 C=周边 D=无关
  "reason": "一句话说明判断依据"
}
```

**逻辑**：
1. 批量调用，建议 batch size 50，每 batch 之间 sleep 避免 rate limit；
2. 无 abstract 也无 tldr 的论文，仅凭 title 判断，在 `reason` 中注明；
3. `relevance` 为 C 或 D，或三个二值标签任一为 false 的论文，直接丢弃；
4. 只有通过筛选的 A/B 级论文写入 `data/filtered_papers.json`，在原字段基础上新增 `relevance`、`relevance_reason`。

**`filtered_papers.json` 即为最终交付**。

---

## 5. 相关性等级说明

| 等级 | 含义 |
|------|------|
| A | 直接研究 LLM 个体模拟在心理学/社会科学实验中的应用或评估 |
| B | 研究 LLM 个体/群体 agent 行为模拟，并有明确社会科学解释或实验验证 |
| C | 方法、平台或理论相关，但个体模拟/社科实验不是主任务 |
| D | 泛 agent / ABM / social simulation，个体建模不足，原则上排除 |

---

## 6. 标签体系

每篇论文（A/B 级）需要在后续人工整理阶段标注以下标签，供主题汇报使用。

### 6.1 Research problem / bottleneck

`accuracy` / `validity` / `individual_consistency` / `demographic_bias` / `cultural_bias` / `political_bias` / `personality_bias` / `over-alignment` / `sycophancy` / `effect_size_inflation` / `replication_failure` / `distribution_shift` / `stability` / `controllability` / `privacy_ethics` / `human_replacement_risk`

### 6.2 Theory model

`Big_Five` / `Theory_of_Mind` / `BDI` / `social_identity` / `attitude_theory` / `value_belief_norm` / `Maslow` / `planned_behavior` / `cognitive_architecture` / `personality_psychology` / `behavioral_economics` / `political_psychology` / `organizational_behavior` / `social_learning` / `opinion_dynamics`

### 6.3 Algorithm / method

`persona_prompting` / `role_prompting` / `demographic_conditioning` / `interview_based_agent` / `memory` / `reflection` / `planning` / `RAG` / `multi_agent_interaction` / `environment_simulation` / `survey_prompting` / `scenario_prompting` / `fine_tuning` / `LoRA` / `representation_editing` / `steering_vector` / `MoE` / `RL` / `calibration` / `validation` / `benchmarking`

---

## 7. 后续主题汇报的使用方式

论文池构造完成后，反向组织三个汇报部分。

### 7.1 所针对的研究问题

从 `research_problem` 标签中归纳：LLM 模拟个体是否准确？是否能复现真实实验结果？是否存在系统性偏差（效应量夸大、虚假显著）？是否稳定可重复？是否能跨文化/跨人口泛化？是否能替代真人被试？

### 7.2 所采用的理论模型

从 `theory_model` 标签中归纳：人格模型如何进入 agent 构造？信念、态度、价值观如何被表示？认知架构、记忆、反思如何支撑个体连续性？社会身份、意见动力学如何支撑群体中的个体行为？

### 7.3 所使用的具体算法

从 `algorithm` 标签中归纳：
- 非参数方法：persona/role/scenario prompt、memory、reflection、RAG、multi-agent interaction。
- 参数方法：fine-tuning、LoRA、representation editing、steering vector、MoE、RL。
- 评估方法：与真实问卷、实验、博弈、心理量表进行对齐验证。

---
