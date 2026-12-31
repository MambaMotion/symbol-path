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

  var els = {
    hud: document.getElementById("hud"),
    scoreValue: document.getElementById("score-value"),
    progressValue: document.getElementById("progress-value"),
    loadStatus: document.getElementById("load-status"),
    play: document.getElementById("play"),
    drawingHost: document.getElementById("drawing-host"),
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

  function showDrawing(path) {
    return loadDrawing(path).then(function (markup) {
      els.drawingHost.replaceChildren(svgFromMarkup(markup));
    });
  }

  function currentQuestion() {
    return state.round[state.index];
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

  function showQuestion() {
    var question = currentQuestion();
    state.answered = false;
    els.feedback.hidden = true;
    els.feedback.replaceChildren();
    els.nextButton.hidden = true;
    els.prompt.textContent = question.prompt;
    updateHud();
    renderChoices(question);
    return showDrawing(question.drawing).then(function () {
      els.prompt.scrollIntoView({ behavior: "smooth", block: "start" });
    });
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
      state.missed.push({
        question: question,
        chosen: choice,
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
    els.nextButton.focus();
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

  function startRound(questions) {
    var pool = questions.filter(function (question) {
      return question.interaction === "multiple-choice";
    });
    var size = Math.min(roundSize, pool.length);
    state = {
      round: shuffle(pool).slice(0, size),
      index: 0,
      score: 0,
      missed: [],
      askedByTopic: {},
      missedByTopic: {},
      answered: false,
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

  function openEnlargeDialog() {
    var svg = els.drawingHost.querySelector("svg");
    if (!svg) {
      return;
    }
    els.enlargeStage.replaceChildren(svg.cloneNode(true));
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
