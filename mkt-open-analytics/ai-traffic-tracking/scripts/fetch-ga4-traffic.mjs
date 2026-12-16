#!/usr/bin/env node
/** GA4 raw collection for a project AI-source registry. No interpretation here. */
import { mkdirSync, writeFileSync } from 'fs';
import { join } from 'path';
import { DATA_DIR, loadRegistry } from './lib/config.mjs';
import { createClient, getReportPeriods, fetchPeriodRows, regexFilter, withHostnameFilter } from './lib/ga4-client.mjs';

async function main() {
  const registry = loadRegistry();
  if (!registry.sourceRegex) throw new Error('Registry requires sourceRegex for GA4 candidate extraction');
  const { client, propertyId } = createClient();
  const periods = getReportPeriods(process.env.REPORT_WEEK_END);
  const hostname = registry.ga4Hostname;
  const aiFilter = withHostnameFilter(hostname, regexFilter('sessionSource', registry.sourceRegex));
  const referrerFilter = withHostnameFilter(hostname, regexFilter('pageReferrer', registry.sourceRegex));
  const siteFilter = withHostnameFilter(hostname);
  const specs = [
    { key: 'siteOverview', dimensions: [], metrics: ['sessions', 'totalUsers', 'newUsers', 'engagedSessions'] },
    { key: 'siteByChannel', dimensions: ['sessionDefaultChannelGroup'], metrics: ['sessions', 'totalUsers', 'engagedSessions'] },
    { key: 'aiBySource', dimensions: ['sessionSource', 'sessionMedium', 'sessionDefaultChannelGroup'], metrics: ['sessions', 'totalUsers', 'engagedSessions'], ai: true },
    { key: 'aiByLanding', dimensions: ['sessionSource', 'landingPage'], metrics: ['sessions', 'totalUsers'], ai: true },
    { key: 'aiEvents', dimensions: ['sessionSource', 'eventName'], metrics: ['eventCount', 'totalUsers'], ai: true },
    { key: 'allPagesByPath', dimensions: ['pagePath'], metrics: ['sessions', 'screenPageViews'], site: true },
    { key: 'aiByReferrer', dimensions: ['pageReferrer', 'sessionSource'], metrics: ['sessions'], referrer: true, optional: true },
  ];
  const raw = {
    source: 'ga4-api', parserVersion: 2, fetchedAt: new Date().toISOString(),
    ga4PropertyId: propertyId, hostname, period: { current: periods.current, previous: periods.previous },
    registryUpdated: registry.meta?.lastUpdated || null, reports: {}, warnings: [],
  };
  for (const spec of specs) {
    const dimensionFilter = spec.ai ? aiFilter : spec.referrer ? referrerFilter : siteFilter;
    try {
      const result = await fetchPeriodRows(client, propertyId, periods, {
        dimensions: spec.dimensions, metrics: spec.metrics, dimensionFilter,
      });
      raw.reports[spec.key] = result.rows;
      console.log(`${spec.key}: ${result.rows.length} grouped rows`);
    } catch (error) {
      if (!spec.optional) throw error;
      raw.reports[spec.key] = null;
      raw.warnings.push(`${spec.key} unavailable: ${error.message}`);
    }
  }
  mkdirSync(DATA_DIR, { recursive: true });
  const path = join(DATA_DIR, `ga4-traffic-weekly-${periods.fileSuffix}.json`);
  writeFileSync(path, JSON.stringify(raw, null, 2), 'utf8');
  console.log(`Saved ${path}`);
}

main().catch((error) => { console.error(error.message || error); process.exitCode = 1; });
