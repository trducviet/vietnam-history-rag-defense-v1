const serviceUrl = process.env.RAG_SERVICE_URL || 'http://127.0.0.1:31114';

async function postJson(path, payload) {
  const response = await fetch(`${serviceUrl}${path}`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload),
  });
  const data = await response.json();
  return { status: response.status, data };
}

async function getJson(path) {
  const response = await fetch(`${serviceUrl}${path}`);
  const data = await response.json();
  return { status: response.status, data };
}

try {
  const health = await getJson('/health');
  const ready = await getJson('/ready');
  const warmup = await postJson('/warmup', {});
  const metrics = await getJson('/metrics');
  console.log(JSON.stringify({ serviceUrl, health, ready, warmup, metrics }, null, 2));
  if (health.status >= 400 || ready.status >= 400 || warmup.status >= 400) {
    process.exit(1);
  }
} catch (error) {
  console.error(JSON.stringify({ serviceUrl, error: error.message }, null, 2));
  process.exit(1);
}
