# Symbol Path — PRODUCT.md

## Summary
Symbol Path is a simple, fun, browser-based practice game that helps welding students learn to read welding prints. Students open a link and play; there are no accounts.

## Audience and purpose
- **Who:** Welding students studying print reading.
- **Purpose:** Practice and study through a game. It is not a grading or classroom-management tool.
- **Scope:** Online learning only. No shop-floor activities, no striking arcs, no hands-on welding content.

## Access
- Open a link and play on desktop or phone.
- No sign-in, no accounts, practice only.

## Standards
- **Weld symbols:** AWS A2.4.
- **Lines, views, and title blocks:** The drafting conventions taught in the Goodheart-Willcox *Welding Print Reading* textbook (ASME Y14.2 / Y14.3 style).

## Look and feel
- Blue-and-white blueprint theme.
- Works on desktop and phone.

## Core flow
- Students play one mixed stream of questions drawn from all three games. The three games below are separated only to organize the build; players don't pick a game.
- One question at a time.
- A running score.
- A **Next** button that moves to the next question and scrolls to the new prompt.
- A round is 10 questions (may change as the bank grows).
- No scores or progress are saved between visits.

## Mistakes and review
- **Wrong answer:** Shows the correct answer plus a one-sentence explanation, reusing the line definitions where they fit.
- **During a round:** Students can open a list of the questions they've missed so far.
- **End of round:** A results screen shows the score, the questions they got wrong, and an analysis of which topics they should focus on studying (for example, "You missed 3 of 4 hidden-line questions").
- **Retry missed questions:** An option to play another round made up of only the questions they got wrong.
- **Play Again:** Start a fresh round.

## Question bank
- Launch with a smaller set of fully reviewed questions.
- Grow toward about 100 total questions across all three games as the end goal, adding as many new questions over time as possible.

## Drawings
- Every print is based on a realistic part so the drawing makes sense.
- Third-angle projection with standard views: top view above the front view, right side view to the right of the front view.
- The views must agree with each other. Each part is modeled in 3D with CAD and its views exported from that model, which guarantees they agree.
- The pictorial (3D) view of the part is never shown.
- Example parts: Mounting Plate, Angle Bracket, Pipe Flange, Locator Block, Flanged Hub, Drive Shaft, Tie Bar.

## Game 1: "Find the Line"
- Rotates through all seven parts.
- The player is asked to click a specific line type: visible, hidden, center, dimension, or extension line.
- **Highlighting:** Hovering or pressing highlights only the single line under the pointer, in place.
  - Bright amber with a soft halo.
  - The line keeps its own weight and dash pattern while highlighted.
- **Hit detection:** Picks the nearest line along its full length, so overlapping lines are easy to select.
- Never highlights linked geometry in other views, and never highlights hole circles.

## Game 2: "What type of line is highlighted?"
- A line is highlighted and the player names its type.
- Wrong-answer choices are drawn from the full alphabet of lines.
- Definitions used in the game:
  - **Visible:** Thick line that defines the shape and shows the outline and edges of an object.
  - **Hidden:** Thin dashed line that shows features hidden from view.
  - **Center:** Thin line of alternating long and short dashes that locates the centers of arcs and circles.
  - **Dimension:** Thin line that shows the size or location of a feature, with the measurement placed in it.
  - **Extension:** Thin line that extends from the object to show where a dimension starts and ends.
  - **Leader:** Thin line with an arrowhead that calls out a specific feature or note.
  - **Cutting-plane:** Thick line with arrows at its ends that shows where a part is cut to reveal internal features.
  - **Section:** Thin lines drawn at an angle on the cut surface to identify internal features.
  - **Long break:** Thin line with zigzags used to shorten a long part on the drawing.
  - **Short break:** Thick wavy freehand line used to show a short break in a part.
  - **Phantom:** Thin line of alternating one long and two short dashes that shows alternate positions of moving parts, adjacent parts, or repeated details.
- Also covers clicking, identifying, and defining phantom, cutting-plane, section, long break, short break, and leader lines.
- Follow-up questions on hole callouts (hole diameter, hole count, what ⌀ means) and title blocks (material, drawing number, scale, etc.).

## Game 3: "Read the Symbol"
- Shows an AWS weld symbol on a real part print (bordered sheet with a compact title block), with the symbol's arrow pointing at an actual joint on the part.
- No labels or explanations on the symbol; the student reads it the way they would on a real print (modeled on the textbook figure "Location of Elements of a Welding Symbol").
- Uses the parts that make sense as welded assemblies, so every joint the arrow points to really exists in the 3D model.
- Asks about: size, depth of bevel, groove angle, root opening, arrow side vs. other side, both sides, weld-all-around, field weld, contour, finish, length, and pitch.
- Weld symbols are fixed: each joint has one set symbol, checked by Jacob.
- Not covered: the tail (specification, process, or other reference) and the number of welds (N).
