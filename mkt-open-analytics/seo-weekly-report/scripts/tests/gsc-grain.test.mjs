import test from 'node:test';
import assert from 'node:assert/strict';
import { fetchSiteTotal, mergeDualPeriod } from '../lib/gsc-client.mjs';

test('site total is queried at property grain, not summed from page rows', async () => {
  const requests = [];
  const client = { searchanalytics: { query: async (request) => {
    requests.push(request);
    return { data: { rows: [{ clicks: 377, impressions: 32330, ctr: 377 / 32330, position: 8.61 }] } };
  } } };
  const total = await fetchSiteTotal(client, 'sc-domain:example.com', '2026-10-10', '2026-10-16');
  assert.equal(total.clicks, 377);
  assert.equal(total.avgPosition, 8.61);
  assert.deepEqual(requests[0].requestBody.dimensions, []);
  assert.equal(requests[0].requestBody.aggregationType, 'byProperty');
});

test('previous-only pages remain visible without fabricating a current zero', () => {
  const rows = mergeDualPeriod(
    [{ url: '/new', clicks: 4, impressions: 90 }],
    [{ url: '/old', clicks: 7, impressions: 110 }],
    'url',
  );
  assert.deepEqual(rows.map((row) => [row.url, row.clicks, row.clicksPrev]), [
    ['/new', 4, null], ['/old', null, 7],
  ]);
  assert.equal(rows[1].rowPresentCurrent, false);
});
