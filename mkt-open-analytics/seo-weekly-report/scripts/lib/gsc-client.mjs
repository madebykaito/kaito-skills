/**
 * GSC Search Analytics API client
 */

import { google } from 'googleapis';
import dotenv from 'dotenv';
import { fileURLToPath } from 'url';
import { dirname, join } from 'path';
import { getReportPeriods } from './ga4-client.mjs';
import { stripDomain } from './landing-page-classifier.mjs';
import { loadProjectConfig, ENV_FILE } from './config.mjs';
import { loadGoogleServiceAccountCredentials } from '../../../../platforms/google/service-account.mjs';

const __dirname = dirname(fileURLToPath(import.meta.url));
dotenv.config({ path: ENV_FILE });

export function getGscConfig() {
  const cfg = loadProjectConfig();
  const siteUrl = process.env.GSC_SITE_URL || cfg.project?.siteUrl;
  if (!siteUrl) {
    throw new Error('Missing GSC_SITE_URL in scripts/.env or project-config.yaml');
  }
  const { client_email: clientEmail, private_key: privateKey } = loadGoogleServiceAccountCredentials();
  return { siteUrl, clientEmail, privateKey };
}

export function createGscClient() {
  const { clientEmail, privateKey } = getGscConfig();
  const auth = new google.auth.JWT({
    email: clientEmail,
    key: privateKey,
    scopes: ['https://www.googleapis.com/auth/webmasters.readonly'],
  });
  return google.searchconsole({ version: 'v1', auth });
}

async function fetchDimension(client, siteUrl, dimension, startDate, endDate, rowLimit = 25000) {
  const rows = [];
  let startRow = 0;

  while (true) {
    const res = await client.searchanalytics.query({
      siteUrl,
      requestBody: {
        startDate,
        endDate,
        dimensions: [dimension],
        rowLimit: Math.min(25000, rowLimit),
        startRow,
        dataState: 'final',
        type: 'web',
      },
    });

    const batch = res.data.rows || [];
    rows.push(...batch);
    if (batch.length < 25000) break;
    startRow += batch.length;
    if (startRow >= rowLimit) break;
  }

  return rows;
}

function mapPageRows(rows) {
  return rows.map((r) => ({
    url: stripDomain(r.keys[0]),
    clicks: r.clicks || 0,
    impressions: r.impressions || 0,
    ctr: r.ctr || 0,
    position: r.position || 0,
  }));
}

function mapQueryRows(rows) {
  return rows.map((r) => ({
    query: r.keys[0],
    clicks: r.clicks || 0,
    impressions: r.impressions || 0,
    ctr: r.ctr || 0,
    position: r.position || 0,
  }));
}

function mapSimpleRows(rows, keyName) {
  return rows.map((r) => ({
    [keyName]: r.keys[0],
    clicks: r.clicks || 0,
    impressions: r.impressions || 0,
    ctr: r.ctr || 0,
    position: r.position || 0,
  }));
}

export function mergeDualPeriod(currentRows, previousRows, keyField) {
  const currentMap = new Map(currentRows.map((r) => [r[keyField], r]));
  const prevMap = new Map(previousRows.map((r) => [r[keyField], r]));
  const keys = new Set([...currentMap.keys(), ...prevMap.keys()]);
  return [...keys].map((key) => {
    const cur = currentMap.get(key) || { [keyField]: key, clicks: null, impressions: null, ctr: null, position: null };
    const prev = prevMap.get(key);
    return {
      ...cur,
      rowPresentCurrent: currentMap.has(key),
      rowPresentPrevious: Boolean(prev),
      clicksPrev: prev?.clicks ?? null,
      impressionsPrev: prev?.impressions ?? null,
      ctrPrev: prev?.ctr ?? null,
      positionPrev: prev?.position ?? null,
    };
  });
}

export async function fetchSiteTotal(client, siteUrl, startDate, endDate) {
  const res = await client.searchanalytics.query({
    siteUrl,
    requestBody: {
      startDate,
      endDate,
      dimensions: [],
      aggregationType: 'byProperty',
      rowLimit: 1,
      dataState: 'final',
      type: 'web',
    },
  });
  const row = res.data.rows?.[0];
  if (!row) return { clicks: 0, impressions: 0, ctr: 0, avgPosition: null };
  return {
    clicks: row.clicks || 0,
    impressions: row.impressions || 0,
    ctr: row.ctr || 0,
    avgPosition: row.position ?? null,
  };
}

export async function fetchGscWeeklyBundle() {
  const { siteUrl } = getGscConfig();
  const client = createGscClient();
  const periods = getReportPeriods(process.env.REPORT_WEEK_END);
  const result = { periods, dimensions: {}, dimensionRowLimits: {} };

  [result.overall, result.overallPrev] = await Promise.all([
    fetchSiteTotal(client, siteUrl, periods.current.start, periods.current.end),
    fetchSiteTotal(client, siteUrl, periods.previous.start, periods.previous.end),
  ]);

  for (const dim of ['page', 'query', 'country', 'device']) {
    process.stdout.write(`  GSC ${dim}... `);
    const [cur, prev] = await Promise.all([
      fetchDimension(client, siteUrl, dim, periods.current.start, periods.current.end),
      fetchDimension(client, siteUrl, dim, periods.previous.start, periods.previous.end),
    ]);
    result.dimensionRowLimits[dim] = {
      currentRows: cur.length,
      previousRows: prev.length,
      currentAtCap: cur.length >= 25000,
      previousAtCap: prev.length >= 25000,
    };

    if (dim === 'page') {
      result.dimensions.pages = mergeDualPeriod(mapPageRows(cur), mapPageRows(prev), 'url');
    } else if (dim === 'query') {
      result.dimensions.queries = mergeDualPeriod(mapQueryRows(cur), mapQueryRows(prev), 'query');
    } else if (dim === 'country') {
      result.dimensions.countries = mergeDualPeriod(mapSimpleRows(cur, 'country'), mapSimpleRows(prev, 'country'), 'country');
    } else if (dim === 'device') {
      result.dimensions.devices = mergeDualPeriod(mapSimpleRows(cur, 'device'), mapSimpleRows(prev, 'device'), 'device');
    }

    const key = dim === 'page' ? 'pages' : dim === 'query' ? 'queries' : dim === 'country' ? 'countries' : 'devices';
    console.log(`✓ ${result.dimensions[key].length} rows`);
  }

  result.overallScope = 'gsc-property-web';
  result.dimensionRowsScope = 'returned-rows-only';
  return result;
}
