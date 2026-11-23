// SPDX-License-Identifier: GPL-3.0-only
'use strict';
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const path = require('node:path');
async function scenario(fail) {
  const status = {style: {}};
  const button = {};
  const storage = new Map([['eloAdminToken', 'test-token']]);
  let sent = false, timer, publishCalls = 0;
  const context = {
    window: {}, console,
    document: {getElementById: id => id === 'btn-publish' ? button : status, addEventListener() {}},
    sessionStorage: {getItem: k => storage.get(k), setItem: (k,v) => storage.set(k,v)},
    clearInterval() {}, setInterval: callback => { timer = callback; return 1; },
    fetch: async (url, init = {}) => {
      let body;
      if (url === '/api/publish') {
        publishCalls++;
        body = publishCalls === 1 ? {code: 'version_conflict'} : {success: true, content_hash: 'source', version: '0.1.1'};
      } else if (url === '/api/packages' && init.method !== 'POST') {
        body = {packages: [{bundle_id: 'app', version: '0.1.0', published_versions: ['0.1.0'], atom_ids: ['a']}]};
      } else if (url === '/api/packages') {
        assert.equal(JSON.parse(init.body).version, '0.1.1'); body = {success: true};
      } else if (url === '/manage/send') {
        assert.equal(init.headers.Authorization, 'Bearer test-token');
        assert.equal(JSON.parse(init.body).expected_hash, 'source');
        if (fail) return {ok: false, json: async () => ({error: 'Imagem inválida'})};
        sent = true; body = {success: true, sha256: 'new-sha', pages: 6};
      } else if (url === '/manage/terminals') {
        body = [{id: 'pi', name: 'Raspberry', recent: true, presented_sha256: 'old', received_sha256: sent ? 'new-sha' : 'old'}];
      } else throw Error(url);
      return {ok: true, json: async () => body};
    }
  };
  vm.createContext(context);
  vm.runInContext(fs.readFileSync(path.resolve(__dirname, '../../web/distribution/studio-publishing.js'), 'utf8'), context);
  if (fail) {
    await assert.rejects(context.window.eloStudioPublishing.send('app'), /Imagem inválida/);
    assert.match(status.textContent, /Envio não concluído/);
    assert.equal(timer, undefined);
  } else {
    await context.window.eloStudioPublishing.send('app');
    assert.match(status.textContent, /recebido; entra ao terminar/);
    assert.equal(storage.get('eloExpectedDelivery'), 'new-sha');
    assert.equal(publishCalls, 2);
    assert.equal(typeof timer, 'function');
  }
  assert.equal(button.disabled, false);
}
(async () => { await scenario(false); await scenario(true); console.log('PASS: one-click send, automatic revision, authenticated dispatch, receipt and failure feedback'); })().catch(e => {console.error(e);process.exitCode=1;});
