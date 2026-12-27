-- More names for graphics cards, checked by hand and approved by the owner (docs/MISSING_HARDWARE.md). Can be run again without harm.
-- Run by load_data.py after the files are loaded. Alone: python -I database/load_data.py --names

INSERT INTO sources (source_id, code, name, license, can_publish, allowed_use, collected_date, notes)
VALUES (10, 'epicrig_extra_names', 'EpicRig: other names of the same graphics card', 'Own work', false,
        'Private: each alias points at a PassMark row.', '2026-12-25', 'The published specifications are the same. Sources: docs/MISSING_HARDWARE.md')
ON CONFLICT (source_id) DO NOTHING;

INSERT INTO gpu_aliases (alias, gpu_id, source_id, is_approximate, note)
SELECT v.alias, g.gpu_id, 10, false, v.note
FROM (VALUES
    ('NVIDIA GeForce GTX 650 Ti OEM', 'GeForce GTX 650 Ti', 'same chip and speeds, 2 GB'),
    ('ATI FirePro V4800', 'FirePro 3D V4800', 'the same card under its full name'),
    ('ATI Mobility Radeon HD 5470', 'Mobility Radeon HD 5470', 'the same name and memory'),
    ('NVIDIA GeForce GT 635 OEM', 'GeForce GT 635', 'only sold as OEM')
) AS v (alias, card, note)
JOIN gpus g ON g.name = v.card
ON CONFLICT (lower(alias)) DO NOTHING;
