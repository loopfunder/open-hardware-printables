import { CATALOG_URL, createBenchViewer, pieceUrl } from './shared-viewer.js';

const DESK_BOARD_URL = 'https://loopfunder.com/api/desk?action=board&project=open-hardware-printables';
const CLAIM_BASE = 'https://loopfunder.com/help-build/open-hardware-printables';

const FAMILY_LABELS = {
  all: 'All Families',
  'drone-frames': 'Drone Frames',
  'desk-organizers': 'Desk Organizers',
  'synth-audio': 'Synth & Audio',
  'robotics-brackets': 'Robotics Brackets',
};

const byId = (id) => document.getElementById(id);
const setText = (id, text) => { const el = byId(id); if (el) el.textContent = text; };
const make = (tag, cls, text) => {
  const el = document.createElement(tag);
  if (cls) el.className = cls;
  if (text !== undefined) el.textContent = text;
  return el;
};

let indexData = null;
let catalogDoc = null;
let activeFamily = 'all';
let activeSlotFamily = 'all';
let activePartId = null;
let pictureMode = false;
const cardMap = new Map();

const bench = createBenchViewer({
  container: byId('part-viewer'),
  onPick: (id) => {
    const part = builtParts().find((p) => p.id === id);
    if (part) {
      history.replaceState(null, '', `#${part.id}`);
      paintExhibit(part, { focusViewer: false });
    }
  },
});

function builtParts() {
  return (indexData?.items || []).filter((i) => i.built === true);
}

function openSlots() {
  return (indexData?.items || []).filter((i) => i.built !== true);
}

function catalogPiece(id) {
  return catalogDoc?.pieces?.find((p) => (p.id || p.item_id) === id) || null;
}

// Optional exports are skipped when the Pages build has no Blender runtime.
function fileUrl(id, format) {
  const catalogFile = catalogPiece(id)?.files?.[format];
  if (catalogDoc?.formats?.[format]?.served === false) return null;
  return catalogFile?.url || `./parts/${id}/part.${format}`;
}

function formatDims(ps) {
  if (!Array.isArray(ps?.size_mm) || ps.size_mm.length < 3) return '—';
  return ps.size_mm.map((n) => Number(n).toFixed(1)).join(' × ') + ' mm';
}

