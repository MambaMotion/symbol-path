# Symbol Path

Symbol Path is a browser game that helps welding students practice reading welding prints. Students open a link and play. There are no accounts and nothing to install.

This repository is the starting point for that game. Right now the website is a placeholder page that says **Coming soon**. Drawings, questions, and game play will be added in later steps.

## Folder layout

```
symbol-path/
├── index.html          The page students will open
├── css/                Styles for the page (the blueprint look)
├── js/                 JavaScript for the game (empty for now)
├── drawings/           SVG print drawings used in the game
├── questions/          Question bank data
├── cad/                CadQuery Python scripts that generate the SVG drawings
├── docs/               Planning documents
│   ├── PRODUCT.md
│   ├── TECHNICAL.md
│   ├── ROADMAP.md
│   └── STANDARDS.md
├── .nojekyll           Tells GitHub Pages to serve files as they are
└── README.md           This file
```

The site is plain HTML, CSS, and JavaScript. There is no framework and no build step. GitHub Pages can serve these files directly from the repository root.

## Hosting on GitHub Pages

This project is hosted on **GitHub Pages** from the **main** branch, using the repository **root** (`/`).

GitHub Pages is free hosting for a static website. After it is turned on, students get a simple link they can open on a computer or a phone.

### Turn on GitHub Pages (first time)

Do this after the placeholder page has been merged into `main`.

1. Open this repository on GitHub: [https://github.com/MambaMotion/symbol-path](https://github.com/MambaMotion/symbol-path)
2. Click **Settings** (near the top of the repository page).
3. In the left sidebar, click **Pages**.
4. Under **Build and deployment**, set **Source** to **Deploy from a branch**.
5. Set **Branch** to **main**, and set the folder to **/ (root)**.
6. Click **Save**.
7. Wait about a minute, then refresh the Pages settings screen. GitHub will show the public link. It looks like:
   `https://mambamotion.github.io/symbol-path/`
8. Open that link. You should see the **Symbol Path** placeholder page with **Coming soon**.

If the link shows a 404 error at first, wait another minute and try again. The first publish can take a little time.

The empty `.nojekyll` file at the root tells GitHub Pages to serve the files exactly as they are stored.

## Planning documents

The agreed plans are in `docs/` and were copied in unchanged:

- `docs/PRODUCT.md` — what the game is and how students use it
- `docs/TECHNICAL.md` — how the site, drawings, and hosting work
- `docs/ROADMAP.md` — the build order from setup to launch
- `docs/STANDARDS.md` — the approved standards reference for drawings, weld symbols, and question tags
