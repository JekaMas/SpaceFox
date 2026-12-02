"""SPDX-License-Identifier: MIT. Exercise current export callbacks and raster ownership."""
import json
import subprocess
import unittest

from tools.composition_audit import ROOT


def run_node(script):
    result = subprocess.run(
        ['node', '-e', script], cwd=ROOT, text=True, capture_output=True, check=True,
    )
    return json.loads(result.stdout)


class BrowserResourceTest(unittest.TestCase):
    def test_export_callbacks_release_every_owned_url(self):
        result = run_node(r"""
const fs = require('fs'), vm = require('vm');
const handlers = [
  ['prototype/relay/header-review.js', '#download'],
  ['prototype/relay/review.js', '#download'],
  ['prototype/countdown-status/status-review.js', '#download'],
  ['prototype/focus/review.js', '#download'],
  ['prototype/rocket-models/review.js', '#download'],
  ['prototype/wide-map/review.js', '#download'],
  ['prototype/marker/compare.js', '#exportCompare'],
  ['prototype/marker/lab.js', '#export'],
  ['prototype/composition/recheck.js', '#exportControlAudit'],
  ['prototype/composition/lab.js', '#exportMetrics'],
  ['prototype/features/lab.js', '#exportButton'],
];
function callback(path, selector, context) {
  const source = fs.readFileSync(path, 'utf8');
  const start = source.indexOf(`$('${selector}').onclick=`);
  if (start < 0) throw Error('Missing callback ' + path);
  const tail = source.slice(start + `$('${selector}').onclick=`.length);
  // Compile successive statement boundaries to retain the complete real callback.
  for (let end = tail.indexOf(';'); end >= 0; end = tail.indexOf(';', end + 1)) {
    let script;
    try { script = new vm.Script('(' + tail.slice(0, end) + ')'); }
    catch { continue; }
    return script.runInNewContext(context);
  }
  throw Error('Unclosed callback ' + path);
}
(async () => {
  const results = [];
  for (const [path, selector] of handlers) {
    for (const failure of [null, 'createElement', 'href', 'download', 'click', 'timer']) {
      const live = new Set(), revoked = [], timers = [], clicked = [];
      let next = 0;
      const fail = where => { if (failure === where) throw Error(where); };
      const context = {
        result: {kind: 'result'}, stats: {kind: 'stats'},
        campaign: {kind: 'campaign'}, output: {kind: 'output'},
        $: () => ({value: 'G3'}), guard: fn => fn,
        Blob: class { stream() { return {pipeThrough() { return {}; }}; } },
        CompressionStream: class {}, Response: class { async blob() { return {}; } },
        URL: {
          createObjectURL() { const url = 'blob:' + (++next); live.add(url); return url; },
          revokeObjectURL(url) {
            if (!live.delete(url)) throw Error('Invalid/double release ' + url);
            revoked.push(url);
          },
        },
        setTimeout(fn, delay) {
          fail('timer');
          if (!(delay > 0)) throw Error('Download revoked before delivery');
          timers.push(fn);
        },
        document: {createElement() {
          fail('createElement');
          let href;
          return {
            set href(value) { fail('href'); href = value; }, get href() { return href; },
            set download(value) { fail('download'); },
            click() { fail('click'); if (!live.has(href)) throw Error('Early release'); clicked.push(href); },
          };
        }},
      };
      const handler = callback(path, selector, context);
      let errors = 0;
      for (let i = 0; i < 25; i++) {
        try { await handler(); } catch { errors++; }
      }
      const pending = live.size;
      for (const timer of timers) timer();
      results.push({path, failure, live: live.size, pending, created: next,
        revoked: revoked.length, clicked: clicked.length, errors});
    }
  }
  process.stdout.write(JSON.stringify(results));
})();
""")
        self.assertEqual(len(result), 66)
        for case in result:
            with self.subTest(path=case['path'], failure=case['failure']):
                self.assertEqual(case['live'], 0)
                self.assertEqual(case['created'], case['revoked'])
                self.assertEqual(case['errors'], 25 if case['failure'] else 0)
                if case['failure'] is None:
                    self.assertEqual(case['pending'], 25)
                    self.assertEqual(case['clicked'], 25)

    def test_raster_cache_follows_face_lifetime_and_replaces_its_last_image(self):
        result = run_node(r"""
const fs = require('fs'), vm = require('vm');
const stores = [], urls = new Set();
let reads = 0, currentVersion = '', imageFailure = false, drawFailure = false;
class TrackedWeakMap extends WeakMap {
  constructor() { super(); stores.push(this); }
  set(key, value) { this.lastKey = key; this.lastValue = value; return super.set(key, value); }
}
function element() {
  return {style: {}, setAttribute() {}, append() {}, remove() {},
    querySelectorAll() { return []; }, cloneNode() { return element(); }};
}
function face() {
  const source = element(), geo = element();
  source.querySelector = () => ({});
  geo.querySelector = selector => selector === 'svg' ? source : null;
  geo.getBoundingClientRect = () => ({x: 0, y: 0, width: 390, height: 390});
  return {dataset: {}, querySelectorAll() { return []; },
    querySelector: () => geo,
    getBoundingClientRect: () => ({x: 0, y: 0, width: 390, height: 390})};
}
const context = {window: {}, WeakMap: TrackedWeakMap, Blob,
  getComputedStyle: () => new Proxy({}, {get: () => ''}),
  XMLSerializer: class { serializeToString() { return currentVersion; } },
  URL: {createObjectURL() { const url = 'blob:' + (reads + urls.size); urls.add(url); return url; },
    revokeObjectURL(url) { if (!urls.delete(url)) throw Error('Double release'); }},
  Image: class { set src(value) { queueMicrotask(() => imageFailure ? this.onerror() : this.onload()); } },
  document: {createElementNS: element, createElement() { return {getContext() { return {
    drawImage() { if (drawFailure) throw Error('draw'); },
    getImageData() { reads++; return {data: new Uint8ClampedArray(390 * 390 * 4)}; },
    measureText() { return {actualBoundingBoxAscent: 60, actualBoundingBoxDescent: 0}; },
  }; }}; }},
};
vm.runInNewContext(fs.readFileSync('prototype/composition/metrics.js', 'utf8'), context);
const measure = context.window.SpaceFoxCM.measure;
const scene = {clock: '', fixture: {rocket: {}, operator: {}, purpose: {}, site: {}},
  countdown: {}, fields: [], flags: {}};
const candidate = {id: 'test', control: true}, policy = {fontMin: {timeInk: 0}};
// measure reaches raster and then the absent clock style. The raster result is real.
async function rasterViaMeasure(target, version) {
  currentVersion = version;
  try { await measure(target, candidate, scene, policy); }
  catch (error) { if (imageFailure || drawFailure) return; throw error; }
}
(async () => {
  const first = face(), second = face();
  await rasterViaMeasure(first, 'A');
  await rasterViaMeasure(first, 'A');
  const afterReuse = reads;
  await rasterViaMeasure(first, 'B');
  await rasterViaMeasure(first, 'A');
  const afterReplacement = reads;
  await rasterViaMeasure(second, 'A');
  const afterOtherFace = reads;
  imageFailure = true; await rasterViaMeasure(first, 'C'); imageFailure = false;
  drawFailure = true; await rasterViaMeasure(first, 'C'); drawFailure = false;
  await rasterViaMeasure(first, 'C');
  process.stdout.write(JSON.stringify({stores: stores.length, afterReuse, afterReplacement,
    afterOtherFace, finalReads: reads, liveURLs: urls.size,
    firstVersion: stores[0]?.get(first)?.text, secondVersion: stores[0]?.get(second)?.text}));
})();
""")
        self.assertEqual(result, {
            'stores': 1, 'afterReuse': 1, 'afterReplacement': 3,
            'afterOtherFace': 4, 'finalReads': 5, 'liveURLs': 0,
            'firstVersion': 'C', 'secondVersion': 'A',
        })
