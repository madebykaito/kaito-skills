/**
 * Landing page path normalization and classification (rules from YAML)
 */

import { readFileSync, existsSync } from 'fs';
import { parse as parseYaml } from 'yaml';
import { configPath } from './config.mjs';
import { classifyPage, normalizePath as normalizeSharedPath } from '../../../../platforms/pages/classifier.mjs';

let cachedRules = null;

export function getRules() {
  if (cachedRules) return cachedRules;
  const path = configPath('landing-page-rules.yaml');
  if (!existsSync(path)) {
    cachedRules = { rules: [], defaultType: 'other' };
  } else {
    cachedRules = parseYaml(readFileSync(path, 'utf8'));
  }
  return cachedRules;
}

export function normalizePath(raw) {
  return normalizeSharedPath(raw);
}

export function stripDomain(url) {
  if (!url) return '';
  try {
    if (url.startsWith('http')) {
      return normalizePath(new URL(url).pathname);
    }
  } catch {
    /* fall through */
  }
  return normalizePath(url);
}

export function classifyLandingPage(rawPath) {
  const { rules = [], defaultType = 'other' } = getRules();
  return classifyPage(rawPath, rules, defaultType);
}
