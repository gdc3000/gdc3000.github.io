# geoffcoyner.com

Source for [geoffcoyner.com](https://geoffcoyner.com), built with [Astro](https://astro.build). GitHub Actions deploys it to GitHub Pages on every push to `main`.

## Commands

| Command | Action |
| :-- | :-- |
| `npm install` | Installs dependencies and points git at `.githooks/` |
| `npm run dev` | Starts the dev server at `localhost:4321` |
| `npm run build` | Builds the site to `dist/` |
| `npm run strip-image -- <file>` | Removes EXIF, GPS, and other metadata from an image |

## Commit guard

`.githooks/` runs `scripts/site_guard.py` on every commit. It blocks a commit when the author email, a staged file or file name, or the message contains a private term. It also blocks images that carry metadata and any file that still holds copy marked as a stand-in. The term files live outside the repo, and local git config names each one (`git config --add siteguard.terms <path>`). With none configured, every commit blocks. A `.hashes` term file holds salted fingerprints instead of readable terms, for answers to security questions. To add answers, run `python3 -I scripts/site_guard.py add` in a terminal; it asks the common questions and hides what you type. Each clone commits as the GitHub noreply address (`git config user.email 28905347+gdc3000@users.noreply.github.com`).
