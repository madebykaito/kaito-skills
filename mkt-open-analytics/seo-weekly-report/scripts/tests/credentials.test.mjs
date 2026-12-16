import test from 'node:test';
import assert from 'node:assert/strict';
import { loadGoogleServiceAccountCredentials } from '../../../../platforms/google/service-account.mjs';

test('GA4 and GSC keep their own credential pairs', () => {
  const names = ['GSC_CLIENT_EMAIL', 'GSC_PRIVATE_KEY', 'GA4_CLIENT_EMAIL', 'GA4_PRIVATE_KEY'];
  const before = Object.fromEntries(names.map((name) => [name, process.env[name]]));
  try {
    process.env.GSC_CLIENT_EMAIL = 'gsc@example.com';
    process.env.GSC_PRIVATE_KEY = 'gsc\\nkey';
    process.env.GA4_CLIENT_EMAIL = 'ga4@example.com';
    process.env.GA4_PRIVATE_KEY = 'ga4\\nkey';
    assert.deepEqual(loadGoogleServiceAccountCredentials(), {
      client_email: 'gsc@example.com', private_key: 'gsc\nkey',
    });
    assert.deepEqual(loadGoogleServiceAccountCredentials('ga4'), {
      client_email: 'ga4@example.com', private_key: 'ga4\nkey',
    });
    delete process.env.GA4_PRIVATE_KEY;
    assert.equal(loadGoogleServiceAccountCredentials('ga4').client_email, 'gsc@example.com');
  } finally {
    for (const name of names) {
      if (before[name] === undefined) delete process.env[name];
      else process.env[name] = before[name];
    }
  }
});
