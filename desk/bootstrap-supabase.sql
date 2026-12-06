-- One-step Supabase registration for Open Hardware Printables (open-hardware-printables).
insert into desk.projects (
  slug, owner_user_id, repo_owner, repo_name, default_branch, state, licence, title, summary, site_url,
  item_one, item_many, built_one, built_many, whole_name, site_label,
  capability_rung, ladder_enabled, max_bundle_bytes, max_bundle_files, max_asset_bytes, allowed_media_types
) values (
  'open-hardware-printables', 'e53c0b64-5abe-4c63-acd7-8ec269f86ac7'::uuid, 'loopfunder', 'open-hardware-printables', 'main', 'open', 'CC0-1.0',
  'Open Hardware Printables', 'Parametric 3D-printable open hardware parts built deterministically in Blender 5.3 with watertight STL, GLB, glTF, and USDZ exports.',
  'https://loopfunder.github.io/open-hardware-printables/',
  'part slot', 'part slots', 'printable part', 'printable parts', 'open hardware library', 'Explore printable hardware',
  3, true, 2097152, 3, 8388608, ARRAY['model/gltf+json', 'application/json', 'model/gltf-binary', 'model/vnd.usdz+zip', 'model/stl']::text[]
) on conflict (slug) do nothing;

insert into desk.work_items (project_id, item_id, title, brief, acceptance, slot_path, slot_kind, check_kind, points, agree, state, detail)
select id, 'p001', 'Open Hardware Printables Piece P001', 'Sculpt a textured PBR 3D asset for slot p001 and pass the 4-view Cycles Gauntlet.',
  'Pass local desk-check and the 4-view Cycles Gauntlet (500 to 14,000 tris, baked PBR maps, preset studio_dramatic).',
  'parts/p001', 'bundle', 'auto', 3, 1, 'open', '{"summary":"Sculpt a textured PBR 3D asset for slot p001 and pass the 4-view Cycles Gauntlet.","effort":"light","tier":"starter","measures":["500 to 14,000 tris","baked PBR maps","preset studio_dramatic"]}'::jsonb
from desk.projects where slug = 'open-hardware-printables' on conflict (project_id, item_id) do nothing;
insert into desk.work_items (project_id, item_id, title, brief, acceptance, slot_path, slot_kind, check_kind, points, agree, state, detail)
select id, 'p002', 'Open Hardware Printables Piece P002', 'Sculpt a textured PBR 3D asset for slot p002 and pass the 4-view Cycles Gauntlet.',
  'Pass local desk-check and the 4-view Cycles Gauntlet (500 to 14,000 tris, baked PBR maps, preset studio_dramatic).',
  'parts/p002', 'bundle', 'auto', 3, 1, 'open', '{"summary":"Sculpt a textured PBR 3D asset for slot p002 and pass the 4-view Cycles Gauntlet.","effort":"light","tier":"starter","measures":["500 to 14,000 tris","baked PBR maps","preset studio_dramatic"]}'::jsonb
from desk.projects where slug = 'open-hardware-printables' on conflict (project_id, item_id) do nothing;
insert into desk.work_items (project_id, item_id, title, brief, acceptance, slot_path, slot_kind, check_kind, points, agree, state, detail)
select id, 'p003', 'Open Hardware Printables Piece P003', 'Sculpt a textured PBR 3D asset for slot p003 and pass the 4-view Cycles Gauntlet.',
  'Pass local desk-check and the 4-view Cycles Gauntlet (500 to 14,000 tris, baked PBR maps, preset studio_dramatic).',
  'parts/p003', 'bundle', 'auto', 3, 1, 'open', '{"summary":"Sculpt a textured PBR 3D asset for slot p003 and pass the 4-view Cycles Gauntlet.","effort":"light","tier":"starter","measures":["500 to 14,000 tris","baked PBR maps","preset studio_dramatic"]}'::jsonb
from desk.projects where slug = 'open-hardware-printables' on conflict (project_id, item_id) do nothing;
insert into desk.work_items (project_id, item_id, title, brief, acceptance, slot_path, slot_kind, check_kind, points, agree, state, detail)
select id, 'p004', 'Open Hardware Printables Piece P004', 'Sculpt a textured PBR 3D asset for slot p004 and pass the 4-view Cycles Gauntlet.',
  'Pass local desk-check and the 4-view Cycles Gauntlet (500 to 14,000 tris, baked PBR maps, preset studio_dramatic).',
  'parts/p004', 'bundle', 'auto', 3, 1, 'open', '{"summary":"Sculpt a textured PBR 3D asset for slot p004 and pass the 4-view Cycles Gauntlet.","effort":"light","tier":"starter","measures":["500 to 14,000 tris","baked PBR maps","preset studio_dramatic"]}'::jsonb
