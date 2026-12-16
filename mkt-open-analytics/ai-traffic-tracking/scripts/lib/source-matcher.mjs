/** Match registered assistant domains without substring false positives. */
import { normalizeDomain, domainMatches } from '../../../../platforms/urls/domain.mjs';
export { normalizeDomain, domainMatches } from '../../../../platforms/urls/domain.mjs';

export function matchSource(source, sources) {
  const domain = normalizeDomain(source);
  if (!domain) return null;
  for (const entry of sources) {
    if ((entry.matchPatterns || []).some((pattern) => domainMatches(domain, pattern))) return entry.id;
  }
  return null;
}

export function isExcluded(source, exclusions) {
  const domain = normalizeDomain(source);
  return (exclusions || []).some((pattern) => domainMatches(domain, pattern));
}

export function classifySourceRows(rows, registry) {
  const groups = new Map(registry.aiSources.map((entry) => [entry.id, []]));
  const unmatched = [];
  for (const row of rows) {
    const source = row.dimensions.sessionSource;
    if (isExcluded(source, registry.trafficExclusions?.domains)) continue;
    const id = matchSource(source, registry.aiSources);
    if (id) groups.get(id).push(row);
    else unmatched.push(row);
  }
  return { groups, unmatched };
}
