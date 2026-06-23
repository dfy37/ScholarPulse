这一部分主要探讨社科/心理学实验中的个体模拟方法。
# 1. 所针对的研究问题
目前用LLM做社科/心理学实验所面临的关键瓶颈（模拟精度不够之类的，但是要具体，有论文论证）

# 2. 所采用的理论模型
用于LLM构建个体模拟Agent，所采用的心理学或者社会学上的理论方法，比如心智建模、信念理论等等

# 3. 所使用的具体算法
非参数方法，比如prompt、multi-agent；参数方法，比如vetor steering、训练、MOE等等



# 4. 最前沿的科研机构/小组（国内、国外）

本节先从“谁在专门做这个方向”入手。这里的筛选标准不是泛泛的 LLM Agent/NLP 小组，而是看其是否直接研究以下问题之一：

- LLM 作为 synthetic participants / silicon subjects / simulated humans；
- LLM Agent 复现实验、问卷、行为经济学博弈、心理测量或社会科学实验；
- 基于真实个体数据、访谈、社交媒体痕迹或人口属性构建可验证的个体/群体模拟；
- LLM-driven social simulation / agent-based modeling，用于社会科学、心理学、政策或公共治理问题。

## 4.1 强相关：优先跟踪

### Stanford University：Stanford HCI / Stanford NLP / HAI / AI for Public Benefit

- 关键词：Generative Agents, individual behavior simulation, social science experiments, survey/experiment prediction, fine-tuning for human behavior prediction。
- 代表人物/团队：Joon Sung Park, Michael Bernstein, Percy Liang, Robb Willer 等。
- 代表工作：
  - Generative Agents: Interactive Simulacra of Human Behavior。该工作构建带有记忆、反思和计划机制的 LLM agents，用于模拟可信的人类个体行为。来源：https://hci.stanford.edu/publications/paper.php?id=482
  - Generative Agent Simulations of 1,000 People / Stanford HAI 报道。该方向用深度访谈转写构建 1,000+ 个真实个体的生成式代理，并在 GSS、Big Five、行为经济学游戏和社会科学实验上评估其与真人回答的一致性。来源：https://hai.stanford.edu/news/ai-agents-simulate-1052-individuals-personalities-with-impressive-accuracy
  - Predicting Results of Social Science Experiments Using LLMs。该项目用 GPT-4 模拟美国代表性样本对社会科学实验刺激的反应，用于预测 treatment effects。来源：https://ai4pb.stanford.edu/projects/predicting-results-of-social-science-experiments-using-large-language-models
  - SOCRATES / Finetuning LLMs for Human Behavior Prediction in Social Science Experiments。该工作用大规模个体实验响应数据微调模型，提高对社会科学实验中人类响应分布的预测。来源：https://stanfordhci.github.io/socrates/
- 相关性判断：目前全球最核心的个体模拟/合成被试团队之一，尤其适合作为调研主线。

### Tsinghua University：电子工程系 FIB Lab / 城市科学与社会计算相关团队

- 关键词：LLM-agent-based modeling and simulation, AgentSociety, social-network simulation, urban simulation, macroeconomic simulation, human society simulation。
- 代表人物/团队：清华大学电子工程系 Future Intelligence laB（FIB Lab），Yong Li、Chen Gao、Fengli Xu、Nian Li、Xiaochong Lan 等。
- 代表工作：
  - Large Language Models Empowered Agent-based Modeling and Simulation: A Survey and Perspectives。清华 FIB 系统梳理 LLM 赋能 ABM/ABS 的方法、场景和挑战，覆盖 cyber、physical、social、hybrid 多类模拟场景。来源：https://www.nature.com/articles/s41599-024-03611-3
  - AgentSociety: Large-Scale Simulation of LLM-Driven Generative Agents Advances Understanding of Human Behaviors and Society。该项目面向大规模社会模拟，强调 mind-behavior coupling，将 LLM 的规划、记忆、推理能力与 Maslow 需求层次、计划行为理论等显式行为模型结合。来源：https://github.com/tsinghua-fib-lab/AgentSociety
  - S^3: Social-network Simulation System with Large Language Model-Empowered Agents。该工作构建 LLM Agent 社交网络模拟系统，用于模拟情绪、态度、互动和群体层面涌现现象。来源：https://huggingface.co/papers/2307.14984
  - EconAgent: Large Language Model-Empowered Agents for Simulating Macroeconomic Activities。该工作用具有人类特征的 LLM Agent 进行宏观经济活动模拟。来源：https://arxiv.org/abs/2310.10436
  - Urban Generative Intelligence / Towards a foundational platform for generative agents in simulated city environment。该路线把 LLM agents 放入城市环境和城市知识图谱中，服务复杂城市系统模拟。来源：https://arxiv.org/abs/2312.11813
  - Simulating Human Society with LLM-Driven Agents: City, Social Media, and Economic System。WWW 2024 tutorial，聚焦城市、社交媒体和经济系统的 LLM agents 社会模拟。来源：https://fi.ee.tsinghua.edu.cn/~gaochen/papers/WWW2024-Tutorial-LLM4Simu.pdf
