# Epidemiological Research Idea Discovery Skill

## 流行病学研究选题发现 Skill

**Version 0.2.0 | One-time literature analysis | ChatGPT / Codex / DeepSeek Harness Skill**

[中文使用教程](docs/USAGE.zh-CN.md) · [English User Guide](docs/USAGE.en.md) · [Changelog](CHANGELOG.md) · [License](LICENSE) · [Product Handoff](CODEX_HANDOFF.md)

> **Status:** v0.2.0 is a research prototype: an Agent Skill plus bounded, deterministic helpers. It is not a systematic-review engine, and generic candidate design for arbitrary topics remains the Agent/user's semantic responsibility. Candidate ideas in the `demo-*` modes are format examples, not findings.
>
> **状态：** v0.2.0 是研究原型，由 Agent Skill 与有界的确定性 helper 组成；不是系统综述引擎。通用模式下，任意主题的候选课题设计仍由 Agent/用户承担语义判断；`demo-*` 中的候选是格式示例，不是研究发现。

---

## 中文简介

这是一个面向流行病学研究者的文献证据与研究选题发现 Skill。它从一个主要 Exposure、一个主要 Outcome 或二者开始，检索并整理可用文献，构建 Exposure–Outcome 证据图谱，区分真实研究机会与伪新颖性，并对候选课题进行可行性评估和模拟同行评审。

它的定位是一次性、可追溯的研究分析工作流。当前版本不建设长期文献数据库，不提供网页应用，也不承诺自动更新。

**v0.2 的重要变化：** 增加 `exposure-outcome`、`outcome-only`、`exposure-only` 三个通用运行模式；outcome-only/exposure-only 通过 discovery panel 让 Agent 明确列出要筛查的暴露或结局；加入 PubMed 重试/退避、显式日期窗口、Skill validator 和离线端到端测试。原有名称容易误解的三个模式已改名为 `demo-*`，它们包含预写候选，仅用于展示报告格式；对无关查询会拒绝运行。

### 主要能力

- 校验 Exposure 和 Outcome 输入，避免一次运行中混入多个主要变量。
- 支持 Association、Population、Outcome、Mechanistic 四类研究缺口。
- 归一化同义词、缩写和近似变量标签，避免把改名误判为新颖性。
- 区分原始研究、系统综述、Meta-analysis、protocol 和非经验性记录。
- 保留综述与其纳入的原始研究之间的关系，避免双重计数。
- 记录检索来源、查询、日期范围、结果数量、全文状态和证据置信度。
- 对结果冲突、新人群、新数据集和复制研究进行单独评价。
- 生成研究候选、淘汰原因和模拟同行评审。
- 输出 JSONL、CSV、Markdown，并支持有限度的 PubMed E-utilities 检索。

### 研究逻辑边界

- 每次运行最多一个主要 Exposure 和一个主要 Outcome。
- 默认时间窗为最近 10 年，可选 5 年、10 年、20 年或 inception-to-present。
- Methodological Gap 不作为第五类默认创新类别。
- 少量检索结果不等于已证明存在研究空白。
- Web of Science、引文追踪和全文访问必须在确实可用时才声明完成。
- 新人群或新数据集可以有价值，但需要说明独立性和增量贡献。
- outcome-only/exposure-only 的 discovery panel 是语义层，由 Agent 或用户提供；通用 runner 不会仅凭一个疾病名自动发明全部候选暴露/结局。
- `demo-*` 模式中的候选是预写示例，不是对用户主题的发现结果。

---

## English overview

This Skill is a traceable literature and research-idea discovery workflow for epidemiological research. It starts from one primary Exposure, one primary Outcome, or both. It maps the available evidence, distinguishes genuine opportunities from false novelty, assesses feasibility, and performs simulated peer review for serious candidates.

The product is designed for one-time analysis. Version 0.2 does not build a long-lived literature database, a web application, or an automatic update service.

**What changed in v0.2:** generic `exposure-outcome`, `outcome-only`, and `exposure-only` runner modes; discovery panels for the Agent's semantic exposure/outcome selection; PubMed retry/backoff; explicit search windows; a Skill validator; and offline end-to-end tests. The three old topic modes were renamed to `demo-*`: they contain pre-specified candidate exemplars, are for format demonstration only, and reject mismatched queries.

### Main capabilities

