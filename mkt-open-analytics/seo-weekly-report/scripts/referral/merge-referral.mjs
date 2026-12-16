#!/usr/bin/env node
import { existsSync, readFileSync, writeFileSync } from 'fs';
import { join } from 'path';
import { DATA_DIR, loadRegistry, loadLandingRules } from './lib/config.mjs';
import { getReportPeriods } from '../../../../platforms/reporting/week-period.mjs';
import { buildReferralBundle } from './lib/build-bundle.mjs';

try {
  const periods = getReportPeriods(process.env.REPORT_WEEK_END);
  const rawPath = join(DATA_DIR, `ga4-referral-weekly-${periods.fileSuffix}.json`);
  if (!existsSync(rawPath)) throw new Error(`Missing ${rawPath}; collect GA4 Referral data first`);
  const raw = JSON.parse(readFileSync(rawPath, 'utf8'));
  const bundle = buildReferralBundle(raw, loadRegistry(), loadLandingRules(), periods);
  const path = join(DATA_DIR, `referral-bundle-${periods.fileSuffix}.json`);
  writeFileSync(path, JSON.stringify(bundle, null, 2), 'utf8');
  console.log(`Saved ${path}`);
} catch (error) {
  console.error(error.message || error);
  process.exitCode = 1;
}
