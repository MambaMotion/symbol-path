# Symbol Path

Symbol Path is a browser game that helps welding students practice reading welding prints. Students open a link and play. There are no accounts and nothing to install.

The site is plain HTML, CSS, and JavaScript. There is no framework and no build step. GitHub Pages can serve these files directly from the repository root.

## Folder layout

```
symbol-path/
├── index.html          The game page
├── css/                Blueprint theme and layout
├── js/                 Game script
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

## Play

Open `index.html` through a local static server or the GitHub Pages link. A round draws 10 questions from `questions/bank.json`. Score and missed questions stay in memory only and are gone when the page closes.

The current question bank is a sample set about the Mounting Plate, Angle Bracket, Pipe Flange, and Locator Block prints, including Game 1 click-a-line questions and Game 2 identify-the-highlighted-line questions. Those questions are marked `"status": "sample"` for review. Sample Locator Block questions stay out of live rounds until that print is approved. Each question opens the print on the area it asks about.

## Hosting on GitHub Pages

This project is hosted on **GitHub Pages** from the **main** branch, using the repository **root** (`/`).

1. Open this repository on GitHub: [https://github.com/MambaMotion/symbol-path](https://github.com/MambaMotion/symbol-path)
2. Click **Settings**.
3. In the left sidebar, click **Pages**.
4. Under **Build and deployment**, set **Source** to **Deploy from a branch**.
5. Set **Branch** to **main**, and set the folder to **/ (root)**.
6. Click **Save**.
7. Open the public link GitHub shows, which looks like `https://mambamotion.github.io/symbol-path/`.

The empty `.nojekyll` file at the root tells GitHub Pages to serve the files exactly as they are stored.

## Planning documents

- `docs/PRODUCT.md` — what the game is and how students use it
- `docs/TECHNICAL.md` — how the site, drawings, and hosting work
- `docs/ROADMAP.md` — the build order from setup to launch
- `docs/STANDARDS.md` — the approved standards reference for drawings, weld symbols, and question tags
