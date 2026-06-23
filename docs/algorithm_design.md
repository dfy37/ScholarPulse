# 算法方法提取流程设计（第 3 节）

## 目标

对 68 篇已下载 PDF，输入**完整正文**（去掉附录和参考文献），调用 DeepSeek API，对每篇论文回答两个问题：

1. **用了什么算法操作**：是非参数还是参数形式？是 single-agent 还是 multi-agent？
2. **这个算法具体是怎么做的**：机制细节 + 举例说明

---

## 1. 与前两节的关系

| 节 | 关注点 | 输出粒度 |
|----|--------|----------|
| §1 研究问题 | LLM 模拟的局限性 | 一段叙述 |
| §2 理论模型 | 用了什么心理学/社会学理论 | 三问 + 理论名词 |
| **§3 算法** | **用了什么工程方法实现模拟** | **结构化分类 + 两问 + 举例** |

---

## 2. 核心分类维度

### 2.1 参数 vs 非参数

**非参数（Non-parametric）**：不修改模型权重，通过外部手段引导模型行为。
- 代表：Persona prompting、Role prompting、RAG（检索增强生成）、Memory module、Reflection、Multi-agent interaction、Scenario prompting

**参数（Parametric）**：修改或新增模型权重，改变模型本身。
- 代表：Fine-tuning、LoRA、Representation editing、Steering vector、MoE（专家混合）、RL（强化学习）

部分论文同时使用两类，标记为 **both**。
仅做评测无方法创新的论文标记为 **evaluation-only**。

### 2.2 Single-agent vs Multi-agent

**Single-agent**：每次模拟是一个独立的 LLM 实例扮演一个人，不与其他 LLM 互动。
- 例：让 GPT-4 扮演"65岁女性保守派"填写问卷

**Multi-agent**：多个 LLM 实例互相交互，产生群体行为或社会涌现。
- 例：25 个 LLM agent 在虚拟小镇里互相对话、组织派对

部分论文在 single-agent 评测后，再做 multi-agent 社会模拟，标记为 **both**。

---

## 3. 算法受控词表

以下是 LLM 个体模拟领域常见算法/方法的规范名称，要求模型优先使用这些名词：

**非参数方法：**
- Persona Prompting（人格提示）：在 prompt 中设定角色人格、背景、态度
- Role Prompting（角色提示）：让模型扮演特定身份（职业、年龄、种族等）
- Demographic Conditioning（人口统计条件化）：通过人口属性（年龄/性别/教育/政治倾向）条件化输出
- Interview-based Agent Construction（访谈式 agent 构建）：用真实个体访谈记录作为 agent 的知识基础
- Memory Module（记忆模块）：为 agent 添加外部记忆存储，支持跨轮次信息检索
- Reflection（反思机制）：agent 定期对过去行为进行高层次总结和自我反思
- Planning（规划机制）：agent 基于目标生成行动计划
- RAG（Retrieval-Augmented Generation，检索增强生成）：检索外部知识库来增强回答
- Chain-of-Thought Prompting（思维链提示）：引导模型显式推理步骤
- Multi-agent Interaction（多智能体交互）：多个 LLM 实例相互对话、协作或竞争
- Environment Simulation（环境模拟）：为 agent 提供可交互的虚拟环境（地图、物品、事件）
- Survey Prompting（问卷提示）：将社科问卷题目直接呈现给模型作答
- Scenario Prompting（情景提示）：为模型设定具体的社科实验情景（如 Milgram 实验、博弈论游戏）
- In-context Learning（上下文学习）：通过少量示例在 prompt 中教会模型任务

**参数方法：**
- Supervised Fine-tuning（监督微调）：用标注数据全量更新模型权重
- LoRA（Low-Rank Adaptation，低秩适应）：通过低秩矩阵高效微调
- Representation Editing（表示编辑）：直接修改模型内部隐层表示
- Activation Steering / Steering Vector（激活引导 / 引导向量）：在推理时向隐层注入方向向量
- RLHF（Reinforcement Learning from Human Feedback，基于人类反馈的强化学习）
- Reward Modeling（奖励建模）：训练奖励模型评估输出质量
- MoE（Mixture of Experts，专家混合）：不同 expert 负责不同人格/角色
- Contrastive Learning（对比学习）：通过正负样本对齐人格表示