- 相关性判断：这是清华在“LLM-driven social simulation / LLM-ABM”上的核心技术团队，重点不是单个心理实验复现，而是把个体 agent、环境、交互网络和宏观涌现连接起来。适合放在“社会模拟平台与多智能体系统”主线下。

### Tsinghua University：经济管理学院领导力与组织管理系 Li Ning 团队

- 关键词：scenario-based experiments, psychology and management experiments, digital laboratory, silicon participants, AI-assisted social science。
- 代表人物/团队：清华大学经济管理学院领导力与组织管理系，Li Ning（李宁）、Ziyan Cui、Huaikang Zhou 等。
- 代表工作：
  - A Large-Scale Replication of Scenario-Based Experiments in Psychology and Management Using Large Language Models。团队选取近十年 5 个心理学和管理学顶刊中的 156 个情景实验，让 GPT-4、Claude 3.5 Sonnet、DeepSeek-V3 完成实验，并与真人被试结果比较。论文发表于 Nature Computational Science。来源：https://www.nature.com/articles/s43588-025-00840-7
  - 清华大学英文新闻稿指出，该研究让 LLM 经历近 700 次 main effects 测试和 160 多次 interaction effects 测试，主题覆盖工作场所行为、个人决策、社会心理和团队协作；同时发现 LLM 会系统性放大效应量，且在原研究无显著效应时可能产生显著结果。来源：https://www.tsinghua.edu.cn/en/info/1418/14473.htm
  - Tsinghua SEM 新闻稿将其概括为“digital laboratory”，即把经典心理/管理情景实验呈现给多个 LLM，让其模拟 human participants。来源：https://www.sem.tsinghua.edu.cn/en/info/1021/9254.htm
  - From Text to Insight: Leveraging Large Language Models for Performance Evaluation in Management。该工作讨论 LLM 在组织管理绩效评价中的作用，比较 GPT 评分与人类评分的一致性，并指出 halo effect 等上下文偏差。来源：https://papers.ssrn.com/sol3/papers.cfm?abstract_id=4912642
- 相关性判断：这是清华在“LLM 作为心理学/管理学实验被试或评价者”上的关键团队。它和电子系 FIB 的区别在于：经管团队不是先搭社会仿真平台，而是直接进入组织行为、管理学和心理学实验范式，评估 LLM 能否复现 human-subject studies，以及在哪些主题上会失真。

### Fudan University：Fudan DISC / NLP / 社会模拟方向

- 关键词：SocioVerse, LLM-agent-driven social simulation, real-world user pool, population dynamics, individual differences。
- 代表人物/团队：Zhongyu Wei、Xuanjing Huang、Libo Wu、Baohua Zhou、Shiping Tang 等相关作者；Fudan DISC 方向高度相关。
- 代表工作：
  - SocioVerse: A World Model for Social Simulation Powered by LLM Agents and A Pool of 10 Million Real-World Users。该工作构建 1,000 万真实用户池，将社交媒体痕迹、人口属性、场景引擎和行为引擎结合，用于政治、新闻和经济场景中的大规模社会模拟。来源：https://arxiv.org/abs/2504.10157
  - 项目页/GitHub 指向 FudanDISC/SocioVerse。来源：https://github.com/FudanDISC/SocioVerse
- 相关性判断：国内非常强相关，尤其适合从“真实用户画像 + LLM agent + 大规模社会模拟”角度展开。

### National University of Singapore：CSSH / School of Computing 信息系统与分析系的政策社会模拟团队

- 关键词：computational social science, AI-driven social simulation platform, policy design, public personas, synthetic public opinion。
- 代表人物/团队：NUS Centre for Computational Social Science and Humanities（CSSH）；Atreyi Kankanhalli（NUS School of Computing, Department of Information Systems and Analytics；CSSH Co-Director）、Dandan Qiao（NUS School of Computing, Department of Information Systems and Analytics；CSSH Deputy Director）等。CSSH 是跨学院中心，不是一个单一课题组，但其政策社会模拟旗舰项目是这里最强相关的 NUS 线索。
- 代表工作/项目：
  - Computational Social Simulations for Aiding Policy Design。CSSH 旗舰五年项目，由 Atreyi Kankanhalli 牵头，NUS 与 NTU、SMU、SUTD 等新加坡高校合作，开发面向政策制定者的 AI-driven social simulation platform。平台使用 LLM 建模多样化 public personas，用于在政策推出前快速测试公众反应，并通过真实调查和田野研究进行关键节点验证。来源：https://fass.nus.edu.sg/news/2026/03/05/new-centre-for-computational-social-science-and-humanities/
  - Straits Times / Singapore Research Nexus 报道指出，该项目涉及 14 位 PI、8 位 collaborators 和 20 多名研究人员/学生，应用场景包括文化遗产保护、可持续发展、健康政策等。来源：https://fass.nus.edu.sg/srn/2026/03/05/predicting-public-opinion-preserving-historical-texts-new-nus-centre-marries-humanities-with-ai/
  - NUS Computing 的 computational social science 方向本身关注用计算方法理解微观人类行为与宏观社会现象；Atreyi Kankanhalli 和 Dandan Qiao 都在 School of Computing 信息系统与分析系，研究背景分别涉及信息系统、电子政务、健康信息学、数字平台设计与计算社会科学。来源：https://www.comp.nus.edu.sg/disa/research/cssci/；https://www.comp.nus.edu.sg/disa/people/atreyi/；https://www.comp.nus.edu.sg/disa/people/qiaodd/
