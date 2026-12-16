import test from 'node:test';
import assert from 'node:assert/strict';
import { parseDualPeriodRows, runDualPeriodReport } from '../../../../platforms/ga4/dual-period.mjs';

test('GA4 implicit dateRange rows are joined by dimensions, not alternating metrics', () => {
  const rows = parseDualPeriodRows({
    dimensionHeaders: [{ name: 'sessionSource' }, { name: 'dateRange' }],
    metricHeaders: [{ name: 'sessions' }, { name: 'totalUsers' }],
    rows: [
      { dimensionValues: [{ value: 'google' }, { value: 'previous' }], metricValues: [{ value: '9' }, { value: '8' }] },
      { dimensionValues: [{ value: 'chatgpt.com' }, { value: 'current' }], metricValues: [{ value: '4' }, { value: '3' }] },
      { dimensionValues: [{ value: 'google' }, { value: 'current' }], metricValues: [{ value: '12' }, { value: '10' }] },
    ],
  }, ['sessionSource'], ['sessions', 'totalUsers']);
  assert.deepEqual(rows.find((row) => row.dimensions.sessionSource === 'google').metrics, {
    current: { sessions: 12, totalUsers: 10 },
    previous: { sessions: 9, totalUsers: 8 },
  });
  const assistant = rows.find((row) => row.dimensions.sessionSource === 'chatgpt.com');
  assert.equal(assistant.metrics.previous.sessions, null);
  assert.equal(assistant.periodPresentPrevious, false);
});

test('GA4 single property total remains one row across date ranges', () => {
  const rows = parseDualPeriodRows({
    dimensionHeaders: [{ name: 'dateRange' }],
    metricHeaders: [{ name: 'totalUsers' }],
    rows: [
      { dimensionValues: [{ value: 'current' }], metricValues: [{ value: '10' }] },
      { dimensionValues: [{ value: 'previous' }], metricValues: [{ value: '7' }] },
    ],
  }, [], ['totalUsers']);
  assert.equal(rows.length, 1);
  assert.equal(rows[0].metrics.current.totalUsers, 10);
  assert.equal(rows[0].metrics.previous.totalUsers, 7);
});

test('GA4 truncated response is rejected instead of silently reporting a partial total', async () => {
  const client = { runReport: async () => [{ rowCount: 2, rows: [{ dimensionValues: [], metricValues: [] }] }] };
  await assert.rejects(runDualPeriodReport(client, '123', {
    current: { start: '2026-10-12', end: '2026-10-18' },
    previous: { start: '2026-10-05', end: '2026-10-11' },
  }, { dimensions: ['sessionSource'], metrics: ['sessions'] }), /truncated/);
});
