---
title: 手动块规范
description: 定义周报人工补充信息的输入和使用边界
type: spec
date: 2026-10-21
updated: 2026-10-21
---

# 手动块规范

平台指标之外的执行与观察信息，可从项目台账或下列可选人工块提供；无需为了执行周报强制创建四个文件。

| 块名 | 模板文件 | 用途 |
|------|----------|------|
| `===CONTENT===` | content-weekly-block.txt | 新发布/更新内容与索引状态 |
| `===BACKLINKS===` | backlinks-weekly-block.txt | 购买/获得外链 |
| `===PROJECT_STATUS===` | project-status-block.txt | 技术 SEO / 执行项 |
| `===OBSERVATIONS===` | observations-block.txt | 异常与假设 |

**周期规则**：`week_start` / `week_end` 应与所述执行窗口一致；若使用 API bundle，再核对其 `period.current`。上线动作日与平台可用数据日不同则分别标明，不强行抹平。

---

## Agent 处理要求

1. 解析 YAML 风格字段（冒号后内容）
2. `===CONTENT===.published` 与当期 GSC/GA4 可见页面证据对照；只有来源覆盖该 URL 与窗口时才报告首周点击、sessions 或展示
3. `===BACKLINKS===` → 报告外链章；若有 GA4 Referral 可交叉提及（不强制）
4. 若某块为空且项目台账也无此类证据，省略不适用章节或注明项目执行信息未提供；不把缺失写成零产出

---

## UTM 提醒（外链投放）

外链若带 campaign，建议：

- `utm_source` / `utm_medium` / `utm_campaign`
- 便于 GA4 Source/Medium 报告核对（**Paid/Social 完整归因见 extensions.md**）