- Validate Exposure and Outcome inputs and reject multiple primary concepts in one run.
- Use exactly four primary gap categories: Association, Population, Outcome, and Mechanistic.
- Normalize synonyms, abbreviations, and near-equivalent labels without erasing meaningful measurement differences.
- Separate original studies, systematic reviews, meta-analyses, protocols, and non-empirical records.
- Link reviews to included primary studies and avoid double counting.
- Record sources, queries, date windows, result counts, full-text status, and evidence confidence.
- Evaluate conflicting results, new populations, new datasets, and replication value separately.
- Generate candidates, preserve rejected ideas, and run simulated peer review.
- Use generic runner modes for exposure+outcome, outcome-only, and exposure-only runs; use labeled demo modes only to inspect report formatting.
- Export JSONL, CSV, and Markdown, with a bounded PubMed E-utilities retrieval command.

### Research boundaries

- One run accepts at most one primary Exposure and one primary Outcome.
- The default window is the most recent 10 years. The supported alternatives are 5 years, 10 years, 20 years, and inception-to-present.
- Methodological Gap is not a fifth default innovation category.
- A small number of retrieved records does not prove that a gap exists.
- Web of Science, citation tracking, and full-text review are reported only when actually available and completed.
- A new population or dataset may be valuable when its independent contribution is defensible.
- The outcome-only/exposure-only discovery panel is a semantic input from the Agent or user; the generic runner does not invent a complete candidate concept list from a disease name alone.
- Candidate ideas in `demo-*` modes are pre-specified examples, not findings about the user's topic.

---

## Repository contents

```text
epidemiology-idea-discovery-skill/
├── SKILL.md                         # Skill entrypoint and operating rules
├── LICENSE                          # MIT
├── CHANGELOG.md                     # Version history
├── agents/openai.yaml               # Optional ChatGPT UI metadata
├── CODEX_HANDOFF.md                 # Product decisions and acceptance criteria
├── README.md                        # This bilingual overview
├── examples/run.json                # Synthetic deterministic-helper configuration
├── examples/outcome-only-panel.template.json  # Discovery-panel schema template
├── .github/workflows/tests.yml      # CI: tests + Skill validator
├── references/
│   ├── workflow.md                  # End-to-end workflow
│   ├── search-protocol.md           # Search and citation protocol
│   ├── literature-schema.md         # Structured literature schema
│   ├── idea-evaluation.md           # Gap, novelty, feasibility, peer review
│   ├── output-spec.md               # Markdown and workbook specification
│   ├── runner-modes.md              # Generic modes, panels, candidate JSON, demos
│   └── tool-capability-matrix.md    # Capability and fallback rules
├── scripts/
│   ├── epi_engine.py                # Deterministic helper and PubMed adapter
│   ├── generic_discovery.py         # Generic panel/evidence-map orchestration
│   ├── semantic_report.py           # Legacy demo semantic report
│   ├── run_full_analysis.py         # CLI: generic and demo modes
│   └── validate_skill.py            # Lightweight Skill/package validator
└── tests/
    ├── test_cases.json              # Handoff test-case index
    ├── test_epi_engine.py           # Deterministic helper tests
    ├── test_semantic_report.py      # Legacy demo tests
    └── test_generic_pipeline.py     # Generic modes + network retry tests
```

---

## Installation and use in ChatGPT, Codex, or DeepSeek Harness

### 中文

1. 下载或克隆本仓库。
2. 在 ChatGPT 的 Skills 页面选择上传 Skill，上传 `epidemiology-idea-discovery-skill` 文件夹或 ZIP。
3. 在 Codex 中把该目录放入可发现的 Skills 目录。
4. 在 DeepSeek Harness 中把该目录复制到用户级 `~/.dsh/skills/`，或项目级 `<project>/.dsh/skills/`。Skill 会出现在会话技能目录中，无需重启。
5. 使用一个明确的研究请求，例如“评估膳食钠与高血压的研究空白”。也可以只给疾病，例如“我想研究高血压，但还没想好暴露”；此时 Skill 会先让 Agent 建立候选暴露 panel，再进入检索和证据评估。
6. 如果使用本地 CLI，通用模式需要 discovery panel 或候选 JSON（见 `references/runner-modes.md`）；不要用 `demo-*` 模式回答真实研究问题。
7. 如果需要真实检索，确认目标环境具备 PubMed 或可在本地运行 Python helper；Web of Science 和引文追踪不是本包自带能力。

Skill 会根据实际工具状态披露已搜索的数据库和未提供的能力。没有接口时，它不会把通用网页搜索描述成 Web of Science，也不会虚构引文关系或全文审阅。

### English

