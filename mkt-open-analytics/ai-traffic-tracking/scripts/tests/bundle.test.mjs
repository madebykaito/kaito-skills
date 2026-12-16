import test from 'node:test';
import assert from 'node:assert/strict';
import { matchSource } from '../lib/source-matcher.mjs';
import { buildAiTrafficBundle } from '../lib/build-bundle.mjs';

const periods = {
  current: { start: '2026-10-12', end: '2026-10-18' },
  previous: { start: '2026-10-05', end: '2026-10-11' },
};
const registry = {
  ga4Hostname: 'example.com', meta: { lastUpdated: '2026-10-01' },
  aiSources: [{ id: 'chatgpt', label: 'ChatGPT', category: 'assistant', matchPatterns: ['chatgpt.com'] }],
  conversionEvents: ['sign_up'], trafficExclusions: { domains: ['example.com'] },
};
const rules = [{ pageType: 'homepage', exact: ['/'] }];
const row = (dimensions, current, previous) => ({ dimensions, metrics: { current, previous } });
const raw = {
  parserVersion: 2, fetchedAt: '2026-10-21T00:00:00Z', hostname: 'example.com',
  ga4PropertyId: '123', period: periods,
  reports: {
    siteOverview: [row({}, { sessions: 10, totalUsers: 8, newUsers: 5, engagedSessions: 6 },
      { sessions: 7, totalUsers: 6, newUsers: 4, engagedSessions: 4 })],
    siteByChannel: [row({ sessionDefaultChannelGroup: 'Referral' }, { sessions: 5 }, { sessions: 4 })],
    aiBySource: [row({ sessionSource: 'chatgpt.com', sessionMedium: 'referral' },
      { sessions: 4, totalUsers: 3, engagedSessions: 3 }, { sessions: 2, totalUsers: 2, engagedSessions: 1 })],
    aiByLanding: [row({ sessionSource: 'chatgpt.com', landingPage: '/' }, { sessions: 4 }, { sessions: 2 })],
    aiEvents: [row({ sessionSource: 'chatgpt.com', eventName: 'sign_up' }, { eventCount: 1, totalUsers: 1 },
      { eventCount: 0, totalUsers: 0 })],
    allPagesByPath: [row({ pagePath: '/' }, { sessions: 6, screenPageViews: 8 }, { sessions: 4, screenPageViews: 5 })],
    aiByReferrer: [row({ pageReferrer: 'https://chatgpt.com/share/x' }, { sessions: 5 }, { sessions: 0 })],
  },
};

test('domain matching rejects misleading substring domains', () => {
  assert.equal(matchSource('notchatgpt.com', registry.aiSources), null);
  assert.equal(matchSource('chatgpt.com.evil.test', registry.aiSources), null);
  assert.equal(matchSource('sub.chatgpt.com', registry.aiSources), 'chatgpt');
});

test('referrer evidence is not added to source-labeled sessions', () => {
  const bundle = buildAiTrafficBundle(raw, registry, rules, periods);
  assert.equal(bundle.aiTrafficOverview.current.sessions, 4);
  assert.equal(bundle.aiShareOfSite, 0.4);
  assert.equal(bundle.aiSources[0].referrerEvidence.returnedRows, 1);
  assert.equal(bundle.aiSources[0].events[0].eventCount, 1);
  assert.equal(bundle.aiTrafficOverview.current.totalUsers, null);
  assert.equal(bundle.aiLandingPageSummary[0].pageType, 'homepage');
});

test('legacy or wrong-hostname raw input cannot be merged', () => {
  assert.throws(() => buildAiTrafficBundle({ ...raw, parserVersion: undefined }, registry, rules, periods), /Legacy/);
  assert.throws(() => buildAiTrafficBundle({ ...raw, hostname: 'preview.example.com' }, registry, rules, periods), /hostname/);
});