---

## 4. 流程

与 Step 8 完全相同：

```
for each paper in filtered_papers_dedup.json:
    1. 检查 data/papers/ 下是否有对应 PDF → 无则跳过
    2. 检查 data/algorithms.json 是否已有 dedup_key → 有则跳过
    3. 提取完整正文（去掉附录/参考文献），截断到 32000 tokens
    4. 组装 prompt
    5. 调用 DeepSeek API
    6. 解析 JSON，写入 data/algorithms.json（每 5 篇 checkpoint）

并发：ThreadPoolExecutor(max_workers=16)
代理：unset ALL_PROXY，export HTTP/HTTPS_PROXY=http://127.0.0.1:23380
```

---

## 5. Prompt 设计

### System Prompt

```
你是一位熟悉大语言模型工程方法的研究者，同时了解社会科学实验设计。
你正在阅读一批关于"用 LLM 模拟人类个体行为"的论文。

你的任务是：识别每篇论文所使用的工程算法方法，
判断其是参数型还是非参数型，是单智能体还是多智能体，
并用通俗易懂的方式（附例子）解释具体实现。

读者是不了解 LLM 工程细节的人，解释时需要举具体例子。
请务必只返回 JSON 对象，不要添加任何解释或 Markdown 代码块。
```

### User Prompt（关键字段设计）

```json
{
  "param_type": "non-parametric | parametric | both | evaluation-only",
  "agent_setup": "single | multi | both",
  "methods": ["从受控词表中选取，可多选"],
  "q1_what_algo": "【用了什么算法？】说明：(1)是参数还是非参数方法，并解释这两者的区别（用比喻）；
                   (2)是 single-agent 还是 multi-agent，并举例说明区别；
                   (3)用了哪些具体方法（从受控词表中选名称），每个方法一句话说清楚是什么。
                   200–350 字。",
  "q2_how_implemented": "【算法具体怎么做的？】说明：(1)最核心方法的具体实现步骤；
                         (2)如果是 prompt 方法，给出论文中实际 prompt 的结构或示例；
                         如果是参数方法，说明训练数据来源、训练目标和模型架构改动；
                         (3)举一个论文中的具体运行实例（输入→过程→输出）。
                         250–450 字。"
}
```

### Prompt 设计说明

| 设计点 | 理由 |
|--------|------|
| `param_type` 枚举 | 参数/非参数是最重要的维度，不能混淆 |
| `agent_setup` 枚举 | single vs multi 决定了仿真规模和交互假设 |
| `methods` 受控词表 | 统一名称，方便后续统计哪种方法最常见 |
| Q2 要求 prompt 示例 | 非参数方法最核心的就是 prompt 设计，必须具体 |
| Q2 要求运行实例 | "输入→过程→输出" 的例子让外行能看懂 |
| evaluation-only 类型 | 很多论文只做 benchmark，没有方法贡献，需单独标记 |

---

## 6. 输出文件

| 文件 | 内容 |
|------|------|
| `data/algorithms.json` | 68 篇逐篇提取结果，支持断点续跑 |
| `data/algorithms.html` | 可交互展示页面（后续生成） |

---

## 7. 注意事项

- **脚本**：`scripts/09_extract_algorithms.py`（复用 Step 8 的 PDF 提取和 API 调用逻辑）
- **运行**：`bash scripts/run_09_extract.sh`
- **费用估算**：68 篇 × 平均 12K input tokens ≈ 82 万 tokens ≈ $0.22
- **JSON 解析**：`methods` 字段是数组，需验证格式；`param_type` 和 `agent_setup` 做枚举校验
