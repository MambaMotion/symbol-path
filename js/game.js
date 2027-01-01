(function () {
  "use strict";

  var TOPIC_NAMES = {
    "visible-lines": "Visible lines",
    "hidden-lines": "Hidden lines",
    "center-lines": "Center lines",
    "dimension-lines": "Dimension lines",
    "extension-lines": "Extension lines",
    "leader-lines": "Leader lines",
    "cutting-plane-lines": "Cutting-plane lines",
    "section-lines": "Section lines",
    "break-lines": "Break lines",
    "phantom-lines": "Phantom lines",
    "hole-diameter": "Hole diameters",
    "hole-count": "Number of holes",
    "title-material": "Material in the title block",
    "title-identification": "Drawing information",
    "title-scale": "Drawing scale",
    "title-tolerances": "Tolerances",
    "weld-size": "Weld size",
    "weld-depth-of-bevel": "Depth of bevel",
    "weld-groove-angle": "Groove angle",
    "weld-root-opening": "Root opening",
    "weld-sides": "Arrow side, other side, and both sides",
    "weld-all-around-field": "Weld-all-around and field welds",
    "weld-contour-finish": "Weld contour and finish",
    "weld-length-pitch": "Weld length and pitch",
  };

  var LINE_TYPE_LABELS = {
    visible: "a visible line",
    hidden: "a hidden line",
    center: "a center line",
    dimension: "a dimension line",
    extension: "an extension line",
    leader: "a leader line",
    "cutting-plane": "a cutting-plane line",
    section: "a section line",
  };

  var CLICK_LINE_TYPES = {
    visible: true,
    hidden: true,
    center: true,
    dimension: true,
    extension: true,
    "cutting-plane": true,
    section: true,
  };

  var FULL_SHEET = { x: 0, y: 0, w: 431.8, h: 279.4 };

  var FOCUS_BY_DRAWING = {
    "drawings/mounting-plate.svg": {
      "title-block": { x: 226, y: 200, w: 202, h: 76 },
      "hole-callouts": { x: 28, y: 14, w: 278, h: 148 },
      views: { x: 28, y: 14, w: 350, h: 190 },
      full: FULL_SHEET,
    },
    "drawings/angle-bracket.svg": {
      "title-block": { x: 226, y: 200, w: 202, h: 76 },
      "hole-callouts": { x: 18, y: 10, w: 250, h: 118 },
      views: { x: 8, y: 8, w: 258, h: 224 },
      full: FULL_SHEET,
    },
    "drawings/pipe-flange.svg": {
      "title-block": { x: 226, y: 200, w: 202, h: 76 },
      "hole-callouts": { x: 36, y: 18, w: 250, h: 150 },
      views: { x: 16, y: 16, w: 360, h: 200 },
      full: FULL_SHEET,
    },
    "drawings/locator-block.svg": {
      "title-block": { x: 226, y: 200, w: 202, h: 76 },
      "hole-callouts": { x: 36, y: 8, w: 280, h: 140 },
      views: { x: 28, y: 8, w: 280, h: 196 },
      full: FULL_SHEET,
    },
  };

  var els = {
    hud: document.getElementById("hud"),
    scoreValue: document.getElementById("score-value"),
    progressValue: document.getElementById("progress-value"),
    loadStatus: document.getElementById("load-status"),
    play: document.getElementById("play"),
    drawingHost: document.getElementById("drawing-host"),
    drawingHint: document.getElementById("drawing-hint"),
    prompt: document.getElementById("prompt"),
    choices: document.getElementById("choices"),
    feedback: document.getElementById("feedback"),
    nextButton: document.getElementById("next-button"),
    missedOpen: document.getElementById("missed-open"),
    missedDialog: document.getElementById("missed-dialog"),
    missedDialogBody: document.getElementById("missed-dialog-body"),
    enlargeOpen: document.getElementById("enlarge-open"),
    enlargeClose: document.getElementById("enlarge-close"),
    enlargeDialog: document.getElementById("enlarge-dialog"),
    enlargeStage: document.getElementById("enlarge-stage"),
    fullSheetToggle: document.getElementById("full-sheet-toggle"),
    results: document.getElementById("results"),
    resultsScore: document.getElementById("results-score"),
    focusList: document.getElementById("focus-list"),
    resultsMissed: document.getElementById("results-missed"),
    retryMissed: document.getElementById("retry-missed"),
    playAgain: document.getElementById("play-again"),
  };

  var bank = [];
  var roundSize = 10;
  var drawingCache = {};
  var state = null;

  function shuffle(list) {
    var copy = list.slice();
    for (var i = copy.length - 1; i > 0; i -= 1) {
      var j = Math.floor(Math.random() * (i + 1));
      var tmp = copy[i];
      copy[i] = copy[j];
      copy[j] = tmp;
    }
    return copy;
  }

  function topicName(tag) {
    return TOPIC_NAMES[tag] || tag;
  }

  function setStatus(message) {
    els.loadStatus.hidden = !message;
    els.loadStatus.textContent = message || "";
  }

  function loadDrawing(path) {
    if (drawingCache[path]) {
      return Promise.resolve(drawingCache[path]);
    }
    return fetch(path)
      .then(function (response) {
        if (!response.ok) {
          throw new Error("Could not load " + path);
        }
        return response.text();
      })
      .then(function (markup) {
        drawingCache[path] = markup;
        return markup;
      });
  }

  function svgFromMarkup(markup) {
    var parsed = new DOMParser().parseFromString(markup, "image/svg+xml");
    var svg = parsed.documentElement;
    if (!svg || svg.nodeName.toLowerCase() !== "svg") {
      throw new Error("Drawing file is not an SVG.");
    }
    svg.removeAttribute("width");
    svg.removeAttribute("height");
    svg.setAttribute("aria-hidden", "true");
    return document.importNode(svg, true);
  }

  function currentQuestion() {
    return state.round[state.index];
  }

  function focusRegion(question) {
    if (!question || state.showFullSheet) {
      return FULL_SHEET;
    }
    var regions =
      FOCUS_BY_DRAWING[question.drawing] ||
      FOCUS_BY_DRAWING["drawings/mounting-plate.svg"];
    return regions[question.focus] || regions.views;
  }

  function applyFocus(svg, question) {
    var region = focusRegion(question);
    svg.setAttribute(
      "viewBox",
      region.x + " " + region.y + " " + region.w + " " + region.h
    );
  }

  function updateFullSheetButton() {
    if (!els.fullSheetToggle) {
      return;
    }
    els.fullSheetToggle.textContent = state && state.showFullSheet
      ? "Show question area"
      : "Show full sheet";
  }

  function updateDrawingHint(question) {
    if (!els.drawingHint) {
      return;
    }
    if (question && question.interaction === "click-line") {
      els.drawingHint.textContent =
        "Hover or press a line to highlight it, then click to answer. Show full sheet if you need the rest of the print.";
    } else if (question && question.interaction === "identify-line") {
      els.drawingHint.textContent =
        "One line is highlighted. Name its type. Show full sheet if you need the rest of the print.";
    } else {
      els.drawingHint.textContent =
        "The print opens on the part this question asks about. Show full sheet to see the whole drawing.";
    }
  }

  function updateHud() {
    els.scoreValue.textContent = String(state.score);
    els.progressValue.textContent = state.index + 1 + " of " + state.round.length;
  }

  function renderMissedCards(target, missed) {
    target.replaceChildren();
    if (!missed.length) {
      var empty = document.createElement("p");
      empty.className = "empty-note";
      empty.textContent = "No missed questions yet.";
      target.appendChild(empty);
      return;
    }
    missed.forEach(function (item, index) {
      var card = document.createElement("article");
      card.className = "missed-card";
      var prompt = document.createElement("p");
      prompt.textContent = index + 1 + ". " + item.question.prompt;
      var answer = document.createElement("p");
      answer.textContent = "Correct answer: " + item.question.answer;
      var explanation = document.createElement("p");
      explanation.textContent = item.question.explanation;
      card.appendChild(prompt);
      card.appendChild(answer);
      card.appendChild(explanation);
      target.appendChild(card);
    });
  }

  function renderChoices(question) {
    els.choices.replaceChildren();
    if (
      question.interaction !== "multiple-choice" &&
      question.interaction !== "identify-line"
    ) {
      els.choices.hidden = true;
      return;
    }
    els.choices.hidden = false;
    shuffle(question.choices).forEach(function (choice) {
      var button = document.createElement("button");
      button.type = "button";
      button.className = "choice";
      button.textContent = choice;
      button.addEventListener("click", function () {
        answerQuestion(choice, button);
      });
      els.choices.appendChild(button);
    });
  }

  function isSelectableLine(el) {
    if (!el || !el.getAttribute) {
      return false;
    }
    var type = el.getAttribute("data-line-type");
    if (!CLICK_LINE_TYPES[type]) {
      return false;
    }
    if (el.getAttribute("data-feature") === "hole") {
      return false;
    }
    var tag = el.tagName.toLowerCase();
    return tag === "line" || tag === "polygon" || tag === "polyline";
  }

  function selectableLines(svg) {
    return Array.prototype.filter.call(
      svg.querySelectorAll("[data-line-type]"),
      isSelectableLine
    );
  }

  function distToSegment(px, py, x1, y1, x2, y2) {
    var dx = x2 - x1;
    var dy = y2 - y1;
    var len2 = dx * dx + dy * dy;
    if (len2 === 0) {
      return Math.hypot(px - x1, py - y1);
    }
    var t = ((px - x1) * dx + (py - y1) * dy) / len2;
    t = Math.max(0, Math.min(1, t));
    return Math.hypot(px - (x1 + t * dx), py - (y1 + t * dy));
  }

  function parsePoints(points) {
    return (points || "")
      .trim()
      .split(/[\s,]+/)
      .map(Number)
      .reduce(function (pairs, value, index, list) {
        if (index % 2 === 0 && index + 1 < list.length) {
          pairs.push([value, list[index + 1]]);
        }
        return pairs;
      }, []);
  }

  function pointInPolygon(px, py, points) {
    var inside = false;
    for (var i = 0, j = points.length - 1; i < points.length; j = i, i += 1) {
      var xi = points[i][0];
      var yi = points[i][1];
      var xj = points[j][0];
      var yj = points[j][1];
      var intersect =
        yi > py !== yj > py &&
        px < ((xj - xi) * (py - yi)) / (yj - yi + 0.0) + xi;
      if (intersect) {
        inside = !inside;
      }
    }
    return inside;
  }

  function distToPolygon(px, py, points) {
    if (points.length < 2) {
      return Infinity;
    }
    if (pointInPolygon(px, py, points)) {
      return 0;
    }
    var best = Infinity;
    for (var i = 0; i < points.length; i += 1) {
      var a = points[i];
      var b = points[(i + 1) % points.length];
      best = Math.min(best, distToSegment(px, py, a[0], a[1], b[0], b[1]));
    }
    return best;
  }

  function distToElement(el, px, py) {
    var tag = el.tagName.toLowerCase();
    if (tag === "line") {
      return distToSegment(
        px,
        py,
        Number(el.getAttribute("x1")),
        Number(el.getAttribute("y1")),
        Number(el.getAttribute("x2")),
        Number(el.getAttribute("y2"))
      );
    }
    if (tag === "polygon" || tag === "polyline") {
      return distToPolygon(px, py, parsePoints(el.getAttribute("points")));
    }
    return Infinity;
  }

  function clientToSvg(svg, clientX, clientY) {
    var ctm = svg.getScreenCTM();
    if (!ctm) {
      return null;
    }
    var point = svg.createSVGPoint();
    point.x = clientX;
    point.y = clientY;
    return point.matrixTransform(ctm.inverse());
  }

  function hitTolerance(svg, pointerType) {
    var pixels = pointerType === "touch" || pointerType === "pen" ? 24 : 12;
    var ctm = svg.getScreenCTM();
    var scale = ctm ? Math.hypot(ctm.a, ctm.b) : 1;
    return pixels / (scale || 1);
  }

  function nearestLine(svg, clientX, clientY, pointerType) {
    var point = clientToSvg(svg, clientX, clientY);
    if (!point) {
      return null;
    }
    var limit = hitTolerance(svg, pointerType);
    var best = null;
    var bestDist = Infinity;
    selectableLines(svg).forEach(function (el) {
      var dist = distToElement(el, point.x, point.y);
      if (dist < bestDist) {
        bestDist = dist;
        best = el;
      }
    });
    if (!best || bestDist > limit) {
      return null;
    }
    return best;
  }

  function clearHighlight(svg) {
    if (!svg) {
      return;
    }
    svg.querySelectorAll(".line-halo").forEach(function (halo) {
      halo.remove();
    });
    svg.querySelectorAll(".is-line-hot").forEach(function (el) {
      el.classList.remove("is-line-hot");
      if (el.hasAttribute("data-orig-stroke")) {
        el.setAttribute("stroke", el.getAttribute("data-orig-stroke"));
        el.removeAttribute("data-orig-stroke");
      }
      if (el.hasAttribute("data-orig-fill")) {
        el.setAttribute("fill", el.getAttribute("data-orig-fill"));
        el.removeAttribute("data-orig-fill");
      }
    });
  }

  function highlightElement(svg, el) {
    if (!el) {
      return;
    }
    var halo = el.cloneNode(true);
    halo.removeAttribute("id");
    halo.setAttribute("class", "line-halo");
    halo.setAttribute("pointer-events", "none");
    halo.removeAttribute("data-line-type");
    halo.removeAttribute("data-feature");
    var tag = el.tagName.toLowerCase();
    if (tag === "polygon") {
      halo.setAttribute("fill", "#f0b429");
      halo.setAttribute("stroke", "#f0b429");
      halo.setAttribute("stroke-width", "1.6");
      halo.setAttribute("opacity", "0.55");
    } else {
      var width = Number(el.getAttribute("stroke-width") || "1");
      halo.setAttribute("stroke", "#f0b429");
      halo.setAttribute("stroke-width", String(width + 2.8));
      halo.setAttribute("opacity", "0.62");
      halo.setAttribute("fill", "none");
    }
    el.parentNode.insertBefore(halo, el);
    el.classList.add("is-line-hot");
    if (tag === "polygon") {
      el.setAttribute("data-orig-fill", el.getAttribute("fill") || "#111");
      el.setAttribute("fill", "#ffbf1a");
    } else {
      el.setAttribute("data-orig-stroke", el.getAttribute("stroke") || "#111");
      el.setAttribute("stroke", "#ffbf1a");
    }
  }

  function highlightLine(svg, el) {
    clearHighlight(svg);
    highlightElement(svg, el);
  }

  function highlightLines(svg, elements) {
    clearHighlight(svg);
    elements.forEach(function (el) {
      highlightElement(svg, el);
    });
  }

  function isHighlightableLine(el) {
    if (!el || !el.getAttribute) {
      return false;
    }
    if (el.getAttribute("data-feature") === "hole") {
      return false;
    }
    var tag = el.tagName.toLowerCase();
    return tag === "line" || tag === "polygon" || tag === "polyline" || tag === "path";
  }

  function identifyTargets(svg, question) {
    if (!svg || !question || !question.highlight) {
      return [];
    }
    return Array.prototype.filter.call(
      svg.querySelectorAll(question.highlight),
      isHighlightableLine
    );
  }

  function applyIdentifyHighlight(svg, question) {
    highlightLines(svg, identifyTargets(svg, question));
  }

  function longestLineOfType(svg, type) {
    var best = null;
    var bestLen = -1;
    selectableLines(svg).forEach(function (el) {
      if (el.getAttribute("data-line-type") !== type) {
        return;
      }
      if (el.tagName.toLowerCase() !== "line") {
        return;
      }
      var len = Math.hypot(
        Number(el.getAttribute("x2")) - Number(el.getAttribute("x1")),
        Number(el.getAttribute("y2")) - Number(el.getAttribute("y1"))
      );
      if (len > bestLen) {
        bestLen = len;
        best = el;
      }
    });
    return best;
  }

  function eachLiveSvg(callback) {
    var hostSvg = els.drawingHost.querySelector("svg");
    if (hostSvg) {
      callback(hostSvg);
    }
    var enlargeSvg = els.enlargeStage.querySelector("svg");
    if (enlargeSvg) {
      callback(enlargeSvg);
    }
  }

  function attachLinePicker(svg) {
    var pointer = {
      id: null,
      startX: 0,
      startY: 0,
      moved: false,
      type: "mouse",
    };

    svg.addEventListener("pointermove", function (event) {
      if (!state || state.answered || currentQuestion().interaction !== "click-line") {
        return;
      }
      if (event.pointerType === "mouse") {
        highlightLine(svg, nearestLine(svg, event.clientX, event.clientY, "mouse"));
        return;
      }
      if (pointer.id === event.pointerId) {
        var dist = Math.hypot(event.clientX - pointer.startX, event.clientY - pointer.startY);
        if (dist > 14) {
          pointer.moved = true;
          clearHighlight(svg);
        } else {
          highlightLine(
            svg,
            nearestLine(svg, event.clientX, event.clientY, event.pointerType)
          );
        }
      }
    });

    svg.addEventListener("pointerleave", function (event) {
      if (event.pointerType === "mouse" && state && !state.answered) {
        clearHighlight(svg);
      }
    });

    svg.addEventListener("pointerdown", function (event) {
      if (!state || state.answered || currentQuestion().interaction !== "click-line") {
        return;
      }
      if (event.pointerType === "mouse" && event.button !== 0) {
        return;
      }
      pointer.id = event.pointerId;
      pointer.startX = event.clientX;
      pointer.startY = event.clientY;
      pointer.moved = false;
      pointer.type = event.pointerType;
      highlightLine(
        svg,
        nearestLine(svg, event.clientX, event.clientY, event.pointerType)
      );
    });

    svg.addEventListener("pointerup", function (event) {
      if (!state || currentQuestion().interaction !== "click-line") {
        return;
      }
      if (pointer.id !== event.pointerId) {
        return;
      }
      var moved = pointer.moved;
      pointer.id = null;
      if (state.answered || moved) {
        if (!state.answered) {
          clearHighlight(svg);
        }
        return;
      }
      var line = nearestLine(svg, event.clientX, event.clientY, event.pointerType);
      if (!line) {
        clearHighlight(svg);
        return;
      }
      answerClickLine(line.getAttribute("data-line-type"), line, svg);
    });

    svg.addEventListener("pointercancel", function () {
      pointer.id = null;
      if (state && !state.answered) {
        clearHighlight(svg);
      }
    });
  }

  function prepareSvg(svg, question, interactive) {
    applyFocus(svg, question);
    clearHighlight(svg);
    if (interactive && question.interaction === "click-line") {
      svg.classList.add("is-click-line");
      attachLinePicker(svg);
    } else {
      svg.classList.remove("is-click-line");
    }
    if (question.interaction === "identify-line") {
      applyIdentifyHighlight(svg, question);
    }
  }

  function showDrawing(question) {
    return loadDrawing(question.drawing).then(function (markup) {
      var svg = svgFromMarkup(markup);
      prepareSvg(svg, question, true);
      els.drawingHost.replaceChildren(svg);
      els.drawingHost.classList.toggle(
        "is-clickable",
        question.interaction === "click-line"
      );
      updateDrawingHint(question);
      updateFullSheetButton();
    });
  }

  function showQuestion() {
    var question = currentQuestion();
    state.answered = false;
    state.showFullSheet = false;
    els.feedback.hidden = true;
    els.feedback.replaceChildren();
    els.nextButton.hidden = true;
    els.prompt.textContent = question.prompt;
    updateHud();
    renderChoices(question);
    return showDrawing(question).then(function () {
      els.drawingHost.scrollIntoView({ behavior: "smooth", block: "start" });
    });
  }

  function finishAnswer(correct, chosenLabel) {
    var question = currentQuestion();
    if (!correct) {
      state.missed.push({
        question: question,
        chosen: chosenLabel,
      });
    } else {
      state.score += 1;
    }
    state.askedByTopic[question.topic] = (state.askedByTopic[question.topic] || 0) + 1;
    if (!correct) {
      state.missedByTopic[question.topic] = (state.missedByTopic[question.topic] || 0) + 1;
    }

    els.feedback.hidden = false;
    els.feedback.className = "feedback " + (correct ? "is-correct" : "is-wrong");
    els.feedback.replaceChildren();
    var result = document.createElement("p");
    result.textContent = correct ? "Correct." : "Correct answer: " + question.answer;
    els.feedback.appendChild(result);
    if (!correct) {
      var explanation = document.createElement("p");
      explanation.textContent = question.explanation;
      els.feedback.appendChild(explanation);
    }
    updateHud();
    els.nextButton.hidden = false;
    els.nextButton.focus({ preventScroll: true });
  }

  function answerQuestion(choice, button) {
    if (state.answered) {
      return;
    }
    state.answered = true;
    var question = currentQuestion();
    var correct = choice === question.answer;
    var buttons = els.choices.querySelectorAll(".choice");
    buttons.forEach(function (choiceButton) {
      choiceButton.disabled = true;
      if (choiceButton.textContent === question.answer) {
        choiceButton.classList.add("is-correct");
      }
    });
    if (!correct) {
      button.classList.add("is-wrong");
    }
    finishAnswer(correct, choice);
  }

  function answerClickLine(lineType, line, svg) {
    if (state.answered) {
      return;
    }
    state.answered = true;
    var question = currentQuestion();
    var correct = lineType === question.targetLineType;
    var chosenLabel = LINE_TYPE_LABELS[lineType] || lineType;
    eachLiveSvg(function (liveSvg) {
      if (correct) {
        var match =
          liveSvg === svg
            ? line
            : longestLineOfType(liveSvg, question.targetLineType);
        highlightLine(liveSvg, match);
      } else {
        highlightLine(liveSvg, longestLineOfType(liveSvg, question.targetLineType));
      }
    });
    finishAnswer(correct, chosenLabel);
  }

  function topicSummary() {
    return Object.keys(state.askedByTopic)
      .sort()
      .map(function (tag) {
        var asked = state.askedByTopic[tag];
        var missed = state.missedByTopic[tag] || 0;
        return {
          tag: tag,
          asked: asked,
          missed: missed,
        };
      });
  }

  function showResults() {
    els.play.hidden = true;
    els.results.hidden = false;
    els.hud.hidden = true;
    els.resultsScore.textContent =
      "You scored " + state.score + " out of " + state.round.length + ".";

    els.focusList.replaceChildren();
    var summaries = topicSummary();
    var focusItems = summaries.filter(function (item) {
      return item.missed > 0;
    });
    if (!focusItems.length) {
      var perfect = document.createElement("li");
      perfect.textContent = "You answered every question in this round correctly.";
      els.focusList.appendChild(perfect);
    } else {
      focusItems.forEach(function (item) {
        var li = document.createElement("li");
        var noun = item.asked === 1 ? "question" : "questions";
        li.textContent =
          "You missed " +
          item.missed +
          " of " +
          item.asked +
          " " +
          topicName(item.tag) +
          " " +
          noun +
          ".";
        els.focusList.appendChild(li);
      });
    }

    renderMissedCards(els.resultsMissed, state.missed);
    els.retryMissed.hidden = state.missed.length === 0;
    els.results.scrollIntoView({ behavior: "smooth", block: "start" });
  }

  function partIsApproved(question) {
    if (!question.part) {
      return true;
    }
    var parts = bank.parts || {};
    var info = parts[question.part];
    // A part stays out of live rounds until the owner sets approved to true.
    if (!info) {
      return true;
    }
    return info.approved !== false;
  }

  function playableQuestions(questions) {
    return questions.filter(function (question) {
      return (
        partIsApproved(question) &&
        (question.interaction === "multiple-choice" ||
          question.interaction === "click-line" ||
          question.interaction === "identify-line")
      );
    });
  }

  function startRound(questions) {
    var pool = playableQuestions(questions);
    var size = Math.min(roundSize, pool.length);
    state = {
      round: shuffle(pool).slice(0, size),
      index: 0,
      score: 0,
      missed: [],
      askedByTopic: {},
      missedByTopic: {},
      answered: false,
      showFullSheet: false,
    };
    els.results.hidden = true;
    els.play.hidden = false;
    els.hud.hidden = false;
    setStatus("");
    return showQuestion();
  }

  function startMissedRound() {
    var missedQuestions = state.missed.map(function (item) {
      return item.question;
    });
    roundSize = missedQuestions.length;
    return startRound(missedQuestions).then(function () {
      roundSize = bank.roundSize;
    });
  }

  function goNext() {
    if (!state.answered) {
      return;
    }
    if (state.index >= state.round.length - 1) {
      showResults();
      return;
    }
    state.index += 1;
    showQuestion();
  }

  function openMissedDialog() {
    renderMissedCards(els.missedDialogBody, state ? state.missed : []);
    if (typeof els.missedDialog.showModal === "function") {
      els.missedDialog.showModal();
    }
  }

  function refreshFramedDrawings() {
    var question = currentQuestion();
    eachLiveSvg(function (svg) {
      applyFocus(svg, question);
      if (question.interaction === "identify-line") {
        applyIdentifyHighlight(svg, question);
      }
    });
    updateFullSheetButton();
  }

  function openEnlargeDialog() {
    var svg = els.drawingHost.querySelector("svg");
    if (!svg) {
      return;
    }
    var clone = svg.cloneNode(true);
    clone.querySelectorAll(".line-halo").forEach(function (halo) {
      halo.remove();
    });
    prepareSvg(clone, currentQuestion(), true);
    els.enlargeStage.replaceChildren(clone);
    if (typeof els.enlargeDialog.showModal === "function") {
      els.enlargeDialog.showModal();
    }
  }

  els.nextButton.addEventListener("click", goNext);
  els.missedOpen.addEventListener("click", openMissedDialog);
  els.enlargeOpen.addEventListener("click", openEnlargeDialog);
  els.enlargeClose.addEventListener("click", function () {
    els.enlargeDialog.close();
  });
  els.fullSheetToggle.addEventListener("click", function () {
    if (!state) {
      return;
    }
    state.showFullSheet = !state.showFullSheet;
    refreshFramedDrawings();
  });
  els.retryMissed.addEventListener("click", function () {
    startMissedRound();
  });
  els.playAgain.addEventListener("click", function () {
    roundSize = bank.roundSize;
    startRound(bank.questions);
  });

  fetch("questions/bank.json")
    .then(function (response) {
      if (!response.ok) {
        throw new Error("Could not load the question bank.");
      }
      return response.json();
    })
    .then(function (data) {
      bank = data;
      roundSize = data.roundSize || 10;
      return startRound(data.questions || []);
    })
    .catch(function (error) {
      setStatus(error.message || "The game could not start.");
    });
})();