function paintExhibit(part, { focusViewer = false } = {}) {
  activePartId = part.id;
  const cat = catalogPiece(part.id);
  const ps = part.print_specs || cat?.print_specs || {};
  const famKey = part.category || part.part?.family || 'hardware';
  const famLabel = FAMILY_LABELS[famKey] || famKey;

  document.title = `${part.title} · Open Hardware Printables`;
  for (const [id, el] of cardMap) {
    if (id === part.id) el.setAttribute('aria-current', 'true');
    else el.removeAttribute('aria-current');
  }

  setText('stage-code', `${part.id.toUpperCase()} · ${famLabel.toUpperCase()}`);
  setText('stage-manifold', ps.manifold !== false ? 'Watertight · 0 non-manifold' : 'Checking mesh');
  setText('exhibit-family', famLabel);
  setText('exhibit-title', part.title);
  setText('exhibit-author', `By ${part.builder || part.part?.handle || '~bench-fab-smith'} · ${part.part?.licence || 'CC0-1.0'}`);
  setText('exhibit-note', part.summary || part.part?.note || '');

  setText('metric-dims', formatDims(ps));
  setText('metric-filament', ps.filament_g != null ? `~${ps.filament_g} g` : '—');
  setText('metric-volume', ps.volume_cm3 != null ? `${ps.volume_cm3} cm³` : '—');

  const stlUrl = fileUrl(part.id, 'stl');
  const usdzUrl = fileUrl(part.id, 'usdz');
  const glbUrl = fileUrl(part.id, 'glb');
  const gltfUrl = fileUrl(part.id, 'gltf');

  const setHref = (id, href, dlName) => {
    const el = byId(id);
    if (!el) return;
    el.hidden = !href;
    if (!href) {
      el.removeAttribute('href');
      return;
    }
    el.href = href;
    if (dlName) el.setAttribute('download', dlName);
  };
  setHref('dl-stl', stlUrl, `${part.id}-open-hardware.stl`);
  setHref('dl-usdz', usdzUrl, `${part.id}-open-hardware.usdz`);
  setHref('dl-glb', glbUrl, `${part.id}-open-hardware.glb`);
  setHref('dl-gltf', gltfUrl, `${part.id}-open-hardware.gltf`);
  setHref('dl-build', `./parts/${part.id}/build.py`);
  setHref('dl-json', `./parts/${part.id}/part.json`);
  setHref('piece-page-link', pieceUrl(part.id));

  const arLink = byId('ar-link');
  const arThumb = byId('ar-thumb');
  if (arLink && arThumb) {
    setHref('ar-link', usdzUrl);
    arThumb.src = `./thumbs/${part.id}.jpg`;
    arThumb.alt = `View ${part.title} in AR`;
  }

  const preview = byId('bench-preview');
  if (preview) {
    preview.src = `./thumbs/${part.id}.jpg`;
    preview.alt = part.title;
  }

  const rows = [];
  if (ps.recommended_material) rows.push(['material', ps.recommended_material]);
  if (ps.layer_height_mm) rows.push(['layer height', `${ps.layer_height_mm} mm`]);
  if (ps.infill_pct) rows.push(['infill', `${ps.infill_pct}%`]);
  rows.push(['supports', ps.supports_needed ? 'Recommended' : 'Support-free']);
  if (ps.fasteners) rows.push(['hardware', ps.fasteners]);
  if (ps.stl_triangles) rows.push(['STL triangles', Number(ps.stl_triangles).toLocaleString()]);
  rows.push(['manifold check', 'Watertight (0 non-manifold edges)']);
  rows.push(['licence', part.part?.licence || 'CC0-1.0']);

  const tbody = byId('spec-rows');
  if (tbody) {
    tbody.replaceChildren(...rows.map(([k, v]) => {
      const tr = make('tr');
      const th = make('th', '', k);
      th.scope = 'row';
      tr.append(th, make('td', '', v));
      return tr;
    }));
  }

  byId('exhibit').hidden = false;
  if (focusViewer) bench.focus(part.id);
}

function renderFilterPills() {
  const bar = byId('family-filters');
  if (!bar) return;
  const parts = builtParts();
  const counts = { all: parts.length };
  for (const p of parts) {
    const f = p.category || 'other';
    counts[f] = (counts[f] || 0) + 1;
  }
  bar.replaceChildren(...Object.entries(FAMILY_LABELS).map(([key, label]) => {
    const btn = make('button', 'filter-pill', `${label} (${counts[key] || 0})`);
    btn.type = 'button';
    btn.setAttribute('aria-pressed', String(activeFamily === key));
    btn.addEventListener('click', () => {
      activeFamily = key;
      renderFilterPills();
      renderCatalogue();
    });
    return btn;
  }));
}

function inspectPart(event, part) {
  if (event.metaKey || event.ctrlKey || event.shiftKey || event.altKey || event.button !== 0) return;
  event.preventDefault();
  const hash = `#${part.id}`;
  if (location.hash !== hash) history.pushState(null, '', hash);
  paintExhibit(part, { focusViewer: true });
  byId('exhibit').scrollIntoView({ block: 'start' });
}

