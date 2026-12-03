/* SPDX-License-Identifier: MIT. Bind retained observations to their original source epoch. */
(function (root) {
  'use strict';
  const manifestPath = '../../openspec/changes/audit-all-code-state-memory/evidence/browser-resources/historical-source-bindings.json';
  const hash = async bytes => [...new Uint8Array(await crypto.subtle.digest('SHA-256', bytes))]
    .map(value => value.toString(16).padStart(2, '0')).join('');

  async function read(path) {
    const response = await fetch(path, {cache: 'no-store'});
    if (!response.ok) throw Error('Recorded source unavailable: ' + path);
    return response;
  }

  async function qualify(record) {
    const manifest = await (await read(manifestPath)).json();
    const sources = {}, currentSourceDrift = {};
    for (const [path, expected] of Object.entries(record.sourceSHA256)) {
      const current = await hash(await (await read('../../' + path)).arrayBuffer());
      let container = path;
      if (current !== expected) {
        const preserved = manifest.sources[path];
        if (!preserved || preserved.recordedSha256 !== expected) {
          throw Error('Unqualified historical source: ' + path);
        }
        container = preserved.container;
        currentSourceDrift[path] = current;
        if (await hash(await (await read('../../' + container)).arrayBuffer()) !== expected) {
          throw Error('Historical source changed: ' + path);
        }
      }
      sources[path] = {container, recordedSha256: expected};
    }
    return {kind: 'recorded-browser-source-epoch', currentRuntimeEvidence: false,
      sources, currentSourceDrift};
  }

  root.SpaceFoxRecordedSources = {qualify};
})(window);