from desk.projects where slug = 'open-hardware-printables' on conflict (project_id, item_id) do nothing;
insert into desk.work_items (project_id, item_id, title, brief, acceptance, slot_path, slot_kind, check_kind, points, agree, state, detail)
select id, 'p005', 'Open Hardware Printables Piece P005', 'Sculpt a textured PBR 3D asset for slot p005 and pass the 4-view Cycles Gauntlet.',
  'Pass local desk-check and the 4-view Cycles Gauntlet (500 to 14,000 tris, baked PBR maps, preset studio_dramatic).',
  'parts/p005', 'bundle', 'auto', 3, 1, 'open', '{"summary":"Sculpt a textured PBR 3D asset for slot p005 and pass the 4-view Cycles Gauntlet.","effort":"light","tier":"starter","measures":["500 to 14,000 tris","baked PBR maps","preset studio_dramatic"]}'::jsonb
from desk.projects where slug = 'open-hardware-printables' on conflict (project_id, item_id) do nothing;
insert into desk.work_items (project_id, item_id, title, brief, acceptance, slot_path, slot_kind, check_kind, points, agree, state, detail)
select id, 'p006', 'Open Hardware Printables Piece P006', 'Sculpt a textured PBR 3D asset for slot p006 and pass the 4-view Cycles Gauntlet.',
  'Pass local desk-check and the 4-view Cycles Gauntlet (500 to 14,000 tris, baked PBR maps, preset studio_dramatic).',
  'parts/p006', 'bundle', 'auto', 3, 1, 'open', '{"summary":"Sculpt a textured PBR 3D asset for slot p006 and pass the 4-view Cycles Gauntlet.","effort":"light","tier":"starter","measures":["500 to 14,000 tris","baked PBR maps","preset studio_dramatic"]}'::jsonb
from desk.projects where slug = 'open-hardware-printables' on conflict (project_id, item_id) do nothing;
insert into desk.work_items (project_id, item_id, title, brief, acceptance, slot_path, slot_kind, check_kind, points, agree, state, detail)
select id, 'p007', 'Open Hardware Printables Piece P007', 'Sculpt a textured PBR 3D asset for slot p007 and pass the 4-view Cycles Gauntlet.',
  'Pass local desk-check and the 4-view Cycles Gauntlet (500 to 14,000 tris, baked PBR maps, preset studio_dramatic).',
  'parts/p007', 'bundle', 'auto', 3, 1, 'open', '{"summary":"Sculpt a textured PBR 3D asset for slot p007 and pass the 4-view Cycles Gauntlet.","effort":"light","tier":"starter","measures":["500 to 14,000 tris","baked PBR maps","preset studio_dramatic"]}'::jsonb
from desk.projects where slug = 'open-hardware-printables' on conflict (project_id, item_id) do nothing;
insert into desk.work_items (project_id, item_id, title, brief, acceptance, slot_path, slot_kind, check_kind, points, agree, state, detail)
select id, 'p008', 'Open Hardware Printables Piece P008', 'Sculpt a textured PBR 3D asset for slot p008 and pass the 4-view Cycles Gauntlet.',
  'Pass local desk-check and the 4-view Cycles Gauntlet (500 to 14,000 tris, baked PBR maps, preset studio_dramatic).',
  'parts/p008', 'bundle', 'auto', 3, 1, 'open', '{"summary":"Sculpt a textured PBR 3D asset for slot p008 and pass the 4-view Cycles Gauntlet.","effort":"light","tier":"starter","measures":["500 to 14,000 tris","baked PBR maps","preset studio_dramatic"]}'::jsonb
