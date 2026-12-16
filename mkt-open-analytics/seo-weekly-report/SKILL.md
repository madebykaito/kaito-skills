---
name: seo-weekly-report
description: Generate an evidence-led SEO weekly report from GSC, GA4 and optional Bing using connected tools, browser, API or exports, with source-specific health checks.
metadata:
  version: 1.4.0
  locale: zh-CN
  load-rule: progressive-disclosure
  max-primary-lines: 500
  schemaVersion: 1.0.0
  ssot-portable: references/portable/
---

# SEO 周报 · 通用引擎

**这是什么**：Open Analytics 的完整 SEO 周报入口。优先使用当前工作环境中已授权的数据入口：GA4 可由 Analytics MCP 读取，GSC 与 Bing Webmaster Tools 可由 Codex 内置浏览器操作；API 脚本与平台导出是可选的取数路径，不是完成周报的前提。Agent 基于取得的证据生成 Markdown 周报。Python `weekly-organic-performance` 只是单周期页面摘要，不是另一套完整周报。

**不是什么**：

- 不是实时看板（WorkBuddy 等读 bundle JSON 另建）
- 不是 Google Ads / 社媒完整归因（见 `references/extensions.md`）
- 不是 GTM/GA4 安装教程（站点需已接好测量）

**渐进式加载**：默认只读本文件。取数时读取 `references/portable/evidence-intake.md`，成稿时读取 `references/portable/report-template.md`；其他参考资料按问题选读，不机械全量加载。客户配置由外部提供，不把客户事实写进本仓库。

**取数方式**：先确认本次可用的 MCP、浏览器登录态、API 或导出，以及项目在各平台的属性和权限。使用 GA MCP／内置浏览器时不要求客户目录存在 `.env`。仅在选择本 Skill 的 API 采集器时，才设置 `OPEN_ANALYTICS_PROJECT_ROOT` 并从 `scripts/` 执行命令；客户配置、凭据和数据仍留在客户目录。不要把客户事实复制进公开仓库。

---

## §0 如何使用

### 触发语

```text
按 seo-weekly-report/SKILL.md 执行：
- 项目根：./（本文件夹）
- 报告周结束日：2026-08-23（周日，可选；默认上周日）
- 取数方式：connected（GA MCP + GSC/Bing 内置浏览器）| api | export；按实际可用来源组合
- 项目执行记录：有则提供，不强制套四个文本块
- 上周报告（可选）：reports/{project-id}-seo-weekly-{prev}.md
```

### 输入

| 输入 | 必填 | 说明 |
|------|:---:|------|
| 项目属性与页面范围 | ✅ | 可来自客户配置或已核验的项目文档；逐项确认 GSC、GA4、Bing 属性及生产 hostname |
| `config/project-config.yaml` | API 模式 | 采集器读取的站点 ID、GA4 hostname、可选阈值和事件配置 |
| `config/brand-query-registry.yaml` | 品牌拆分时 | 品牌词规则；缺失则不报告品牌份额 |
| `scripts/.env` | API 模式 | 仅供本地 API 采集器使用；MCP／浏览器模式不需要 |
| `data/seo-report-bundle-*.json` | API 模式 | `npm run fetch-all` 产出；连接态和导出模式可直接使用可核验证据 |
| `templates/*.txt` | 可选 | 内容、外链、观察、项目状态；也可由项目执行记录提供 |
| 上周报告 | 可选 | 环比叙事与延续动作 |
| `backlink-registry.yaml` + 当期 Referral 证据 | 可选 | 仅在要求外链 Referral 分析时加载；证据可来自 MCP、界面、导出或 API bundle |

### 输出

| # | 交付物 | 路径 |
|---|--------|------|
| 1 | 数据证据与来源记录；API 模式另有合并数据包 | 项目数据目录或平台记录；API 包为 `data/seo-report-bundle-{YYYY-MM-DD}.json` |
| 2 | 周报 Markdown | `reports/{project-id}-seo-weekly-{YYYY-MM-DD}.md` |
| 3 | 健康检查摘要 | 写入报告 §1 + 文首 quote |

### 每周取数与成稿

1. 确认报告对象、页面所有权、时区、当前/对比周期，以及各平台属性。不要把站点全量数据误称为某仓库页面数据。
2. 按实际可用性选取 GA MCP、已登录的 Codex 内置浏览器、用户导出或 API；不同来源可混用，没有固定优先级。逐项记录实际日期窗口、过滤条件、数据新鲜度与不可用项。没有权限或界面数据尚未处理完时如实降级。
3. API 已配置且适合批量复跑时，可运行本 Skill 的采集器形成 bundle；选择其他方式时无需这一步。不能因项目没有 `.env` 就判定周报无法执行。
4. 对齐各来源的窗口和页面范围，核对项目上线记录与上期报告；每个数字必须能回溯到当期平台数据、导出或 bundle，再按报告模板成稿。真实数据与私有凭据不进入公开仓库。

各取数方式的共同证据要求见 **`references/portable/evidence-intake.md`**；仅选择 API 采集器时才读取 **`references/portable/api-setup.md`**。