1. Download or clone this repository.
2. In ChatGPT Skills, choose Upload a Skill and upload the `epidemiology-idea-discovery-skill` folder or ZIP.
3. In Codex, place the directory in a discoverable Skills location when appropriate.
4. In DeepSeek Harness, copy the directory into the user-level `~/.dsh/skills/` or project-level `<project>/.dsh/skills/` root. It appears in the session skill catalog without a restart.
5. Start with a focused request such as “evaluate research gaps for dietary sodium and hypertension”. You can also provide only a disease, such as “I want to study hypertension but do not know which exposure to choose”; the Skill then asks the Agent to build an exposure discovery panel before retrieval and evidence assessment.
6. For local CLI use, generic modes require a discovery panel or candidate JSON (see `references/runner-modes.md`); do not use `demo-*` modes to answer real research questions.
7. For live retrieval, confirm that the target environment has PubMed or can run the local Python helper; Web of Science and citation tracking are not bundled capabilities.

The Skill reports which databases were actually searched and which capabilities were unavailable. It does not describe generic web search as Web of Science and does not invent citation relationships or full-text review.

---

## Local helper quick start

The helper uses only Python standard libraries and does not create a persistent database. It has been run locally on Python 3.8.8; the CI workflow is configured for Python 3.11–3.13. Generic runner modes build query-level evidence maps and classify publication types; they do not perform semantic study-level extraction (design, population, effect direction) from abstracts. That remains the Agent workflow.

### Validate a configuration

```bash
python scripts/epi_engine.py validate examples/run.json
```

### Run a one-time analysis from supplied records

```bash
python scripts/epi_engine.py run examples/run.json outputs/run-001
```

The output directory contains a run manifest, normalized publication records, an evidence map, candidate tables, a search log, and `report.md`.

### Retrieve a bounded PubMed set

```bash
python scripts/epi_engine.py pubmed \
  "dietary sodium AND hypertension" \
  outputs/pubmed.json \
  --start-date 2016-12-17 \
  --end-date 2026-12-17 \
  --retmax 100
```

The PubMed command uses public NCBI E-utilities. It records the query, date window, total result count, retrieved count, and retrieved metadata. It does not provide Web of Science or citation relationships.

### Run a generic exposure–outcome report

Use the full runner when the expected output is an evidence map and report rather than a raw retrieval export. The generic modes do not invent candidate ideas when an evidence edge exists; supply `--candidates` for idea-level screening.

```bash
python scripts/run_full_analysis.py \
  --mode exposure-outcome \
  --exposure "dietary sodium" \
  --outcome "hypertension" \
  --query '(("dietary sodium"[Title/Abstract] OR "sodium intake"[Title/Abstract] OR "salt intake"[Title/Abstract]) AND (hypertension[Title/Abstract] OR "high blood pressure"[Title/Abstract]))' \
  --exposure-terms "dietary sodium, sodium intake, salt intake" \
  --outcome-terms "hypertension, high blood pressure" \
  --research-focus 'nutrition epidemiology; sodium' \
  --start-date 2016-12-17 \
  --end-date 2026-12-17 \
  --retmax 100 \
  --output-dir outputs/sodium-hypertension
```

If `--query` is omitted, the runner builds a direct query from the concept terms and their synonyms. Without `--candidates`, it creates an automatic Association lead only when no evidence edge is retrieved; otherwise the report states that candidate design is still required.

### Run an outcome-only exposure discovery panel

Outcome-only mode requires an exposure panel JSON. The Skill/Agent builds the panel from recent reviews, preliminary searches, and domain reasoning; the runner then performs the reproducible screening.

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

The panel schema and candidate metadata rules are documented in `references/runner-modes.md`; `examples/outcome-only-panel.template.json` is a schema template (replace its example concepts before use). For exposure-only mode, use `--outcome-panel` with the same schema. Do not treat `demo-*` modes as generic runners.

### Run the tests

```bash
python -m unittest discover -s tests -v
```

---

## Configuration example

`examples/run.json` shows the complete shape accepted by the helper. The records in that file are synthetic fixtures and must not be treated as real evidence.

```json
{
  "execution_date": "2026-12-17",
  "search_period": 10,
  "exposure": "dietary sodium",
  "outcome": "hypertension",
  "concept_dictionary": {
    "Dietary sodium": ["sodium intake", "salt intake"],
    "Hypertension": ["high blood pressure"]
  },
  "source_status": {
    "PubMed": "searched",
    "Web of Science": "unavailable",
    "citation tracking": "unavailable",
    "full text": "abstract only"
  },
  "search_log": [],
  "records": [],
  "candidates": []
}
```

### Configuration fields

