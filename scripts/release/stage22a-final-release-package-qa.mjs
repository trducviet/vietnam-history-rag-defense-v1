import { createHash } from 'crypto';
import { existsSync, mkdirSync, readFileSync, readdirSync, statSync, writeFileSync } from 'fs';
import { join, relative, resolve } from 'path';

const root = resolve(import.meta.dirname, '../..');
const packageRoot = resolve(root, 'release/vietnam-history-rag-defense-v1');
const artifactRoot = resolve(root, 'data_packs/release_packaging/stage22a_final_release_package_and_safe_archive_prep');
const webBase = process.env.STAGE22A_WEB_BASE_URL || 'http://127.0.0.1:3001';
const serviceBase = process.env.STAGE22A_SERVICE_BASE_URL || 'http://127.0.0.1:31115';
const runCloud = (process.env.STAGE22A_RUN_CLOUD || 'false').toLowerCase() === 'true';
const staticOnly = (process.env.STAGE22A_STATIC_ONLY || 'false').toLowerCase() === 'true';

for (const name of ['inventory', 'qa', 'governance', 'secrets_audit', 'manifests', 'warnings', 'risks']) {
  mkdirSync(join(artifactRoot, name), { recursive: true });
}

function walk(dir) {
  return readdirSync(dir, { withFileTypes: true }).flatMap(entry => {
    const path = join(dir, entry.name);
    if (entry.name === 'node_modules' || entry.name === '__pycache__') return [];
    return entry.isDirectory() ? walk(path) : [path];
  });
}

function sha256(path) {
  return createHash('sha256').update(readFileSync(path)).digest('hex');
}

function writeJson(path, value) {
  writeFileSync(path, `${JSON.stringify(value, null, 2)}\n`, 'utf8');
}

function stripSensitive(value) {
  if (Array.isArray(value)) return value.map(stripSensitive);
  if (value && typeof value === 'object') {
    const safe = {};
    for (const [key, item] of Object.entries(value)) {
      if (/api[_-]?key|authorization|secret|token/i.test(key)) {
        safe[key] = '<redacted>';
      } else {
        safe[key] = stripSensitive(item);
      }
    }
    return safe;
  }
  return value;
}

async function fetchJson(url, options) {
  const started = performance.now();
  try {
    const response = await fetch(url, options);
    const text = await response.text();
    let data = {};
    try { data = text ? JSON.parse(text) : {}; } catch { data = { raw_text: text }; }
    return {
      url,
      http_status: response.status,
      latency_ms: Math.round((performance.now() - started) * 10) / 10,
      response: stripSensitive(data),
      runtime_error: null,
    };
  } catch (error) {
    return {
      url,
      http_status: null,
      latency_ms: Math.round((performance.now() - started) * 10) / 10,
      response: null,
      runtime_error: error.message,
    };
  }
}