- 相关性判断：这是 NUS 最应该重点跟踪的一条线。它不是传统 NLP/Agent lab，而是“计算社会科学中心 + 信息系统团队 + 政策设计场景”的组合，核心问题是用 LLM persona / synthetic public opinion 辅助政策预评估。

### National University of Singapore：WING / CTIC 信息生态与社交媒体治理方向

- 关键词：LLMs for social simulation, misinformation governance, trusted internet, social media, election/public opinion simulation。
- 代表人物/团队：WING（Web IR / NLP Group, NUS School of Computing）、NUS Centre for Trusted Internet and Community（CTIC）；Min-Yen Kan、Jiaying Wu 等。
- 代表工作/项目：
  - Jiaying Wu 在 NUS CTIC iGyro meeting 做过 “LLMs for Social Simulation: Progress, Opportunities and Challenges” 报告，内容包括用 LLM 做社会模拟、预测选举、连接社会科学实验等。来源：https://wing.comp.nus.edu.sg/post/24-09-23-jiaying-talk/
  - Jiaying Wu 主页显示其同时隶属 WING 和 CTIC，研究关注 NLP/data mining、信息生态治理、misinformation governance 和 socially intelligent agentic systems。来源：https://jiayingwu19.github.io/
  - CTIC 是 NUS 关于可信互联网与社群的跨学科中心，整合社会/行为科学、数字技术、数据驱动方法和政策研究，主要关注互联网社会影响、错误/虚假信息治理等。来源：https://ctic.nus.edu.sg/
- 相关性判断：这条线与“LLM 社会模拟”有关，但目前更像信息生态/虚假信息治理和社交媒体场景中的相邻方向，不应和 CSSH 旗舰政策社会模拟项目混为一个团队。它可作为 NUS 的补充线索，低于 CSSH 政策模拟项目的优先级。

### Renmin University of China：中国人民大学高瓴人工智能学院 / 国家治理大数据和人工智能创新平台

- 关键词：YuLan-OneSim, Social Simulation as a Service, LLM agents, 社会科学实验场, 国家治理, 计算社会科学。
- 代表人物/团队：中国人民大学高瓴人工智能学院，Xu Chen、Wenbing Huang 等；中国人民大学国家治理大数据和人工智能创新平台。
- 代表工作/项目：
  - 玉兰-万象（YuLan-OneSim）社会模拟平台。人大高瓴人工智能学院将其定位为“面向社会科学领域的综合性仿真系统”，以大语言模型为核心模拟人类个体行为，并进一步推出 YuLan-OneSim Online，强调 Social Simulation as a Service。来源：https://ai.ruc.edu.cn/research/science/20251126101.html
  - “基于大模型智能体的社会模拟研究”讲座。Xu Chen 系统介绍大模型智能体的记忆、角色扮演、规划、动作生成等模块，以及其在社会科学研究中的应用前景。来源：https://ai.ruc.edu.cn/newslist/newsdetail/20250413008.html
  - 国家治理大数据和人工智能创新平台。该平台以“大数据 + 人工智能”推进人文社会科学研究范式更新，官网工具区明确推荐“新一代社会模拟平台玉兰-万象”。来源：https://brain.ruc.edu.cn/
  - 2025 年计算社会科学（网络分析和大模型）暑期课程。课程覆盖网络分析、大语言模型、智能体构建、人岗匹配算法等交叉实践主题。来源：https://brain.ruc.edu.cn/jcyj/jcdt/538178eb85fd4e28a884ea190e0e90b6.htm
- 相关性判断：人大不应放在“暂未发现明确专门团队”。其高瓴 AI 学院已经有明确面向社会科学的大模型社会模拟平台，且与国家治理、计算社会科学基础设施结合紧密。与复旦 SocioVerse 相比，人大更像“社会模拟平台/服务化科研工具 + 国家治理场景”的路线。

### Duke University：Society-Centered AI Initiative / Polarization Lab

- 关键词：generative AI for social science, AI and human behavior, social media simulation, democratic discourse。
- 代表人物/团队：Christopher A. Bail。
- 代表工作：
  - Can Generative AI improve social science? 讨论生成式 AI 对调查研究、在线实验、自动内容分析和 agent-based models 的潜在作用与限制。来源：https://scholars.duke.edu/publication/1631652
  - Chris Bail 主页列出 Society-Centered AI Initiative、Polarization Lab，以及 “Simulating Social Media Using Large Language Models”。来源：https://www.chrisbail.net/
- 相关性判断：更偏社会学/政治传播/平台治理中的生成式 AI 方法论，不一定是个体模拟技术团队，但对“社科实验方法论”很关键。

### MIT EECS / CSAIL：AI agents 社会场景模拟与社交网络模拟

