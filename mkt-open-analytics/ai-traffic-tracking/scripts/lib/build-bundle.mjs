import { classifySourceRows, isExcluded, matchSource } from './source-matcher.mjs';
import { classifyPage } from '../../../../platforms/pages/classifier.mjs';

const number = (value) => value ?? 0;
const percentChange = (current, previous) => previous ? (current - previous) / previous : null;

function periodsMatch(actual, expected) {
  return ['current', 'previous'].every((key) =>
    actual?.[key]?.start === expected[key].start && actual?.[key]?.end === expected[key].end);
}

export function buildAiTrafficBundle(raw, registry, rules, periods) {
  if (raw.parserVersion !== 2) throw new Error('Legacy GA4 dual-date raw data is invalid; refetch it');
  if (!periodsMatch(raw.period, periods)) throw new Error('GA4 raw periods do not match requested windows');
  if (raw.hostname !== registry.ga4Hostname) throw new Error('GA4 hostname differs from project registry');
  const reports = raw.reports || {};
  const required = ['siteOverview', 'siteByChannel', 'aiBySource', 'aiByLanding', 'aiEvents', 'allPagesByPath'];
  for (const key of required) if (!Array.isArray(reports[key])) throw new Error(`Missing GA4 report: ${key}`);

  const site = reports.siteOverview[0];
  if (!site && reports.siteByChannel.length) throw new Error('GA4 site overview missing despite channel data');
  const siteTrafficOverview = {
    current: site?.metrics.current || { sessions: 0, totalUsers: 0, newUsers: 0, engagedSessions: 0 },
    previous: site?.metrics.previous || { sessions: 0, totalUsers: 0, newUsers: 0, engagedSessions: 0 },
  };

  const { groups, unmatched } = classifySourceRows(reports.aiBySource, registry);
  const aiSources = registry.aiSources.map((source) => {
    const rows = groups.get(source.id) || [];
    const sum = (period, field) => rows.reduce((total, row) => total + number(row.metrics[period][field]), 0);
    const current = { sessions: sum('current', 'sessions'), engagedSessions: sum('current', 'engagedSessions'), totalUsers: null };
    const previous = { sessions: sum('previous', 'sessions'), engagedSessions: sum('previous', 'engagedSessions'), totalUsers: null };
    const landing = new Map();
    for (const row of reports.aiByLanding) {
      if (matchSource(row.dimensions.sessionSource, registry.aiSources) !== source.id) continue;
      if (isExcluded(row.dimensions.sessionSource, registry.trafficExclusions?.domains)) continue;
      const { path, pageType } = classifyPage(row.dimensions.landingPage, rules);
      if (!path) continue;
      if (!landing.has(path)) landing.set(path, { path, pageType, sessions: 0, sessionsPrev: 0 });
      const item = landing.get(path);
      item.sessions += number(row.metrics.current.sessions);
      item.sessionsPrev += number(row.metrics.previous.sessions);
    }
    const events = reports.aiEvents
      .filter((row) => matchSource(row.dimensions.sessionSource, registry.aiSources) === source.id)
      .filter((row) => (registry.conversionEvents || []).includes(row.dimensions.eventName))
      .map((row) => ({
        eventName: row.dimensions.eventName,
        eventCount: number(row.metrics.current.eventCount),
        eventCountPrev: number(row.metrics.previous.eventCount),
        totalUsers: row.metrics.current.totalUsers,
      }));
    const referrerRows = (reports.aiByReferrer || []).filter((row) =>
      matchSource(row.dimensions.pageReferrer, registry.aiSources) === source.id);
    return {
      id: source.id, label: source.label, category: source.category,
      matchMethod: 'sessionSource', current, previous,
      wowSessionsPct: percentChange(current.sessions, previous.sessions),
      landingPages: [...landing.values()].sort((a, b) => b.sessions - a.sessions),
      events,
      referrerEvidence: {
        returnedRows: referrerRows.length,
        scope: 'diagnostic-page-referrer-rows; not additive to source-labeled sessions',
      },
    };
  }).sort((a, b) => b.current.sessions - a.current.sessions);

  const aiTrafficOverview = {
    current: {
      sessions: aiSources.reduce((sum, source) => sum + source.current.sessions, 0),
      engagedSessions: aiSources.reduce((sum, source) => sum + source.current.engagedSessions, 0),
      totalUsers: null,
    },
    previous: {
      sessions: aiSources.reduce((sum, source) => sum + source.previous.sessions, 0),
      engagedSessions: aiSources.reduce((sum, source) => sum + source.previous.engagedSessions, 0),
      totalUsers: null,
    },
    scope: 'GA4 sessions with registered AI source labels; not verified AI recommendations',
  };

  const landingSummary = new Map();
  for (const source of aiSources) {
    for (const landing of source.landingPages) {
      if (!landingSummary.has(landing.path)) {
        landingSummary.set(landing.path, { path: landing.path, pageType: landing.pageType, aiSessions: 0, topAiSources: [] });
      }
      const item = landingSummary.get(landing.path);
      item.aiSessions += landing.sessions;
      item.topAiSources.push({ label: source.label, sessions: landing.sessions });
    }
  }
  const aiLandingPageSummary = [...landingSummary.values()].sort((a, b) => b.aiSessions - a.aiSessions).slice(0, 25);
  const allPages = reports.allPagesByPath.map((row) => ({
    ...classifyPage(row.dimensions.pagePath, rules),
    sessions: number(row.metrics.current.sessions),
    screenPageViews: number(row.metrics.current.screenPageViews),
    sessionsPrev: number(row.metrics.previous.sessions),
  })).sort((a, b) => b.sessions - a.sessions).slice(0, 100);
  const channelBreakdown = reports.siteByChannel.map((row) => ({
    channel: row.dimensions.sessionDefaultChannelGroup,
    sessions: number(row.metrics.current.sessions),
    sessionsPrev: number(row.metrics.previous.sessions),
  })).sort((a, b) => b.sessions - a.sessions);
  const unmatchedAiLikeSources = unmatched.filter((row) => number(row.metrics.current.sessions) > 0)
    .map((row) => ({
      sessionSource: row.dimensions.sessionSource,
      sessions: number(row.metrics.current.sessions),
      note: 'Matched candidate regex, but not a registered assistant domain',
    })).sort((a, b) => b.sessions - a.sessions).slice(0, 15);

  return {
    source: 'api-auto', parserVersion: 2, fetchedAt: raw.fetchedAt,
    ga4PropertyId: raw.ga4PropertyId, hostname: raw.hostname,
    period: raw.period, registryUpdated: registry.meta?.lastUpdated || null,
    aiTrafficOverview, siteTrafficOverview,
    aiShareOfSite: siteTrafficOverview.current.sessions
      ? aiTrafficOverview.current.sessions / siteTrafficOverview.current.sessions : null,
    aiSources, aiLandingPageSummary,
    allPages, allPagesScope: 'pagePath diagnostic rows; sessions across paths are non-additive',
    channelBreakdown, unmatchedAiLikeSources,
    geoContentClusters: registry.geoContentClusters || [],
    healthCheck: {
      d0_dataSource: 'ga4-api', d1_periodAligned: true,
      d2_registryLoaded: registry.aiSources.length > 0,
      d3_hostnameFiltered: true,
      d4_referrerDiagnosticAvailable: Array.isArray(reports.aiByReferrer),
      d5_siteDataPresent: siteTrafficOverview.current.sessions > 0,
      warnings: raw.warnings || [],
    },
  };
}