| Field | Required | Description |
|---|---:|---|
| `exposure` | One of exposure or outcome | One primary exposure or construct |
| `outcome` | One of exposure or outcome | One primary outcome or condition |
| `search_period` | No | `5`, `10`, `20`, or `inception-to-present` |
| `execution_date` | No | ISO date used to calculate the search window |
| `concept_dictionary` | No | Canonical concepts and synonyms |
| `source_status` | No | Actual status for each source |
| `search_log` | No | Queries, counts, dates, and errors |
| `records` | No | Retrieved or user-supplied publication records |
| `candidates` | No | Structured candidate ideas for deterministic screening |

---

## Output files

Generic runs write the following files for a one-time run.

- `run_manifest.json` records the execution date, explicit time window, source status, and counts.
- `publications.jsonl` and `publications.csv` contain normalized publication records.
- `duplicate_records.jsonl` preserves records removed during deduplication.
- `evidence_map.jsonl`, `evidence_map.csv`, and `evidence_map.json` summarize normalized Exposure–Outcome edges.
- `review_links.jsonl` and `review_links.csv` link reviews to included primary records.
- `candidate_ideas.jsonl`, `candidate_ideas.csv`, and `candidate_ideas.json` contain recommended and rejected candidates.
- `search_log.jsonl`, `search_log.csv`, and `search_log.json` preserve the search trace, including bounded-retrieval and retry-policy fields.
- `report.md` contains the evidence map, discovery panel (if any), candidate details, screening, and limitations.
- `discovery_panel.csv` and `discovery_panel.json` exist for outcome-only/exposure-only panel runs.
- `run_config.json` records the compact run settings; `retrieved_records.json` preserves the annotated retrieved records.

`demo-*` runs additionally write the legacy semantic files (`semantic_records.*`, `evidence_edges.*`, `candidate_ideas.*`, `qualified_report.md`) and a `report.md` copy. The demo report begins with a DEMO MODE WARNING.

An Excel workbook can be produced only when the target environment provides a tested workbook exporter. CSV is the reliable fallback.

---

## Data-source capability boundary

| Capability | Version 0.2 status | What is required |
|---|---|---|
| PubMed metadata and abstracts | Supported through bounded E-utilities command with retry/backoff | Network access, optional API key and email |
| Web of Science | Optional, not bundled | Clarivate API or authorized institutional interface |
| Backward citation tracking | Optional, not bundled | A source exposing references or lawful full text |
| Forward citation tracking | Optional, not bundled | WoS, OpenAlex, or another citation source |
| Open full text | Optional, not bundled | PMC, Europe PMC, Unpaywall, or lawful access |
| Markdown, JSON, CSV | Supported | Local file access |
| Excel XLSX | Environment-dependent | Tested spreadsheet or XLSX exporter |

The Skill must report unavailable sources explicitly. No credential, subscription, paper, identifier, or search result may be invented.

---

## Scientific evaluation model

The workflow separates the following dimensions.

- Association novelty
- Population novelty
- Dataset novelty
- Replication value
- Scientific plausibility
- Data feasibility
- Methodological feasibility
- Publication potential

The workflow does not collapse these dimensions into a pseudo-precise total score. Serious candidates receive a critical simulated peer review covering novelty overstatement, design validity, bias, outcome reliability, event count, multiple testing, and required improvements.

---

## Testing and quality assurance

The test suite covers the 13 handoff cases, four semantic demo checks, generic-mode/panel checks, and network-retry checks. The full suite is offline and currently contains 28 tests.

1. Exposure-only input
2. Outcome-only input
3. Exposure plus Outcome
4. Missing topic
5. Multiple exposures or outcomes
6. Same association under different labels
7. New population replication
8. New dataset with overlapping population
9. Conflicting results
10. Review plus included primary studies
11. Abstract-only evidence
12. Web of Science unavailable
13. No candidate passes screening

The package should pass both the Python test suite and the Skill validator before release:

```bash
python -m unittest discover -s tests -v
python scripts/validate_skill.py .
```

---

## Privacy, credentials, and reproducibility

- Do not commit API keys, institutional cookies, access tokens, or private datasets.
- Use environment variables or the host connector for credentials.
- Keep query strings, dates, counts, source status, and errors in the run log.
- Treat user-supplied records as unverified until their provenance is recorded.
- Temporary outputs may be deleted after the analysis unless the user chooses to archive them.

---

## Contributing

Please preserve the research logic in `CODEX_HANDOFF.md` when proposing changes. New features should include a focused test and should document whether they require an external API, subscription, or connector.

Do not add a persistent database, web interface, multi-exposure input matrix, or methodological novelty category without changing the product scope explicitly.

---

## License

MIT License. See [`LICENSE`](LICENSE). If you use the Skill in research outputs, cite the repository and record the version/commit; the Skill is a research aid, not a substitute for a systematic review or methodological peer review.