- 关键词：AI agents, social scenarios, organizational arrangements, policy simulation, social network simulation, misinformation, LLM as computational model of humans。
- 代表人物/团队：Jacob Andreas（MIT EECS / CSAIL）、Marzyeh Ghassemi（MIT CSAIL）、John J. Horton（MIT Sloan School of Management）等。这里以 CSAIL/EECS 为技术核心，Horton 代表 Sloan 管理学/经济学问题侧。
- 代表工作/项目：
  - Using AI Agents to Simulate Social Scenarios。MIT Schwarzman College of Computing 2023 年 AI augmentation and productivity seed grant 项目，由 John Horton 和 Jacob Andreas 共同牵头，目标是用 AI agents 在真实实施前模拟政策、组织安排和沟通工具。项目明确提出：LLM 可作为人类的计算模型，使 social simulation 更现实，也更有预测性。来源：https://news.mit.edu/2023/artificial-intelligence-augmentation-and-productivity-0818；https://computing.mit.edu/industry-programs/call-for-proposals-artificial-intelligence-for-augmentation-and-productivity/artificial-intelligence-for-augmentation-and-productivity-seed-grants/
  - MOSAIC: Modeling Social AI for Content Dissemination and Regulation in Multi-Agent Simulations。该工作构建开源社交网络模拟框架，让生成式语言 agent 预测用户点赞、分享、举报等行为，并结合有向社交图研究内容扩散、误信息传播和内容审核策略。论文作者单位包括 UCLA 和 MIT CSAIL，EMNLP 2025 版本显示 Marzyeh Ghassemi 的单位为 MIT CSAIL。来源：https://arxiv.org/abs/2504.07830；https://aclanthology.org/2025.emnlp-main.325.pdf
- 相关性判断：这应合并为 MIT 计算机方向的一条线。前者偏“组织/政策场景中的 LLM agent simulation”，后者偏“社交网络/误信息传播中的多智能体模拟”；共同点是都依托 CSAIL/EECS 的 agent 和 AI 技术能力，但应用场景不同。

### MIT Center for Constructive Communication / Media Lab：PersonaLLM 个体人格模拟线

- 关键词：LLM personas, Big Five personality, persona consistency, psycholinguistic features, human-AI conversation。
- 代表人物/团队：Hang Jiang、Xiajie Zhang、Cynthia Breazeal、Deb Roy、Jad Kabbara 等；MIT Center for Constructive Communication（CCC）、MIT Media Lab。
- 代表工作：
  - PersonaLLM: Investigating the Ability of Large Language Models to Express Personality Traits。该工作构造 320 个 LLM personas，按 Big Five 人格类型和性别角色分配特征，让模型完成 BFI-44 量表并生成童年故事，检验 LLM persona 是否能稳定表达指定人格特质。来源：https://www.ccc.mit.edu/project/personallm/
  - NAACL Findings 2024 论文显示作者单位包括 MIT、MIT Center for Constructive Communication 和 Stanford。来源：https://aclanthology.org/2024.findings-naacl.229.pdf
- 相关性判断：这条线不是社会系统仿真，而是“个体 persona / personality trait simulation”的关键补充，和心理学实验中的个体模拟高度相关。

### MIT / NBER 经济学团队：LLM 作为虚拟经济主体

- 关键词：LLMs as simulated economic agents, Homo silicus, behavioral economics simulation。
- 代表人物/团队：John J. Horton, Benjamin Manning 等。
- 代表工作：
  - Large Language Models as Simulated Economic Agents: What Can We Learn from Homo Silicus? 该工作把 LLM 视为隐含的人类计算模型，给定禀赋、信息、偏好后考察其在经济学场景中的行为。来源：https://papers.ssrn.com/sol3/papers.cfm?abstract_id=4413859
- 相关性判断：偏行为经济学和经济实验模拟，是“LLM 作为虚拟经济主体”的重要分支；应保留，但不应作为 MIT 唯一线索。

### Georgia Tech / Microsoft Research / Olin College 相关团队

- 关键词：Turing Experiment, replicate human subject studies, synthetic participants。
- 代表人物/团队：Rosa I. Arriaga, Adam Tauman Kalai, Gati Aher。
- 代表工作：
  - Using Large Language Models to Simulate Multiple Humans and Replicate Human Subject Studies。提出 Turing Experiment，用 LLM 模拟代表性被试样本，并复现 Ultimatum Game、Milgram、Wisdom of Crowds 等经典实验。来源：https://proceedings.mlr.press/v202/aher23a
- 相关性判断：这是合成被试/复现实验方向的早期核心论文，虽然不是单一高校专门中心，但必须纳入前沿团队谱系。

### Carnegie Mellon University：LTI / HCII / Foundation and Language Model Center