### Agent 执行顺序

```
确认项目属性、页面范围与本次可用的取数方式
→ 读取 MCP／浏览器当期证据，或 API bundle／导出；不得只凭手动执行块写数据周报
→ 按 D0–D5 独立核对每个来源的实际周期、过滤器、维度和新鲜度；有 bundle 时读取 healthCheck 与 inputs.fetchedAt，不能把 merge 时间当来源新鲜度
→ 读取项目执行记录与可用的手动块
→ 可选读上周 reports/*.md
→ 按 references/portable/report-template.md 先建立事实与证据链，再生成 reports/*.md
→ 不编造任何当期证据中不存在的数字
```

所有 GA4 页面与渠道结论都应核对生产 hostname；API 模式由 `config/project-config.yaml` 提供过滤值，MCP／界面模式须记录实际过滤条件，避免 localhost、预览域或其他站点污染周报。

### 可选覆盖

同目录若有 `project-skill-overlay.md`，在读完本文件后读取（语气、基线、额外章节）。**禁止**引用文件夹外路径。

---

## §1 数据包（bundle）

API 采集模式的命名为 `data/seo-report-bundle-{YYYY-MM-DD}.json`（日期 = current 周周日）。MCP／浏览器模式不要求先造一个同构 JSON。

**Schema**：`references/portable/report-bundle-schema.md`（`schemaVersion: 1.0.0`）

**校验**：

```bash
python tools/validate_bundle.py data/seo-report-bundle-YYYY-MM-DD.json
python tools/week_period.py --week-end 2026-08-23
```

### 关键块

| 块 | 用途 |
|----|------|
| `gsc` | 搜索点击、品牌/非品牌、top queries/pages |
| `ga4` | 渠道、落地页、Key events、`aiAssistant` |
| `bing` | 第二搜索引擎、 crawl issues |
| `content.weeklyNewPosts` | 来自 `content-catalog.yaml`（可选） |
| `healthCheck` | API bundle 的 D0–D5；无 bundle 时按相同问题人工核对并在报告列明 |
| `extensions` | 预留 Ads / Social / landing×转化（当前为 null） |

---

## §2 健康检查 D0–D5

详表：**`references/portable/health-check.md`**

生成报告前必须处理：

| ID | 失败时 Agent 行为 |
|----|-------------------|
| D0 | 标注每个来源是 MCP、浏览器、API 还是导出；缺失来源只跳过依赖章节，Bing 缺失不使 GSC+GA4 报告整体失效 |
| D1 false | **停止无条件周环比**；修正周期或保留平台真实窗口并明确不可直接对比 |
| D2 缺维度 | 对应 GSC 小节标注「数据不可用」 |
| D3 无 GA4/Bing | 跳过 §3 或 §5 |
| D4 低于项目阈值 | 文首 ⚠️ 页面对齐率低；§4 交叉解读保守；没有双源数据时为未知 |
| D5 false | 文首 ⚠️ 点击量超出项目自定区间，核对属性与周期；未配置区间时为未知 |

---

## §3 品牌词拆分

规则在 `config/brand-query-registry.yaml`；逻辑说明见 **`references/portable/brand-query-split.md`**。

报告 §2.2 使用 `gsc.branded` / `gsc.nonBranded`，勿用 query 加总冒充 overall（匿名 query 被 GSC 隐藏）。

---

## §4 报告结构与写作

成稿与验收规范：**`references/portable/report-template.md`**。它决定分析深度和动态章节，不能把 `weekly-organic-performance` 的页面对照摘要当作本 Skill 的完整周报。

**路径**：`reports/{project.id}-seo-weekly-{period.current.end}.md`

**原则**：

- 中文正文；URL、事件名、渠道英文名保留
- 每个数字可追溯到当期 MCP／浏览器记录、平台导出或 bundle；执行块不是平台指标的替代品
- 新采集的 GSC `overall` 来自无维度的属性级查询，不从 page/query 行求和；项目只分析部分页面时，属性总览不能冒充项目页面族总量。旧数据包若标记 `legacy-page-row-sum-unverified`，须重新拉取或只按页面样本解读。品牌词仅匹配可见 query，发布前抽检短品牌词误判。
- 页面/查询候选同时保留本期、上期和大幅变化的行；前期有而本期未返回的 URL/查询需保留供核查，但“未返回”不是本期真实 0，不能直接宣称下跌。
- 报告必须给出具体变化、主要贡献与抵消、数据边界和可复核动作；只有数字表而没有判断，不算完成周报。
- 早期站点 0 点击：写「基数低，看趋势不看绝对值」
- 环比只比较同来源、等长且对齐的 current / previous；无法严格对齐时分别呈现窗口与限制，不伪造周环比。上期为 0 时写绝对变化，不写百分比

### 手动块映射

| 模板文件 | 报告章节 | 说明 |
|----------|----------|------|
| `templates/content-weekly-block.txt` | 上线与观察窗口 | `===CONTENT===` 区间 |
| `templates/backlinks-weekly-block.txt` | 条件性引荐分析 | `===BACKLINKS===` |
| `templates/observations-block.txt` | 异常解释与待验证事项 | `===OBSERVATIONS===` |
| `templates/project-status-block.txt` | 决策与下期复核 | `===PROJECT_STATUS===` |

