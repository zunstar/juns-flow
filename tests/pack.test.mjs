import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {execSync} from 'node:child_process';

test('archive is self-contained and respects the browser boundary',()=>{
 const pkg=JSON.parse(readFileSync('package.json','utf8'));
 const [archive]=JSON.parse(execSync('npm pack --dry-run --ignore-scripts --json',{encoding:'utf8'}));
 const names=archive.files.map(file=>file.path);
 for(const path of pkg.files.filter(path=>!path.startsWith('!')))
   assert.ok(names.some(item=>item===path || item.startsWith(path+'/')),path);
 for(const file of names) {
   assert.doesNotMatch(file,/(^|\/)(\.env|\.venv|__pycache__|projects|work|session\.json|node_modules)(\/|$)|\.pyc$/);
   assert.doesNotMatch(readFileSync(file,'utf8'),/\/Users\/[^/]+\/Desktop\/project\/|BEGIN (?:RSA )?PRIVATE KEY/);
 }
 const browser=pkg.name==='@zunstar/browser';
 assert.equal(names.filter(name=>name.endsWith('manifest.json')).length,browser?1:0);
 assert.equal(names.includes('packages/native_host/hands-host'),browser);
 assert.equal(names.includes('browser_client.py'),!browser);
 if(!browser) {
   assert.doesNotMatch(readFileSync('start.mjs','utf8'),/register\(|connectNative/);
 }
});