- 关键词：SOTOPIA, LLM social simulation, social intelligence, qualitative research participants, safe/social agents。
- 代表人物/团队：Maarten Sap（CMU LTI）、Tongshuang Sherry Wu（CMU HCII）、Hao Zhu、Anita Woolley、Motahhare Eslami、Hoda Heidari、Sarah Fox 等。
- 代表工作：
  - SOTOPIA / SOTOPIA-S4。SOTOPIA 是 CMU 相关团队推动的开放式社会学习/社会模拟环境，用于模拟复杂社会互动并评估 LLM agent 的 social intelligence；SOTOPIA-S4 进一步提供可扩展、可配置的 LLM social simulation 系统，支持多轮、多方交互、招聘谈判和多方规划等场景。来源：https://www.cmu.edu/flame/research/index.html；https://www.cs.cmu.edu/~sherryw/assets/pubs/2025-sotopia-s4.pdf
  - Sotopia-π: Interactive Learning of Socially Intelligent Language Agents。该工作训练语言 agents 在真实社会场景中扮演 realistic characters，并提升其社会互动能力。来源：https://sotopia.world/projects/sotopia-pi
  - “Simulacrum of Stories”: Examining Large Language Models as Qualitative Research Participants。CMU SCS/HCII/S3D 团队研究 LLM 是否可替代 qualitative research participants，结论强调其局限与伦理风险。来源：https://www.cs.cmu.edu/news/2025/llms-study-participants
- 相关性判断：CMU 应作为强相关团队加入。它的重点不是大规模城市/经济仿真，而是 social interaction simulation、agent social intelligence 评估，以及 LLM 作为研究参与者的有效性与伦理边界。

### Princeton University：Computational Cognitive Science Lab / Princeton AI Lab

- 关键词：human cognition model, behavioral prediction, Centaur, Psych-101, LLM as cognitive model。
- 代表人物/团队：Tom Griffiths（Departments of Psychology and Computer Science；Computational Cognitive Science Lab；Princeton Laboratory for Artificial Intelligence）。
- 代表工作：
  - A foundation model to predict and capture human cognition / Centaur。该工作基于 Psych-101 数据集微调 LLM，覆盖 160 个心理学实验、60,000+ 被试和 10,000,000+ trial-level choices，目标是预测和模拟自然语言可表达实验中的人类行为。来源：https://www.nature.com/articles/s41586-025-09215-4
  - Tom Griffiths 的 Computational Cognitive Science Lab 长期研究用统计学、机器学习和 AI 理解人类认知，并强调用 ML 预测和解释 human decisions。来源：https://cocosci.princeton.edu/tom/index.php
- 相关性判断：Princeton 不是 LLM 社会仿真平台路线，但在“心理实验中的人类行为预测/认知模型”上非常核心。Centaur 与本调研的“参数方法/训练个体或认知模拟模型”高度相关。

### University of Illinois Urbana-Champaign：U Lab / Siebel School of Computing and Data Science

- 关键词：ResearchTown, research community simulation, social agents, SOTOPIA-RL, graph-based agent simulation。
- 代表人物/团队：Jiaxuan You（UIUC Siebel School of Computing and Data Science；U Lab）。
- 代表工作：
  - ResearchTown: Simulator of Human Research Community。该工作把人类科研共同体建模为 agent-data graph，其中研究者和论文分别作为 agent-type / data-type nodes，并用 LLM agents 模拟论文阅读、写作、评审等科研活动。来源：https://arxiv.org/abs/2412.17767；https://github.com/ulab-uiuc/research-town
  - Jiaxuan You 主页明确列出 Social Agents 方向，目标包括模拟社会演化和预测复杂社会动态；U Lab GitHub 也维护 ResearchTown、MultiAgentBench 等 agent 项目。来源：https://jiaxuan.web.illinois.edu/；https://github.com/ulab-uiuc
  - SOTOPIA-RL: Reward Design for Social Intelligence。UIUC 与 Stanford、MIT、AI2 等合作，用强化学习提升 LLM agent 的社会目标完成能力，并在 SOTOPIA 社会互动任务上评估。来源：https://sotopia.world/projects/sotopia-rl
- 相关性判断：UIUC 是新增学校里较强的一条线，尤其适合放在“科研共同体/社会互动系统的 LLM agent simulation”分支。它不完全是传统社科实验被试模拟，但明显符合“个体 agent + 群体互动 + 社会过程模拟”主题。

## 4.2 中强相关：需要继续核实具体项目

### University of Washington：Responsible AI / User Simulation / Human-AI Interaction 相关团队

- 关键词：user simulators, persona policies, realistic behavioral variation, AI agents interacting with diverse users, responsible AI。
- 代表人物/团队：Aylin Caliskan、Tadayoshi Kohno、Chirag Shah、Natasha Jaques 等相关作者。
- 代表工作/线索：
  - Beyond Cooperative Simulators: Generating Realistic User Personas for Robust Evaluation of LLM Agents / Persona Policies (PPol)。该工作指出 LLM-based user simulators 往往过于合作且同质化，提出 plug-and-play control layer 以诱导更真实的行为差异，涉及不清楚、不耐烦、不愿意分享信息等用户沟通模式。来源：https://arxiv.org/abs/2605.12894
  - UW 团队在 HCI、安全、责任 AI 和人机交互评估上有强基础，但目前这条线更偏 user simulator / agent evaluation，而不是社科实验或宏观社会模拟平台。