from desk.projects where slug = 'open-hardware-printables' on conflict (project_id, item_id) do nothing;
insert into desk.work_items (project_id, item_id, title, brief, acceptance, slot_path, slot_kind, check_kind, points, agree, state, detail)
select id, 'p009', 'Open Hardware Printables Piece P009', 'Sculpt a textured PBR 3D asset for slot p009 and pass the 4-view Cycles Gauntlet.',
  'Pass local desk-check and the 4-view Cycles Gauntlet (500 to 14,000 tris, baked PBR maps, preset studio_dramatic).',
  'parts/p009', 'bundle', 'auto', 3, 1, 'open', '{"summary":"Sculpt a textured PBR 3D asset for slot p009 and pass the 4-view Cycles Gauntlet.","effort":"light","tier":"starter","measures":["500 to 14,000 tris","baked PBR maps","preset studio_dramatic"]}'::jsonb
from desk.projects where slug = 'open-hardware-printables' on conflict (project_id, item_id) do nothing;
insert into desk.work_items (project_id, item_id, title, brief, acceptance, slot_path, slot_kind, check_kind, points, agree, state, detail)
select id, 'p010', 'Open Hardware Printables Piece P010', 'Sculpt a textured PBR 3D asset for slot p010 and pass the 4-view Cycles Gauntlet.',
  'Pass local desk-check and the 4-view Cycles Gauntlet (500 to 14,000 tris, baked PBR maps, preset studio_dramatic).',
  'parts/p010', 'bundle', 'auto', 3, 1, 'open', '{"summary":"Sculpt a textured PBR 3D asset for slot p010 and pass the 4-view Cycles Gauntlet.","effort":"light","tier":"starter","measures":["500 to 14,000 tris","baked PBR maps","preset studio_dramatic"]}'::jsonb
from desk.projects where slug = 'open-hardware-printables' on conflict (project_id, item_id) do nothing;
insert into desk.work_items (project_id, item_id, title, brief, acceptance, slot_path, slot_kind, check_kind, points, agree, state, detail)
select id, 'p011', 'Open Hardware Printables Piece P011', 'Sculpt a textured PBR 3D asset for slot p011 and pass the 4-view Cycles Gauntlet.',
  'Pass local desk-check and the 4-view Cycles Gauntlet (500 to 14,000 tris, baked PBR maps, preset studio_dramatic).',
  'parts/p011', 'bundle', 'auto', 3, 1, 'open', '{"summary":"Sculpt a textured PBR 3D asset for slot p011 and pass the 4-view Cycles Gauntlet.","effort":"light","tier":"starter","measures":["500 to 14,000 tris","baked PBR maps","preset studio_dramatic"]}'::jsonb
from desk.projects where slug = 'open-hardware-printables' on conflict (project_id, item_id) do nothing;
insert into desk.work_items (project_id, item_id, title, brief, acceptance, slot_path, slot_kind, check_kind, points, agree, state, detail)
select id, 'p012', 'Open Hardware Printables Piece P012', 'Sculpt a textured PBR 3D asset for slot p012 and pass the 4-view Cycles Gauntlet.',
  'Pass local desk-check and the 4-view Cycles Gauntlet (500 to 14,000 tris, baked PBR maps, preset studio_dramatic).',
  'parts/p012', 'bundle', 'auto', 3, 1, 'open', '{"summary":"Sculpt a textured PBR 3D asset for slot p012 and pass the 4-view Cycles Gauntlet.","effort":"light","tier":"starter","measures":["500 to 14,000 tris","baked PBR maps","preset studio_dramatic"]}'::jsonb
from desk.projects where slug = 'open-hardware-printables' on conflict (project_id, item_id) do nothing;
insert into desk.work_items (project_id, item_id, title, brief, acceptance, slot_path, slot_kind, check_kind, points, agree, state, detail)
select id, 'p013', 'Open Hardware Printables Piece P013', 'Sculpt a textured PBR 3D asset for slot p013 and pass the 4-view Cycles Gauntlet.',
  'Pass local desk-check and the 4-view Cycles Gauntlet (500 to 14,000 tris, baked PBR maps, preset studio_dramatic).',
  'parts/p013', 'bundle', 'auto', 3, 1, 'open', '{"summary":"Sculpt a textured PBR 3D asset for slot p013 and pass the 4-view Cycles Gauntlet.","effort":"light","tier":"starter","measures":["500 to 14,000 tris","baked PBR maps","preset studio_dramatic"]}'::jsonb
