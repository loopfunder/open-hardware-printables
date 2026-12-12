import assert from 'node:assert/strict';
import { test } from 'node:test';
import { fileURLToPath } from 'node:url';
import { buildIndexData } from '../tools/registry/registry-format.mjs';
import { createBenchViewer, fallbackCatalogFromIndex, placePart } from '../src/shared-viewer.js';

const root = fileURLToPath(new URL('../', import.meta.url));
const index = buildIndexData(root);
const catalog = fallbackCatalogFromIndex(index);

function viewer() {
  const calls = [];
  const bench = createBenchViewer({
    container: {},
    mountViewer: async (_, options) => {
      calls.push(options);
      return {
        focus: (id) => calls.push(id),
        frame: () => calls.push('frame'),
      };
    },
  });
  return { calls, bench };
}

test('the opening bench can load every built model with the original maker and scale', async () => {
  const { calls, bench } = viewer();
  await bench.mountCatalog(index, catalog);
  const [options] = calls;
  assert.equal(options.maxLoaded, catalog.pieces.length);
  assert.deepEqual(options.catalog.pieces.map(p => p.maker), index.credits.map(p => p.maker));
  assert.ok(options.catalog.pieces.every((p, i) => options.place(p, i).scale === 1));
});

test('overview uses the v1 frame API after part focus', async () => {
  const { calls, bench } = viewer();
  await bench.mountCatalog(index, catalog);
  bench.focus('p021');
  bench.overview();
  assert.deepEqual(calls.slice(1), ['p021', 'frame']);
});

test('overview cancels a queued focus if the viewer is still loading', async () => {
  const { calls, bench } = viewer();
  const mounted = bench.mountCatalog(index, catalog);
  bench.focus('p028');
  bench.overview();
  await mounted;
  assert.deepEqual(calls.slice(1), []);
});

test('rotated print footprints stay separate on the bench at real scale', () => {
  const models = catalog.pieces.map((p, i) => {
    const { position: [x, , z], rotationY: angle } = placePart(p, i);
    const [width, , depth] = p.size_m;
    const c = Math.abs(Math.cos(angle));
    const s = Math.abs(Math.sin(angle));
    return { id: p.id, x, z, w: width * c + depth * s, d: width * s + depth * c };
  });
  for (const [i, a] of models.entries()) {
    for (const b of models.slice(i + 1)) {
      const space = Math.max(Math.abs(a.x - b.x) - (a.w + b.w) / 2,
                             Math.abs(a.z - b.z) - (a.d + b.d) / 2);
      assert.ok(space > 0, a.id + ' overlaps ' + b.id);
    }
  }
  // The first five additional parts fit one shelf, even with gaps in their slot numbers.
  const shelf = models.filter(m => ['p017', 'p021', 'p025', 'p026', 'p028'].includes(m.id));
  assert.equal(shelf.length, 5);
  assert.ok(Math.max(...shelf.map(p => p.z)) - Math.min(...shelf.map(p => p.z)) < 0.05);
});

test('hidden footprint lines cannot intercept pointer hits on small models', async () => {
  const { calls, bench } = viewer();
  await bench.mountCatalog(index, catalog);
  assert.equal(calls[0].placeholder, 'none');
});

test('shared links request an initial view before a model has its world bounds', async () => {
  const events = [];
  const bench = createBenchViewer({
    container: {},
    mountViewer: async () => ({ focus: (id, options) => events.push([id, options?.initial]) }),
  });
  const loading = bench.mountCatalog(index, catalog);
  bench.focus('p025');
  await loading;
  bench.focus('p001');
  assert.deepEqual(events, [['p025', true], ['p001', undefined]]);
});

test('the picture gallery follows a shared link, selection and return to all previews', async () => {
  const calls = [];
  const bench = createBenchViewer({
    container: {},
    mountViewer: async () => ({ scene: null, setVisible: ids => calls.push(ids) }),
  });
  bench.focus('p025');
  await bench.mountCatalog(index, catalog);
  bench.focus('p008');
  bench.overview();
  assert.deepEqual(calls, [['p025'], ['p008'], null]);
});
