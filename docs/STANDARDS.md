# Symbol Path — STANDARDS.md

**Status:** Approved. The drawing and weld symbol conventions below follow ASME and AWS standards. SVG line weights were raised after the Phase 4 desktop and phone check; dash lengths and gaps stay provisional.

## 1. Purpose and how to use this doc

This doc lists the drawing rules for Symbol Path. Every drawing, weld symbol, question, answer, and explanation is checked against it before it goes into the game.

- **Weld symbols** follow AWS A2.4.
- **Lines, views, and title blocks** follow the conventions taught in *Welding Print Reading* (ASME Y14.2 / Y14.3 style).
- **Decided — standing rule:** Wherever sources or the textbook disagree, follow ASME for drawing conventions (**ASME Y14.2** for lines, **ASME Y14.3** for views, **ASME Y14.5** for dimensioning) and **AWS A2.4** for weld symbols.
- PRODUCT.md, TECHNICAL.md, and ROADMAP.md still define how the game works. This doc does not change them.
- Jacob's definitions in PRODUCT.md are final. They are copied here word for word.

**What the labels mean**

- **Decided:** Jacob has chosen this, the project docs already record it, or the governing ASME or AWS standard sets it.
- **Proposed:** A suggestion for the build. Jacob can accept or change it.
- **Open:** Still waiting for Jacob's choice or review. These items are collected in Section 9.

**How to check a drawing or question**

1. Look at the drawing with this doc open. Check the line types, the view positions, the dimensions, and the title block.
2. For a weld symbol, check that the arrow touches a real joint. Read every element on the symbol.
3. For a question, find the answer on the drawing. Make sure only one answer choice is correct.
4. Check that each line and each question has the right tag.
5. If sources or the textbook disagree, follow the standing rule above. Update this doc, then update any drawings or questions that the change affects.

Textbook unit and page numbers below refer to the edition of *Welding Print Reading* that Jacob filmed. Other editions may use different page numbers.

## 2. Alphabet of lines

### Line weights

Use two line weights. A thick line is twice as wide as a thin line. ASME Y14.2-2014 gives a 2:1 ratio, with recommended minimums of 0.3 mm for thin lines and 0.6 mm for thick lines. All lines of the same type look the same across a drawing.

**Rendering units:** In this doc, **1 SVG drawing unit = 1 mm** on the original sheet layout. For example, a landscape letter-size sheet would be 279.4 × 215.9 drawing units. If the build uses a different size, multiply every value by the same number.

- Thin lines: `stroke-width="0.5"`
- Thick lines: `stroke-width="1.0"`

These are drawing sizes on the screen. They are **not** the units of the part itself (see Section 5).

### The eleven lines

The line weights and the types of patterns follow ASME Y14.2. **The exact dash, gap, and shape sizes in the right-hand column are rendering values for the build**, to check for readability on the first drawing. In a dash pattern, the first number is a drawn dash, the second is a gap, the third is the next dash, and so on. The pattern then repeats.