格式见 **`references/portable/manual-blocks.md`**。

---

## §5 指标 glossary

Agent 解释指标时读 **`references/portable/metrics-glossary.md`**（GSC clicks vs GA4 sessions 等）。

---

## §6 可选扩展

扩展按状态加载；不得因存在文档就假装项目已提供对应数据：

| 模块 | 状态与文档 |
|------|------|
| Paid Ads | 未接入；`references/extensions.md` §1 |
| Social | 未接入；§2 |
| 落地页 × 转化 | 未接入；§3 |
| 外链 registry 自动对账 | 项目提供 registry 与 Referral 数据时读取 `references/portable/referral-analysis.md`；自动模式从本 Skill 的 `scripts/` 运行 `npm run fetch-referral-all` |
| 看板 | 未接入；§5，只读 bundle，本包不建 UI |

未接入模块可提及「待接入」。Referral 模式只有在项目输入齐全时启用，**勿假装已有任何来源的当期数据**。

---

## §7 连接态与导出模式（无项目 API 凭据也可执行）

使用 GA MCP、已登录的 GSC/Bing 内置浏览器或平台导出时，`merge` 不会替这些来源自动生成数据包：

1. 直接读取可用平台的当期总览、页面和查询样本；需要精算或留存时导出 XLSX/CSV。每个来源记录属性、实际日期、搜索类型/渠道、hostname、筛选器和数据完成状态。只有执行块、没有平台指标时只能写执行记录。
2. Agent 独立核对总览与维度样本，不用可见 top rows 相加冒充全站总量，也不把上周报告当本周原始数据。缺失维度时裁剪相关章节。
3. 文首分别标注「GA MCP」「GSC 内置浏览器」「Bing 内置浏览器」「平台导出」等实际来源及限制；不因其中一个来源采用 API 就把整份报告写成 `api-auto`。

---

## §8 可选 API 采集器命令

在 `scripts/` 目录：

| 命令 | 作用 |
|------|------|
| `npm run fetch-gsc` | `data/gsc-weekly-*.json` |
| `npm run fetch-ga4` | `data/ga4-weekly-*.json` |
| `npm run fetch-bing` | `data/bing-weekly-*.json` |
| `npm run merge` | `data/seo-report-bundle-*.json` |
| `npm run fetch-all` | 上述全部 |

环境变量 `REPORT_WEEK_END=YYYY-MM-DD`（周日）可固定报告周。

---

## §9 发给客户前自检

见 **`references/project-skill-contract.md`** 末尾清单：

- [ ] 无其他仓库路径、无客户名、无内网 URL
- [ ] `.env` 不在包内（仅 `.env.example`）
- [ ] `data/`、`reports/` 已脱敏或清空
- [ ] 本 SKILL + `references/portable/` 可离线运行

---

## §10 文件索引

| 路径 | 读者 |
|------|------|
| `README.md` | 人类概览 |
| `SKILL.md` | Agent 主流程（本文件） |
| `references/portable/api-setup.md` | 人类配 API |
| `references/portable/evidence-intake.md` | MCP、浏览器、导出与 API 的共同证据入口 |
| `references/portable/report-bundle-schema.md` | Agent / 集成 |
| `references/portable/report-template.md` | Agent 成稿 |
| `references/portable/referral-analysis.md` | 可选的外链 Referral 归因与专项报告契约 |
| `references/extensions.md` | 未来 Ads/Social/看板 |
| `config/*.example.yaml` | 复制后改名 |

---

## §11 故障排查

| 现象 | 可能原因 | 处理 |
|------|----------|------|
| GSC 403 / 404 | 服务账号未加 Full 权限；`GSC_SITE_URL` 与属性不一致 | 核对 Search Console 用户列表与 URL 前缀（含尾斜杠） |
| GA4 403 | 服务账号未加 Property Viewer | GA4 Admin → Property access |
| Bing HTTP 401 | API Key 无效或站点未验证 | 重新 Generate API Key |
| `fetch-all` 跳过 Bing | 未设 `BING_API_KEY` | 可选；GSC 与 GA4 齐全时 `d0_dataSource=api-auto` |
| `d1_periodAligned=false` | `REPORT_WEEK_END` 不是周日 | 改为该周周日，如 `2026-08-23` |
| `d4` 过低 | GSC page path 与 GA4 landingPage 不一致 | 检查 trailing slash、多域名；见 landing-page-rules |
| GSC 点击为 0 | 新站 / 属性 URL 错误 / 数据延迟 2–3 天 | 确认属性；早期站点看趋势 |
| merge 找不到文件 | 未跑 fetch 或 `REPORT_WEEK_END` 与文件名后缀不一致 | 统一环境变量后重跑 |
| 品牌词全为非品牌 | 未复制 `brand-query-registry.yaml` | 从 example 复制并填 patterns |