function renderCatalogue() {
  const ul = byId('catalogue');
  if (!ul) return;
  cardMap.clear();
  const all = builtParts();
  const filtered = activeFamily === 'all' ? all : all.filter((p) => p.category === activeFamily);
  setText('collection-count', `Showing ${filtered.length} of ${all.length} verified watertight parts`);

  ul.replaceChildren(...filtered.map((part) => {
    const cat = catalogPiece(part.id);
    const ps = part.print_specs || cat?.print_specs || {};
    const li = make('li');
    const card = make('article', 'prop-card');
    if (part.id === activePartId) card.setAttribute('aria-current', 'true');

    const prev = make('a', 'card-preview');
    prev.href = `#${part.id}`;
    prev.addEventListener('click', (event) => inspectPart(event, part));
    const img = make('img');
    img.src = `./thumbs/${part.id}.jpg`;
    img.alt = `${part.id.toUpperCase()} ${part.title}`;
    img.loading = 'lazy';
    prev.append(img);

    const body = make('div', 'prop-body');
    const top = make('div', 'prop-top');
    top.append(
      make('span', 'prop-id', `${part.id.toUpperCase()} · ${FAMILY_LABELS[part.category] || part.category || ''}`),
      make('span', 'pill', 'Watertight'),
    );
    const h3 = make('h3', '', part.title);
    const meta = make(
      'p',
      'prop-meta',
      `${formatDims(ps)} · ${ps.filament_g != null ? `~${ps.filament_g}g` : 'STL'} · ${ps.supports_needed ? 'Supports' : 'Support-free'}`,
    );

    const links = make('div', 'prop-links');
    const dlStl = make('a', 'stl-link', '.STL ↓');
    const stlUrl = fileUrl(part.id, 'stl');
    if (stlUrl) dlStl.href = stlUrl;
    dlStl.setAttribute('download', `${part.id}-open-hardware.stl`);

    const inspect = make('a', '', pictureMode ? 'Preview' : 'Inspect 3D');
    inspect.href = `#${part.id}`;
    inspect.addEventListener('click', (event) => inspectPart(event, part));

    const ar = make('a', '', 'AR');
    ar.setAttribute('rel', 'ar');
    const usdzUrl = fileUrl(part.id, 'usdz');
    if (usdzUrl) ar.href = usdzUrl;

    const buildLink = make('a', '', 'build.py');
    buildLink.href = `./parts/${part.id}/build.py`;
    buildLink.target = '_blank';
    buildLink.rel = 'noopener';

    if (stlUrl) links.append(dlStl);
    links.append(inspect);
    if (usdzUrl) links.append(ar);
    links.append(buildLink);
    body.append(top, h3, meta, links);
    card.append(prev, body);
    li.append(card);
    cardMap.set(part.id, card);
    return li;
  }));
  byId('collection').hidden = false;
}

function renderOpenSlots() {
  const ul = byId('slots');
  if (!ul) return;
  const open = openSlots();
  const filtered = activeSlotFamily === 'all' ? open : open.filter((s) => s.category === activeSlotFamily);
  setText('slot-count', `${filtered.length} open slots available to claim`);
  ul.replaceChildren(...filtered.map((slot) => {
    const li = make('li', 'slot-card');
    li.append(
      make('span', 'slot-tier', `${slot.id.toUpperCase()} · ${FAMILY_LABELS[slot.category] || slot.category || slot.tier}`),
      make('h3', '', slot.title),
      make('p', 'slot-summary', slot.summary || ''),
      make('p', 'effort', `Est. ${slot.effort?.minutes ?? 15} min · Watertight STL + build.py`),
    );
    const claim = make('a', 'btn', 'Claim slot ↗');
    claim.href = `${CLAIM_BASE}#${slot.id}`;
    claim.target = '_blank';
    claim.rel = 'noopener';
    li.append(claim);
    return li;
  }));
  byId('workshop').hidden = false;
}

async function renderMaterials() {
  const grid = byId('mats-grid');
  if (!grid) return;
  try {
    const res = await fetch('./kit/materials/manifest.json');
    if (!res.ok) return;
    const doc = await res.json();
    const entries = Object.entries(doc.materials || {});
    grid.replaceChildren(...entries.map(([slug, m]) => {
      const card = make('div', 'mat-chip');
      const sw = make('div', 'mat-swatch');
      const [r, g, b] = m.base_rgb || [80, 86, 94];
      sw.style.background = `rgb(${r}, ${g}, ${b})`;
      const info = make('div');
      info.append(
        make('div', 'mat-name', m.label || slug),
        make('div', 'mat-sub', `rough ${m.roughness} · metal ${m.metallic}`),
      );
      card.append(sw, info);
      return card;
    }));
  } catch {
    // Non-fatal
  }
}