| Line | Weight | Dash pattern | Definition (from PRODUCT.md) | SVG rendering |
|---|---|---|---|---|
| **Visible** | Thick | Continuous, no dashes | Thick line that defines the shape and shows the outline and edges of an object. | `stroke-width="1.0"`; no dash pattern |
| **Hidden** | Thin | A series of equal short dashes with small, equal gaps | Thin dashed line that shows features hidden from view. | `stroke-width="0.5"`; `stroke-dasharray="6 1.6"`. The textbook gives about 1/4 in. (6 mm) dashes and 1/16 in. (1.6 mm) gaps. |
| **Center** | Thin | One long dash, then one short dash, repeating | Thin line of alternating long and short dashes that locates the centers of arcs and circles. | `stroke-width="0.5"`; `stroke-dasharray="19 1.6 3 1.6"`. The textbook gives long dashes of about 3/4 in. (19 mm). |
| **Dimension** | Thin | Continuous | Thin line that shows the size or location of a feature, with the measurement placed in it. | `stroke-width="0.5"`; no dash pattern. Leave a gap in the middle for the measurement. Add arrowheads (Section 5). |
| **Extension** | Thin | Continuous | Thin line that extends from the object to show where a dimension starts and ends. | `stroke-width="0.5"`; no dash pattern. See Section 5 for gaps. |
| **Leader** | Thin | Continuous, usually a slanted straight line, with an arrowhead at one end | Thin line with an arrowhead that calls out a specific feature or note. | `stroke-width="0.5"`; no dash pattern. One filled arrowhead touching the feature. An optional short horizontal part may lead to the text, but it should not underline the text. |
| **Cutting-plane** | Thick | Equally spaced dashes. ASME Y14.2 also permits long dashes alternating with pairs of short dashes, or lines that show only the ends. The ends turn 90° and have arrows. | Thick line with arrows at its ends that shows where a part is cut to reveal internal features. | `stroke-width="1.0"`; equal dashes, `stroke-dasharray="8 1.6"`. Arrows point in the direction the section is viewed from. |
| **Section** | Thin | Continuous, evenly spaced parallel lines (hatching) | Thin lines drawn at an angle on the cut surface to identify internal features. | `stroke-width="0.5"`; no dash pattern. Draw at 45°. **3** units apart is the rendering spacing (ASME Y14.2: at least 1.5 mm). |
| **Long break** | Thin | Continuous straight line with zigzags. Usually drawn in pairs. | Thin line with zigzags used to shorten a long part on the drawing. | `stroke-width="0.5"`; draw as a `<path>`, not with a dash pattern. Rendering zigzag: 2 units wide along the line and 4 units tall. |
| **Short break** | Thick | Continuous, irregular wavy line that looks freehand | Thick wavy freehand line used to show a short break in a part. | `stroke-width="1.0"`; draw as a wavy `<path>`, not with a dash pattern. |
| **Phantom** | Thin | One long dash, then two short dashes, repeating | Thin line of alternating one long and two short dashes that shows alternate positions of moving parts, adjacent parts, or repeated details. | `stroke-width="0.5"`; `stroke-dasharray="25 1.6 6 1.6 6 1.6"`. The textbook gives long dashes of 3/4–1 1/2 in. (19–37 mm), short dashes of about 1/4 in. (6 mm), and gaps of 1/16 in. (1.6 mm). |

### Notes on drawing the lines

- **Cutting-plane lines and sections:** The arrows show the direction of sight. Matching letters, such as A–A, connect the cutting-plane line to its section view when the section is placed elsewhere or when there is more than one section.
- **Section lines (ASME Y14.2 and Y14.3):** Use general-purpose section lining: evenly spaced parallel lines at 45°. The material is named in the title block, so material-specific patterns are not needed. Hatch only the material that was cut. Leave holes and open spaces empty. In a welded assembly, hatch neighboring parts in opposite directions; choose another angle for a third part if needed. Avoid hatching that runs parallel or perpendicular to the visible lines. Stop hatching where it would run through lettering.
- **Center lines:** To tell a center line from a phantom line, count the short dashes. A center line has one; a phantom line has two.
- **Break lines:** A break only shortens the view. The dimension still gives the full actual length of the part. The textbook also shows S-shaped breaks for round stock and pipe. Those are not among the game's eleven line types.
- **Advanced lines:** Add phantom, cutting-plane, section, long break, and short break lines only where the part's drawing calls for them.

**Line ends and intersections (decided, ASME Y14.2):**

- Start and end each hidden line with a dash touching the visible or hidden line where it starts or ends. The exception is when that dash would look like a continuation of a visible line, or when CAD limitations prevent it. Join hidden dashes at corners, and start hidden arcs with dashes at tangent points.
- Start and end center lines and phantom lines with long dashes. Two center lines cross along their long dashes at the center of a circle or arc. Extend center lines a short, even distance beyond the part or feature. A very short center line may be drawn unbroken if it cannot be confused with another line.
- Cut the pattern to fit each line. Shorten dashes on short lines so the pattern is still readable.

**Rendering details:**

- Use butt line ends (`stroke-linecap="butt"`) so the ends do not make dashes longer or close the gaps.
- Scale the whole SVG drawing up or down together. This keeps the 2:1 ratio and the dash patterns the same on desktop and phone. Check that thin lines are still visible on a phone.
- When a line is highlighted (bright amber with a soft halo), keep its own weight and dash pattern, as PRODUCT.md describes.

## 3. Line precedence

Lines **coincide** when two lines lie on top of each other along the same path. In that stretch, draw only the more important line. Outside that stretch, keep drawing the other line in its own style.

**Decided (ASME Y14.3):**

| Case | Draw this one |
|---|---|
| Visible line and hidden line | Visible line |
| Visible line and center line | Visible line |
| Hidden line and center line | Hidden line |
| Cutting-plane line and center line | Cutting-plane line |

In short: **visible > hidden > center**. When a cutting plane is located along a center line, the cutting-plane line wins.

**Other combinations:** ASME Y14.3 does not set an order for every other combination, such as phantom, section, or break lines. Arrange the drawing so those lines do not overlap.

