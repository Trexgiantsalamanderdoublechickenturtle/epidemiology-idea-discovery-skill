# 使用教程

## 适用场景

本 Skill 用于一次性发现和评估流行病学研究选题。它适合以下任务。

- 从一个 Exposure 发现可能的 Outcome 方向。
- 从一个 Outcome 反向梳理可能的 Exposure。
- 评估一个已知 Exposure–Outcome 关联是否还有人群、结局或机制方面的研究空间。
- 判断新数据集是否真正提供了独立信息。
- 从文献证据出发生成少量可执行的候选课题。

## 最小输入

至少提供以下一个项目。

- 一个主要 Exposure，例如 dietary sodium。
- 一个主要 Outcome，例如 hypertension。

也可以同时提供一个 Exposure 和一个 Outcome。每个字段只允许一个主要概念。如果有多个 Exposure 或 Outcome，请先选择主变量。

## 推荐输入模板

```text
请分析 dietary sodium 与 hypertension 的流行病学研究空白。

研究设计偏好为前瞻性队列。
可用数据集为某大型生物样本库。
可用模块包括生活方式、实验室指标和电子健康记录。
默认检索最近 10 年。
```

如果不确定数据集中的变量名称，可以描述可用模块。不要要求 Skill 猜测未验证的字段名。未核对 codebook 的信息应标记为“requires dataset codebook confirmation”。

## 运行工作流

### 第一步，输入校验

Skill 会确认 Exposure、Outcome 和时间窗。如果缺少 Exposure 和 Outcome，它应先提出简短补充问题。如果输入了多个主要概念，它应要求选择，而不是自动合并。

### 第二步，构建检索式

检索式应包含规范概念、同义词、缩写、MeSH 或其他受控词，以及相关的测量和结局表达。检索式、日期和结果数量都应写入 Search Log。

### 第三步，来源检索

PubMed 和 Web of Science 只有在实际可用时才声明已搜索。若 Web of Science 没有授权接口，报告中必须明确写出未搜索原因。通用网页检索可以辅助发现线索，但不能被描述成完整的数据库检索。

如果输入只有 Outcome 或只有 Exposure，Agent 先建立 discovery panel（要筛查的暴露或结局列表及理由），再运行 generic runner；不要要求用户在开始前就提供暴露。panel 是语义层，runner 的检索和计数是可重复层。

### 第四步，去重和证据分类

优先使用 DOI、PMID 和规范化标题去重。每条记录应区分原始研究、系统综述、Meta-analysis、protocol、commentary 和其他非经验性记录。

### 第五步，证据图谱

将记录归一化到 Exposure–Outcome 边。分别记录论文数、原始经验研究数、独立数据集数、综述数、结果方向和最新年份。不能把综述和其纳入的原始研究相加为独立复制证据。

### 第六步，候选选题

候选必须属于以下四类之一。

1. Association Gap
2. Population Gap
3. Outcome Gap
4. Mechanistic Gap

Routine statistical extensions 可以作为设计或稳健性分析，不能自动成为第五类新颖性。

### 第七步，候选评审

每个严肃候选都应接受模拟同行评审。评审内容包括反向因果、残余混杂、选择偏倚、测量误差、结局可靠性、样本量、事件数、多重比较、过拟合和研究设计是否支持目标推断。

## 本地辅助程序

### 验证配置

```bash
python scripts/epi_engine.py validate examples/run.json
```

### 运行一次分析

```bash
python scripts/epi_engine.py run examples/run.json outputs/run-001
```

### 查询 PubMed

```bash
python scripts/epi_engine.py pubmed \
  "dietary sodium AND hypertension" \
  outputs/pubmed.json \
  --start-date 2016-12-17 \
  --end-date 2026-12-17 \
  --retmax 100
```

该命令通过 NCBI E-utilities 获取有限数量的 PubMed 记录。它不提供 Web of Science 或引文关系。高频运行时应遵守 NCBI 的速率限制，并可使用 API key 和 email 参数。

### 生成通用证据图谱报告

使用通用模式时，Agent/用户负责提供 discovery panel 或候选课题；runner 负责可重复的检索、证据边验证、候选筛选和报告输出。

