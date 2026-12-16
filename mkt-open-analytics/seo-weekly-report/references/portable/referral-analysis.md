---
title: Referral 外链归因与专项报告
description: 定义外链登记表、GA4 Referral 采集与证据分级，禁止将域名流量误写为单篇文章效果。
type: spec
date: 2026-10-21
updated: 2026-10-21
---

# Referral 外链归因与专项报告

仅在项目提供 `backlink-registry.yaml`，并要求分析已追踪外链的 Referral 表现时读取本文件。普通 SEO 周报不加载。

## 1. SSOT 边界

| 信息 | 单一维护源 |
|---|---|
| 通用归因顺序、健康检查、报告结构 | 本文件 |
| 项目域名、排除域、事件名、外链状态与目标页 | 项目的 `backlink-registry.yaml` |
| 项目页面分类 | 项目的 `landing-page-rules.yaml` |
| 当周数值 | `referral-bundle-YYYY-MM-DD.json` 或当周 GA4 导出 |

不得把示例阈值、历史报告或项目说明反向写成产品事实。

## 2. 输入与模式

自动模式至少需要：

- `backlink-registry.yaml`：读取 `status: live` 的记录；
- `referral-bundle-YYYY-MM-DD.json`：本周与上周两个等长周期；
- 项目页面分类规则；
- 上周报告和当周外链变更可选。

执行器位于本 Skill 的 `scripts/referral/`，从 `scripts/` 运行 `npm run fetch-referral-all`；设置 `OPEN_ANALYTICS_PROJECT_ROOT` 指向项目的 Referral 报告目录。项目只保存 registry、分类规则、私有 `.env`、数据和历史报告，不复制通用脚本。自动采集须固定生产 `ga4Hostname` 和 GA4 `Referral` 渠道，且原始数据的 `parserVersion` 必须为 2；旧版多周期结果需要重拉。

手动降级模式使用 GA4 导出的 Referral `Session source / medium`、`Landing page × Session source`、可选的 `Page referrer × Landing page` 与事件数据。缺少哪类数据，就跳过依赖它的结论并标注精度限制。

## 3. 归因规则

按以下证据层级报告，禁止跨层偷换或重复计数：

1. `pageReferrer` 的域名和文章 path 精确匹配 registry URL，只说明出现了文章级引用信号；事件级 referrer 的 `sessions` 不当作可靠单篇文章流量。
2. `sessionSource` 匹配 registry domain，是域名级候选 sessions，不等于该篇外链带来的 sessions。多篇文章共享域名时，单篇 sessions 留空，不均分、不复制。
3. 若有专属且已验证的 UTM campaign/content，可另行做链接级归因；当前执行器不推断此层。

即便域名只登记一篇文章，域名流量也只能标为“该文章的候选来源域流量”，因为同域可能有未登记的入口。全站 Referral 总量取经过 hostname 和渠道筛选的无维度查询；不得相加各 source 的 `totalUsers`。`pagePath × source` 和 referrer 报表只做诊断，不能以其行总和替代全站总量。自有域、支付域和 registry 排除域不计入候选域名。

## 4. 数据健康

生成分析前检查：

| 检查 | 失败处理 |
|---|---|
| 当前与对比周期等长且对齐 | 停止环比计算 |
| registry 至少一条 live 记录 | 不生成单链分析 |
| GA4 Referral 数据存在 | 标明零数据或属性/周期待核查 |
| `pageReferrer` 证据 | 缺失或覆盖不足时明确只报告域名级候选 |
| 量级与历史基线合理 | 标注属性、hostname 或筛选器风险 |

必须区分“真实零流量”和“无法归因”。Referral 为零时依次检查：链接是否仍存在、目标域是否正确、重定向是否丢失 referrer、GA4 属性/hostname 是否正确、排除规则是否误伤，以及是否需要补 UTM。

## 5. 分析维度

- 全站 Referral 与已登记来源域候选 sessions 的规模和占比，准确标注两者层级；
- 单域 sessions 和同域多链歧义，不输出无法证实的单篇 users 或转化；
- 候选来源域的落地页与 registry `targetUrl` 是否一致；
- 主题簇、批次仅在证据能区分来源文章时给出流量聚合；
- registry 之外的新 Referral 来源；
- 来源域未见 Referral、环比骤降、目标页不符及同域多链歧义。

阈值应来自项目配置或历史基线；没有依据时不自动宣称“单链零流量”“低转化”或套用固定百分比。来源域未见 Referral 与链接本身零流量不是一回事。

## 6. 输出方式

用户要求专项报告时输出：

1. 数据健康与归因精度；
2. 核心看板；
3. 来源域候选表现与单篇文章的证据等级；
4. 来源域落地页与登记目标页匹配；
5. 转化事件（有数据才写，且不得宣称单篇归因）；
6. 可归因时的主题簇与批次；
7. 异常、新来源和下一步动作。

用户要求全站 SEO 周报时，将 Referral 作为独立小节并保持篇幅服从主要搜索结论；不要复制一份完整专项报告。

所有数字必须能追溯到当周 bundle 或导出。建议必须明确对应异常、机会或缺失数据，不能只罗列指标。

## 7. Bundle 最小字段

自动化实现可提供以下块；字段缺失时按实际数据降级：

- `period`
- `referralOverview`
- `trackedDomainsOverview`
- `domains[]`
- `backlinks[]`
- `unmatchedReferralSources[]`
- `healthCheck`

`backlinks[]` 至少保留 registry ID、URL、domain、targetUrl、publishedAt、`attributionLevel`、current/previous、`articleReferrerEvidence` 与 alert。同域多链时单篇 sessions 为 `null`，域名总量只在 `domains[]` 计一次。
