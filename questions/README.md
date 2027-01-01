# Questions

Plain question-bank files for Symbol Path. The game page loads `bank.json`. Nothing is saved after the page closes.

Each question is one object. The game plays `multiple-choice`, `click-line`, and `identify-line` questions in one mixed stream.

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
| `interaction` | How the student answers. Current values: `multiple-choice`, `click-line`, and `identify-line`. |
| `focus` | Named drawing area opened for the question: `title-block`, `hole-callouts`, `views`, or `full`. |
| `prompt` | The question text |
| `answer` | The correct answer |
| `choices` | Wrong-answer choices plus the correct answer, for multiple choice |
| `targetLineType` | For `click-line`, the line type the student must click, such as `"hidden"` |
| `highlight` | For `identify-line`, a selector for the tagged SVG element or elements that make up the one highlighted line |
| `explanation` | One sentence shown after a wrong answer |

The page inlines the SVG, so click-line questions find `data-line-type` elements in the drawing. Hole circles also carry `data-feature="hole"` and are never selectable or highlighted. Identify-line questions highlight only the line named in `highlight`.

## Sample bank

The current file holds sample Mounting Plate questions: Game 1 click-line questions, Game 2 identify-line questions for visible, hidden, center, dimension, extension, and leader lines, definition questions for all eleven line types, and hole-callout and title-block follow-ups. It also holds smaller sample sets for the Angle Bracket, the Pipe Flange, and the Locator Block, including the first cutting-plane and section-line questions. Every question is marked `"status": "sample"` so it can be reviewed and replaced.

`parts` records whether a drawing has passed owner review. The game draws live rounds only from approved parts. Set `"approved": true` for a part after its print is accepted. The Mounting Plate, Angle Bracket, and Pipe Flange are approved. The Locator Block stays `"approved": false` until that review.
