import test from 'node:test';
import assert from 'node:assert/strict';
import { buildReferralBundle, referrerMatchesArticle } from '../referral/lib/build-bundle.mjs';

const periods = {
  current: { start: '2026-10-12', end: '2026-10-18' },
  previous: { start: '2026-10-05', end: '2026-10-11' },
};
const row = (dimensions, current, previous) => ({ dimensions, metrics: { current, previous } });
const registry = {
  ga4Hostname: 'example.com',
  backlinks: [
    { id: 'one', status: 'live', url: 'https://publisher.test/a', domain: 'publisher.test', targetUrl: 'https://example.com/one' },
    { id: 'two', status: 'live', url: 'https://publisher.test/b', domain: 'publisher.test', targetUrl: 'https://example.com/two' },
  ],
  referralExclusions: { domains: ['example.com'] }, conversionEvents: ['purchase'],
};
const raw = {
  parserVersion: 2, hostname: 'example.com', period: periods, ga4PropertyId: '123',
  reports: {
    referralOverview: [row({}, { sessions: 10, totalUsers: 8 }, { sessions: 7, totalUsers: 6 })],
    referralBySource: [row({ sessionSource: 'publisher.test' }, { sessions: 6 }, { sessions: 4 })],
    referralByLanding: [row({ sessionSource: 'publisher.test', landingPage: '/one' }, { sessions: 6 }, { sessions: 4 })],
    referralEvents: [row({ sessionSource: 'publisher.test', eventName: 'purchase' }, { eventCount: 2 }, { eventCount: 1 })],
    referralByReferrer: [row({ pageReferrer: 'https://publisher.test/a' }, { sessions: 3 }, { sessions: 1 })],
  },
};

test('strict article referrer matching does not accept sibling URLs or deceptive hosts', () => {
  assert.equal(referrerMatchesArticle('https://publisher.test/a?src=x', 'https://publisher.test/a'), true);
  assert.equal(referrerMatchesArticle('https://publisher.test/a/b', 'https://publisher.test/a'), false);
  assert.equal(referrerMatchesArticle('https://publisher.test.evil/a', 'https://publisher.test/a'), false);
});

test('multiple registered articles on one domain are not assigned fabricated sessions', () => {
  const bundle = buildReferralBundle(raw, registry, [{ pageType: 'feature', exact: ['/one'] }], periods);
  assert.equal(bundle.referralOverview.current.sessions, 10);
  assert.equal(bundle.trackedDomainsOverview.current.sessions, 6);
  assert.equal(bundle.trackedDomainsOverview.shareOfAllReferral, 0.6);
  assert.equal(bundle.backlinks[0].current.sessions, null);
  assert.equal(bundle.backlinks[1].current.sessions, null);
  assert.equal(bundle.backlinks[0].domainCandidateSessions.current, 6);
  assert.equal(bundle.backlinks[0].articleReferrerEvidence.returnedRows, 1);
  assert.equal(bundle.backlinks[1].articleReferrerEvidence.returnedRows, 0);
});

test('even one registered article receives candidate-domain data, not confirmed article sessions', () => {
  const single = { ...registry, backlinks: [registry.backlinks[0]] };
  const bundle = buildReferralBundle(raw, single, [], periods);
  assert.equal(bundle.backlinks[0].current.sessions, null);
  assert.equal(bundle.backlinks[0].domainCandidateSessions.current, 6);
  assert.equal(bundle.backlinks[0].attributionLevel, 'domain-candidate-not-article');
});

test('nested registered domains do not double-count one source row', () => {
  const nested = {
    ...registry,
    backlinks: [registry.backlinks[0], {
      id: 'nested', status: 'live', url: 'https://blog.publisher.test/c',
      domain: 'blog.publisher.test', targetUrl: 'https://example.com/three',
    }],
  };
  const observed = {
    ...raw,
    reports: {
      ...raw.reports,
      referralBySource: [row({ sessionSource: 'blog.publisher.test' }, { sessions: 6 }, { sessions: 4 })],
    },
  };
  const bundle = buildReferralBundle(observed, nested, [], periods);
  assert.equal(bundle.trackedDomainsOverview.current.sessions, 6);
  assert.equal(bundle.domains.find((domain) => domain.domain === 'publisher.test').current.sessions, 0);
  assert.equal(bundle.domains.find((domain) => domain.domain === 'blog.publisher.test').current.sessions, 6);
});

test('legacy referral raw files are rejected', () => {
  assert.throws(() => buildReferralBundle({ ...raw, parserVersion: undefined }, registry, [], periods), /Legacy/);
});