- Do not write questions about a stretch where two line types coincide. A student could reasonably name either type.
- Tag the line that is actually drawn with the type that the student sees.
- Lines that simply cross each other are not coinciding lines. Draw both.

A center line may continue past the part to locate a hole for dimensioning. See Section 5.

## 4. View layout

**Decided:** Use **third-angle projection**. Every view of a part comes from the same 3D CAD model. Never show a pictorial (3D) view of the part.

```
   +-----------+
   | TOP VIEW  |
   +-----------+

   +-----------+      +------------+
   | FRONT VIEW|      | RIGHT SIDE |
   +-----------+      |    VIEW    |
                      +------------+
```

The names above are shown here only to explain the layout.

### Arrangement and alignment

**Decided (ASME Y14.3):** The views are aligned and oriented as follows.

- The **top view** is directly above the front view.
- The **right side view** is directly to the right of the front view.
- The **front and top views** line up vertically. Their left edges match, and their right edges match. Both show the same left-to-right width.
- The **front and right side views** line up horizontally. Their top edges match, and their bottom edges match. Both show the same height.
- The **top and right side views** show the same front-to-back depth.
- In the top view, the edge **closest to the front view** (the bottom edge of the top view) is the front of the part. The far edge is the back of the part.
- In the right side view, the edge **closest to the front view** (the left edge of the side view) is the front of the part. The far edge is the back of the part.
- Every feature must appear in matching positions in all views. A hole near the left side of the front view is near the left side of the top view.
- Draw the main views on a sheet at the same scale. Do not rotate or mirror one view.
- Do not use first-angle projection, which places the top view below the front view and the right side view to the left. The textbook shows the difference between the two systems (Unit 5).
- If a section view is added, label it to match its cutting-plane line, such as A–A.

### Spacing

ASME Y14.3 aligns adjacent views but does not set a fixed distance between them. **The following spacing values are build values**, not requirements from the standard. Use the drawing units from Section 2:

- Leave at least **40** drawing units between neighboring views when dimensions sit between them, and at least **20** when no dimensions sit between them. Increase the space if needed to keep every dimension and weld symbol clear.
- Keep all views, dimensions, weld symbols, and the title block inside the sheet border.
- Leave at least **10** drawing units between any part of a view or annotation and the border or title block.
- Keep the vertical and horizontal alignment even if one view needs to move.
- Projection lines between views are optional in ASME Y14.2 and Y14.3. **Decided:** Do not draw them between the main views. Center lines do not run across the space between the main views (ASME Y14.2).
- **Decided:** Do not label the main views as "Front view," "Top view," and "Right side view". ASME Y14.3 does require a corresponding label, such as **SECTION A-A**, for a section view identified by letters. Use section letters in alphabetical order, skipping I, O, Q, S, X, and Z.
- The textbook teaches that a print uses only as many views as needed. The game's first drawing, the Mounting Plate, uses top, front, and right side views (ROADMAP.md, Phase 3).

## 5. Dimensioning and hole callouts

### Units

**Decided:** The game's prints use **inches** (US customary).

**Decided:** Fractional inches throughout, for part dimensions and weld symbols alike, such as `1/2`, `3/8`, and `1 1/4`. The textbook also teaches decimal inches, millimeters, and dual dimensions (Units 2 and 7), but the game uses fractions only. The title block states that the units are inches. Weld symbol dimensions are also in fractional inches.

### Dimension and extension lines

- A dimension line is thin and straight, with an arrowhead at each end. It usually sits between two extension lines.
- Put the measurement midway between the arrowheads, in a gap in the dimension line.
- Extension lines show where the dimension starts and ends. They do **not** touch the part. Leave a small gap between the part and the start of the extension line.
- Extension lines continue a short distance **past** the dimension line.
- Extension lines are usually at right angles to the dimension line.
- Put the arrowheads between the extension lines when there is room. For a small space, the arrowheads may go outside and point inward. The textbook shows this in Figure 4-9.
- Give each dimension once. Do not repeat the same dimension in another view (Unit 9).
- Put smaller dimensions closer to the part and the overall dimension farther out.
- Match every dimension to the CAD model.

**Decided dimension values (ASME Y14.2 and Y14.5):** These values use the drawing units from Section 2.

