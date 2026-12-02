// NFR-04: 95% of documents reach a terminal status < 2 min after upload (100 docs/hour target).
// Per iteration: presign -> PUT bytes -> complete -> poll GET /v1/documents/{id} until terminal.
// Custom metric doc_processing_ms = upload request start -> terminal status.
//   API_URL default http://localhost:8000     SEED_FILE default /tmp/medilens-k6-seed/seed.json
//   VUS default 5   DURATION default 1m   (one user per VU: the API rate-limits uploads per user)
//   TERMINAL  comma list of terminal statuses. Default = full pipeline
//             (needs_review,confirmed,failed,rejected). Without worker+OCR+LLM the pipeline never
//             goes past `uploaded`: run with TERMINAL=uploaded to measure the API-side stage only.
//   PACE  seconds between a VU's uploads, default 7 (rate limit 10/min/user)
//   TOKEN + PROFILE_ID  override SEED_FILE (single identity)
import http from 'k6/http';
import { check, sleep } from 'k6';
import { Trend, Rate } from 'k6/metrics';

const API = __ENV.API_URL || 'http://localhost:8000';
const TERMINAL = (__ENV.TERMINAL || 'needs_review,confirmed,failed,rejected').split(',');
const LIMIT_MS = 120000;
const users = __ENV.TOKEN
  ? [{ token: __ENV.TOKEN, profile_id: __ENV.PROFILE_ID }]
  : JSON.parse(open(__ENV.SEED_FILE || '/tmp/medilens-k6-seed/seed.json'));

const processing = new Trend('doc_processing_ms', true);
const inTime = new Rate('doc_processed_within_2min');

export const options = {
  vus: Number(__ENV.VUS || 5),
  duration: __ENV.DURATION || '1m',
  thresholds: {
    doc_processing_ms: [`p(95)<${LIMIT_MS}`],
    doc_processed_within_2min: ['rate>0.95'],
    http_req_failed: ['rate<0.01'],
  },
};

// PNG magic + unique tail: the API sniffs the type and rejects duplicate sha256 per profile.
function uniquePng() {
  const tail = `synthetic-${__VU}-${__ITER}-${Date.now()}-${Math.random()}`;
  const bytes = [0x89, 0x50, 0x4e, 0x47, 0x0d, 0x0a, 0x1a, 0x0a];
  for (let i = 0; i < tail.length; i++) bytes.push(tail.charCodeAt(i));
  return new Uint8Array(bytes).buffer; // raw bytes: a JS string would UTF-8 encode 0x89
}

export default function () {
  // API caps uploads at 10/min/user (SEC-AP-08) and 50/day: pace each VU below that (PACE seconds).
  sleep(Number(__ENV.PACE || 7));
  const u = users[(__VU - 1) % users.length];
  const auth = { Authorization: `Bearer ${u.token}`, 'Content-Type': 'application/json' };
  const body = uniquePng();
  const t0 = Date.now();

  const up = http.post(
    `${API}/v1/profiles/${u.profile_id}/documents`,
    JSON.stringify({ content_type: 'image/png', size_bytes: body.byteLength }),
    { headers: auth, tags: { name: 'request_upload' } },
  );
  if (!check(up, { 'presign 201': (r) => r.status === 201 })) return;
  const { document_id, upload_url, headers } = up.json();

  const put = http.put(upload_url, body, { headers, tags: { name: 's3_put' } });
  if (!check(put, { 'put 2xx': (r) => r.status >= 200 && r.status < 300 })) return;
  const done = http.post(`${API}/v1/documents/${document_id}/complete`, null, {
    headers: auth,
    tags: { name: 'complete' },
  });
  if (!check(done, { 'complete 200': (r) => r.status === 200 })) return;

  let status = done.json('status');
  while (!TERMINAL.includes(status) && Date.now() - t0 < LIMIT_MS + 30000) {
    sleep(2);
    status = http.get(`${API}/v1/documents/${document_id}`, { headers: auth, tags: { name: 'poll' } }).json('status');
  }
  const ms = Date.now() - t0;
  processing.add(ms);
  inTime.add(TERMINAL.includes(status) && ms < LIMIT_MS);
}
