---
title: API 接入清单
description: 说明完整周报的 GSC、GA4 与可选 Bing 接入
type: spec
date: 2026-10-21
updated: 2026-10-31
---

# API 接入清单（人类操作）

按顺序完成。使用客户目录时设置 `OPEN_ANALYTICS_PROJECT_ROOT`；项目配置、私有 `scripts/.env` 和数据包都留在客户目录，通用脚本从 Open Analytics 运行。未设置客户目录时才在本 Skill 文件夹操作。

---

## 1. Google Search Console（GSC）

| 步骤 | 操作 |
|------|------|
| 1 | [Google Cloud Console](https://console.cloud.google.com/) 创建项目 |
| 2 | 启用 **Google Search Console API** |
| 3 | 凭据 → 服务账号 → 创建 JSON 密钥 |
| 4 | [Search Console](https://search.google.com/search-console) 添加 **URL 前缀** 属性 |
| 5 | 设置 → 用户 → 添加服务账号邮箱，权限 **Full** |
| 6 | 写入客户目录的 `scripts/.env`：`GSC_SITE_URL`（须含尾斜杠，如 `https://example.com/`），以及 `GSC_CLIENT_EMAIL` + `GSC_PRIVATE_KEY`；也可用 `GSC_KEY_FILE` 或 `GOOGLE_SERVICE_ACCOUNT_KEY_FILE` 指向本机服务账号 JSON，勿将密钥提交仓库 |

**注意**：GSC 日期为**太平洋时间**；数据延迟约 **2–3 天**。国内拉数可能需要 VPN 访问 Google OAuth 端点。

**核心 API**：`POST .../webmasters/v3/sites/{siteUrl}/searchAnalytics/query`

| 请求字段 | 说明 |
|----------|------|
| startDate, endDate | YYYY-MM-DD |
| dimensions | `page` `query` `country` `device` |
| rowLimit | 最大 25000，超出用 startRow 分页 |
| dataState | `final` |
| type | `web` |

| 响应字段 | 说明 |
|----------|------|
| rows[].keys | 维度值 |
| clicks, impressions, ctr, position | 指标 |

---

## 2. Google Analytics 4（GA4）

| 步骤 | 操作 |
|------|------|
| 1 | 同一 GCP 项目启用 **Google Analytics Data API** |
| 2 | GA4 Admin → Property access → 添加服务账号 **Viewer** |
| 3 | 记录 Property ID（纯数字） |
| 4 | 写入客户目录的 `.env`：`GA4_PROPERTY_ID`；凭据可用 `GA4_CLIENT_EMAIL` + `GA4_PRIVATE_KEY`、复用 GSC 凭据，或使用上面的显式服务账号 JSON 文件变量 |

**核心 API**：`runReport` on `properties/{id}`

| 常用 dimension | 用途 |
|----------------|------|
| sessionDefaultChannelGroup | 渠道 |
| landingPage / pagePath | 落地页 |
| eventName | 事件 |
| date | 日趋势 |

| 常用 metric | 用途 |
|-------------|------|
| sessions, totalUsers, newUsers | 体量 |
| screenPageViews, engagedSessions | 参与 |
| eventCount | 转化事件 |

本包脚本对 **current 周 vs previous 周** 各跑一次 report（双 dateRange）。

### CLI OAuth / ADC 恢复（可选取数方式）

已由 Google Analytics CLI/API 使用的 OAuth 授权失效时，可恢复用户 ADC 授权后直接读取 GA API；本包现有 Node 采集器仍按服务账号配置，不因 ADC 恢复而自动切换认证。

1. 先测试当前授权。`invalid_grant` 通常表示刷新令牌失效；`ACCESS_TOKEN_SCOPE_INSUFFICIENT` 表示当前令牌缺少所需 scope，二者不能混为一谈。
2. Google 若拦截 gcloud 默认客户端，不反复重试或绕过拦截。优先使用用户已有、允许 Analytics 访问的自定义 OAuth 客户端；没有可用客户端时需由用户配置，不能假设默认客户端可用。
3. 使用本机私有 OAuth 客户端配置文件发起授权，例如 PowerShell：

   ```powershell
   gcloud auth application-default login '--client-id-file=C:\private\oauth-client.json' '--scopes=https://www.googleapis.com/auth/cloud-platform,https://www.googleapis.com/auth/analytics.readonly'
   ```

   本次验证的 gcloud 版本要求同时包含 `cloud-platform`；这属于 CLI 的要求，不代表 GA 报告本身需要 Cloud API 权限。用户应在授权页核对权限；不需要该范围时使用支持 Analytics-only scope 的 OAuth 流程。
4. 用户完成浏览器授权后，确认 CLI 回调成功，再实际调用 Analytics Admin API 的账户/属性列表和 Data API 的目标报告。ADC 成功不证明 MCP 进程已重新加载凭据，必要时重新连接 MCP。
5. 如复用旧 ADC 中的自定义客户端信息，仅在本机私密环境生成标准客户端配置，不输出 client secret 或 refresh token；临时文件使用后删除。不要把 ADC、授权码、令牌或客户属性复制进仓库。

上述流程于 2026-10-31 验证恢复了 Analytics Admin API 读取；具体属性 Data API 权限仍须逐项验证。不要覆盖无关账户授权或自动扩大 scope。

---

## 3. Bing Webmaster Tools

| 步骤 | 操作 |
|------|------|
| 1 | [Bing Webmaster](https://www.bing.com/webmasters) 验证站点 |
| 2 | Settings → API Access → **Generate API Key** |
| 3 | 写入 `.env`：`BING_API_KEY`、`BING_SITE_URL` |

**端点**：`GET https://ssl.bing.com/webmaster/api.svc/json/{Method}?siteUrl=...&apikey=...`

| Method | 响应 `d[]` 主要字段 |
|--------|---------------------|
| GetPageStats | Query（实为 URL）, Clicks, Impressions, AvgImpressionPosition, Date |
| GetQueryStats | Query, Clicks, Impressions, AvgClickPosition, AvgImpressionPosition |
| GetCrawlIssues | Issue, URL, 等 |

**Date 格式**：`/Date(毫秒)/` — 脚本内已解析。Bing 按**周**返回多条，需按报告周聚合。

**SOAP/POX 已废弃**：仅用 `/json/` 路径。

---

## 4. 报告周

| 变量 | 说明 |
|------|------|
| `REPORT_WEEK_END` | YYYY-MM-DD，**必须是周日**；默认=上周日 |

周期：current = 该周 Mon–Sun；previous = 再上一周 Mon–Sun。

验证：`python tools/week_period.py --week-end 2026-08-23`

---

## 5. 首次跑通

```bash
cd scripts
cp .env.example .env
# 编辑 .env
npm install
npm run fetch-all
python ../tools/validate_bundle.py ../data/seo-report-bundle-*.json
```

失败时见 `SKILL.md` §11 故障排查。
