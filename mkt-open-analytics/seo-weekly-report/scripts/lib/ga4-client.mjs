/**
 * GA4 Data API — dual-period weekly reports
 */

import { BetaAnalyticsDataClient } from '@google-analytics/data';
import dotenv from 'dotenv';
import { fileURLToPath } from 'url';
import { dirname, join } from 'path';
import { ENV_FILE } from './config.mjs';
import { loadGoogleServiceAccountCredentials } from '../../../../platforms/google/service-account.mjs';
import { runDualPeriodReport as runSharedDualPeriodReport } from '../../../../platforms/ga4/dual-period.mjs';
import { getReportPeriods } from '../../../../platforms/reporting/week-period.mjs';
export { getReportPeriods, parseDateOnly } from '../../../../platforms/reporting/week-period.mjs';

const __dirname = dirname(fileURLToPath(import.meta.url));
dotenv.config({ path: ENV_FILE });

export function getGa4Config() {
  const propertyId = process.env.GA4_PROPERTY_ID;
  if (!propertyId) {
    throw new Error('Missing GA4_PROPERTY_ID in scripts/.env');
  }
  const { client_email: clientEmail, private_key: privateKey } = loadGoogleServiceAccountCredentials('ga4');
  return { propertyId, clientEmail, privateKey };
}

export function createGa4Client() {
  const { clientEmail, privateKey } = getGa4Config();
  return new BetaAnalyticsDataClient({
    credentials: { client_email: clientEmail, private_key: privateKey },
  });
}

export async function runDualPeriodReport(client, propertyId, { dimensions, metrics, dimensionFilter, limit = 250000 }) {
  const periods = getReportPeriods(process.env.REPORT_WEEK_END);
  return runSharedDualPeriodReport(client, propertyId, periods, { dimensions, metrics, dimensionFilter, limit });
}

export function sumMetrics(rows, period = 'current') {
  const totals = {};
  for (const row of rows) {
    for (const [key, val] of Object.entries(row.metrics[period])) {
      totals[key] = (totals[key] || 0) + val;
    }
  }
  return totals;
}

export function pctChange(current, previous) {
  if (previous === 0) return null;
  return (current - previous) / previous;
}
