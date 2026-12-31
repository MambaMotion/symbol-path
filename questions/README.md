# Questions

Plain question-bank files for Symbol Path. The game page loads `bank.json`. Nothing is saved after the page closes.

Each question is one object. Later phases can add click-on-the-drawing questions and highlighted-line questions by using a different `interaction` value and the extra fields those types need. Phase 4 plays `multiple-choice` only.

## Fields

| Field | Meaning |
|---|---|
| `id` | Stable unique id |
| `status` | `sample` for placeholder questions the owner still needs to review; later reviewed questions can use `reviewed` |
| `game` | `1`, `2`, or `3`. Used only to organize the build. Players never pick a game. |
| `topic` | One approved tag from `docs/STANDARDS.md` Section 8 |
| `part` | Part id, such as `mounting-plate`. Use `null` when a question is about a symbol instead of a part. |
| `symbol` | Weld-symbol id for Game 3. Use `null` when the question is not about a weld symbol. |
| `drawing` | Path to the SVG print, such as `drawings/mounting-plate.svg` |
| `interaction` | How the student answers. Phase 4 uses `multiple-choice`. Later values: `click-line` (Game 1) and `identify-line` (Game 2). |
| `prompt` | The question text |
| `answer` | The correct answer |
| `choices` | Wrong-answer choices plus the correct answer, for multiple choice |
| `explanation` | One sentence shown after a wrong answer |

## Later interaction fields

These are reserved so the bank can grow without changing the file layout:

- `click-line`: add `targetLineType`, such as `"hidden"`. The student clicks a tagged line on the inline SVG.
- `identify-line`: add `highlight`, a selector or line id for the tagged SVG element to highlight. Wrong-answer choices come from the alphabet of lines.

The page already inlines the SVG, so those later phases can find `data-line-type` elements in the drawing.

## Sample bank

The current file holds 12 sample multiple-choice questions about the Mounting Plate print. Every one is marked `"status": "sample"` so it can be reviewed and replaced.
