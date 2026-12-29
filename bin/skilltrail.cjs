#!/usr/bin/env node
const {spawnSync} = require('node:child_process');
const script = require('node:path').resolve(__dirname, '..', 'skilltrail.py');
const choices = process.platform === 'win32' ? [['py','-3'],['python']] : [['python3'],['python']];
for (const [command,...args] of choices) {
  const check = spawnSync(command,[...args,'-I','-c','import sys; sys.exit(sys.version_info < (3,10))']);
  if (check.status !== 0) continue;
  const result = spawnSync(command,[...args,'-I',script,...process.argv.slice(2)],{stdio:'inherit'});
  if (result.error) console.error(result.error.message);
  process.exit(result.status ?? 2);
}
console.error('SkillTrail requires Python 3.10+ on PATH.');
process.exit(2);