- 相关性判断：UW 可列为中等相关。它对“个体模拟的行为多样性和评估偏差”有价值，但目前未看到像 Stanford/CMU/NUS 那样直接以 social science simulation 为中心的稳定平台。


### The University of Hong Kong：HKU NLP / 个人线索

- 关键词：LLM-based social simulation, game intelligence of social agents, strategic reasoning, social agents。
- 代表人物/团队：Xiachong Feng（HKU NLP postdoctoral fellow, working with Lingpeng Kong）。
- 代表工作/线索：
  - Xiachong Feng 主页显示其在 HKU NLP 做博士后，并多次报告 “LLM-based Social Simulation”、“The Game Intelligence of Social Agents: Evaluation Benchmarks and Agent Architectures”、“Strategic Reasoning of Large Language Models from a Game Theory Perspective”。来源：https://xcfeng.net/
- 相关性判断：HKU 目前只能列为个人/团队线索，不能写成成熟平台。它适合后续继续跟踪 HKU NLP 在 social agents、game-theoretic reasoning 和 LLM-based social simulation 上的论文产出。

### Oxford University

- 关键词：multi-agent systems, LLM-powered agents, agent-based modelling, large-scale agent-based models, socio-technical systems, individual actors, validation and calibration of simulations。
- 代表人物/团队：Michael Wooldridge（Professor of Computer Science, Head of Department of Computer Science），Oxford Department of Computer Science 多智能体系统方向。
- 已发现相关工作/项目：
  - Architectures for LLM-powered agents。Oxford Department of Computer Science 2025 年招聘信息显示，Michael Wooldridge 作为 PI 正在开展 LLMs / multi-agent systems 项目，目标是研究 LLM-based agent architectures，以及构建 LLM-based multi-agent systems 的方法。来源：https://www.cs.ox.ac.uk/news/2469-full.html
  - The Large Agent Collider。Oxford CS 项目，目标是发展大规模 agent-based models 的建模、填充、校准和验证方法；项目明确强调 ABM 可建模复杂 socio-technical systems，关注 individual actors 之间的交互和 emergent properties。来源：https://www.cs.ox.ac.uk/projects/TheLargeAgentCollider/
  - Michael Wooldridge 个人介绍显示其长期研究 social software agents 与 multiagent systems，使用逻辑、计算复杂性和博弈论研究能够代表用户自主行动的 agents。来源：https://www.ox.ac.uk/node/112388
- 相关性判断：Oxford 更适合作为“计算机科学中的多智能体系统 / ABM 方法论 / LLM-powered agent architecture”团队来写，而不是作为心理学合成被试团队。它和本调研的关系主要在方法基础：如何构建、校准和验证大规模 agent-based simulations，尤其是未来将 LLM 放入 individual agents 后的系统架构问题。

### Cambridge University：Psychometrics Centre / Cambridge Judge Business School / El-Erian Institute of Behavioural Economics and Policy

- 关键词：LLM psychometrics, synthetic personality, synthetic responses, public opinion proxies, behavioural policy, institutional trust。
- 代表人物/团队：David Stillwell, Luning Sun, Gregory Serapio-Garcia, Malte Dewies, Lucia A. Reisch 等；Psychometrics Centre, Cambridge Judge Business School；El-Erian Institute of Behavioural Economics and Policy。
- 代表工作/项目：
  - A psychometric framework for evaluating and shaping personality traits in large language models。剑桥与 Google DeepMind 合作，用心理测量方法评估和塑造 LLM 的 synthetic personality，并测试人格特质是否能预测真实任务行为。来源：https://www.cam.ac.uk/research/news/personality-test-shows-how-ai-chatbots-mimic-human-traits-and-how-they-can-be-manipulated
  - Do LLM architecture and prompt parsimony drive alignment between synthetic and human responses? 该项目评估 LLM 是否可作为公共态度代理，比较 synthetic responses 与 human responses 在机构信任和 nudge approval 上的对齐，并考察模型架构与 prompt 结构影响。来源：https://www.jbs.cam.ac.uk/centres/el-erian-behavioural-economics/research/
  - Cambridge Judge Business School 的 David Stillwell 明确为 Professor of Computational Social Science / Psychometrics Centre Academic Director，并参与 LLM 能力评估、心理测量与 AI 行为评估相关研究。来源：https://www.jbs.cam.ac.uk/2026/new-studys-model-predicts-how-ai-will-perform-on-unseen-tasks/
- 相关性判断：剑桥不是“LLM 社会仿真平台”路线，但在“心理测量 + synthetic personality/synthetic responses + 人类响应对齐”上非常相关。它应作为心理学实验与个体特质模拟方向的重要团队，而不是放在低优先级待查。

### Zhejiang University：ZJUNLP / 相关心理与社会模拟方向