const required = [
  'README.md',
  'vietnam-history-chatbot/.env.example',
  'vietnam-history-chatbot/public/index.html',
  'vietnam-history-chatbot/public/app.js',
  'vietnam-history-chatbot/src/api/server.ts',
  'scripts/web-demo/start-release-service.py',
  'scripts/web-demo/persistent-rag-runtime-service.py',
  'scripts/release/stage22a-final-release-package-qa.mjs',
  'scripts/data-pack/stage20g2-targeted-blind-holdout-gap-repair.py',
  'scripts/data-pack/stage20f1-local-style-human-review-promotion-gate-no-cloud.py',
  'scripts/data-pack/stage20f0-local-answer-naturalness-public-evidence-render-polish-no-cloud.py',
  'scripts/data-pack/stage16-unified-canonical-corpus-v16.py',
  'data_packs/human_gold/stage20g2_targeted_blind_holdout_gap_repair/corpus/stage20g2_targeted_gap_repair_corpus_candidate.jsonl',
  'data_packs/human_gold/stage20g2_targeted_blind_holdout_gap_repair/index/local_faiss.index',
  'data_packs/human_gold/stage20g2_targeted_blind_holdout_gap_repair/cache/local_embeddings.float32.npy',
  'data_packs/human_gold/stage20g2_targeted_blind_holdout_gap_repair/cache/local_embedding_metadata.jsonl',
  'data_packs/reports/STAGE_20G5_PROMOTE_STAGE20G4_DEFAULT_AND_FINAL_DUAL_MODE_QA_REPORT.json',
  'data_packs/reports/STAGE_21B_USER_CENTERED_VISUAL_SYSTEM_AND_MOTION_POLISH_REPORT.json',
];
const forbidden = ['vietnam-history-chatbot/.env', 'vietnam-history-chatbot/dist'];
const missingRequired = required.filter(path => !existsSync(join(packageRoot, path)));
const forbiddenPresent = forbidden.filter(path => existsSync(join(packageRoot, path)));
const files = walk(packageRoot);
const textCandidates = files.filter(path => /\.(?:json|jsonl|md|js|mjs|ts|py|html|css|txt|example|log)$/i.test(path));
const keyLeaks = [];
for (const path of textCandidates) {
  const content = readFileSync(path, 'utf8');
  for (const line of content.split(/\r?\n/)) {
    if (/9ROUTER_API_KEY\s*=/.test(line) && !/<DO_NOT_COMMIT_REAL_KEY>|^\s*#/.test(line)) {
      keyLeaks.push(relative(packageRoot, path).replaceAll('\\', '/'));
      break;
    }
    if (/Bearer\s+(?!\$\{|<redacted>|<DO_NOT_COMMIT)[A-Za-z0-9_-]{16,}/.test(line)) {
      keyLeaks.push(relative(packageRoot, path).replaceAll('\\', '/'));
      break;
    }
  }
}
const checksumFile = join(packageRoot, 'manifests', 'sha256_checksums.json');
const hashManifest = files
  .filter(path => path !== checksumFile)
  .map(path => ({
    path: relative(packageRoot, path).replaceAll('\\', '/'),
    bytes: statSync(path).size,
    sha256: sha256(path),
  }));
const packageBytes = hashManifest.reduce((sum, row) => sum + row.bytes, 0);
writeJson(join(artifactRoot, 'inventory', 'release_file_inventory.json'), {
  package_path: relative(root, packageRoot).replaceAll('\\', '/'),
  files: hashManifest.length,
  size_bytes: packageBytes,
  size_mb: Math.round(packageBytes / 1024 / 1024 * 100) / 100,
  required_files_present: missingRequired.length === 0,
  missing_required: missingRequired,
  forbidden_present: forbiddenPresent,
  excluded_dependency_install_dir: 'vietnam-history-chatbot/node_modules',
  excluded_python_bytecode_dirs: '**/__pycache__',
  excluded_generated_checksum_manifest: 'manifests/sha256_checksums.json',
});
writeJson(checksumFile, hashManifest);
writeJson(join(artifactRoot, 'manifests', 'release_sha256_checksums.json'), hashManifest);
writeJson(join(artifactRoot, 'secrets_audit', 'package_secret_scan.json'), {
  package_scanned_files: textCandidates.length,
  env_real_file_present: existsSync(join(packageRoot, 'vietnam-history-chatbot/.env')),
  real_key_or_bearer_detected: keyLeaks.length > 0,
  flagged_files: [...new Set(keyLeaks)],
  placeholder_env_present: existsSync(join(packageRoot, 'vietnam-history-chatbot/.env.example')),
  status: keyLeaks.length === 0 && !existsSync(join(packageRoot, 'vietnam-history-chatbot/.env')) ? 'PASS' : 'FAIL',
});

if (staticOnly) {
  console.log(JSON.stringify({
    static_only: true,
    files: hashManifest.length,
    package_size_mb: Math.round(packageBytes / 1024 / 1024 * 100) / 100,
    missing_required: missingRequired.length,
    forbidden_present: forbiddenPresent.length,
    secret_flags: keyLeaks.length,
  }, null, 2));
  process.exit(0);
}

const health = await fetchJson(`${serviceBase}/health`);
const ready = await fetchJson(`${serviceBase}/ready`);
const webHealth = await fetchJson(`${webBase}/api/web-demo-health`);
const warmup = await fetchJson(`${serviceBase}/local-hybrid-chat`, {
  method: 'POST',
  headers: { 'Content-Type': 'application/json' },
  body: JSON.stringify({
    message: 'Những sự kiện nổi bật năm 1954 là gì?',
    session_id: 'stage22a_release_warmup',
    demo_mode: true,
    return_debug: true,
    data_profile: 'stage20g2_candidate',
    runtime_mode: 'local_no_cloud',
  }),
});
writeJson(join(artifactRoot, 'qa', 'release_warmup_results.json'), warmup);
const local = await fetchJson(`${webBase}/api/local-hybrid-chat`, {
  method: 'POST',
  headers: { 'Content-Type': 'application/json' },
  body: JSON.stringify({
    message: 'Ngày 30/4/1975 xảy ra sự kiện gì?',
    session_id: 'stage22a_release_local',
    demo_mode: true,
    return_debug: true,
    data_profile: 'stage20g2_candidate',
  }),
});
let cloud = { skipped: true, reason: 'STAGE22A_RUN_CLOUD=false' };
if (runCloud) {
  cloud = await fetchJson(`${webBase}/api/9router-fast-chat`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      message: 'Chiến thắng Điện Biên Phủ 1954 có ý nghĩa gì?',
      session_id: 'stage22a_release_cloud',
      demo_mode: true,
      return_debug: true,
      data_profile: 'stage20g2_candidate',
      force_cloud_llm_final: true,
    }),
  });
}
const localDebug = local.response?.debug || {};
const cloudDebug = cloud.response?.debug || {};
const qa = {
  endpoints: { service: serviceBase, web: webBase },
  service_health: health,
  service_ready: ready,
  web_health: webHealth,
  warmup,
  local_smoke: local,
  cloud_smoke: cloud,
  checks: {
    service_ready: health.http_status === 200 && ready.response?.ready === true,
    release_profile_only: health.response?.release_profile_only === true,
    current_profile_loaded: health.response?.data_profiles?.default === 'stage20g2_candidate',
    local_http_ok: local.http_status === 200,
    local_answer_present: Boolean(local.response?.answer),
    local_cloud_calls_zero:
      Number(localDebug.cloud_api_calls || 0) === 0 &&
      Number(localDebug.cloud_llm_calls || 0) === 0 &&
      Number(localDebug.cloud_embedding_calls || 0) === 0,
    cloud_exercised: runCloud,
    cloud_http_ok: !runCloud || cloud.http_status === 200,
    cloud_local_retrieval: !runCloud ||
      cloudDebug.embedding_provider === 'local_sentence_transformer' ||
      cloudDebug.retrieval_local === true,
    cloud_generation_explicit: !runCloud || Number(cloudDebug.cloud_llm_calls || 0) > 0,
  },
};
writeJson(join(artifactRoot, 'qa', 'isolated_release_smoke_results.json'), qa);
const runtimePass = Object.values(qa.checks).every(Boolean);
writeJson(join(artifactRoot, 'governance', 'stage22a_governance_audit.json'), {
  release_package_created: true,
  historical_workspace_files_deleted: false,
  historical_workspace_files_moved: false,
  canonical_profile: 'stage20g2_candidate',
  release_profile_only: qa.checks.release_profile_only,
  local_mode_cloud_api_calls: Number(localDebug.cloud_api_calls || 0),
  local_mode_cloud_llm_calls: Number(localDebug.cloud_llm_calls || 0),
  local_mode_cloud_embedding_calls: Number(localDebug.cloud_embedding_calls || 0),
  cloud_mode_exercised: runCloud,
  cloud_mode_cloud_api_calls: Number(cloudDebug.cloud_api_calls || 0),
  cloud_mode_cloud_llm_calls: Number(cloudDebug.cloud_llm_calls || 0),
  cloud_mode_cloud_embedding_calls: Number(cloudDebug.cloud_embedding_calls || 0),
  secret_scan_pass: keyLeaks.length === 0 && !existsSync(join(packageRoot, 'vietnam-history-chatbot/.env')),
  status: runtimePass && keyLeaks.length === 0 ? 'PASS' : 'FAIL',
});
writeJson(join(artifactRoot, 'manifests', 'stage22a_release_manifest.json'), {
  stage: 'DATA_PACKS_STAGE_22A_FINAL_RELEASE_PACKAGE_AND_SAFE_ARCHIVE_PREP',
  release_package: relative(root, packageRoot).replaceAll('\\', '/'),
  canonical_profile: 'stage20g2_candidate',
  included_file_count: hashManifest.length,
  package_size_mb: Math.round(packageBytes / 1024 / 1024 * 100) / 100,
  qa_path: 'data_packs/release_packaging/stage22a_final_release_package_and_safe_archive_prep/qa/isolated_release_smoke_results.json',
  checksum_path: 'data_packs/release_packaging/stage22a_final_release_package_and_safe_archive_prep/manifests/release_sha256_checksums.json',
  status: runtimePass && missingRequired.length === 0 && forbiddenPresent.length === 0 && keyLeaks.length === 0 ? 'PASS' : 'FAIL',
});
console.log(JSON.stringify({
  files: hashManifest.length,
  package_size_mb: Math.round(packageBytes / 1024 / 1024 * 100) / 100,
  missing_required: missingRequired.length,
  forbidden_present: forbiddenPresent.length,
  secret_flags: keyLeaks.length,
  qa_checks: qa.checks,
}, null, 2));