from desk.projects where slug = 'open-hardware-printables' on conflict (project_id, item_id) do nothing;
insert into desk.work_items (project_id, item_id, title, brief, acceptance, slot_path, slot_kind, check_kind, points, agree, state, detail)
select id, 'p014', 'Open Hardware Printables Piece P014', 'Sculpt a textured PBR 3D asset for slot p014 and pass the 4-view Cycles Gauntlet.',
  'Pass local desk-check and the 4-view Cycles Gauntlet (5,000 to 30,000 tris, baked PBR maps, preset studio_dramatic).',
  'parts/p014', 'bundle', 'auto', 6, 1, 'open', '{"summary":"Sculpt a textured PBR 3D asset for slot p014 and pass the 4-view Cycles Gauntlet.","effort":"standard","tier":"standard","measures":["5,000 to 30,000 tris","baked PBR maps","preset studio_dramatic"]}'::jsonb
from desk.projects where slug = 'open-hardware-printables' on conflict (project_id, item_id) do nothing;
insert into desk.work_items (project_id, item_id, title, brief, acceptance, slot_path, slot_kind, check_kind, points, agree, state, detail)
select id, 'p015', 'Open Hardware Printables Piece P015', 'Sculpt a textured PBR 3D asset for slot p015 and pass the 4-view Cycles Gauntlet.',
  'Pass local desk-check and the 4-view Cycles Gauntlet (5,000 to 30,000 tris, baked PBR maps, preset studio_dramatic).',
  'parts/p015', 'bundle', 'auto', 6, 1, 'open', '{"summary":"Sculpt a textured PBR 3D asset for slot p015 and pass the 4-view Cycles Gauntlet.","effort":"standard","tier":"standard","measures":["5,000 to 30,000 tris","baked PBR maps","preset studio_dramatic"]}'::jsonb
from desk.projects where slug = 'open-hardware-printables' on conflict (project_id, item_id) do nothing;
insert into desk.work_items (project_id, item_id, title, brief, acceptance, slot_path, slot_kind, check_kind, points, agree, state, detail)
select id, 'p016', 'Open Hardware Printables Piece P016', 'Sculpt a textured PBR 3D asset for slot p016 and pass the 4-view Cycles Gauntlet.',
  'Pass local desk-check and the 4-view Cycles Gauntlet (5,000 to 30,000 tris, baked PBR maps, preset studio_dramatic).',
  'parts/p016', 'bundle', 'auto', 6, 1, 'open', '{"summary":"Sculpt a textured PBR 3D asset for slot p016 and pass the 4-view Cycles Gauntlet.","effort":"standard","tier":"standard","measures":["5,000 to 30,000 tris","baked PBR maps","preset studio_dramatic"]}'::jsonb
from desk.projects where slug = 'open-hardware-printables' on conflict (project_id, item_id) do nothing;
insert into desk.work_items (project_id, item_id, title, brief, acceptance, slot_path, slot_kind, check_kind, points, agree, state, detail)
select id, 'p017', 'Open Hardware Printables Piece P017', 'Sculpt a textured PBR 3D asset for slot p017 and pass the 4-view Cycles Gauntlet.',
  'Pass local desk-check and the 4-view Cycles Gauntlet (5,000 to 30,000 tris, baked PBR maps, preset studio_dramatic).',
  'parts/p017', 'bundle', 'auto', 6, 1, 'open', '{"summary":"Sculpt a textured PBR 3D asset for slot p017 and pass the 4-view Cycles Gauntlet.","effort":"standard","tier":"standard","measures":["5,000 to 30,000 tris","baked PBR maps","preset studio_dramatic"]}'::jsonb
from desk.projects where slug = 'open-hardware-printables' on conflict (project_id, item_id) do nothing;
insert into desk.work_items (project_id, item_id, title, brief, acceptance, slot_path, slot_kind, check_kind, points, agree, state, detail)
select id, 'p018', 'Open Hardware Printables Piece P018', 'Sculpt a textured PBR 3D asset for slot p018 and pass the 4-view Cycles Gauntlet.',
  'Pass local desk-check and the 4-view Cycles Gauntlet (5,000 to 30,000 tris, baked PBR maps, preset studio_dramatic).',
  'parts/p018', 'bundle', 'auto', 6, 1, 'open', '{"summary":"Sculpt a textured PBR 3D asset for slot p018 and pass the 4-view Cycles Gauntlet.","effort":"standard","tier":"standard","measures":["5,000 to 30,000 tris","baked PBR maps","preset studio_dramatic"]}'::jsonb
