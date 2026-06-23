# 理论模型提取流程设计（第 2 节）

## 目标

对 68 篇已下载 PDF，输入**完整正文**（去掉附录和参考文献），调用 DeepSeek API，对每篇论文回答三个问题：

1. **用了什么社会学/心理学理论建模方法？**（给出具体理论名称）
2. **这个理论是怎么用在大模型上的？**（具体机制）
3. **用来解决了 LLM 的什么模拟缺陷？**（针对性）

每个答案都必须通过举例子的方式，让完全不懂社会学/心理学的人也能看懂。

只做**逐篇抽取**，不做综合。无 PDF 的论文跳过。

---

## 1. 与第 1 节流程的关键区别

| 维度 | 第 1 节（研究问题） | 第 2 节（理论模型） |
|------|-------------------|-------------------|
| 输入文本 | Abstract + Intro + Conclusion/Limitations | **完整正文，只去掉附录和参考文献** |
| 输出格式 | 一段叙述性总结 | **三个独立问答，每个都有举例** |
| 关注点 | 论文发现了什么问题 | 论文用了什么理论、怎么用、解决了什么 |
| 对无理论论文的处理 | 不适用 | 明确标注"未使用显式理论建模" |

**为什么要给完整正文**：理论建模方法通常在 Method 节详细描述，只给 Abstract/Intro 会遗漏大量关键细节。

---

## 2. PDF 文本提取策略

### 跳过的节

只跳过论文末尾的非实质性内容：

```python
SKIP_SECTIONS = frozenset({
    "appendix", "appendices",
    "references", "bibliography",
    "acknowledgment", "acknowledgments",
    "acknowledgement", "acknowledgements",
    "supplementary", "supplemental",
})
```

遇到这些节标题后，后续所有内容全部丢弃（它们通常在论文最后，跳过后不影响正文）。

### Token 预算

- 目标：每篇不超过 **32000 tokens**（DeepSeek V3 上下文 64K，prompt + 输出预留 ~8K）
- 实际大多数论文正文在 5K–20K tokens，极少超过 32K
- 超出时从末尾截断（附录/参考文献已被去掉，截断不会影响核心内容）
- Token 计算：`len(text) // 4`（字符近似，无需联网下载词表）

---

## 3. 流程

```
for each paper in filtered_papers_dedup.json:
    1. 检查 data/papers/ 下是否有对应 PDF → 无则跳过
    2. 检查 data/theory_models.json 中是否已有该 dedup_key → 有则跳过（断点续跑）
    3. 提取完整正文（去掉附录/参考文献），截断到 32000 tokens
    4. 组装 prompt（见第 4 节）
    5. 调用 DeepSeek API（model=deepseek-chat，无 max_tokens 限制）
    6. 提取 JSON 响应，写入 data/theory_models.json

并发：ThreadPoolExecutor(max_workers=16)
代理：unset ALL_PROXY，显式 export HTTP/HTTPS_PROXY=http://127.0.0.1:23380
```

输出文件 `data/theory_models.json` 结构：

```json
[
  {
    "dedup_key": "arxiv:2304.03442",
    "title": "Generative Agents: ...",
    "year": 2023,
    "citations": 4229,
    "relevance": "B",
    "has_theory": true,
    "theory_name": "BDI 认知架构（信念-欲望-意图）+ 记忆检索理论",
    "q1_what_theory": "...",
    "q2_how_applied": "...",
    "q3_what_deficiency": "...",
    "pdf_file": "2304.03442.pdf",
    "text_tokens": 18500
  }
]
```

---

## 4. Prompt 设计

### System Prompt

```
你是一位跨学科研究者，同时熟悉社会学、心理学理论和大语言模型技术。
你正在阅读一批关于"用 LLM 模拟人类个体行为"的论文。

你的任务是：识别每篇论文所使用的社会学或心理学理论建模方法，
并用通俗易懂的方式解释它是什么、怎么用在大模型上、解决了什么问题。

读者是完全不懂社会学/心理学的人，因此你的解释必须通过举例子来辅助说明。
```

