import test from 'node:test';
import assert from 'node:assert/strict';
import { selectDiagnosticRows } from '../lib/report-selection.mjs';

test('selection retains previous-period leaders that disappeared', () => {
  const rows = [
    { url: '/new', clicks: 20, clicksPrev: 0, impressions: 500, impressionsPrev: 0 },
    { url: '/old', clicks: 0, clicksPrev: 30, impressions: 0, impressionsPrev: 600 },
    { url: '/quiet', clicks: 1, clicksPrev: 1, impressions: 10, impressionsPrev: 10 },
  ];
  const selected = selectDiagnosticRows(rows, 'url', 1);
  assert.deepEqual(selected.map((row) => row.url).sort(), ['/new', '/old']);
});
