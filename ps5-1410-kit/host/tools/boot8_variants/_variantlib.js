#!/usr/bin/env node
'use strict';
// Shared Boot 8 variant machinery: loads the v6c rung, applies a patch,
// re-pads to exactly 9,219 CRLF, recomputes the self-consistent KRECON sha
// (sha256 of the file with the const zeroed), then node --check + dry run.
const fs = require('fs');
const path = require('path');
const crypto = require('crypto');

const RUNG = path.join(__dirname, '..', '..', 'www', 'galberik', 'document', 'en', 'ps5', 'src', 'poc', 'kernel_recon.js');

function padTo9219(lines) {
  let s = Buffer.from(lines.join('\r\n'), 'utf8');
  let d = s.length - 9219;
  if (d > 0) {
    let i = lines.length - 1;
    while (d > 0 && i >= 0) {
      const l = lines[i];
      if (l.startsWith('//') && l.trim().length > 24 && !l.startsWith('//#')) {
        const cut = Math.min(l.length - 24, d);
        lines[i] = l.slice(0, l.length - cut);
        d -= cut;
      }
      i--;
    }
    s = Buffer.from(lines.join('\r\n'), 'utf8');
    d = s.length - 9219;
  }
  if (d > 0) throw new Error('VARIANT OVER THE LAW by ' + d);
  if (d < 0) {
    lines.push('// ' + ' '.repeat(-d - 5));
    s = Buffer.from(lines.join('\r\n'), 'utf8');
  }
  while (s.length !== 9219) {
    const i = s.lastIndexOf('//');
    if (s.length > 9219) s = Buffer.concat([s.slice(0, i + 2), s.slice(i + 3)]);
    else s = Buffer.concat([s.slice(0, i + 2), Buffer.from(' '), s.slice(i + 2)]);
  }
  if (s.length !== 9219) throw new Error('PAD FAILED');
  return s;
}

function finish(lines) {
  const body = padTo9219(lines);
  const zeroed = body.toString('utf8').replace(/const KRECON_SHA = '[0-9a-f]{64}';/, "const KRECON_SHA = '" + '0'.repeat(64) + "';");
  const sha = crypto.createHash('sha256').update(zeroed, 'utf8').digest('hex');
  const out = body.toString('utf8').replace(/const KRECON_SHA = '[0-9a-f]{64}';/, "const KRECON_SHA = '" + sha + "';");
  const buf = Buffer.from(out, 'utf8');
  if (buf.length !== 9219) throw new Error('SHA PASS CHANGED LENGTH: ' + buf.length);
  fs.writeFileSync(RUNG, buf);
  console.log('variant written: ' + buf.length + ' bytes CRLF');
  console.log('FULL SHA: ' + sha);
  return buf;
}

function load() {
  return fs.readFileSync(RUNG, 'utf8').replace(/\r\n/g, '\n');
}

function applyPatch(src, oldText, newText, label) {
  if (!src.includes(oldText)) throw new Error('PATCH TARGET NOT FOUND: ' + label);
  return src.split(oldText).join(newText);
}

function verify() {
  const { execSync } = require('child_process');
  execSync('node --check "' + RUNG + '"', { stdio: 'inherit' });
  console.log('node --check OK');
  execSync('node "' + path.join(__dirname, '..', 'dryrun_recon.js') + '"', { stdio: 'inherit', env: Object.assign({}, process.env, { DRYRUN_STRICT: '0' }) });
}

module.exports = { finish, load, applyPatch, verify };
