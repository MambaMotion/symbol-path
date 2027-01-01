# Symbol Path — ROADMAP.md

High-level build order from idea to launch. Each phase builds on the one before it. Jacob reviews accuracy at every phase that produces a drawing or a question.

## Phase 0 — Finish open decisions ✅
All open questions from planning are settled and recorded in PRODUCT.md and TECHNICAL.md.

## Phase 1 — Project setup ✅
- Create a GitHub account (if needed) and a repository for Symbol Path, with a step-by-step walkthrough for Jacob.
- Set up the folder structure for the game, the drawings, and the CAD models.
- Turn on GitHub Pages and publish a placeholder page to confirm the link works.

## Phase 2 — Standards reference ✅
- Write down the exact conventions the game will follow: line types, thick and thin weights, dash patterns, third-angle view layout, and title block fields (from the Goodheart-Willcox textbook conventions).
- Write down the AWS A2.4 weld symbol elements Game 3 will cover.
- Finalize the definitions for every line in the alphabet of lines.
- Define the list of topics every question will be tagged with, used for the end-of-round study analysis.
- Jacob reviews this reference. Everything after this is checked against it.

## Phase 3 — First drawing (Mounting Plate)
- Model the Mounting Plate in CAD.
- Export its top, front, and right side views as SVG.
- Build the sheet template: border and title block.
- Add annotations: center lines, dimensions, extension lines, leaders, and hole callouts.
- Tag every line with its line type.
- Jacob reviews the print. This proves the drawing pipeline before more parts are made.

## Phase 4 — Game shell ✅
- Page layout with the blue-and-white blueprint theme.
- One mixed stream of questions from all three games, one at a time, with a running score and a Next button that scrolls to the new prompt.
- Rounds of 10 questions drawn from the bank.
- After a wrong answer, show the correct answer and a one-sentence explanation.
- Missed-questions list available during a round.
- End-of-round results: score, missed questions, topics to focus on, a round of only missed questions, and Play Again.
- Works on desktop and phone.

## Phase 5 — Game 1: "Find the Line"
In progress on the Mounting Plate. Sample click-line questions are in the bank for Jacob to review. Each question opens on the part of the print it asks about, with Show full sheet if the rest of the drawing is needed.
- Build and test on the Mounting Plate print first.
- Single-line highlight in place: bright amber with a soft halo, keeping the line's own weight and dash pattern.
- Nearest-line hit detection along the full length, for mouse and touch.
- No highlighting of linked geometry in other views or hole circles.
- Questions for visible, hidden, center, dimension, and extension lines.

## Phase 6 — Game 2: "What type of line is highlighted?"
In progress on the Mounting Plate. Sample identify-line, definition, hole-callout, and title-block questions are in the bank for Jacob to review. The approved Pipe Flange print includes cutting-plane and section lines. Identifying phantom and break lines on a print waits for later Phase 7 parts that contain them.
- Highlight a line and ask for its type, with wrong answers drawn from the full alphabet of lines.
- Use the finalized definitions.
- Add hole-callout and title-block follow-up questions within Game 2.

## Phase 7 — Remaining parts
In progress. The Mounting Plate, the Angle Bracket, and the Pipe Flange (SP-103) are approved and in live rounds. The Locator Block (SP-104) is drawn and waiting for owner review. Three parts remain: Flanged Hub, Drive Shaft, and Tie Bar.
- Model, export, annotate, tag, and review the remaining parts: Flanged Hub, Drive Shaft, and Tie Bar. The Locator Block print is ready for owner review.
- Include the advanced lines (phantom, cutting-plane, section, long break, short break) on the parts where they naturally belong.
- Add each part to Game 1's rotation as its drawing passes review (Game 1 rotates through all seven parts).
- Add click, identify, and define questions for the advanced lines.

## Phase 8 — Game 3: "Read the Symbol"
- Draw AWS A2.4 weld symbols on part prints, with each arrow pointing at a real joint in the part's 3D model, and no labels.
- Use the parts that work as welded assemblies.
- Design one fixed weld symbol for each joint; Jacob checks each one.
- Questions on size, depth of bevel, groove angle, root opening, arrow side vs. other side, both sides, weld-all-around, field weld, contour, finish, length, and pitch.
- Jacob reviews every symbol and answer.

## Phase 9 — Testing
- Accuracy pass: every print, symbol, question, and answer checked against the standards reference.
- Device pass: current Chrome, Edge, Firefox, and Safari on desktop, iPhone, and Android.
- Usability pass: a few students try it and give feedback.

## Phase 10 — Launch
- Launch with a smaller, fully reviewed question bank.
- Publish the finished game on GitHub Pages.
- Share the link with students.

## Phase 11 — After launch
- Collect feedback and fix mistakes.
- Keep adding reviewed questions until the bank reaches about 100 total.
- Decide on any new parts, questions, or features based on what students need.
