# Symbol Path — TECHNICAL.md

## Overview
Symbol Path is a static website: plain HTML, CSS, and JavaScript with no server, database, or framework. The drawings are SVG files produced from real 3D CAD models of each part.

## Stack
| Area | Choice | Why |
|---|---|---|
| Game | HTML, CSS, JavaScript (no framework) | Simple, link-and-play, works on desktop and phone, nothing to install |
| Drawings | SVG | Stays sharp at any size; each line is its own element that can be clicked and highlighted in place |
| Part models | CadQuery (code-based CAD) | One 3D model per part produces every view, so the views always agree |
| Server / database | None | No accounts or saved data across devices |
| Hosting | GitHub Pages | Free hosting for static sites; gives students a simple link |

## Hosting
- Published free on GitHub Pages from a GitHub repository.
- Jacob is new to GitHub, so publishing will include a step-by-step walkthrough.

## Drawing pipeline
1. **Model the part** in CadQuery, one model per part.
2. **Project the views** from the model using third-angle projection: top above front, right side to the right of front. The CAD tool works out visible and hidden edges.
3. **Export each view as SVG.**
4. **Add annotations** that the model can't produce: center lines, dimensions, extension lines, leaders, hole callouts, and the title block. Advanced lines (phantom, cutting-plane, section, long and short break) are added only where a part's drawing calls for them.
5. **Tag every line** with its line type so the game knows what each line is.
6. **Review:** Jacob checks each print against the textbook's conventions before it goes into the game.

The pictorial (3D) view is never shown in the game.

## Line conventions
- Weld symbols follow AWS A2.4.
- Line types, weights, dash patterns, views, and title blocks follow the Goodheart-Willcox *Welding Print Reading* conventions (ASME Y14.2 / Y14.3 style).
- Thick and thin line weights and dash patterns are kept exactly when a line is highlighted.

## Interaction (Game 1 and Game 2)
- **Highlight:** Only the single line under the pointer, in place, in bright amber with a soft halo, keeping the line's own weight and dash pattern.
- **Hit detection:** Finds the nearest line along its full length, so overlapping lines are easy to pick. Works with mouse hover and with touch.
- Never highlights linked geometry in other views or hole circles.

## Weld symbols (Game 3)
- Drawn as SVG following AWS A2.4 and placed on a part print (bordered sheet with a compact title block).
- The arrow points at a real joint in the part's 3D model, so the joint locations come from the CAD model.
- No labels on the symbol.
- Fixed symbols: each joint has one set weld symbol, checked by Jacob and stored with the question bank.

## Supported browsers
- Current versions of Chrome, Edge, Firefox, and Safari.
- Tested on desktop, iPhone, and Android.

## Layout
- One mixed stream of questions from all three games, one at a time, with a running score.
- Rounds of 10 questions drawn from the question bank.
- Missed questions are tracked in memory during the visit only; nothing is saved after the page closes.
- End-of-round results screen: score, missed questions, topic analysis, a retry round of only missed questions, and Play Again.

## Question data
- Each question records its game (for organization), its topic tag, its part or symbol, the correct answer, its wrong-answer choices, and a one-sentence explanation shown after a wrong answer.
- Topic tags drive the end-of-round "where to focus" analysis.
- A **Next** button that advances to the next question and scrolls the new prompt into view.
- Blue-and-white blueprint theme that adapts to desktop and phone screens.
