import { normalizeDomain, domainMatches } from '../../../../../platforms/urls/domain.mjs';
import { classifyPage, normalizePath } from '../../../../../platforms/pages/classifier.mjs';

const numeric = (value) => value ?? 0;
const total = (rows, period, metric) => rows.reduce((sum, row) => sum + numeric(row.metrics[period][metric]), 0);

export function referrerMatchesArticle(referrer, articleUrl) {
  try {
    const observed = new URL(referrer);
    const article = new URL(articleUrl);
    return normalizeDomain(observed.hostname) === normalizeDomain(article.hostname)
      && normalizePath(observed.pathname) === normalizePath(article.pathname);
  } catch {
    return false;
  }
}

function periodsMatch(actual, expected) {
  return ['current', 'previous'].every((key) =>
    actual?.[key]?.start === expected[key].start && actual?.[key]?.end === expected[key].end);
}

export function buildReferralBundle(raw, registry, rules, periods) {
  if (raw.parserVersion !== 2) throw new Error('Legacy GA4 dual-date raw data is invalid; refetch it');
  if (!periodsMatch(raw.period, periods)) throw new Error('GA4 raw periods do not match requested windows');
  if (raw.hostname !== registry.ga4Hostname) throw new Error('GA4 hostname differs from project registry');
  const reports = raw.reports || {};
  for (const key of ['referralOverview', 'referralBySource', 'referralByLanding', 'referralEvents']) {
    if (!Array.isArray(reports[key])) throw new Error(`Missing GA4 report: ${key}`);
  }
  const overview = reports.referralOverview[0];
  if (!overview && reports.referralBySource.length) throw new Error('Referral total missing despite source rows');
  const referralOverview = {
    current: overview?.metrics.current || { sessions: 0, totalUsers: 0, engagedSessions: 0 },
    previous: overview?.metrics.previous || { sessions: 0, totalUsers: 0, engagedSessions: 0 },
    scope: 'GA4 Referral channel on the configured production hostname',
  };
  const exclusions = registry.referralExclusions?.domains || [];
  const sourceRows = reports.referralBySource.filter((row) =>
    !exclusions.some((domain) => domainMatches(normalizeDomain(row.dimensions.sessionSource), domain)));
  const active = registry.backlinks.filter((backlink) => backlink.status === 'live');
  const domains = new Map();
  for (const backlink of active) {
    const domain = normalizeDomain(backlink.domain || backlink.url);
    if (!domains.has(domain)) domains.set(domain, []);
    domains.get(domain).push(backlink);
  }
  const bestRegisteredDomain = (source) => [...domains.keys()]
    .filter((domain) => domainMatches(normalizeDomain(source), domain))
    .sort((a, b) => b.length - a.length)[0] || null;
  const domainResults = new Map();
  for (const [domain, links] of domains) {
    const matchedSource = sourceRows.filter((row) => bestRegisteredDomain(row.dimensions.sessionSource) === domain);
    const matchedLanding = reports.referralByLanding.filter((row) =>
      bestRegisteredDomain(row.dimensions.sessionSource) === domain);
    const landingMap = new Map();
    for (const row of matchedLanding) {
      const { path, pageType } = classifyPage(row.dimensions.landingPage, rules);
      if (!path) continue;
      if (!landingMap.has(path)) landingMap.set(path, { path, pageType, sessions: 0, sessionsPrev: 0 });
      const item = landingMap.get(path);
      item.sessions += numeric(row.metrics.current.sessions);
      item.sessionsPrev += numeric(row.metrics.previous.sessions);
    }
    domainResults.set(domain, {
      domain, registeredArticleCount: links.length,
      current: { sessions: total(matchedSource, 'current', 'sessions'), totalUsers: null },
      previous: { sessions: total(matchedSource, 'previous', 'sessions'), totalUsers: null },
      landingPages: [...landingMap.values()].sort((a, b) => b.sessions - a.sessions),
      scope: 'source-domain candidate; not article-attributed sessions',
    });
  }
  const backlinks = active.map((backlink) => {
    const domain = normalizeDomain(backlink.domain || backlink.url);
    const candidate = domainResults.get(domain);
    const ambiguous = candidate.registeredArticleCount > 1;
    const referrerRows = (reports.referralByReferrer || []).filter((row) =>
      referrerMatchesArticle(row.dimensions.pageReferrer, backlink.url));
    const eventRows = reports.referralEvents.filter((row) =>
      bestRegisteredDomain(row.dimensions.sessionSource) === domain
      && (registry.conversionEvents || []).includes(row.dimensions.eventName));
    const expectedPath = backlink.targetUrl ? normalizePath(backlink.targetUrl) : null;
    const landingPages = ambiguous ? [] : candidate.landingPages.map((page) => ({
      ...page, isExpectedTarget: expectedPath === page.path,
    }));
    return {
      id: backlink.id, url: backlink.url, domain, title: backlink.title,
      topicCluster: backlink.topicCluster, targetUrl: backlink.targetUrl,
      publishedAt: backlink.publishedAt, status: backlink.status, campaignBatch: backlink.campaignBatch,
      attributionLevel: ambiguous ? 'shared-domain-unattributed' : 'domain-candidate-not-article',
      current: { sessions: null, totalUsers: null },
      previous: { sessions: null, totalUsers: null },
      domainCandidateSessions: { current: candidate.current.sessions, previous: candidate.previous.sessions },
      landingPages,
      articleReferrerEvidence: {
        returnedRows: referrerRows.length,
        scope: 'matching referrer rows only; session values may be non-additive',
      },
      events: ambiguous ? [] : eventRows.map((row) => ({
        eventName: row.dimensions.eventName,
        eventCount: numeric(row.metrics.current.eventCount),
        note: 'source-domain event signal, not article conversion',
      })),
      alert: ambiguous ? ['MULTIPLE_LINKS_SAME_DOMAIN_UNATTRIBUTABLE'] : [],
    };
  });
  const trackedDomainSessions = [...domainResults.values()].reduce((sum, domain) => sum + domain.current.sessions, 0);
  const unmatchedReferralSources = sourceRows.filter((row) =>
    !bestRegisteredDomain(row.dimensions.sessionSource)
    && numeric(row.metrics.current.sessions) > 0)
    .map((row) => ({ sessionSource: row.dimensions.sessionSource, sessions: numeric(row.metrics.current.sessions) }))
    .sort((a, b) => b.sessions - a.sessions).slice(0, 20);
  return {
    source: 'api-auto', parserVersion: 2, fetchedAt: raw.fetchedAt,
    ga4PropertyId: raw.ga4PropertyId, hostname: raw.hostname, period: raw.period,
    registryUpdated: registry.meta?.lastUpdated || null, referralOverview,
    trackedDomainsOverview: {
      current: { sessions: trackedDomainSessions, totalUsers: null, registeredArticleCount: active.length, domainCount: domains.size },
      previous: { sessions: [...domainResults.values()].reduce((sum, domain) => sum + domain.previous.sessions, 0), totalUsers: null },
      shareOfAllReferral: referralOverview.current.sessions
        ? trackedDomainSessions / referralOverview.current.sessions : null,
      scope: 'distinct registered source domains, not article-attributed sessions',
    },
    domains: [...domainResults.values()], backlinks, unmatchedReferralSources,
    healthCheck: {
      d0_dataSource: 'ga4-api', d1_periodAligned: true,
      d2_registryLoaded: active.length > 0,
      d3_hostnameAndReferralFiltered: true,
      d4_referrerDiagnosticAvailable: Array.isArray(reports.referralByReferrer),
      warnings: raw.warnings || [],
    },
  };
}
