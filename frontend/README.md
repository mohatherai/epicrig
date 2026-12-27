# EpicRig, the pages

The pages of the site. They ask the backend (`/api/v2`, [how it works](../docs/ARCHITECTURE.md)).

    npm ci                                   # once; three.js, esbuild, TypeScript
    npm run build                            # checks the types, writes dist/
    python -I ../scripts/serve.py         # http://localhost:8000

| Folder | Holds |
|---|---|
| `pages/`, `partials/` | The pages with both languages inside; `{{key}}` is replaced by the texts |
| `src/text*.ts` | Every text, English and Arabic side by side |
| `src/components/` | Parts of the pages; `src/pages/` starts each page |
| `src/three/` | The 3D number, loaded late and only where the computer can draw it |
| `src/motion/` | The only place for motion rules: full, light, none |
| `src/market/` | The pages of shops and laptops: `api.ts` asks the server, `parts.ts` draws, `text.ts` holds the words |
| `styles/` | tokens, base, parts, frame, pages |
| `public/` | Copied as it is |

Why it looks and moves this way: [ART_DIRECTION.md](ART_DIRECTION.md). `?gl=any` in the address draws the 3D also on weak graphics.
