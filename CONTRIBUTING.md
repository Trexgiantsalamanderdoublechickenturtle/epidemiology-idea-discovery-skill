# Contributing / 贡献指南

## 中文

感谢参与改进这个 Skill。提交改动时请遵守以下原则。

### 研究逻辑

- 以 `CODEX_HANDOFF.md` 为产品决策基准。
- 不要删除或弱化单 Exposure、单 Outcome、四类 Gap、证据置信度、拒绝候选和模拟同行评审规则。
- 不要把 Routine Methodological Extension 添加为第五类默认创新。

### 代码和测试

- 可复用的确定性逻辑放入 `scripts/epi_engine.py`。
- 新功能应配套一个聚焦测试。
- 运行 `python -m unittest discover -s tests -v`。
- 运行 `python scripts/validate_skill.py .` 并检查相对路径。
- 不要移除 generic runner 对 discovery panel/候选元数据的明确语义边界；`demo-*` 必须保持固定主题守卫和 DEMO 警告。

### 数据源和凭据

- 任何外部 API 都应记录访问前提、速率限制、错误和覆盖范围。
- 不要提交 API key、机构 Cookie、访问令牌或私有数据。
- 不要把未验证的检索结果写成确定性科研结论。

### Pull Request 内容

请说明改动目的、影响的研究规则、是否需要新接口，以及测试结果。

## English

Thank you for improving this Skill. Please follow these principles when contributing.

### Research logic

- Treat `CODEX_HANDOFF.md` as the product-decision baseline.
- Do not remove or weaken the one-Exposure, one-Outcome, four-gap, evidence-confidence, rejected-candidate, or simulated-peer-review rules.
- Do not add routine methodological extensions as a fifth default innovation category.

### Code and tests

- Put reusable deterministic logic in `scripts/epi_engine.py`.
- Add a focused test for every new behavior.
- Run `python -m unittest discover -s tests -v`.
- Run `python scripts/validate_skill.py .` and check all relative paths.
- Keep the generic runner's explicit semantic boundary for discovery panels/candidate metadata; `demo-*` modes must retain their fixed-topic guards and DEMO warning.

### Sources and credentials

- Document access prerequisites, rate limits, errors, and coverage for every external API.
- Never commit API keys, institutional cookies, access tokens, or private data.
- Do not present unverified retrieval results as established scientific conclusions.

### Pull requests

Describe the purpose, affected research rules, new interface requirements, and test results.
