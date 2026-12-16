#!/usr/bin/env node
/** Collect hostname-scoped Referral data; attribution happens only in merge. */
import { mkdirSync, writeFileSync } from 'fs';
import { join } from 'path';
import dotenv from 'dotenv';
import { BetaAnalyticsDataClient } from '@google-analytics/data';
import { DATA_DIR, ENV_FILE, loadRegistry } from './lib/config.mjs';
import { loadGoogleServiceAccountCredentials } from '../../../../platforms/google/service-account.mjs';
import { runDualPeriodReport } from '../../../../platforms/ga4/dual-period.mjs';
import { getReportPeriods } from '../../../../platforms/reporting/week-period.mjs';
import { withHostnameFilter, exactFilter } from '../../../../platforms/ga4/filters.mjs';

dotenv.config({ path: ENV_FILE });

async function main() {
  const registry = loadRegistry();
  const propertyId = process.env.GA4_PROPERTY_ID;
  if (!propertyId) throw new Error('Missing GA4_PROPERTY_ID in project scripts/.env');
  const client = new BetaAnalyticsDataClient({ credentials: loadGoogleServiceAccountCredentials('ga4') });
  const periods = getReportPeriods(process.env.REPORT_WEEK_END);
  const hostname = registry.ga4Hostname;
  const filter = withHostnameFilter(hostname, exactFilter('sessionDefaultChannelGroup', 'Referral'));
  const specs = [
    { key: 'referralOverview', dimensions: [], metrics: ['sessions', 'totalUsers', 'engagedSessions'] },
    { key: 'referralBySource', dimensions: ['sessionSource', 'sessionMedium'], metrics: ['sessions', 'totalUsers', 'engagedSessions'] },
    { key: 'referralByLanding', dimensions: ['sessionSource', 'landingPage'], metrics: ['sessions', 'totalUsers'] },
    { key: 'referralEvents', dimensions: ['sessionSource', 'eventName'], metrics: ['eventCount', 'totalUsers'] },
    { key: 'referralByReferrer', dimensions: ['pageReferrer', 'sessionSource'], metrics: ['sessions'], optional: true },
  ];
  const raw = {
    source: 'ga4-api', parserVersion: 2, fetchedAt: new Date().toISOString(),
    ga4PropertyId: propertyId, hostname, period: { current: periods.current, previous: periods.previous },
    registryUpdated: registry.meta?.lastUpdated || null, reports: {}, warnings: [],
  };
  for (const spec of specs) {
    try {
      const result = await runDualPeriodReport(client, propertyId, periods, {
        dimensions: spec.dimensions, metrics: spec.metrics, dimensionFilter: filter,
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
  const path = join(DATA_DIR, `ga4-referral-weekly-${periods.fileSuffix}.json`);
  writeFileSync(path, JSON.stringify(raw, null, 2), 'utf8');
  console.log(`Saved ${path}`);
}

main().catch((error) => { console.error(error.message || error); process.exitCode = 1; });
