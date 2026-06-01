const serviceUrl = process.env.RAG_SERVICE_URL || 'http://127.0.0.1:31114';

async function getJson(path) {
  const response = await fetch(`${serviceUrl}${path}`);
  const data = await response.json();
  return { status: response.status, data };
}

try {
  const health = await getJson('/health');
  const ready = await getJson('/ready');
  console.log(JSON.stringify({ serviceUrl, health, ready }, null, 2));
  if (health.status >= 400 || ready.status >= 400 || !ready.data.ready) {
    process.exit(1);
  }
} catch (error) {
  console.error(JSON.stringify({ serviceUrl, error: error.message }, null, 2));
  process.exit(1);
}
