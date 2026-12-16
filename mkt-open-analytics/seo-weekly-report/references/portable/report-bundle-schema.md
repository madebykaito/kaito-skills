---
title: Report Bundle Schema
description: 定义完整 SEO 周报数据包的字段和含义
type: spec
date: 2026-10-21
updated: 2026-10-21
---

# report-bundle JSON Schema v1.0.0

本 Schema 只约束可选 Node API 采集器的 JSON 产物，不是周报必须提交的输入格式。GA MCP、内置浏览器／computer use 与用户导出按 [周报证据接入契约](evidence-intake.md) 提供可回查证据，无需伪造同构 bundle。

文件命名：`data/seo-report-bundle-{YYYY-MM-DD}.json`（日期 = current 周周日）

---

## 顶层

| 字段 | 类型 | 说明 |
|------|------|------|
| schemaVersion | string | `"1.0.0"` |
| source | string | `api-auto` \| `partial`；手动报告不由 merge 生成 bundle |
| fetchedAt | ISO8601 | 合并时间 |
| project.id | string | 来自 project-config |
| period.current / previous | {start,end} | YYYY-MM-DD |
| inputs | object | 本次实际合并的各来源、原始采集时间和属性标识；缺源为 null |
| gsc | object \| null | GSC 块 |
| ga4 | object \| null | GA4 块 |
| bing | object \| null | Bing 块 |
| content | object | 可选 catalog |
| supplements | object | 预留 + 手动块解析结果 |
| extensions | object | **预留** Ads/Social（见 extensions.md） |
| healthCheck | object | D0–D5 |

---

## gsc

```json
{
  "overall": { "clicks", "impressions", "ctr", "avgPosition" },
  "overallPrev": { "..." },
  "overallScope": "gsc-property-web",
  "dimensionRowsScope": "returned-rows-only",
  "dimensionRowLimits": { "page": { "currentRows", "previousRows", "currentAtCap", "previousAtCap" } },
  "overallChange": { "clicksPct", "impressionsPct" },
  "branded": { "clicks", "impressions", "share" },
  "nonBranded": { "clicks", "impressions", "share" },
  "pages": [{ "url", "clicks", "impressions", "ctr", "position", "clicksPrev", "rowPresentCurrent", "rowPresentPrevious", "..." }],
  "queries": [{ "query", "clicks", "isBranded", "rowPresentCurrent", "rowPresentPrevious", "..." }],
  "countries": [],
  "devices": []
}
```

新采集器的 `overall` 通过无维度属性级查询取得，不能用 page/query 行求和代替；它覆盖整个 GSC 属性，不自动等于客户指定的页面家族。旧包可能标记 `legacy-page-row-sum-unverified`，不可称为全站总量。`pages`、`queries` 只保留本期/上期高值及两期均有返回行的变化候选，绝非全量行；`dimensionRowLimits` 暴露原始维度查询是否达到 25,000 行上限。`rowPresentCurrent/Previous=false` 时对应指标是 `null`（未返回，不等于真实 0），不得自动算增减。`branded.share` 的分母是返回的可见 query 点击之和，不是 GSC overall；`*Pct` 在上期为 0 时为 null，不得写成 100%。

GA4 原始文件必须有 `parserVersion: 2`：多日期范围由返回行中的隐式 `dateRange` 维度区分，而非每行两套交替指标列。合并器拒绝旧解析器产物，需重新拉取。`ga4.overview.totalUsers` 来自无业务维度的整期 GA4 查询，不可把每日或渠道的用户数相加冒充整期去重用户。

---

## ga4

```json
{
  "overall": { "sessions", "totalUsers", "screenPageViews", "engagedSessions" },
  "overallPrev": { "..." },
  "organicSearch": { "sessions", "sessionsPrev" },
  "channels": [{ "channel", "sessions", "sessionsPrev", "screenPageViews" }],
  "topPages": [{ "path", "pageType", "sessions", "sessionsPrev" }],
  "events": [{ "eventName", "eventCount", "eventCountPrev" }],
  "aiAssistant": { "sessions", "sessionsPrev", "sources": [] }
}
```

`aiAssistant`：当渠道含 `AI Assistant` 或 project-config 配置 regex 时填充。

---

## bing

```json
{
  "overall": { "clicks", "impressions", "ctr", "avgPosition" },
  "overallPrev": { "..." },
  "pages": [],
  "queries": [],
  "crawlIssuesCount": 0
}
```

---

## healthCheck

| 键 | 含义 |
|----|------|
| d0_dataSource | api-auto / partial；手动报告在报告中单独标明 |
| d1_periodAligned | 周期是否 Mon–Sun 对齐 |
| d2_gscDimensionsComplete | pages, queries, countries, devices 是否均有数据 |
| d3_ga4Present | bool |
| d3_bingPresent | bool |
| d4_pageOverlapRate | GSC page path 与 GA4 topPages path 交集比例；缺任一源时为 null |
| d5_magnitudeReasonable | GSC 点击是否在项目自定区间；缺 GSC 或未配置区间时为 null |

Agent 生成报告时**必须先读 healthCheck**，异常须在文首标注。

---

## supplements（预留）

```json
{
  "manualBlocksParsed": false,
  "backlinksTracked": [],
  "weeklyContent": []
}
```

手动块由 Agent 读 `templates/` 文本，不必写入 JSON；若需程序化可后续扩展 parser。

---

## extensions（空对象占位）

```json
{
  "paidAds": null,
  "social": null,
  "landingConversionMap": null
}
```

见 `references/extensions.md`。
