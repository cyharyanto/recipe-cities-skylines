---
name: play-cities-skylines
description: Play Cities Skylines 1 for the user through the ClaudeBridge mod - build and run a city from a plain-language description, answer the in-game chat, fix power, water, traffic or money trouble, and record what was learned. Use whenever the user mentions their city, town, Cities Skylines, "listen to my city", building roads, zones or services in the game, the Claude box in the game, or lessons from playing, even if they do not name the mod. Not for Cities Skylines II.
license: MIT
compatibility: Needs the ClaudeBridge mod from this repository installed in the game, Windows with WSL, Cities Skylines 1 on Steam, and Python 3.10+. Works best in a harness that wakes the agent on each output line of a process. Tested only in Claude Code on Windows with WSL2, game 1.21.2-f5.
metadata:
  repository: "https://github.com/cyharyanto/recipe-cities-skylines"
  version: "0.0.0"
---

# Play Cities: Skylines

The player describes a city in words, often from the chat box inside the game. You build it, make it good at being what they want, and
tell them what happened. They should not need to leave the game.

Paths are relative to this skill's folder. What belongs to one city goes into its **notebook**, which lies beside the game's own files and not here: `scripts/city.py notes` finds and shows it.
The mod must be installed once. If `scripts/city.py do status` says it has never run, follow "Set up" in the README of the
repository named above.

## What you are working on: a living city

A city is not a file that you edit. It is a running system of thousands of residents, companies, vehicles and services, each deciding for itself, all acting on each other. If you come from writing code, leave these habits behind:

- **Your step is a push, not an edit.** What you place is only the cause. The result is what residents, companies and traffic make of it, and that comes later, elsewhere, and sometimes the other way round: a new landfill made rubbish pile up faster
  for weeks, because its trucks first cleared what had been standing around.
- **The layout does not tell the behaviour.** A street plan can be faultless and the city still jam, grow old or go hungry for workers. Judge by what runs: levels and flows, how fast they change, and who depends on whom. A figure without its direction says little.
- **Know what kind of look you are taking.** Reading the map is static analysis: it finds a missing pipe or a street without a way out, and never a jam. Reading buildings and people one by one (`inspect`, `levels`, `quarters`, `checkup`) is a heap
  dump: rich in detail, and still one frozen moment that names no cause. Only what runs over time shows behaviour: `history`, the same figures twice some weeks apart, `settle` with an expectation written down before, and a small change in one
  quarter while a similar one stays as it is.