| Item | Value |
|---|---|
| Arrowheads | Filled triangles, approximately 3 times as long as they are wide (ASME Y14.2). Use the same filled style for dimensions, leaders, and cutting-plane lines. Dimension and leader arrowheads: length **3.6**, width **1.2**. Cutting-plane arrowheads: length **5.4**, width **1.8**, because those lines are thicker and the arrowhead width must be at least three times the line width. |
| Gap between the part and an extension line | A short visible gap (ASME Y14.5). Render it as **1.5** (about 1/16 in.). |
| Extension line past the dimension line | Extend past the outermost related dimension line (ASME Y14.5). Render the extension as **3** (about 1/8 in.). |
| Distance from the part to the first dimension line | At least **10** (ASME Y14.5). |
| Distance between two parallel dimension lines | At least **6** (ASME Y14.5). |
| Direction of dimension text | Horizontal, read from the bottom of the sheet, for both horizontal and vertical dimensions (ASME Y14.5). |

ASME Y14.5 does not give exact numbers for the extension line gap or for how far the line extends past the dimension. The 1.5 and 3 values are the fixed rendering sizes used to meet those rules. ASME describes the 10 and 6 dimension spacings as guides.

Leaders that point to a circle or an arc run in a radial direction, toward or away from its center (ASME Y14.5).

**Decided — center lines and dimensions (ASME Y14.2 and Y14.5):** A center line may be extended outside the part for dimensioning, such as to locate a hole. Keep drawing it in the center line pattern, with no gap where it leaves the part. Tag that continuous line as a **center line**. Never use a center line, an extension line, or the outline of the part as a dimension line.

- Game note: Because this line also serves as the end of a dimension, do not use it as the only correct answer in a question where a student could reasonably call it either a center line or an extension line.

### Hole callouts

A hole callout is usually a **leader**. Its arrowhead touches the hole, and the other end connects to text that describes the hole.

- **⌀ means diameter.** The diameter is the distance across a circle through its center. The symbol goes **before** the number. Example: `⌀1/2` means a hole with a diameter of 1/2 inch.
- **Decided (ASME Y14.5):** Put the diameter symbol immediately before every diameter value. Older prints may write the word or abbreviation after the number, such as `1 1/4 DIA.` Do not use that older form in the game.
- **Hole count — decided (Jacob):** This is a deliberate exception to ASME Y14.5's `nX` form, matching the textbook. Write the diameter first, then the count in words after it. `⌀1/2, 4 HOLES` means **four holes, each with a diameter of 1/2 inch**.
- Use this form for all repeated holes.
- A single hole keeps no count, for example `⌀1/2`. A callout with no count refers to the hole its leader points to.
- **Through holes — decided (Jacob):** A hole with no depth given goes through the part. Write through holes without `THRU`, such as `⌀1` and `⌀1/2, 4 HOLES`.
- The count and diameter in a callout must match the 3D model.
- **Diameter character (decided):** The ASME symbol is a circle crossed by a slanted line. Write it as **⌀** (Unicode U+2300, the diameter sign), which is the character chosen for the build; ASME does not specify a Unicode character. The letter **Ø** looks similar but is a different character. Check that ⌀ displays correctly in all supported browsers.

**Number style (decided):**

- Fractions are written with the whole number, a space, then the fraction, such as `1 1/4`. Values under 1 inch are written as the fraction alone, such as `3/8`.
- Write fractions clearly so the slash is not confused with another mark.

## 6. Title block

**Decided:** Game 3 uses a bordered sheet with a compact title block. Game 2 includes follow-up questions on title blocks, such as material, drawing number, and scale. The Mounting Plate phase (Phase 3) creates the sheet template.

**Decided:** Put the compact title block in the **lower right-hand corner** of the sheet, inside the border. The textbook describes a parts list as usually appearing above the title block in that corner (Unit 6). Give every field a clear label.

| Field label | What it tells the student | Example (for illustration only) | Status |
|---|---|---|---|
| **MATERIAL** | What the part is made from, including the grade if given | AISI 1020 STEEL | Named in PRODUCT.md |
| **DRAWING NO.** | The number that identifies the drawing. The textbook also calls this the print number or identifying number. | SP-101 | Named in PRODUCT.md |
| **SCALE** | The size of the drawing compared with the actual part. 1:1 = full size; 1:2 = half size; 2:1 = twice the size. | 1:1 | Named in PRODUCT.md |
| **TITLE** | The name of the part | MOUNTING PLATE | Decided |
| **DRAWN BY** | Who made the drawing | JM | Decided |
| **DATE** | When the drawing was made | 2026-12-31 (format to be checked) | Decided |
| **TOLERANCES** | How much the size may vary unless another tolerance is given | UNLESS OTHERWISE SPECIFIED, followed by tolerance values | Decided |
| **SHEET** | Which sheet this is and how many sheets there are | 1 OF 1 | Decided |
| **UNITS** | Units used for dimensions | INCHES | Decided |

Notes:

