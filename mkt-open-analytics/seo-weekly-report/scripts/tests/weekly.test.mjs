import assert from 'node:assert/strict';
import test from 'node:test';
import { pctChange } from '../lib/ga4-client.mjs';
import { buildHealthCheck } from '../lib/health-check.mjs';
import { classifyQuery, splitBrandedMetrics } from '../lib/brand-matcher.mjs';
import { assertRawPeriod, selectBing } from '../lib/source-selection.mjs';

const period = {
  current: { start: '2026-10-12', end: '2026-10-18' },
  previous: { start: '2026-10-05', end: '2026-10-11' },
};

test('Bing is optional and unconfigured magnitude is unknown', () => {
  const health = buildHealthCheck({
    gsc: { overall: { clicks: 10 }, pages: [{}], queries: [{}], countries: [{}], devices: [{}] },
    ga4: { overall: { sessions: 8 } },
    bing: null,
    overlapRate: 0.4,
    period,
  });
  assert.equal(health.d0_dataSource, 'api-auto');
  assert.equal(health.d3_bingPresent, false);
  assert.equal(health.d4_pageOverlapRate, 0.4);
  assert.equal(health.d5_magnitudeReasonable, null);
  assert.equal(health.d1_periodAligned, true);
});

test('Missing GSC makes a partial report and unknown page overlap', () => {
  const health = buildHealthCheck({ ga4: {}, overlapRate: 0, period });
  assert.equal(health.d0_dataSource, 'partial');
  assert.equal(health.d4_pageOverlapRate, null);
});

test('Zero baseline is not described as 100 percent growth', () => {
  assert.equal(pctChange(10, 0), null);
  assert.equal(pctChange(10, 5), 1);
});

test('Brand share describes returned query rows only', () => {
  const registry = { brandGroups: [{ id: 'main', patterns: ['acme'] }] };
  assert.equal(classifyQuery('acme editor', registry).isBranded, true);
  const result = splitBrandedMetrics([
    { query: 'acme editor', clicks: 3, impressions: 10 },
    { query: 'video editor', clicks: 1, impressions: 20 },
  ], registry);
  assert.equal(result.branded.share, 0.75);
});

test('Skipped Bing cannot reuse a stale same-week file', () => {
  const stale = { period };
  assert.equal(selectBing(stale, 'exclude'), null);
  assert.equal(selectBing(stale, 'include'), stale);
  assert.throws(() => selectBing(null, 'include'));
});

test('Every raw source must declare the exact requested periods', () => {
  assert.doesNotThrow(() => assertRawPeriod('GSC', { period }, period));
  assert.throws(() => assertRawPeriod('GA4', {
    period: { ...period, previous: { start: '2026-10-04', end: '2026-10-11' } },
  }, period));
});
