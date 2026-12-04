import http from 'k6/http';
import { sleep } from 'k6';
import { Counter, Trend } from 'k6/metrics';

const host = 'http://api:8000';
const base = host + '/api/v1/sessions';
const completed = new Counter('sessions_completed');
const created = new Counter('sessions_created');
const rejected = new Counter('http_429');
const rejectedCreate = new Counter('create_429');
const failures = new Counter('unexpected_responses');
const successful = new Trend('successful_request_ms', true);
const lifecycle = new Trend('completed_lifecycle_ms', true);
const ops = Object.fromEntries(['create', 'facts', 'screen', 'correct', 'rescreen', 'delete']
  .map(name => [name, new Trend(name + '_ok_ms', true)]));

export const options = {
  vus: Number(__ENV.VUS || 1),
  duration: __ENV.DURATION || '20s',
  summaryTrendStats: ['count', 'avg', 'p(50)', 'p(95)', 'p(99)', 'max'],
  systemTags: ['method', 'status', 'name', 'expected_response'],
};

function request(name, expected, method, url, body, owner, step) {
  const headers = { 'Content-Type': 'application/json' };
  if (owner) {
    headers.Authorization = 'Bearer ' + owner;
    const key = String(step).padStart(12, '0');
    headers['Idempotency-Key'] = '00000000-0000-4000-8000-' + key;
  }
  const response = http.request(method, url, body === null ? null : JSON.stringify(body),
    { headers, tags: { name }, timeout: '5s' });
  rejected.add(response.status === 429 ? 1 : 0);
  if (name === 'create') rejectedCreate.add(response.status === 429 ? 1 : 0);
  failures.add(response.status !== expected && response.status !== 429 ? 1 : 0);
  if (response.status !== expected) return null;
  successful.add(response.timings.duration);
  ops[name].add(response.timings.duration);
  return response;
}

export default function () {
  const started = Date.now();
  const init = request('create', 201, 'POST', base,
    { synthetic: true, persona: 'alex' }, null, 0);
  created.add(init ? 1 : 0);
  let reachedEnd = false;
  let deleted = false;
  if (init) {
    const session = init.json();
    const path = base + '/' + session.session_id;
    const owner = session.owner_token;
    try {
      const facts = request('facts', 200, 'PATCH', path + '/facts', {
        expected_revision: session.revision,
        facts: { primary_residence: true, household_size: 2, annual_income: 32000 },
      }, owner, 1);
      if (facts) {
        const revision = facts.json('revision');
        const screened = request('screen', 200, 'POST', path + '/screen',
          { expected_revision: revision }, owner, 2);
        const correction = screened && request('correct', 200, 'PATCH', path + '/facts', {
          expected_revision: revision, facts: { annual_income: 70000 },
        }, owner, 3);
        reachedEnd = Boolean(correction && request('rescreen', 200, 'POST', path + '/screen',
          { expected_revision: correction.json('revision') }, owner, 4));
      }
    } finally {
      deleted = Boolean(request('delete', 204, 'DELETE', path, null, owner, 5));
    }
  }
  completed.add(reachedEnd && deleted ? 1 : 0);
  if (reachedEnd && deleted) lifecycle.add(Date.now() - started);
  sleep(Number(__ENV.PACE_SECONDS || 3.5));
}

export function handleSummary(data) {
  return { stdout: JSON.stringify(data) };
}