- A sample title block in the textbook (Unit 7) includes tolerances, material, drawn by, date, checked by, heat treatment, title, scale, sheet, and drawing number.
- The textbook also describes other title block information, such as heat treatment, finish, revisions, and next assembly. These are not needed for a compact title block and are left off this list.
- **Decided:** Use one material per welded assembly to start. For a welded assembly made of several materials, make sure a material question still has one clear answer. For example, ask about a specific piece if the pieces use different materials.
- **Decided:** The general fractional tolerance is ±1/16 inch. Do not copy default tolerances as if they were universal.
- The textbook warns readers to use the written dimensions and not to measure the drawing itself. This matters even more in a browser, where the whole sheet shrinks to fit the screen. If a scale question is written, ask what the scale value means, not how large the drawing looks on the screen.
- **Decided:** The scale field shows the drawing's original scale, and questions ask only what that scale means.

## 7. AWS A2.4 weld symbol elements

### Basic layout

- The **reference line** is always horizontal.
- The **arrow** connects one end of the reference line to the joint. Its arrowhead touches a real joint on the part.
- The **weld symbol** is the small shape on the reference line that shows the type of weld. For example, a triangle means a fillet weld, and a V means a V-groove weld. The whole drawing, including the reference line and arrow, is called a **welding symbol**.
- Keep all weld symbols within the length of the reference line.
- Do not put labels or explanations on the symbol in the game. The student reads it like a real print.
- Each joint has one fixed weld symbol, checked by Jacob.
- **Not covered:** The **tail** (specification, process, or other reference) and the **number of welds (N)**. Do not write questions about them. The textbook says the tail may be omitted when it is not needed. **Decided:** Leave the tail and N off the game's symbols, so nothing on the symbol depends on them.

**Reversing the arrow and tail:** The arrow may be on the right end or the left end of the reference line. Jacob's textbook figure says the elements between the ends of the reference line remain as shown when the tail and arrow are reversed.

- Size and depth of bevel stay on the **left** of the weld symbol.
- Length and pitch stay on the **right** of the weld symbol.
- Arrow side stays **below** the reference line. Other side stays **above** it.
- In other words, do not mirror the numbers and weld symbols. The field weld flag and the weld-all-around circle stay at the junction where the arrow meets the reference line, so they move to whichever end has the arrow.

**Same side:** Put each weld's dimensions, contour, and finish on the same side of the reference line as that weld's symbol.

All weld dimensions in the game are in fractional inches. The sample numbers below are inches, except for angles.

### The twelve covered elements

