---
title: 项目配置契约
description: 规定项目适配与 Open Analytics 通用周报运行时的职责边界
type: spec
date: 2026-10-21
updated: 2026-10-21
---

# 项目配置契约

每个项目目录只维护项目事实、可选配置与凭据、上线记录、原始数据和历史报告；不复制本 Skill 的 `scripts/`、`tools/`、`templates/` 或 `references/portable/`。通过 MCP、浏览器或用户导出取数不要求本地脚本或 `.env`。仅运行可选 API 采集器时设置 `OPEN_ANALYTICS_PROJECT_ROOT` 指向项目目录，采集与校验代码只从 Open Analytics 执行。

---

## API 采集器配置（选择此方式时必填）

| 文件 | 用途 |
|------|------|
| project-config.yaml | 站点 ID、URL、GA4 生产 hostname、health 阈值、conversionEvents |
| brand-query-registry.yaml | 需要自动品牌词拆分时提供；无规则则不报告品牌份额 |

---

## 可选

| 文件 | 用途 |
|------|------|
| landing-page-rules.yaml | GA4 落地页分类 |
| content-catalog.yaml | 内容清单（slug、date、title）— merge 填 content.weeklyNewPosts |
| backlink-registry.yaml | 启用 Referral 自动匹配；格式和分析规则见 `portable/referral-analysis.md` |

---

## SKILL 覆盖（同目录可选）

若需定制语气/阈值/章节，可新增 `project-skill-overlay.md`：

- 站点一句话定位
- 周点击「正常」基线描述
- 额外章节（如多语言、多属性）
- 项目事实与判断必须自包含；可保留定位 Open Analytics 运行入口的运维路径，不复制通用规则

Agent 加载顺序：Open Analytics `SKILL.md` 与证据接入规则 → 项目 `project-skill-overlay.md`（若存在）→ 相关项目事实和可用配置。`config/*` 仅按实际存在的文件读取；项目 `SKILL.md` 若存在，只作入口，不再完整重写通用流程。

---

## 自包含检查清单（发给客户前）

- [ ] 无其他仓库路径、无客户名、无内网 URL
- [ ] `.env` 不在包内（仅 `.env.example`）
- [ ] `data/`、`reports/` 示例已剥离或脱敏