from desk.projects where slug = 'open-hardware-printables' on conflict (project_id, item_id) do nothing;
insert into desk.work_items (project_id, item_id, title, brief, acceptance, slot_path, slot_kind, check_kind, points, agree, state, detail)
select id, 'p019', 'Open Hardware Printables Piece P019', 'Sculpt a textured PBR 3D asset for slot p019 and pass the 4-view Cycles Gauntlet.',
  'Pass local desk-check and the 4-view Cycles Gauntlet (5,000 to 30,000 tris, baked PBR maps, preset studio_dramatic).',
  'parts/p019', 'bundle', 'auto', 6, 1, 'open', '{"summary":"Sculpt a textured PBR 3D asset for slot p019 and pass the 4-view Cycles Gauntlet.","effort":"standard","tier":"standard","measures":["5,000 to 30,000 tris","baked PBR maps","preset studio_dramatic"]}'::jsonb
from desk.projects where slug = 'open-hardware-printables' on conflict (project_id, item_id) do nothing;
insert into desk.work_items (project_id, item_id, title, brief, acceptance, slot_path, slot_kind, check_kind, points, agree, state, detail)
select id, 'p020', 'Open Hardware Printables Piece P020', 'Sculpt a textured PBR 3D asset for slot p020 and pass the 4-view Cycles Gauntlet.',
  'Pass local desk-check and the 4-view Cycles Gauntlet (5,000 to 30,000 tris, baked PBR maps, preset studio_dramatic).',
  'parts/p020', 'bundle', 'auto', 6, 1, 'open', '{"summary":"Sculpt a textured PBR 3D asset for slot p020 and pass the 4-view Cycles Gauntlet.","effort":"standard","tier":"standard","measures":["5,000 to 30,000 tris","baked PBR maps","preset studio_dramatic"]}'::jsonb
from desk.projects where slug = 'open-hardware-printables' on conflict (project_id, item_id) do nothing;
insert into desk.work_items (project_id, item_id, title, brief, acceptance, slot_path, slot_kind, check_kind, points, agree, state, detail)
select id, 'p021', 'Open Hardware Printables Piece P021', 'Sculpt a textured PBR 3D asset for slot p021 and pass the 4-view Cycles Gauntlet.',
  'Pass local desk-check and the 4-view Cycles Gauntlet (5,000 to 30,000 tris, baked PBR maps, preset studio_dramatic).',
  'parts/p021', 'bundle', 'auto', 6, 1, 'open', '{"summary":"Sculpt a textured PBR 3D asset for slot p021 and pass the 4-view Cycles Gauntlet.","effort":"standard","tier":"standard","measures":["5,000 to 30,000 tris","baked PBR maps","preset studio_dramatic"]}'::jsonb
from desk.projects where slug = 'open-hardware-printables' on conflict (project_id, item_id) do nothing;
insert into desk.work_items (project_id, item_id, title, brief, acceptance, slot_path, slot_kind, check_kind, points, agree, state, detail)
select id, 'p022', 'Open Hardware Printables Piece P022', 'Sculpt a textured PBR 3D asset for slot p022 and pass the 4-view Cycles Gauntlet.',
  'Pass local desk-check and the 4-view Cycles Gauntlet (5,000 to 30,000 tris, baked PBR maps, preset studio_dramatic).',
  'parts/p022', 'bundle', 'auto', 6, 1, 'open', '{"summary":"Sculpt a textured PBR 3D asset for slot p022 and pass the 4-view Cycles Gauntlet.","effort":"standard","tier":"standard","measures":["5,000 to 30,000 tris","baked PBR maps","preset studio_dramatic"]}'::jsonb
from desk.projects where slug = 'open-hardware-printables' on conflict (project_id, item_id) do nothing;
insert into desk.work_items (project_id, item_id, title, brief, acceptance, slot_path, slot_kind, check_kind, points, agree, state, detail)
select id, 'p023', 'Open Hardware Printables Piece P023', 'Sculpt a textured PBR 3D asset for slot p023 and pass the 4-view Cycles Gauntlet.',
  'Pass local desk-check and the 4-view Cycles Gauntlet (5,000 to 30,000 tris, baked PBR maps, preset studio_dramatic).',
  'parts/p023', 'bundle', 'auto', 6, 1, 'open', '{"summary":"Sculpt a textured PBR 3D asset for slot p023 and pass the 4-view Cycles Gauntlet.","effort":"standard","tier":"standard","measures":["5,000 to 30,000 tris","baked PBR maps","preset studio_dramatic"]}'::jsonb