| # | Element | Where it sits | What it means | Example reading |
|---|---|---|---|---|
| 1 | **Size** | To the **left** of the weld symbol. In the textbook figure, S can also mean depth of bevel or strength for certain welds. **(E)**, in parentheses, is the groove weld size. | For a **fillet weld**, the leg size. For a **groove weld**, the number in parentheses, **(E)**, is the groove weld size: how deep the weld penetrates into the joint, not counting reinforcement. If only **(E)** is shown, the welder or fabricator chooses the preparation needed to get that weld size. | Fillet triangle below the line with **1/4** on its left: make a 1/4 fillet weld on the arrow side. V-groove with **1/2 (5/8)** on its left: prepare the groove 1/2 deep; the groove weld size is 5/8. |
| 2 | **Depth of bevel** | To the **left** of a groove weld symbol, **without parentheses**. If a groove weld size is also given, the depth comes first: **S(E)**. | How deep the edge is prepared before welding, also called the depth of preparation. A number alone without parentheses gives only this depth; it does not state the groove weld size. On a bevel-groove or J-groove weld, a bent arrow can point to the piece that gets the bevel. | **3/8** with no parentheses to the left of a bevel-groove symbol: prepare the bevel to a depth of 3/8. |
| 3 | **Groove angle** | Outside the groove weld symbol, just beyond the root opening, on the side away from the reference line. Written with a degree sign. In the textbook figure: **A**. | The total included angle between the faces of the groove. In a symmetrical V-groove, two equal bevel angles add up to the groove angle. In an ordinary single-bevel or J-groove joint where the other piece is square, the groove angle equals the angle of the one prepared piece. Ask for the **groove angle** for every groove type. Square grooves have no groove angle. | V-groove below the line with **60°** under the root opening: the full angle of the V is 60°. |
| 4 | **Root opening** | **Inside** the groove weld symbol. In the textbook figure: **R**. | The gap between the two pieces at the root of the joint. For a square groove, place the root opening within the square-groove symbol as well. On a double groove, show the shared root opening once, normally on the arrow side. | V-groove with **1/8** inside it: leave a gap of 1/8 at the root. |
| 5 | **Arrow side vs. other side** | **Below** the reference line = **arrow side**. **Above** the reference line = **other side**. | The arrow side is the side of the joint that the arrow touches. The other side is the opposite side of the same joint. | Fillet triangle **above** the reference line: weld the side of the joint opposite the arrow. |
| 6 | **Both sides** | Weld symbols **both above and below** the reference line. | Make welds on both sides of the joint. Each side has its own dimensions, which may be the same or different. | A fillet triangle above and a fillet triangle below, with **1/4** above and **5/16** below: make a 5/16 fillet on the arrow side and a 1/4 fillet on the other side. |
| 7 | **Weld-all-around** | An open **circle** at the junction of the arrow and the reference line. | The weld goes all the way around the joint and its connected parts, returning to where it started, including around corners and changes of direction. It works for round joints and for joints with straight sides, such as a square tube on a plate. It applies only to the side or sides shown by the weld symbols. | Fillet triangle below the line, with a circle at the junction: make a continuous fillet weld all the way around the arrow side of the joint. |
| 8 | **Field weld** | A filled **flag** at the junction of the arrow and the reference line. The flagpole stands at right angles to the reference line. | Make the weld somewhere other than the place where the part was originally built, usually at the construction site. The flag may be above or below the reference line and may point either way; the meaning is the same. Draw it above the line, as in the textbook figure, for consistency. With no flag, the symbol does not call for a field weld. | Fillet triangle with a flag at the junction: make this fillet weld in the field. |
| 9 | **Contour** | Just **outside** the weld symbol, on the side away from the reference line. It is **below** an arrow-side weld symbol and **above** an other-side weld symbol. | The shape of the finished weld face. A **straight line** means **flush** on a groove weld or **flat** on a fillet weld (AWS A2.4:2020). A line that **bulges outward**, away from the weld, means convex. A line that **dips inward**, toward the weld, means concave. | V-groove below the line with a straight contour line beneath it: the weld face must be flush. |
| 10 | **Finish** | A **letter** placed next to the contour symbol, on the outer side, farther from the weld symbol. In the textbook figure: **F**. | How the weld face is finished. The letter names the method. It does not say how smooth the surface must be. | Straight contour line with **G**: grind the weld flush. Straight contour line with no letter: make the weld flush; no specific finishing method is required. |
| 11 | **Length** | To the **right** of the weld symbol. In the textbook figure: **L**. | The length of the weld. If no length is given, the weld runs continuously along the joint, stopping where the joint changes direction abruptly unless a weld-all-around symbol or another welding symbol continues it. | Fillet triangle with **1/4** on the left and **3** on the right: a 1/4 fillet weld that is 3 long. |
| 12 | **Pitch** | To the **right** of the weld symbol, after the length, with a hyphen between them: **L-P**. | For intermittent welds (separate weld segments), the distance from the **center** of one segment to the **center** of the next. It is not the unwelded gap. | Fillet triangle with **2-5** on the right: each weld segment is 2 long, and the centers of neighboring segments are 5 apart. The unwelded gap between segments is 3. |

### Finish letters

**Decided (AWS A2.4):** These letters mean the following.

| Letter | Meaning |
|---|---|
| **C** | Chipping |
| **G** | Grinding |
| **H** | Hammering |
| **M** | Machining |
| **R** | Rolling |
| **P** | Planishing (smooth by repeated blows or pressure). Unit 15 of the textbook lists P as planing; AWS A2.4 wins. |
| **U** | Unspecified method |

**Decided:** The game uses C, G, H, M, and R. Leave out P (planishing) and U (unspecified) for now.

### Other reading notes

- A weld symbol may use both the weld-all-around circle and the field weld flag. The weld then goes all the way around the joint and is made in the field.
- For intermittent welds on both sides (AWS A2.4):
  - If the two fillet triangles are directly opposite each other, the segments are directly opposite each other (**chain intermittent**).
  - If the two fillet triangles are offset, the segments alternate (**staggered intermittent**).
- For fillet welds, the vertical leg of the triangle is always drawn on the left side of the triangle, whichever end has the arrow (AWS A2.4).
- A back or backing weld symbol can sit on the opposite side of the reference line from a groove weld. That combination is different from two matching welds on both sides. **Decided:** Use clear pairs, such as two fillets or a double V-groove, for questions about both sides.
- AWS and ISO symbols differ. ISO adds a dashed identification line. Use AWS symbols only.
- If a groove weld symbol shows no size or depth, AWS A2.4 treats a single groove or a symmetrical double groove as a complete joint penetration weld. Do not use an omitted value as a trick in a question unless Jacob has checked it.

