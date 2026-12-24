# Next.js 16.4.3 to 16.4.5 (2026-12-24)

Fixes the seven medium advisories listed for 16.4.3. `before/` holds the old package files.

- `code/pages.py` saves the status and text of 86 addresses (85 pages and one deliberate 404); `code/compare.py` compares two saves.
- Old live site against the new local build: 86 of 86 identical.
- `npm audit --omit=dev`: 0 findings. Eight findings remain in developer tools only.
- `npm run lint` crashes on both versions: `eslint.config.mjs` loads the shared rules through `FlatCompat`, and that fails. Not changed here.
- To go back: `vercel rollback`, or restore `before/` and run `npm ci`.