- 关键词：LLM agents, multi-agent collaboration, social psychology, Society of Mind, conformity, consensus reaching, agent papers/resources。
- 代表人物/团队：ZJUNLP（Zhejiang University NLP Group），Ningyu Zhang、Huajun Chen 等；MachineSoM 相关 ZJU 作者包括 Jintian Zhang、Xin Xu、Ningyu Zhang。
- 已发现相关工作：
  - MachineSoM / Exploring Collaboration Mechanisms for LLM Agents: A Social Psychology View。ZJUNLP 与 NUS、Google DeepMind 合作，从社会心理学视角研究多 LLM agent 协作机制。论文构造具有不同 traits（easy-going / overconfident）和 thinking patterns（debate / reflection）的 LLM agent societies，并分析 conformity、consensus reaching 等类人社会行为。来源：https://zjunlp.github.io/project/MachineSoM/；https://aclanthology.org/2024.acl-long.782/
  - ZJUNLP / MachineSoM GitHub。代码页明确该项目由 zjunlp 维护，并给出作者 Jintian Zhang、Xin Xu、Ningyu Zhang、Ruibo Liu、Bryan Hooi、Shumin Deng。来源：https://github.com/zjunlp/MachineSoM
  - ZJUNLP 维护 LLM Agent papers 资源，覆盖 agent 方法、评估、应用和 social simulation。来源：https://agentpark.fun/en/projects/llmagentpapers
  - 浙江大学语言与认知研究中心本身覆盖“心智与行为、语言认知计算模拟”等传统交叉基础。来源：https://rwsk.zju.edu.cn/rwsken/_t1306/2019/0904/c30505a1640881/page.htm
- 相关性判断：ZJU 更像“LLM Agent + 社会心理机制/协作机制”的相邻强相关团队，是否专门做“社科/心理实验中的个体模拟”还需继续追具体论文。

### Shanghai Jiao Tong University

- 关键词：LLM agents, multi-agent systems, social simulation, psychological experiments, misinformation/knowledge spread, AI for psychology。
- 代表人物/团队：
  - Chen Qian（Shanghai Jiao Tong University School of Artificial Intelligence），主要做 LLM-based agents、多智能体协作和 agentic software engineering。
  - Gongshen Liu、Zhuosheng Zhang、Tianjie Ju（SJTU 计算机/AI 相关团队），Tianjie Ju 的研究兴趣明确包括 Multi-Agent Systems for Social Simulation、LLM agents interpretability and safety。
  - Weijian Zhang 等（SJTU School of Media and Communication），偏 AI 与心理学实验平台。
- 已发现相关工作/线索：
  - Communicative Agents for Software Development / ChatDev。Chen Qian 团队提出基于 LLM communicative agents 的协作式软件开发框架，虽然应用不在社科实验，但代表了 SJTU 在 LLM multi-agent systems 上的核心技术能力。来源：https://arxiv.org/abs/2307.07924；https://github.com/OpenBMB/ChatDev
  - The Landscape of Emerging AI Agent Architectures for Reasoning, Planning, and Tool Calling。Chen Qian 等综述 AI agent architecture，覆盖 single-agent / multi-agent 架构、规划、工具调用和 benchmark。来源：https://arxiv.org/abs/2404.11584
  - Flooding Spread of Manipulated Knowledge in LLM-Based Multi-Agent Communities。Tianjie Ju、Gongshen Liu、Zhuosheng Zhang 等研究 LLM multi-agent communities 中 manipulated knowledge 的传播，构造从个体 agent 到群体传播的实验环境，可作为 social simulation / misinformation diffusion 线索。来源：https://arxiv.org/abs/2407.07791
  - Tianjie Ju 主页列出研究方向包括 Multi-Agent Systems for Social Simulation、LLM Agents Interpretability and Safety，并显示其博士导师为 Gongshen Liu 和 Zhuosheng Zhang。来源：https://tianjieju.github.io/
  - Epitome: An Innovative Tool Platform Connecting AI and Psychological Research。作者单位包含上海交通大学媒体与传播学院，文章系统讨论 LLM 对心理学实验的影响，包括 human subject simulation experiments 和 multi-agent human-machine interaction experiments。来源：https://jps.ecnu.edu.cn/EN/10.16719/j.cnki.1671-6981.20250404
- 相关性判断：SJTU 应从“待确认”上调到中强相关。它的强项不是已经有一个统一的社科个体模拟平台，而是有三条可用线索：AI 学院的 LLM multi-agent 技术底座、计算机/AI 团队的多智能体社会传播/安全实验、媒体传播学院的 AI + 心理实验平台方法论。

### Peking University

- 关键词：large social simulator, AGI society, human/LLM agents, geopolitical decision-making, embodied/social agents, multi-agent reasoning。
- 代表人物/团队：
  - Song-Chun Zhu（Peking University / Beijing Institute for General Artificial Intelligence, BIGAI / PKU-Wuhan Institute for Artificial Intelligence），主线是 AGI、认知架构和大型社会模拟器。
  - Yaodong Yang（PKU-PsiBot Lab）等，偏 embodied agents、强化学习、多智能体和 AI 对齐，为 social/embodied agents 提供方法基础。
