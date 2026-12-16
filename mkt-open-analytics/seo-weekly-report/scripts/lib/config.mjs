/**
 * Load project-config.yaml from package root config/
 */

import { readFileSync, existsSync } from 'fs';
import { join, dirname, resolve } from 'path';
import { fileURLToPath } from 'url';
import { parse as parseYaml } from 'yaml';

const __dirname = dirname(fileURLToPath(import.meta.url));
export const PACKAGE_ROOT = process.env.OPEN_ANALYTICS_PROJECT_ROOT
  ? resolve(process.env.OPEN_ANALYTICS_PROJECT_ROOT)
  : join(__dirname, '..', '..');
export const ENV_FILE = join(PACKAGE_ROOT, 'scripts', '.env');

export function loadProjectConfig() {
  const path = join(PACKAGE_ROOT, 'config', 'project-config.yaml');
  if (!existsSync(path)) {
    throw new Error('Missing config/project-config.yaml; copy and edit project-config.example.yaml before fetching data');
  }
  return parseYaml(readFileSync(path, 'utf8'));
}

export function configPath(name) {
  return join(PACKAGE_ROOT, 'config', name);
}
