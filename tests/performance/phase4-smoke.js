import http from 'k6/http';
import { check, sleep } from 'k6';

const baseUrl = __ENV.BASE_URL || '__REQUIRED_BASE_URL__';

if (baseUrl.startsWith('__REQUIRED_')) {
  throw new Error('Set BASE_URL to the environment under test; no default target is configured.');
}

export const options = {
  stages: [
    { duration: '30s', target: 5 },
    { duration: '1m', target: 10 },
    { duration: '30s', target: 0 },
  ],
  thresholds: {
    http_req_failed: ['rate<0.01'],
    http_req_duration: ['p(95)<500'],
    checks: ['rate>0.99'],
  },
};

export default function () {
  const response = http.get(`${baseUrl}/api/salud`);
  check(response, {
    'health status is 2xx': (r) => r.status >= 200 && r.status < 300,
  });
  sleep(1);
}
