import { existsSync, readFileSync } from 'fs';
import { resolve, join } from 'path';
import { parse as parseYaml } from 'yaml';

export const PROJECT_ROOT = process.env.OPEN_ANALYTICS_PROJECT_ROOT
  ? resolve(process.env.OPEN_ANALYTICS_PROJECT_ROOT) : null;
if (!PROJECT_ROOT) throw new Error('Set OPEN_ANALYTICS_PROJECT_ROOT to the referral project directory');
export const DATA_DIR = join(PROJECT_ROOT, 'data');
export const ENV_FILE = join(PROJECT_ROOT, 'scripts', '.env');

export function loadRegistry() {
  const selected = process.env.BACKLINK_REGISTRY_PATH;
  const path = selected ? resolve(PROJECT_ROOT, selected) : join(PROJECT_ROOT, 'backlink-registry.yaml');
  if (!existsSync(path)) throw new Error(`Missing backlink registry: ${path}`);
  const registry = parseYaml(readFileSync(path, 'utf8'));
  if (!registry.ga4Hostname || !Array.isArray(registry.backlinks)) {
    throw new Error('Registry needs ga4Hostname and backlinks[]');
  }
  return registry;
}

export function loadLandingRules() {
  const path = join(PROJECT_ROOT, 'landing-page-rules.yaml');
  if (!existsSync(path)) throw new Error(`Missing landing-page rules: ${path}`);
  const rules = parseYaml(readFileSync(path, 'utf8'))?.rules;
  if (!Array.isArray(rules)) throw new Error('landing-page-rules.yaml needs rules[]');
  return rules;
}