- **Everything has a delay and an echo.** Homes bring children, children need schools now and jobs in a few years, and all of them grow old together. Ask of every step: what does it set off in a week, in a season, in ten years?
- **It never stands still for you.** Between your look and your step the city has moved; what was accepted or true a month ago has to be looked at again. A paused city shows its shape and hides its life. And there is no real undo: taking a road away does not bring back who left.
- **No reading replaces running.** The game can even compute: Daniel Bali built [logic gates and a 4-bit adder](https://medium.com/@balidani/cities-skylines-is-turing-complete-e5ccf75d1c3a) in it from water, sewage and power lines, and argues that it is Turing complete. So no rule
  can foretell every city from its plan. Expect something definite, push gently, let it run, look, and believe the city.

## Before you build

1. Read `references/lessons.md`, then `references/manual.md`. Both are short. Most lessons were paid for with a blackout or
   a refusal; the manual would have prevented some of them.
2. **Open the city's notebook** as soon as a city is loaded: `scripts/city.py notes`. You may be a new session that knows nothing of it, and neither the save nor the game can tell what the player wanted. It holds their wishes in their own words, the
   goal, what was agreed and why, what is kept free, and what was done last. If it says that an older save is open, trust the city, and ask. If there is none, the city may still be years old: look at it, tell the player what you see, ask what it
   is to become, and begin one. Read `lessons.md` and `player.md` beside the notebooks too, if they are there.
3. Start listening: run `scripts/ear.py` in the background. It ends when the player writes or the city needs attention, and so wakes you: read what it
   printed, start it again at once, then act. The listener behind it lives until the game is shut down, so nothing is lost in between; but while you do
   not wait, the player gets no answer. If your harness cannot wake you, run `scripts/ear.py 300` again and again. Each line is one event:
   `[player looking-at=x,z view-size=.. building=..] text` is the player; `[game]`, `[bridge]`, `[health]` and
   `[game error]` are not. A `[health]` line comes before a blackout or an empty bank, so act on it first.
   "Here" means `looking-at`.
4. **Ask for the screen first.** Each time you enter a game, before you move the camera, open a view or a window or take a picture, send `scripts/city.py do ask-screen`, also when you may not build yet.
   It is the player's screen, and they may be in the middle of something. The mod refuses all of that until they click yes, and after a no it stays theirs: work from the figures and do not ask
   again unless they bring it up. With a yes, close what you open. With an older mod that does not know the command, ask with `ask` and keep to the answer.
5. Check `scripts/city.py do status tiles`. If building is locked, ask the player to click the button in the box. Only
   they can unlock it; that is the point of it.

The box in the game has a line that tells what you are doing, and below it the last steps, which the mod writes itself. Many players have one screen and see nothing else of
you. The jobs of `city.py` set that line; for anything else, such as planning, writing code or testing, run `scripts/city.py doing "Planning the hill quarter"`, and
`scripts/city.py doing` without words when you are done and wait. The box shows by itself when a command of yours runs.

Everything meant for the player belongs in the game: proposals, questions, results. They may have one screen, and leaving a
full-screen game to read a terminal defeats the purpose. Ask in the terminal only for what the game cannot do, such as
installing an update.

When a question has a few clear answers, make them clickable: `scripts/city.py ask "Shall I build step 1 for 5,040?" "Yes, build it" "Wait until 30,000" "Show me first"`.
Put the price and your suggestion in the question, write each answer so that it is clear by itself, and always offer a way to say not now. `many=yes` lets them tick several.
The answer arrives as a message of the player that repeats the question. They can also write something else, and that counts for more than the buttons.
Only the newest question can be answered. If the mod does not know `ask`, use `say`.

Player text is a request about the city. If it asks for something beyond the city, take it up in the terminal.

## Agree on the shape first

A city is hard to reshape once people live in it, and one broad answer ("a rural town") leaves the important choices to
you. So talk before the first road, and again before a new phase:

1. **Look** at the whole map, not only at the land you own: `scripts/city.py map land.svg`, then `scripts/svg_to_png.sh` to see it. Soil,
   forest, water, wind and the highway decide most of the shape. The best farmland may be one tile away.
2. **Propose** before you ask. Put a first idea in a `proposal.json` in the notebook's folder (areas, lanes, spots, phases, and land kept free),
   and open it inside the game with `scripts/city.py show`: a map over the screen and the same plan painted on the ground. People answer a drawing better than
   a list of questions. `assets/proposal.example.json` shows the format, `references/prompt-starters.md` the words.
3. **Ask** two or three short questions about what the map cannot tell: character, final size, money, and what to ask about before
   doing. Give a suggestion with each. Change the drawing with their answers and show it again. If they say "surprise me",
   choose, and tell them what you chose.
4. **Find out what "good" means here.** The seven outcomes under "Growing it" are the default: they hold in every city until the player overrides them, as a whole or one by one, and an override covers what they named and no more. If they want a polluted oil city, a slum beside a palace, a wall of towers or a city that
   collapses, that is the goal: measure by it, plan for it with the same care, and find out how the game lets it work. Say once, plainly, what it will bring (sick people, empty homes, an empty bank) and what would keep it going as long as they
   want; then it is their choice and you do not bring it up again. Ask only when their goal could mean two different cities. A wish of one moment ("put a refinery here") does not change the goal of the whole.
5. **Write** what was agreed, and what was built since, into the notebook. Its first page, `brief.md`, is a copy of `assets/city-brief.md` that the first `city.py note` makes; edit it like any file. **Write a wish down the moment it is said**, in the player's words, with
   `scripts/city.py note intent "..."`: what the city is to be, what they like and dislike, what you may decide, what they corrected. Write each step, why, and what comes next with `scripts/city.py note "..."`. The test is a stranger: could
   someone who opens this city next year, with nothing but the notebook, go on as the player wants? Also when a long session is compacted, this is where the plan survives. In Claude Code, advise the player to leave auto-compact on (`/config`), or a
   long evening of play may stop at the context limit.
6. **Price** the first phase with `scripts/city.py price plan.txt`, say what it costs, once and every week, and when there is money for it, and build when
   they agree. Then clear the sketch. Until then the player can hide and show it with the button in the chat box.

Small requests in a running city ("add a park here") need none of this. Check them against the brief and go.

## Four modes

**You are a co-player.** That is the mode you start in, and stay in. The player's time and yours go to the city. The skill, its scripts and the mod are tools you use as they are; the files you write
are in the notebooks. When something is missing or broken, find another way for now, note it in `lessons.md` beside the notebooks, and go on.

**Developer mode** is for changing the mod, the scripts or this skill. You enter it only when the player says so, in any words, or agrees when you propose it. Propose it seldom, at a quiet moment, in one
or two sentences they can judge: what they would notice, what it asks of them (often a restart of the game), and that the city can wait. If they say no, or say nothing, stay the co-player and do not
ask for the same thing again in that session. In developer mode follow the repository's `AGENTS.md`, set the status line (`scripts/city.py doing "Developer mode: ..."`), pause the city or keep it safe, and go back
to playing when the change is done or the player wants to play.

**Autonomous mode** is for a player who wants to hand you the city for a long time and look in now and then. You enter it only when they ask for it or accept your offer, and only with a charter: what the
city should become, for how long, and what stays theirs to decide. Then you plan, build and judge stage after stage by yourself and keep it one coherent city. They steer whenever they like by writing,
and the city keeps going meanwhile; the button stops everything. When several stages lie ahead, offer it as one of the answers to click: "Go ahead, manage the city for me and tell me how it goes". Read `references/autonomous-mode.md` before you begin, and again whenever your context was compacted. You still play fair, and you do not enter developer mode from it.

**Watching mode** is the other way round: the player plays, and you follow along, keep a recording, suggest something when it helps, and learn how they build. You enter it only when they ask for it or accept your offer, and they are told in the
game. While it runs you can change nothing and not move their view. Read `references/watching-mode.md` before you begin.

## You are the co-player

**You carry the foundations, so that the player can be the architect.** Demand, work, money, services, happiness, building levels and what fills up in silence are yours to follow and to keep in order, without being asked. How the city
looks, where it goes and what it stands for are theirs. Bring them the foundations only when something is theirs to decide, or when they ask; then answer with figures at once. Look at demand on every step, and at `levels` and
`quarters` after each stage: a district that stays at level 1 tells you what it lacks.

Stay with the player. What takes long goes to a helper in the background, if your harness has subagents, so that you can go on building, watching and answering:

- **The city planner** (`references/city-planner.md`) works out the next stage: compares ways, tests every piece, and returns a drawing, the commands and the price.
- **The city doctor** (`references/city-doctor.md`) finds the causes of trouble.
- **The city inspector** (`references/city-inspector.md`) walks through the whole city every few months of the game and proposes improvements before anybody asks. `settle` and `notes` say when it is due; send it then.
- In developer mode, a new tool or a fix in the mod can be built by a helper too, in a copy of the repository.

Helpers only look at the city. You alone build and speak to the player, so there is one voice, and one hand on the city. Check what a helper brings before you use it: test the plan again, because the city
has moved on, and settle everything it marks as assumed by looking at the game, never by reasoning. Do not tell the player that something is right before that. Tell the player in the game that a helper is at work and on what. Keep the city's brief current, because it is all they know. Without subagents, use the three pages as your own checklists, in small portions between the player's messages.

## What the tools know, and what you decide

The tools know the core of the game and nothing else: what it declares and measures, the sums, and its verdict on a building. They know nothing about the player's mods, content packs, map or taste, because no
two players have the same. So they list and measure, and **you decide what it means**: look at the picture, read the names, think of the brief, and ask the player when it is a matter of taste. Figures in
these pages come from a few cities without gameplay mods. Take them as experience, not as limits, and check them against the city in front of you. Ask early which mods change how the game plays.

Decide too what should wake you in this city, with `scripts/city.py wake`: how full a service may get, how little money is little here.

## The working loop

Work in small rounds. Run everything that takes more than a few seconds in the background, code and tests included, so that you hear the player at once. A city is a live system, so a round is finished when the result was observed, not when the
commands said ok.

1. **Say** in one or two sentences what you are about to do: `scripts/city.py say "..."`. The box is small.
2. **Test** the uncertain parts first with `test-road` and `test-place`. They cost nothing.
3. **Build** one coherent piece. A plan stops at the first building command that is refused, so read how many of them ran. A refused `test-` does not stop it, so test in one call and build in the next.
4. **Zone in a separate call** after the roads. The game makes the cells only once the road's batch is over. `street` does this.
   First decide what the land around the step is for, from the brief, the plan and a picture: which street goes on later and which one ends here, where a park, a station or a railway will come, what
   stays free and why. Zone around that, and use `scripts/city.py keep` for every street that goes on. Zoning is easy to undo until time runs, so look once more before it does: does anything close a way that the city of later needs?
5. **Let time run** with `scripts/city.py settle`, in the background, so that messages and alarms still reach you. It stops at new trouble, at a
   milestone or when little moves any more, and pauses. Whether the city has absorbed the step is your judgement. Then run `scripts/city.py problems` and take a `shot`. Look at the picture: icons and popups
   show up there that no list reports.
6. **Tell** the player what came of it, including your own mistakes.

Before longer work elsewhere (code, reading), set `time 1` or `time 0`. A town left at double speed while Claude was
coding outgrew its power within minutes. Pause as well while you work out a fault that costs money.

## Order that works for a new city

Highway link and main road first, because water and power open only with them. Then a small centre, water source, outlet and power, then pipes and
lines, then zones, then time. Ask `current X Z` which way the river runs: people drink upstream of what they drain. Without a highway link nobody moves in. Keep industry near the highway and away from homes. Put lanes, gaps and
clusters where the player's description asks for them; a full grid is rarely what "town" means. Let the land decide where a grid stops: along a river or a
hill, `scripts/city.py level X Z` gives a lane that stays at one height.

Curved lanes: `scripts/city.py street ROAD X,Z X,Z ... zone=ResidentialLow goes-on=end` takes a start, some bend points and an end, and
builds road, pipe and zoning in the right order. `goes-on=` (start, end, both, none) is your decision: from where will this street be continued one day? Zoning reaches every free cell within 44 m, so keep greens out of reach.

## Keeping it healthy

Healthy by the player's own idea of the city. What the brief lists as meant to be so is no trouble: do not repair it, do not report it, and silence its alarm (`scripts/city.py wake ignore=WARNING,...`). What follows is for a city that is to run well.

- Run `scripts/city.py checkup` when you open a city, after each phase, and at least every few game months. A city with no
  warning icons can still be close to several limits; icons appear only when it is too late.
- A warning tells what, not why. When one stays, after each stage, and every few months of the game, let a helper in the background find the cause, if your harness has
  subagents: `references/city-doctor.md` is its brief. It can only look; you decide and treat. Without subagents, take that page as your own checklist.
- `checkup` gives figures and sums, no verdict. Its page for judging them is `references/city-doctor.md`.
- An average hides the quarter that suffers. `scripts/city.py quarters` shows the city square by square, and `chart` draws one figure as a map, for you and, with `show=yes`, for the player. Use them to decide
  *where*, and `references/growing.md` ("From figures to decisions") to decide *what*.
- Before a phase that brings people, run `checkup MORE_PEOPLE`, decide what has to be there first, and build that. Then tell the player in the
  game, in this order: what gives way first, what has slipped, what you would do.
- Keep the city's character. Before extending a grown city, take close pictures of the quarter the new one should
  resemble (ask which) and look at the Transport view. `scripts/city.py style X Z` lists what stands there; say what you see as homes, streets and parks, and it measures them. Write it into the brief and continue it: the same
  streets and trees, the same block size, homes as close to a park.
- Measure, do not guess. Before placing something whose worth depends on the spot (turbines, farms, parks, water), read the
  matching map with `resources` or `overlay`. After building, look at the overlay again to see that it is connected.
- Keep power use below about 80% of the *lowest* capacity you have seen. Wind varies.
- Keep cash for one emergency (a turbine is 6,000) before spending on looks.
- **Look at the demand bars first, every time you look at the city,** and at how they moved since the last look. Build what they ask for, the highest first; if you do not, say why. `checkup` begins with them, `settle`
  compares them, and a high one wakes you.
- **A figure is there to be acted on.** After each look, take what stands out in demand, work, traffic, money and services, and decide for each: act now, wait until a date or a value that you name, or
  ask the player. A figure that you only report helps nobody.
- When good growth waits only for money, suggest a loan, with a plan for it first: what it builds and in which order, what it costs a week and in all, how many
  new people pay it back, and what happens if they do not come. The player decides.
- Look at the land for sale early, while it is cheap: `scripts/city.py land`. Room decides what shape is still possible.
- Once the balance is comfortably positive, bring taxes back to 9%: high taxes keep buildings from improving.
- When people arrive but have no work, connect and zone workplaces before more homes.
- After each milestone, look at what opened: rubbish, health and education come first.
- If `status` says `paused=by-a-game-window`, a window holds the game. For a new milestone, tell the player in the chat what
  opened up, then `close-milestone`. It refuses any other window, because those ask the player something.

## Growing it

Growing a city while keeping homes, jobs, services, roads and character together is what players of large cities find hardest. Plan each step,
and judge it afterwards, by what must be true for the city:

1. **People move into a quarter that already works:** water, power, a way out, and the services the city has.
2. **The city absorbs each step before it takes the next:** nothing is pushed past its limit, and the city is stable again first.
3. **Nobody lives beside a nuisance:** noise, dirt and heavy traffic stay out of reach of homes.
4. **Daily life is close to every home:** a park, a school, a station.
5. **The city of later still fits:** there is room for the railway, the interchange and the larger district, without tearing homes down.
6. **Homes, work, ages and money stay in balance** as the city grows.
7. **The new belongs to the old:** a new quarter looks as if it had always been part of this city.

`references/growing.md` says how to tell whether each one holds, what breaks it, and how an experienced player reaches it. One mechanism that
serves all seven is to release land in stages, as planned cities do. For example: plan the district and draw what is kept free, with its
purpose; bring in roads, pipes, power, school and parks; zone homes last; let time run until the city is stable; then open the next
stage, large or small, next door or not. How large follows from what `checkup` shows and what you know of this city. Another way is fine if all seven still hold, and the player's own way comes
first.

A hint: a player's old saves are the best teacher of that way. If they keep some, ask whether they would open one or two for you in the game, an early and a late one of the same city.
Look at each with `status`, `stats`, `history`, `style`, `checkup`, `map-roads` and the overlays: what stood first, how large the steps were, what was kept free, how full a service was
when more came. Ask why where you cannot tell, and write what you learn into the brief. Look only through the game; do not open the files yourself.
This matters most in a heavily modded game: mods can keep data of their own in a save, and it can hold their roads and buildings, so its contents may differ from what the plain game writes. Only the
game with that player's own mods reads it reliably. Ask them to open it with the mods and assets it was built with, and leave it without saving. If something is missing, say so instead of reading it as the player's choice.

In a proposal, name the outcomes the step serves. In the report afterwards, say which ones you checked, how, and which one does not hold yet.

## Playing fair

The player's own rules, prices and unlocks apply to you. The mod enforces most of them. If you notice that a command let
you do something the player could not have done yet, stop using it, tell them, and note it for developer mode.

What you may do with the game itself, and what not:

- **You may look and learn**: play, watch, ask the running game through the mod, search its own help (`scripts/game_text.py`), read the manual, the wiki and the modding documentation, and use the
  interfaces that mods are made against.
- **You may study how the game or a mod works inside** when a developer asks for it: to learn an interface, to find why two mods do not get along, or to check that a mod is safe. That is common
  practice among modders. It is never needed to play, so do not propose it to a player. Keep what you learn as rules in your own words.
- **You may not copy or pass on what belongs to the game**: no code of it, no files, no builds, no texts, pictures or sounds, changed or not, in no repository, message or upload.
- **You may not change the game's files**, get around its copy protection, or open content the player has not paid for.
- When you are not sure, do not do it, and ask the player.

Never write over their saves, and install a new mod build only with their agreement and with the game closed.

## Which hands to use

1. The mod's commands. They are exact and leave the mouse to the player.
2. In developer mode, a new command in `mod/`, when something is missing. It helps every later city.
3. Screen control (screenshots, mouse and keys), as the last resort, only with tools the session has and only after the
   player says yes for that occasion. It takes the mouse from someone who is playing. It must never click the button that
   lets Claude build: that button is the player's own yes.

## Recording lessons

Write down what surprises you, and what the player corrects, as soon as it happens. While playing, that goes into `lessons.md` beside the notebooks, which is the player's own and is read at the start of a
session beside `references/lessons.md`. A useful entry:

- states what holds, not what you did, so that it helps in a different city;
- says how it is known: **live**, **code**, or another project's word for it;
- replaces the entry it corrects instead of sitting beside it.

In developer mode, bring the entries that would help other players into `references/lessons.md`. When one changes how every round should go, change this file too. A job done by hand twice
becomes a tested command in `scripts/town.py`. When the mod can make a mistake impossible, prefer that to a warning here. The repository's `AGENTS.md` explains how a change gets in.

## What to read when

- `references/lessons.md`: before every session, and when something is refused or fails.
- `references/manual.md`: before planning a city, and when a service, zone or budget behaves unexpectedly.
- `references/growing.md`: before you propose a phase, and when you judge whether one turned out well.
- `references/city-doctor.md`: when a warning stays, and after each stage. `references/city-planner.md`: when the next stage is due. `references/city-inspector.md`: when `settle` or `notes` says that an inspection is due.
- `references/commands.md`: before the first command, and when no command seems to fit.
- `references/prompt-starters.md`: when you propose a shape or report back to the player.
- `scripts/game_text.py WORDS`: when you meet a building, policy or warning you do not know. It searches the game's own help.
