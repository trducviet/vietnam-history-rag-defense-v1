// Self-executing verification script
// Run: node verify_runner.mjs
// This script runs all verification commands and saves results

import { execSync } from 'child_process';
import { writeFileSync } from 'fs';
import { resolve, dirname } from 'path';
import { fileURLToPath } from 'url';

const __dirname = dirname(fileURLToPath(import.meta.url));
const projectDir = resolve(__dirname, '../vietnam-history-chatbot');

const commands = [
  { name: 'npm install', cmd: 'npm install' },
  { name: 'npx tsc --noEmit', cmd: 'npx tsc --noEmit' },
  { name: 'npx tsx scripts/ingest.ts --skip-embeddings', cmd: 'npx tsx scripts/ingest.ts --skip-embeddings' },
  { name: 'npx tsx scripts/run-hard-negative-check.ts', cmd: 'npx tsx scripts/run-hard-negative-check.ts' },
  { name: 'npx tsx scripts/run-retrieval-eval.ts', cmd: 'npx tsx scripts/run-retrieval-eval.ts' },
  { name: 'npm run build', cmd: 'npm run build' },
];

const results = [];
let allPassed = true;

console.log('═══════════════════════════════════════════');
console.log('  Pre-Patch 3 Runtime Verification');
console.log(`  Project: ${projectDir}`);
console.log('═══════════════════════════════════════════\n');

for (let i = 0; i < commands.length; i++) {
  const { name, cmd } = commands[i];
  console.log(`[${i + 1}/${commands.length}] ${name} ...`);
  
  try {
    const output = execSync(cmd, {
      cwd: projectDir,
      encoding: 'utf-8',
      timeout: 120000,
      stdio: ['pipe', 'pipe', 'pipe'],
      env: { ...process.env, PATH: `C:\\Windows\\System32\\WindowsPowerShell\\v1.0;${process.env.PATH}` }
    });
    console.log(`  ✅ PASS`);
    const trimmed = output.trim().split('\n').slice(-10).join('\n');
    results.push({ name, status: 'PASS', output: trimmed });
  } catch (err) {
    const stderr = err.stderr?.toString() || '';
    const stdout = err.stdout?.toString() || '';
    const errorMsg = (stderr + '\n' + stdout).trim().split('\n').slice(-20).join('\n');
    console.log(`  ❌ FAIL`);
    console.log(`  Error: ${errorMsg.substring(0, 300)}`);
    results.push({ name, status: 'FAIL', error: errorMsg });
    allPassed = false;
    // Stop on first failure
    break;
  }
}

// Write results
const logPath = resolve(projectDir, 'verification_log.json');
writeFileSync(logPath, JSON.stringify({ results, allPassed, timestamp: new Date().toISOString() }, null, 2));
console.log(`\nResults saved to: ${logPath}`);
console.log(`\nREADY_FOR_PATCH_3: ${allPassed ? 'YES' : 'NO'}`);