from desk.projects where slug = 'open-hardware-printables' on conflict (project_id, item_id) do nothing;
insert into desk.work_items (project_id, item_id, title, brief, acceptance, slot_path, slot_kind, check_kind, points, agree, state, detail)
select id, 'p024', 'Open Hardware Printables Piece P024', 'Sculpt a textured PBR 3D asset for slot p024 and pass the 4-view Cycles Gauntlet.',
  'Pass local desk-check and the 4-view Cycles Gauntlet (5,000 to 30,000 tris, baked PBR maps, preset studio_dramatic).',
  'parts/p024', 'bundle', 'auto', 6, 1, 'open', '{"summary":"Sculpt a textured PBR 3D asset for slot p024 and pass the 4-view Cycles Gauntlet.","effort":"standard","tier":"standard","measures":["5,000 to 30,000 tris","baked PBR maps","preset studio_dramatic"]}'::jsonb
from desk.projects where slug = 'open-hardware-printables' on conflict (project_id, item_id) do nothing;
insert into desk.work_items (project_id, item_id, title, brief, acceptance, slot_path, slot_kind, check_kind, points, agree, state, detail)
select id, 'p025', 'Open Hardware Printables Piece P025', 'Sculpt a textured PBR 3D asset for slot p025 and pass the 4-view Cycles Gauntlet.',
  'Pass local desk-check and the 4-view Cycles Gauntlet (5,000 to 30,000 tris, baked PBR maps, preset studio_dramatic).',
  'parts/p025', 'bundle', 'auto', 6, 1, 'open', '{"summary":"Sculpt a textured PBR 3D asset for slot p025 and pass the 4-view Cycles Gauntlet.","effort":"standard","tier":"standard","measures":["5,000 to 30,000 tris","baked PBR maps","preset studio_dramatic"]}'::jsonb
from desk.projects where slug = 'open-hardware-printables' on conflict (project_id, item_id) do nothing;
insert into desk.work_items (project_id, item_id, title, brief, acceptance, slot_path, slot_kind, check_kind, points, agree, state, detail)
select id, 'p026', 'Open Hardware Printables Piece P026', 'Sculpt a textured PBR 3D asset for slot p026 and pass the 4-view Cycles Gauntlet.',
  'Pass local desk-check and the 4-view Cycles Gauntlet (5,000 to 30,000 tris, baked PBR maps, preset studio_dramatic).',
  'parts/p026', 'bundle', 'auto', 6, 1, 'open', '{"summary":"Sculpt a textured PBR 3D asset for slot p026 and pass the 4-view Cycles Gauntlet.","effort":"standard","tier":"standard","measures":["5,000 to 30,000 tris","baked PBR maps","preset studio_dramatic"]}'::jsonb
from desk.projects where slug = 'open-hardware-printables' on conflict (project_id, item_id) do nothing;
insert into desk.work_items (project_id, item_id, title, brief, acceptance, slot_path, slot_kind, check_kind, points, agree, state, detail)
select id, 'p027', 'Open Hardware Printables Piece P027', 'Sculpt a textured PBR 3D asset for slot p027 and pass the 4-view Cycles Gauntlet.',
  'Pass local desk-check and the 4-view Cycles Gauntlet (9,000 to 30,000 tris, baked PBR maps, preset studio_dramatic).',
  'parts/p027', 'bundle', 'auto', 12, 1, 'open', '{"summary":"Sculpt a textured PBR 3D asset for slot p027 and pass the 4-view Cycles Gauntlet.","effort":"heavy","tier":"hero","measures":["9,000 to 30,000 tris","baked PBR maps","preset studio_dramatic"]}'::jsonb
