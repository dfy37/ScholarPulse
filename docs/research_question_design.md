# 研究问题提取流程设计

## 目标

对 **68 篇已下载 PDF**，通过代码提取关键文本段落，调用 **DeepSeek API**，对每篇论文生成一段精致的叙述性总结，回答：

> **这篇论文的核心研究问题是什么？它揭示了 LLM 个体模拟作为人类被试替代时的哪些具体局限？**

只做**逐篇抽取**，不做跨论文综合。无 PDF 的论文直接跳过。

---

## 1. API 配置

从 `.env` 文件读取（YAML 格式，`key: "value"`）：

```
model_path: "deepseek-chat"
api_key:    "sk-..."
base_url:   "https://api.deepseek.com"
```

代码解析：

```python
import re, pathlib

def load_env(path=".env"):
    cfg = {}
    for line in pathlib.Path(path).read_text().splitlines():
        m = re.match(r'^(\w+)\s*:\s*"(.+)"', line.strip())
        if m:
            cfg[m.group(1)] = m.group(2)
    return cfg
```

使用 OpenAI SDK（DeepSeek 兼容）：

```python
from openai import OpenAI
cfg = load_env()
client = OpenAI(api_key=cfg["api_key"], base_url=cfg["base_url"])
```

**代理**：外部 API 需要走 HTTP 代理访问。保留 `HTTP_PROXY` / `HTTPS_PROXY`，只 unset 造成问题的 `ALL_PROXY`（socks5，`socksio` 未安装）。

```bash
unset ALL_PROXY
export NO_PROXY=localhost,127.0.0.1
```

---

## 2. PDF 文本提取策略

### 提取哪些部分

| 优先级 | 提取内容 | 说明 |
|--------|----------|------|
| 必取 | **Abstract 全文** | 问题陈述和核心发现 |
| 必取 | **Introduction 全文** | 动机、研究 gap、问题定义、与前人对比 |
| 必取 | **Conclusion / Discussion / Limitations 全文** | 边界条件、失败模式、未来工作 |
| 跳过 | Method / Experiment / Results / Appendix / References | 细节对理解问题价值低 |

### 代码实现

用 PyMuPDF（`sys.path` 指向 `/usr/local/lib/python3.10/dist-packages`）逐行扫描节标题：

```python
TAKE_SECTIONS = {"abstract", "introduction", "conclusion", "conclusions",
                 "discussion", "limitation", "limitations",
                 "related work", "background"}
SKIP_SECTIONS = {"method", "methods", "methodology", "experiment",
                 "experiments", "experimental", "evaluation", "results",
                 "result", "dataset", "datasets", "appendix",
                 "acknowledgment", "acknowledgements", "references"}
```

节标题判断：去空白后转小写，与上述集合匹配，或匹配 `^\d+\.?\s+(Introduction|Method...)` 模式。

逻辑：维护 `current_state = take | skip`，默认 `take`（封面/作者信息也保留），遇到 SKIP 节切换为 skip，遇到 TAKE 节切回 take。

### Token 预算

- 目标：**每篇不超过 20000 tokens**（DeepSeek V3 上下文 64K，留充足空间给 prompt 和输出）
- 用 `tiktoken` cl100k_base 估算
- 超出时截断顺序：先保 Abstract → Introduction → Conclusion/Limitations → Discussion 末尾截断

---

## 3. 流程

```
for each paper in filtered_papers_dedup.json:
    1. 检查 data/papers/ 下是否有对应 PDF
       → 无 PDF：跳过（print warning）
       → 有 PDF：继续
    2. 检查 data/research_problems.json 中 dedup_key 是否已存在
       → 已存在：跳过（断点续跑）
    3. 提取 Abstract + Introduction + Conclusion/Discussion/Limitations
    4. 组装 prompt
    5. 调用 DeepSeek API（model=deepseek-chat，无 max_tokens 限制）
    6. 取 response.choices[0].message.content，写入结果
    7. 追加到 data/research_problems.json

并发：ThreadPoolExecutor(max_workers=5)
      外部 API 有速率限制，5 线程在 DeepSeek 免费/标准档下安全
      用 threading.Lock() 保护文件写入
```

输出文件 `data/research_problems.json` 结构：

```json
[
  {
    "dedup_key": "arxiv:2304.03442",
    "title": "Generative Agents: ...",
    "year": 2023,
    "citations": 4229,
    "relevance": "B",
    "relevance_reason": "...",
    "summary": "这篇论文的核心研究问题是……（连续叙述段落，400–700 字）",
    "pdf_file": "2304.03442.pdf",
    "text_tokens": 15234
  }
]
```

---

## 4. Prompt 设计

### System Prompt

```
你是一位研究"大语言模型个体模拟"的学者，正在阅读一批相关论文，目的是理解：
当 LLM 被用来模拟人类个体在心理学或社会科学实验中的行为、态度、决策时，
这些论文识别了哪些核心研究问题和局限。

你的阅读视角始终围绕一个中心命题：
  "LLM 能否可靠地替代真实人类被试参与社科/心理学实验？"

你需要为每篇论文写出一段精致的叙述性总结，读者是这个领域的研究者。
总结应让读者一眼看懂：该论文围绕上述命题发现了什么问题、做了什么检验、得出了什么结论。
```

### User Prompt

```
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
- 直接进入实质内容，不要用"该论文认为……""本文指出……"开头。
```

---

## 5. 输出质量标准

好的总结必须做到：

| 维度 | 差 | 好 |
|------|----|----|
| 场景 | "LLM 在某些任务上有偏差" | "在 GSS 问卷的政治态度题中……" |
| 失败模式 | "模拟效果不好" | "对 65 岁以上老人的预测准确率比其他群体低 18%" |
| 根因 | "因为有偏差" | "因为 demographic prompt 把个体压缩为群体标签，模型回答的是'典型自由派'而非这个人" |
| 替代命题 | 不提 | "这意味着在涉及边缘人口群体的实验中，LLM 目前不能替代真实被试" |

---

## 6. 注意事项

- **DeepSeek-chat 无 thinking 参数**：不需要 `extra_body`，直接调用标准 chat completion
- **不设 max_tokens**：让模型自由输出，DeepSeek V3 默认输出长度足够
- **并发 5 线程**：DeepSeek API 速率限制下安全，可通过 `MAX_WORKERS` 环境变量覆盖
- **断点续跑**：每完成一篇立即写入文件，中断后重启自动跳过已完成的
- **费用估算**：68 篇 × 平均 18000 input tokens ≈ 122 万 tokens；DeepSeek V3 约 $0.27/M input，总计 ≈ $0.33
