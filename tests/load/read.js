// NFR-02 (read p95 <= 300 ms, p99 <= 1 s) and NFR-03 (50 req/s sustained; 200 req/s 5-min peak).
// Authenticated GETs over synthetic seeded data (tests/load/seed.py). See tests/load/README.md.
//   API_URL   default http://localhost:8000      SEED_FILE  default /tmp/medilens-k6-seed/seed.json
//   RATE      requests/s, default 50 (NFR-03 sustained; use 200 + DURATION=5m for the peak)
//   DURATION  default 2m      VUS  max VUs, default 20
//   TOKEN + PROFILE_ID + DOC_ID  override SEED_FILE (single identity, e.g. a deployed dev env)
import http from 'k6/http';
import { check } from 'k6';

const API = __ENV.API_URL || 'http://localhost:8000';
const RATE = Number(__ENV.RATE || 50);
const users = __ENV.TOKEN
  ? [{ token: __ENV.TOKEN, profile_id: __ENV.PROFILE_ID, doc_ids: [__ENV.DOC_ID] }]
  : JSON.parse(open(__ENV.SEED_FILE || '/tmp/medilens-k6-seed/seed.json'));

export const options = {
  scenarios: {
    read: {
      executor: 'constant-arrival-rate',
      rate: RATE,
      timeUnit: '1s',
      duration: __ENV.DURATION || '2m',
      preAllocatedVUs: Number(__ENV.VUS || 20),
      maxVUs: Number(__ENV.VUS || 20),
    },
  },
  thresholds: {
    http_req_duration: ['p(95)<300', 'p(99)<1000'], // NFR-02
    http_req_failed: ['rate<0.01'],
    http_reqs: [`rate>=${RATE * 0.95}`], // NFR-03: the target rate was actually served
  },
};

export default function () {
  const u = users[Math.floor(Math.random() * users.length)];
  const doc = u.doc_ids[Math.floor(Math.random() * u.doc_ids.length)];
  const paths = [
    ['me', '/v1/me'],
    ['document', `/v1/documents/${doc}`],
    ['fields', `/v1/documents/${doc}/fields`],
    ['findings', `/v1/profiles/${u.profile_id}/findings?limit=50`],
  ];
  const [name, path] = paths[Math.floor(Math.random() * paths.length)];
  const res = http.get(API + path, {
    headers: { Authorization: `Bearer ${u.token}` },
    tags: { name },
  });
  check(res, { 'status 200': (r) => r.status === 200 });
}