## 8. Topic tags

**Decided:** Every question has a topic tag. The end-of-round analysis uses these tags to tell the student what to study. Students play one mixed stream of questions. The games below only organize the build.

**Decided:** 24 topic tags. Give each question **one** primary tag, based on what the question asks. Use the short code in the question data and the plain name on the results screen.

### Game 1: "Find the Line"

Game 2 also asks about these five lines. To keep the study results in one place, **Decided:** Game 2 questions on these lines reuse the same tags. The question data already records which game a question belongs to.

| Tag | Name shown to students | Covers |
|---|---|---|
| `visible-lines` | Visible lines | Finding visible lines |
| `hidden-lines` | Hidden lines | Finding hidden lines |
| `center-lines` | Center lines | Finding center lines |
| `dimension-lines` | Dimension lines | Finding dimension lines |
| `extension-lines` | Extension lines | Finding extension lines |

### Game 2: "What type of line is highlighted?"

Plus the five shared line tags above.

| Tag | Name shown to students | Covers |
|---|---|---|
| `leader-lines` | Leader lines | Clicking, identifying, and defining leaders |
| `cutting-plane-lines` | Cutting-plane lines | Clicking, identifying, and defining cutting-plane lines |
| `section-lines` | Section lines | Clicking, identifying, and defining section lines |
| `break-lines` | Break lines | Long break and short break lines |
| `phantom-lines` | Phantom lines | Clicking, identifying, and defining phantom lines |
| `hole-diameter` | Hole diameters | Reading the diameter and what ⌀ means |
| `hole-count` | Number of holes | Reading how many holes a callout specifies |
| `title-material` | Material in the title block | Reading the material |
| `title-identification` | Drawing information | Drawing number, plus the approved fields: part name, drawn by, date, and sheet |
| `title-scale` | Drawing scale | Reading the scale |
| `title-tolerances` | Tolerances | Reading the tolerance note |

### Game 3: "Read the Symbol"

| Tag | Name shown to students | Covers |
|---|---|---|
| `weld-size` | Weld size | Fillet size and groove weld size |
| `weld-depth-of-bevel` | Depth of bevel | Depth of groove or bevel preparation |
| `weld-groove-angle` | Groove angle | Reading the groove angle |
| `weld-root-opening` | Root opening | Reading the root opening |
| `weld-sides` | Arrow side, other side, and both sides | Which side of the joint is welded |
| `weld-all-around-field` | Weld-all-around and field welds | The circle and the flag |
| `weld-contour-finish` | Weld contour and finish | Contour symbols and finish letters |
| `weld-length-pitch` | Weld length and pitch | Length of weld and pitch of intermittent welds |

No tags are needed for the tail or the number of welds.

## 9. Review checklist

### Lines

- [x] **1. Line weights and patterns (Unit 4, Figure 4-2):** Decided: follow ASME Y14.2. Hidden lines are thin, matching Figure 4-2 and Jacob's definition (the Unit 4 opening text calls them medium). The game uses only two weights, thick and thin.
- [x] **2. Center line uses:** Decided (Jacob): center lines may also mark axes of symmetry (allowed by ASME Y14.2), but not weld locations. Keep Jacob's definition.
- [x] **3. Phantom line uses:** Decided (Jacob): phantom lines are not used for rounded corners, so they match Jacob's definition.
- [x] **4. Cutting-plane form:** Decided: use equally spaced thick dashes, one of the three forms permitted by ASME Y14.2, chosen for the game because it is easy to tell apart from phantom lines.
- [x] **5. Dashed-line details:** Decided: per ASME Y14.2, hidden lines start and end with touching dashes at the lines they meet (with the exceptions in Section 2), and center and phantom lines start and end with long dashes.
- [x] **6. Section lines:** Decided: per ASME Y14.2 and Y14.3, use general-purpose 45° section lining and reverse the direction for neighboring parts.
- [x] **7. Proposed SVG values:** Checked on desktop and phone in Phase 4. At phone width the ANSI B sheet made the 0.3 / 0.6 lines faint, so the screen weights were raised to thin `0.5` and thick `1.0`, keeping the 2:1 ratio. Dash lengths and gaps were left unchanged. The game also fills the width and offers pinch-zoom and a tap-to-enlarge view.
- [x] **8. Line precedence:** Decided: per ASME Y14.3, visible lines win over hidden and center lines, hidden lines win over center lines, and cutting-plane lines win over center lines; avoid other overlaps, which the standard does not rank.

### Views