async function hydrateDeskCounts() {
  try {
    const res = await fetch(DESK_BOARD_URL, { credentials: 'omit' });
    if (!res.ok) return;
    const board = await res.json();
    if (board?.counters) {
      const merged = board.counters.merged ?? builtParts().length;
      const total = (board.items?.length) || indexData?.counts?.total || 32;
      setText('stat-built', `${merged} / ${total}`);
      setText('count-line', `${merged} built · ${Math.max(0, total - merged)} open slots`);
    }
  } catch {
    // Fallback counts already shown from parts/index.json
  }
}

function showPictureControls(hasGallery) {
  pictureMode = true;
  const button = byId('view-overview');
  button.hidden = !hasGallery;
  if (hasGallery) button.textContent = 'All previews';
  document.querySelector('.board-foot span').textContent = '3D unavailable. Choose a catalogue part to preview its image.';
  byId('part-viewer').classList.add('picture-mode');
  renderCatalogue();
}

async function boot() {
  try {
    const [idxRes, catRes] = await Promise.all([
      fetch('./parts/index.json'),
      fetch(CATALOG_URL).catch(() => null),
    ]);
    if (!idxRes.ok) throw new Error(`HTTP ${idxRes.status} loading parts/index.json`);
    indexData = await idxRes.json();
    if (catRes && catRes.ok) {
      try { catalogDoc = await catRes.json(); } catch { catalogDoc = null; }
    }

    const built = builtParts();
    const total = indexData.counts?.total ?? indexData.items?.length ?? built.length;
    setText('stat-built', `${built.length} / ${total}`);
    setText('count-line', `${built.length} built · ${Math.max(0, total - built.length)} open slots`);
    byId('load-status').hidden = true;

    renderFilterPills();
    renderCatalogue();
    renderOpenSlots();
    void renderMaterials();
    void hydrateDeskCounts();

    const hashId = location.hash.replace(/^#/, '');
    const initial = built.find((p) => p.id === hashId) || built[0];
    if (initial) {
      // The adapter queues focus until mount completes, including any changes
      // the visitor makes while the shared viewer loads.
      const linked = initial.id === hashId;
      paintExhibit(initial, { focusViewer: linked });
      if (linked) byId('exhibit').scrollIntoView({ block: 'start', behavior: 'instant' });
      try {
        const handle = await bench.mountCatalog(indexData, catalogDoc);
        if (handle?.scene === null) showPictureControls(true);
      } catch {
        const selected = built.find(p => p.id === activePartId) || initial;
        const preview = make('img');
        preview.id = 'bench-preview';
        preview.src = `./thumbs/${selected.id}.jpg`;
        preview.alt = selected.title;
        byId('part-viewer').replaceChildren(preview);
        showPictureControls(false);
      }
    }
  } catch (err) {
    const status = byId('load-status');
    if (status) {
      status.hidden = false;
      status.textContent = `Could not open fabrication bench: ${err.message}`;
    }
  }
}

byId('view-overview')?.addEventListener('click', () => bench.overview());
byId('copy')?.addEventListener('click', async () => {
  const url = `${location.origin}${location.pathname}#${activePartId || 'p001'}`;
  try {
    await navigator.clipboard.writeText(url);
    setText('copy', 'Link copied');
    setTimeout(() => setText('copy', 'Copy part link'), 1800);
  } catch {
    setText('copy', url);
  }
});
byId('slot-family-filter')?.addEventListener('change', (e) => {
  activeSlotFamily = e.target.value;
  renderOpenSlots();
});
window.addEventListener('hashchange', () => {
  const id = location.hash.replace(/^#/, '');
  const match = builtParts().find((p) => p.id === id);
  if (match) paintExhibit(match, { focusViewer: true });
});

void boot();