```bash
python scripts/run_full_analysis.py \
  --mode exposure-outcome \
  --exposure "dietary sodium" \
  --outcome "hypertension" \
  --query '(("dietary sodium"[Title/Abstract] OR "sodium intake"[Title/Abstract] OR "salt intake"[Title/Abstract]) AND (hypertension[Title/Abstract] OR "high blood pressure"[Title/Abstract]))' \
  --start-date 2016-12-17 \
  --end-date 2026-12-17 \
  --retmax 100 \
  --output-dir outputs/sodium-hypertension
```

如果 `--query` 省略，runner 会用概念和同义词生成直接检索式。没有提供 `--candidates` 时，只有在检索不到任何证据边的情况下才会自动生成一个保守的 Association lead；如果已有证据边，它不会替你编造候选课题，报告会明确说明候选设计尚需完成。

### 只给结局：outcome-only 暴露发现

先由 Agent 根据近期综述、伞形综述和初步检索建立暴露 panel，再运行：

```bash
python scripts/run_full_analysis.py \
  --mode outcome-only \
  --outcome "hypertension" \
  --exposure-panel panels/hypertension.json \
  --start-date 2016-12-17 \
  --end-date 2026-12-17 \
  --retmax 100 \
  --output-dir outputs/hypertension-panel
```

panel 的 JSON 结构、候选元数据、自动 lead 规则和限制见 `references/runner-modes.md`。exposure-only 使用 `--outcome-panel`，结构相同。`demo-*` 模式只用于查看报告格式，包含预写候选；不要用它们回答真实研究问题。

## 输出说明

一次运行会生成以下核心文件。

| 文件 | 用途 |
|---|---|
| `run_manifest.json` | 执行日期、搜索窗、来源状态和数量 |
| `publications.jsonl` | 一条记录一行的文献数据 |
| `publications.csv` | 适合电子表格查看的文献表 |
| `evidence_map.csv` | Exposure–Outcome 证据边 |
| `review_links.csv` | 综述与原始研究关系 |
| `candidate_ideas.csv` | 推荐和拒绝的候选（另有 `.json`/`.jsonl`） |
| `search_log.csv` | 查询、来源、时间、结果数、分页和重试信息 |
| `discovery_panel.csv` | 仅 panel 模式：每个候选暴露/结局的证据状态与候选状态 |
| `report.md` | 决策导向的 Markdown 报告 |
| `run_config.json` / `retrieved_records.json` | 运行设置与带标注的检索记录 |

只有在确实生成并检查 `.xlsx` 文件时，才可以声明 Excel 导出成功。没有 workbook 工具时，应提供 CSV。

## 如何解释结果

### “未发现直接研究”

应理解为“在已搜索的来源和时间范围内未识别到直接研究”。这不等于全世界没有相关研究。自动生成的 `AUTO-###` lead 只是“这次有界检索没有检索到证据边”，不是已证明的研究空白。

### Population Gap

Population Gap 可以是有效的研究方向。需要说明目标人群是否确实代表不足、数据集是否独立、测量和结局是否有增量价值，以及结果是否能够改善外推性或可迁移性。

### 新数据集

新数据集本身不是充分的新颖性依据。应检查来源人群、招募、暴露测量、随访、结局判定和数据独立性。

### 结果冲突

冲突结果可以产生研究机会。进一步检查人群、测量、结局定义、随访、调整集、设计和偏倚差异。

## 常见问题

### Web of Science 不可用

保留 PubMed 或其他可用来源，明确写出 Web of Science 未搜索。不要用其他来源替换后继续声称完成了 Web of Science 检索。

### 只有摘要

可以使用摘要级证据，但必须保留 `abstract only` 状态。不能把摘要中未报告的分析细节当作全文确认内容。

### 没有候选通过

报告“没有候选通过筛选”并列出原因。不要为了满足数量要求而补充弱候选。

## 发布到 GitHub 前检查

```bash
python -m unittest discover -s tests -v
python scripts/validate_skill.py .
```

发布前移除运行生成的临时输出和任何凭据。不要将 API key、机构 Cookie、访问令牌或私有数据提交到仓库。