- 已发现相关工作/线索：
  - Large Social Simulator / AGI Society。PKU-Wuhan Institute for Artificial Intelligence 在研究方向中明确列出“大型社会模拟器”，目标包括通过复杂虚拟社会模拟研究高层认知功能、社会行为与治理，并为 AGI 社会互动提供实验环境。来源：http://ai.pkuwhai.com/index.php?m=content&c=index&a=lists&catid=34
  - Comparative Experiments with Human and LLM Agents: A Large-Scale Social Science Study。Xun Pang 团队的研究报告聚焦 human and LLM agents 的大规模社会科学比较实验，用于揭示 LLM 在政治决策中的系统性偏差。来源：https://www.lawfaremedia.org/article/hawkish-bias-in-geopolitical-decision-making-by-large-language-models
  - Think on Your Feet: Adaptive Mode Learning for Social Agents。该工作提出 Adaptive Mode Policy Optimization，让 LLM social agents 在不同任务阶段自适应选择 reasoning mode，以提升复杂社会互动任务表现；作者单位包含 Peking University。来源：https://arxiv.org/abs/2505.02156
  - Social Agent: Mastering Dyadic Nonverbal Behavior Generation via Conversational LLM Agents。PKU 相关工作用 conversational LLM agents 生成双人互动中的非语言行为，偏 embodied/social interaction。来源：https://ir.pku.edu.cn/handle/20.500.11897/770995
  - Yaodong Yang / PKU-PsiBot Lab 偏 AI/embodied agents、强化学习与大模型对齐。来源：https://yangyaodong.com/
- 相关性判断：PKU 也应从“待确认”上调。它至少有三条方向：BIGAI/PKU-Wuhan 的大型社会模拟器和 AGI society，School of International Studies 的 human/LLM agents 政治决策实验，以及 AI/CS 的 social/embodied agents 方法线索。和复旦/人大不同，北大目前更分散，但覆盖从认知架构、国际关系实验到 embodied social agents 的多个层面。

### Nanyang Technological University

- 关键词：autonomous agents, multi-agent interaction, foundation model-based agents, AI-agent-based social simulation, computational social science, agent-based modeling in psychology。
- 代表人物/团队：
  - Stefano V. Albrecht（Autonomous Agents Research Group, NTU College of Computing and Data Science），主线是 autonomous agents、multi-agent interaction、foundation model-based agents。
  - Dacheng Tao、Yiming Li（NTU College of Computing and Data Science / Generative AI Lab 相关线索），直接讨论 LLM agents 是否足以支撑社会模拟。
  - Lin Qiu（NTU School of Social Sciences；Psychology；Computer Science by courtesy），主线是 social psychology、cyberpsychology、computational social science 和 ABM 在社会心理研究中的应用。
  - CHESS（Centre for Healthy and Sustainable Cities, WKWSCI），跨学科 computational social science 中心，关注健康、可持续城市、科学传播和环境议题中的个体/群体行为模式。
- 已发现相关工作/线索：
  - Autonomous Agents Research Group。该组由 Stefano V. Albrecht 领导，研究 autonomous agents 如何在复杂环境中学习、推理和协作，重点包括 deep reinforcement learning、multi-agent interaction 和 foundation model-based agents。来源：https://agents-lab.org/
  - AI Agents Alone Are Not (Yet) Sufficient for Social Simulation。Yiming Li 和 Dacheng Tao 直接讨论 LLM-integrated agents 用于社会模拟的局限，指出 role-playing plausibility 不等于 faithful human behavioral validity，并将 AI agent-based social simulation 形式化为带有环境、exposure 和 scheduling 机制的 Markov game。来源：https://arxiv.org/abs/2603.00113
  - Lin Qiu 主页列出研究方向包括 Social Psychology、Personality Psychology、Cyberpsychology、Human-computer Interaction 和 Computational Social Science，并担任 Journal of Computational Social Science 副主编。来源：https://personal.ntu.edu.sg/linqiu/
  - Agent-Based Modeling in Political Decision Making。Lin Qiu 参与撰写 Oxford Research Encyclopedia of Politics 词条，讨论 ABM 如何从 individual political decision making 外推到 collective outcomes。来源：https://academic.oup.com/edited-volume/62239/chapter/550821019
  - Dual Attitude Model of Opinion Diffusion: Experiments with Epistemically Motivated Agents。Lin Qiu 等构建更具心理现实性的 opinion diffusion ABM，用 need for cognitive closure 等心理机制建模个体态度变化。来源：https://www3.ntu.edu.sg/home/linqiu/publications/DualAttitudeModelofOpinionDiffusionExperimentswithEpistemicallyMotivatedAgents.pdf
  - CHESS。该中心位于 NTU Wee Kim Wee School of Communication and Information，明确以 computational social science 研究个体和群体行为模式，应用于健康、老龄化、科学传播、环境等议题。来源：https://www.ntu.edu.sg/chess
- 相关性判断：NTU 应从第三梯队上调到第二梯队。它目前不像 Stanford/清华/复旦/人大那样有一个明确的 LLM 社会模拟平台，但具备三类重要基础：CCDS 的 autonomous/multi-agent 技术、Dacheng Tao/Yiming Li 的 LLM social simulation 方法论批判、Lin Qiu/CHESS 的 computational social science 与传统 ABM 社科基础。