- [x] **9. View orientation (Unit 5):** Decided: per ASME Y14.3 third-angle projection, the front of the part is the side nearest the front view in both the top view and the right side view.
- [x] **10. View spacing and labels:** Decided (Jacob): main views are not labeled; keep the existing spacing values. Section views are labeled per ASME Y14.3.
- [x] **11. Projection symbol:** Decided (Jacob): every print shows the third-angle projection symbol.

### Dimensions and hole callouts

- [x] **12. Units (Units 2 and 7):** Decided: fractional inches throughout.
- [x] **13. Extension line gaps:** Decided: per ASME Y14.5, start extension lines with a short visible gap and extend them past the outer dimension line, with at least 10 mm before the first dimension and 6 mm between parallel dimensions; the exact gap and overhang are rendering values (Section 5).
- [x] **14. Arrowheads and dimension text:** Decided: arrowheads are approximately 3:1 per ASME Y14.2, and dimension text is read from the bottom of the sheet per ASME Y14.5.
- [x] **15. Center lines used as extension lines:** Decided: per ASME Y14.2, a center line may extend out for dimensioning; the game keeps that continuous line tagged as a center line, and per ASME Y14.5 it never serves as a dimension line.
- [x] **16. Hole counts:** Decided (Jacob): as a deliberate exception to ASME Y14.5's `nX` form, matching the textbook, write repeated holes with the diameter first and the count in words after it, such as `⌀1/2, 4 HOLES`. A single hole keeps no count, such as `⌀1/2`.
- [x] **17. Diameter symbol:** Decided: per ASME Y14.5, the diameter symbol goes immediately before the value, as in `⌀1/2`; the build uses the ⌀ character.

### Title block

- [x] **18. Title block fields and position (Unit 7):** Decided (Jacob): use all proposed fields (title, drawn by, date, tolerances, sheet, units, plus material, drawing number, and scale), placed in the lower right.
- [x] **19. Scale on screen:** Decided (Jacob): the scale field shows the drawing's original scale, and questions ask only what that scale means.
- [x] **20. Assembly materials and tolerances:** Decided (Jacob): one material per welded assembly to start; general fractional tolerance of ±1/16 inch.

### Weld symbols

- [x] **21. Groove notation (Units 14 and 16):** Decided: per AWS A2.4, a number without parentheses on the left of a groove symbol is the depth of preparation, and the number in parentheses is the groove weld size (penetration, without reinforcement).
- [x] **22. Groove angle for bevel and J grooves:** Decided: per AWS A2.4, the angle shown is the groove angle, the included angle between the groove faces; for an ordinary single-bevel or J-groove joint it equals the angle of the prepared piece.
- [x] **23. Root opening and groove angle placement:** Decided: per AWS A2.4, the root opening goes inside the groove weld symbol, including square grooves, and the groove angle goes outside it on the same side of the reference line.
- [x] **24. Fillet triangle direction:** Decided: per AWS A2.4, the vertical leg of the fillet triangle is always on the left, wherever the arrow is.
- [x] **25. Contour names:** Decided: per AWS A2.4:2020, use flush for groove welds, flat for fillet welds, convex for an outward curve, and concave for an inward curve; a contour without a finish letter does not restrict the finishing method.
- [x] **26. Finish letters:** Decided (Jacob): leave out P (planishing) and U (unspecified) for now.
- [x] **27. Field weld flag:** Decided: per AWS A2.4, the field weld flag's position above or below the line and its direction do not change its meaning; the game draws it above the line for consistency.
- [x] **28. Weld-all-around:** Decided: per AWS A2.4, weld-all-around means the weld continues around the entire joint, including corners, on the side or sides specified.
- [x] **29. Length, pitch, and no length:** Decided: per AWS A2.4, no length means a continuous weld along the joint, pitch is center-to-center, and opposing triangles mean chain intermittent welds while offset triangles mean staggered ones.

### Topic tags

- [x] **30. Topic tags:** Decided (Jacob): approve the 24 proposed tags as written.

## Sources

- Goodheart-Willcox, *Welding Print Reading*, Units 2, 4, 5, 6, 7, 9, 14, 15, and 16, including the figure "Location of Elements of a Welding Symbol."
- ASME Y14.2-2014, *Line Conventions and Lettering*.
- ASME Y14.3, orthographic and sectional views.
- ASME Y14.5-2018, dimensioning and tolerancing.
- AWS A2.4:2020, *Standard Symbols for Welding, Brazing, and Nondestructive Examination*.
- WisTech Open, *Blueprint Reading*, ["Types of Lines Found on Prints"](https://wtcs.pressbooks.pub/blueprintreading/chapter/interpret-the-types-of-lines-found-on-prints/), for a comparison of line precedence.