from desk.projects where slug = 'open-hardware-printables' on conflict (project_id, item_id) do nothing;
insert into desk.work_items (project_id, item_id, title, brief, acceptance, slot_path, slot_kind, check_kind, points, agree, state, detail)
select id, 'p028', 'Open Hardware Printables Piece P028', 'Sculpt a textured PBR 3D asset for slot p028 and pass the 4-view Cycles Gauntlet.',
  'Pass local desk-check and the 4-view Cycles Gauntlet (9,000 to 30,000 tris, baked PBR maps, preset studio_dramatic).',
  'parts/p028', 'bundle', 'auto', 12, 1, 'open', '{"summary":"Sculpt a textured PBR 3D asset for slot p028 and pass the 4-view Cycles Gauntlet.","effort":"heavy","tier":"hero","measures":["9,000 to 30,000 tris","baked PBR maps","preset studio_dramatic"]}'::jsonb
from desk.projects where slug = 'open-hardware-printables' on conflict (project_id, item_id) do nothing;
insert into desk.work_items (project_id, item_id, title, brief, acceptance, slot_path, slot_kind, check_kind, points, agree, state, detail)
select id, 'p029', 'Open Hardware Printables Piece P029', 'Sculpt a textured PBR 3D asset for slot p029 and pass the 4-view Cycles Gauntlet.',
  'Pass local desk-check and the 4-view Cycles Gauntlet (9,000 to 30,000 tris, baked PBR maps, preset studio_dramatic).',
  'parts/p029', 'bundle', 'auto', 12, 1, 'open', '{"summary":"Sculpt a textured PBR 3D asset for slot p029 and pass the 4-view Cycles Gauntlet.","effort":"heavy","tier":"hero","measures":["9,000 to 30,000 tris","baked PBR maps","preset studio_dramatic"]}'::jsonb
from desk.projects where slug = 'open-hardware-printables' on conflict (project_id, item_id) do nothing;
insert into desk.work_items (project_id, item_id, title, brief, acceptance, slot_path, slot_kind, check_kind, points, agree, state, detail)
select id, 'p030', 'Open Hardware Printables Piece P030', 'Sculpt a textured PBR 3D asset for slot p030 and pass the 4-view Cycles Gauntlet.',
  'Pass local desk-check and the 4-view Cycles Gauntlet (9,000 to 30,000 tris, baked PBR maps, preset studio_dramatic).',
  'parts/p030', 'bundle', 'auto', 12, 1, 'open', '{"summary":"Sculpt a textured PBR 3D asset for slot p030 and pass the 4-view Cycles Gauntlet.","effort":"heavy","tier":"hero","measures":["9,000 to 30,000 tris","baked PBR maps","preset studio_dramatic"]}'::jsonb
from desk.projects where slug = 'open-hardware-printables' on conflict (project_id, item_id) do nothing;
insert into desk.work_items (project_id, item_id, title, brief, acceptance, slot_path, slot_kind, check_kind, points, agree, state, detail)
select id, 'p031', 'Open Hardware Printables Piece P031', 'Sculpt a textured PBR 3D asset for slot p031 and pass the 4-view Cycles Gauntlet.',
  'Pass local desk-check and the 4-view Cycles Gauntlet (9,000 to 30,000 tris, baked PBR maps, preset studio_dramatic).',
  'parts/p031', 'bundle', 'auto', 12, 1, 'open', '{"summary":"Sculpt a textured PBR 3D asset for slot p031 and pass the 4-view Cycles Gauntlet.","effort":"heavy","tier":"hero","measures":["9,000 to 30,000 tris","baked PBR maps","preset studio_dramatic"]}'::jsonb
from desk.projects where slug = 'open-hardware-printables' on conflict (project_id, item_id) do nothing;
insert into desk.work_items (project_id, item_id, title, brief, acceptance, slot_path, slot_kind, check_kind, points, agree, state, detail)
select id, 'p032', 'Open Hardware Printables Piece P032', 'Sculpt a textured PBR 3D asset for slot p032 and pass the 4-view Cycles Gauntlet.',
  'Pass local desk-check and the 4-view Cycles Gauntlet (9,000 to 30,000 tris, baked PBR maps, preset studio_dramatic).',
  'parts/p032', 'bundle', 'auto', 12, 1, 'open', '{"summary":"Sculpt a textured PBR 3D asset for slot p032 and pass the 4-view Cycles Gauntlet.","effort":"heavy","tier":"hero","measures":["9,000 to 30,000 tris","baked PBR maps","preset studio_dramatic"]}'::jsonb
from desk.projects where slug = 'open-hardware-printables' on conflict (project_id, item_id) do nothing;
