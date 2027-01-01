# JavaScript

`game.js` runs the Symbol Path practice round.

It loads `questions/bank.json`, draws 10 questions, shows one at a time, and keeps score and missed questions in memory only. Drawings are inlined from `drawings/` so tagged lines can be highlighted. Each question opens on its `focus` area. Game 1 `click-line` questions pick the nearest selectable line under the pointer. Game 2 `identify-line` questions pre-highlight the one line named in `highlight`. Live rounds skip questions whose part is not yet approved in the bank. Click-line questions can also ask for cutting-plane and section lines once a print that contains them is approved.
