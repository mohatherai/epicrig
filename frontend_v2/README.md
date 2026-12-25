# EpicRig, new site

The new site. It uses the new backend (`/api/v2`, [how it works](../docs/NEW_BACKEND.md)). The current site in `frontend/` is not touched by it.

    npm ci                                   # once; three.js, esbuild, TypeScript
    npm run build                            # checks the types, writes dist/
    python -I ../scripts/serve_v2.py         # http://localhost:8002

| Folder | Holds |
|---|---|
| `pages/`, `partials/` | The pages with both languages inside; `{{key}}` is replaced by the texts |
| `src/text*.ts` | Every text, English and Arabic side by side |
| `src/components/` | Parts of the pages; `src/pages/` starts each page |
| `src/three/` | The 3D number, loaded late and only where the computer can draw it |
| `src/motion/` | The only place for motion rules: full, calm, none |
| `src/market/` | The pages of shops and laptops: `api.ts` asks the server, `parts.ts` draws, `text.ts` holds the words |
| `styles/` | tokens, base, parts, frame, pages |
| `public/` | Copied as it is |

Why it looks and moves this way: [ART_DIRECTION.md](ART_DIRECTION.md). `?gl=any` in the address draws the 3D also on weak graphics.
