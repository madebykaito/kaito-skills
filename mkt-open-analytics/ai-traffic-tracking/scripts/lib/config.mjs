import { existsSync, readFileSync } from 'fs';
import { resolve, join } from 'path';
import { parse as parseYaml } from 'yaml';

export const PROJECT_ROOT = process.env.OPEN_ANALYTICS_PROJECT_ROOT
  ? resolve(process.env.OPEN_ANALYTICS_PROJECT_ROOT) : null;
if (!PROJECT_ROOT) throw new Error('Set OPEN_ANALYTICS_PROJECT_ROOT to the client AI traffic project directory');
export const ENV_FILE = join(PROJECT_ROOT, 'scripts', '.env');
export const DATA_DIR = join(PROJECT_ROOT, 'data');

function loadYaml(path) {
  if (!existsSync(path)) throw new Error(`Missing project configuration: ${path}`);
  return parseYaml(readFileSync(path, 'utf8'));
}

export function loadRegistry() {
  const specified = process.env.AI_SOURCE_REGISTRY_PATH;
  const path = specified ? resolve(PROJECT_ROOT, specified) : join(PROJECT_ROOT, 'ai-source-registry.yaml');
  const registry = loadYaml(path);
  if (!registry.ga4Hostname || !Array.isArray(registry.aiSources) || !registry.aiSources.length) {
    throw new Error('Registry requires ga4Hostname and non-empty aiSources');
  }
  return registry;
}

export function loadLandingRules() {
  const path = join(PROJECT_ROOT, 'landing-page-rules.yaml');
  const rules = loadYaml(path);
  if (!Array.isArray(rules.rules)) throw new Error('landing-page-rules.yaml needs rules[]');
  return rules.rules;
}
