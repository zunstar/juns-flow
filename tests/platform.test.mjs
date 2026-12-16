import test from 'node:test';
import assert from 'node:assert/strict';
import {supported, supportedNode, wheelFor} from '../platform.mjs';

test('macOS 27 only, independent of patches', () => {
  for (const v of ['27','27.0','27.2.1','27.99.1']) assert.ok(supported('darwin',v));
  for (const v of ['26.9','28.0','27beta','27.1 beta','']) assert.ok(!supported('darwin',v));
});
test('Windows 11 26H2 client only, including different cumulative updates', () => {
  for (const v of ['26300','26300.10253','26300.99999']) assert.ok(supported('win32',v,'26H2','Client'));
  for (const args of [['28000','26H1','Client'],['26200','25H2','Client'],['26300','26H2','Server'],['26300','25H2','Client'],['26301','26H2','Client'],['26300','','Client']])
    assert.ok(!supported('win32',...args));
  assert.ok(!supported('linux','27'));
});
test('LTS releases and host architecture', () => {
  for (const v of ['22.22.0','24.22.2','26.15.0']) assert.ok(supportedNode(v,true));
  for (const v of ['20.19.4','25.1.0','27.0.0','26.1.0-rc.1']) assert.ok(!supportedNode(v,true));
  assert.ok(!supportedNode('26.0.0',false));
  assert.equal(wheelFor('win32','arm64'),'win32-x64');
  assert.equal(wheelFor('darwin','arm64'),'darwin-arm64');
});
