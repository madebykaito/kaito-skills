import { BetaAnalyticsDataClient } from '@google-analytics/data';
import dotenv from 'dotenv';
import { ENV_FILE } from './config.mjs';
import { loadGoogleServiceAccountCredentials } from '../../../../platforms/google/service-account.mjs';
import { runDualPeriodReport } from '../../../../platforms/ga4/dual-period.mjs';
import { getReportPeriods } from '../../../../platforms/reporting/week-period.mjs';
export { regexFilter, withHostnameFilter } from '../../../../platforms/ga4/filters.mjs';

dotenv.config({ path: ENV_FILE });

export function createClient() {
  const propertyId = process.env.GA4_PROPERTY_ID;
  if (!propertyId) throw new Error('Missing GA4_PROPERTY_ID in project scripts/.env');
  return {
    propertyId,
    client: new BetaAnalyticsDataClient({
      credentials: loadGoogleServiceAccountCredentials('ga4'),
    }),
  };
}

export { getReportPeriods };

export async function fetchPeriodRows(client, propertyId, periods, spec) {
  return runDualPeriodReport(client, propertyId, periods, spec);
}