### User Prompt

```
请阅读以下论文正文，回答三个问题。

论文信息：
- 标题：{title}
- 年份：{year}
- 引用数：{citations}
- 相关性注释（供参考）：{relevance_reason}

论文正文（已去除附录和参考文献）：
====
{extracted_text}
====

请返回如下 JSON，不要添加任何其他内容：

{{
  "has_theory": true 或 false,
  "theory_name": "理论名称，如有多个用 + 连接；若无显式理论则填 null",
  "q1_what_theory": "【问题1：用了什么理论？】\n用 2–4 段文字回答：\n(1) 理论的名称是什么？它来自哪个学科（社会学/心理学/认知科学等）？\n(2) 这个理论的核心观点是什么？请用一个日常生活中的例子打比方来解释。\n(3) 如果论文用了多个理论，分别解释每一个，并说明它们之间的关系。\n(4) 如果没有使用显式理论，说明论文用了什么非理论性的建模假设（例如：人格由若干维度描述、行为由记忆检索驱动等）。",

  "q2_how_applied": "【问题2：这个理论是怎么用在大模型上的？】\n用 2–4 段文字回答：\n(1) 论文用什么方式把这个理论"嵌入"到 LLM 中？（例如：写进系统提示、用于设计记忆模块、用于构造评测任务等）\n(2) 具体的技术实现是怎样的？（例如：如果是 Big Five，那五个维度的分数是怎么转化成 prompt 的？是直接说"你是一个高开放性的人"，还是转化成具体行为描述？）\n(3) 举一个论文中的具体例子，说明该理论在实际运行时如何影响模型的输出。",

  "q3_what_deficiency": "【问题3：用来解决 LLM 的什么模拟缺陷？】\n用 1–3 段文字回答：\n(1) 在没有这个理论建模之前，LLM 模拟人类个体时存在什么具体缺陷？（举例说明那种缺陷长什么样）\n(2) 引入这个理论之后，缺陷被改善了多少？（引用论文中的量化结果或定性描述）\n(3) 改善是否彻底？还有哪些遗留问题？"
}}

重要提醒：
- 每个答案都必须有举例子，不能只说理论名称。
- 如果论文没有使用任何明确的社会学/心理学理论，has_theory 设为 false，
  theory_name 设为 null，三个问答字段仍然填写（解释论文用了什么非理论性假设）。
- 请直接用中文回答。
```

### Prompt 设计说明

| 设计点 | 理由 |
|--------|------|
| 每个问答独立字段 | 便于后续按维度聚合，不同于第 1 节的一段叙述 |
| 强制举例 | 读者是领域外人士，抽象理论名称无意义 |
| `has_theory` 布尔值 | 很多工程论文没有显式理论，需要区分；但仍要求描述其隐式建模假设 |
| `theory_name` 独立字段 | 便于后续统计哪些理论被使用最多 |
| 给完整正文 | Method 节是理论描述的主要位置，不能跳过 |

---

## 5. 输出文件

| 文件 | 内容 |
|------|------|
| `data/theory_models.json` | 68 篇逐篇提取结果，支持断点续跑 |
| `data/theory_models.html` | 可交互展示页面（后续生成） |

---

## 6. 运行注意事项

- **脚本**：`scripts/08_extract_theory_models.py`
- **运行**：`bash scripts/run_08_extract.sh`
- **代理**：与 Step 7 相同，显式 export HTTP/HTTPS_PROXY，unset ALL_PROXY
- **费用估算**：68 篇 × 平均 22K input tokens ≈ 150 万 tokens ≈ $0.40
- **JSON 解析**：模型可能在 JSON 中嵌套换行，用 `re.search(r'\{.*\}', raw, re.DOTALL)` 提取
- **断点续跑**：按 `dedup_key` 判断是否已处理，每 5 篇写一次 checkpoint
