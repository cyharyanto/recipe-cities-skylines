# Play Cities: Skylines with an AI assistant

*For AI assistants: open [`skills/play-cities-skylines/SKILL.md`](skills/play-cities-skylines/SKILL.md) and follow it.*

![A large city seen from above. Beside it stands the first part of a new suburb, and the rest is painted on the land: straight rows of streets inside curved avenues, a green heart, a transit corridor and room for an interchange](docs/images/suburb-plan.jpg)

*"The plan is to have some expanded suburbia, lower density, to ensure birth rate and family friendly." The answer, on the player's own city: the first part is built, the rest is a proposal painted on the land. The streets follow the city's own pattern, straight rows inside curved avenues, turned the same way as the quarter next door.*

## What this is, in plain English

You describe the city you want, in a chat box inside the game. An AI assistant such as Claude Code looks at the map, proposes a plan, builds it, and keeps the city running while you play. You never have to leave the game.

- **You hold the key.** The assistant can only look until you click a button in the game. Each click first saves your city under a new name. Click again to stop it.
- **Your screen is yours.** The assistant asks once in each game before it moves the camera, opens a window or takes a picture.
- **It proposes before it builds.** It draws a plan on your map, asks a few short questions, and starts when you agree.
- **It is your city.** It aims for a balanced, pleasant city unless you say otherwise. Ask for a smoky oil town or a city that is meant to fail, and it helps you do that well.
- **It plays by your rules.** Same prices, same limits, same unlocks as you.
- **It watches the city.** It is warned when power, water or money runs short, or when something catches fire.
- **It remembers.** Your wishes, the plan and the reasons stay in a notebook beside the game. Open the city next month with a new session, and it knows what you wanted.
- **It learns.** What goes wrong becomes a lesson or a tool, so the next city starts smarter.

It began with one rural town that grew from empty land to 2,800 people, with farms, a seafront, schools and a balanced budget. The lessons from it, mistakes included, are in [`lessons.md`](skills/play-cities-skylines/references/lessons.md).

| Talk to it in the game | See the whole plan as a map |
|---|---|
| ![A lit village at night, with the chat box in front](docs/images/village-and-chat.jpg) | ![A map with numbered proposals and a legend, open over the running game](docs/images/map-in-the-game.jpg) |

It can also look at a city you built long ago. In this one, with 92,000 people, it marked four traffic jams and named a likely cause for each. The city stayed locked, so nothing in it could change.

| Its marks on the city | The game's traffic view, with the same marks |
|---|---|
| ![A large city on both sides of a river, with four numbered marks on traffic jams](docs/images/big-city-jams.jpg) | ![The same city in the traffic view, where the marked roads are red](docs/images/big-city-traffic.jpg) |

## How it plans

Growing a city is easy. Growing it for years without losing its balance or its character is the hard part, so that is what the assistant works on.

1. **It checks what the city can carry.** Which service runs out first, and at how many people? Are homes, jobs and ages in balance?
2. **It learns the city's style.** Which streets, straight or curved, how many trees, what kind of buildings, how far to the next park?
3. **It proposes one step.** Drawn on the land and as a map, in phases, with the price of its roads and pipes, and with space kept for later: a transit corridor, an interchange, green.
4. **You decide.** Change the drawing by talking about it. It builds after you agree, then looks at the result before the next step.

![The same proposal as a map with numbers and a legend, open over the running game](docs/images/suburb-map.jpg)

For the suburb above it found that the city had more jobs than people to fill them, few children and many seniors. It chose a field where three of the city's own avenues end, close to a railway station.

![The new suburb from close by: houses with gardens along tree-lined straight streets, held by a curved avenue, with the older city behind](docs/images/suburb-built.jpg)

*The first phase, about six weeks later in the game: 300 people, no warnings, and blocks of the same size as in the rest of the city. It was built twice. The player's advice on the first try became part of the recipe: infrastructure before homes, the city's mix of grid and curves, and space kept for public transport and a future interchange.*

## It can learn from your old cities

If you keep older saves of a city, open an early and a late one and ask "how did I build this city?". The assistant looks at them in the game, as it looks at any city, and learns what came first, how much at a time and what you kept free.

It uses that to reach seven outcomes, such as "nobody lives beside a nuisance" and "the city of later still fits", not to copy every habit. They are in [Growing a city that stays good to live in](skills/play-cities-skylines/references/growing.md), with what one player's 202 saves show about each.

## What you need

- **Cities: Skylines** (the first game, not II) on Steam, on Windows. The mod turns achievements off, as every mod does.
- **WSL** (Linux inside Windows) with Python 3.10 or newer.
- **An AI assistant that runs commands** and can be woken by a running program, for example Claude Code.

**Tested only on** Windows with WSL2, game version 1.21.2-f5, Claude Code. Other setups are untested. It has not been tried together with other mods.

## Set up

1. In WSL, clone this repository and open its folder.
2. Close the game and run `./install.sh`. It builds the mod from the source here, tests it, and copies one file into the game's own mod folder. If your game is in an unusual place, set `CITIES_DIR` to its folder first.
3. Start the game, open **Content Manager > Mods**, and turn on **Claude Bridge**.
4. In the repository's folder, start your assistant and say "listen to my city". Leave it running. In Claude Code, keep auto-compact on (`/config`): a long evening of play fills the assistant's memory, and without it the session may stop at the context limit in the middle of your city.
5. Start a new map or load a city. In the Claude box at the top left, say what you would like. Ctrl+Enter jumps to the box. Drag its title to move it and its lower right corner to resize it, and scroll back with the mouse wheel; it keeps its place. The line at its top shows what the assistant is doing: orange while it is busy, also with work you cannot see in the game, green when it waits for you, and grey when it is away. The + beside it unfolds the last steps. When the assistant asks something, click an answer, tick several, or write your own.

Your assistant may ask for permission to run `skills/play-cities-skylines/scripts/city.py`. That question appears in its own window, not in the game, so allow that one command before you play. The button in the game still decides whether anything is built.

To remove it, turn the mod off, or close the game and delete the `ClaudeBridge` folder from the game's `Addons/Mods` folder.

## Playing, developing, and letting it play

The assistant plays. It uses the mod and its tools as they are, keeps a notebook for each city, and does not start building tools behind your back. If something is missing, it may propose **developer
mode** now and then, or you can ask for it: "go into developer mode and make the box larger". Then it changes the recipe itself, which often needs a restart of the game. Say "back to playing" when you have had enough.

If you would rather watch, or be away for a while, ask for **autonomous mode**: "go ahead, manage the city for me". The assistant may also offer it as an answer to click. You agree on a goal, how long, and what it must still ask you about, such as loans or
removing homes. Then it plans, builds and corrects itself, stage after stage, and writes a short message for each. Steer it whenever you like by writing in the box: the city keeps going, and your words shape the next step. The button stops everything at once. A long run uses your plan or credit.

If you would rather build yourself, ask for **watching mode**: "follow along while I play". The assistant then changes nothing. It notes what you build and how the city takes it, speaks up as much or as little as you like, and goes through the
session with you afterwards. It learns your way of building from it, and plans that way the next time. The recording stays on your computer.

Ask "where do people have no work?" or "show me the traffic", and it draws your city as a map for that one question, in the game.

It can also send helpers that only look at your city: a **city planner** that works out the next stage, a **city doctor** that finds the cause of trouble, and a **city inspector** that walks through the city every few months of the game and proposes improvements by itself, while the assistant stays with you in the game.

## Safety

- Read the code before you install it, as with any mod. A mod can do whatever the game can do on your computer.
- Your own saves are never overwritten or deleted. The game's autosave works as usual.
- Nothing is opened to the network. The mod and the assistant exchange files in the game's data folder.
- The button also stops the clock, so a city is never left running by an assistant that may no longer touch it.
- The button limits what comes in through those files. It cannot protect against someone changing the mod itself.
- The assistant sees what is on the game's screen when it takes a picture.

## For technical users

| Folder | What it is |
|---|---|
| `mod/` | The mod, in C#: chat box, permission, building, info views, sketches on the ground |
| `skills/play-cities-skylines/` | The method, as an [Agent Skill](https://agentskills.io) with its lessons. `.claude/skills` and `.agents/skills` link to it |
| its `scripts/city.py` | The command line, in Python without extra packages. Run it with `--help` for all commands |
| its `scripts/town.py`, `atlas.py` | Whole jobs with their checks built in (`street`, `wire`, `sites`, `first`, `price`), and the map with proposals |
| `prompts/`, `agents/`, `judges/`, `SYSTEM.md` | Starting points, the default agent, rubrics, and the rules for every run, as a [Pi recipe](https://pi.recipes) |

`scripts/check.sh` runs every check that works without the game, and CI runs the same. `./test.sh` also builds the mod against your installed game and tests it. The mod cannot be built in CI, because it needs the game's own files, which are not ours to publish.

### Why it is built this way

- **Internal game classes, not only the official API.** `ICities` has no roads, zoning, taxes or budgets, and
  its `CreateBuilding` skips payment and every placement check.
- **`BuildingTool` is driven through private fields.** Copying its rules would drift from the game. All private
  names live in `Internals`; if a game update moves one, the bridge disables itself at load and says which.
- **Files, not a socket.** WSL normally cannot reach a Windows loopback port, and files open nothing to the network.
- **A request is deleted before it runs.** A crash can lose a plan but cannot build it twice. For the same reason,
  requests left from before a city was loaded are discarded.
- **The chat box uses the game's own text field.** The game mutes its camera keys and shortcuts while one has
  focus, so typing cannot move the view or trigger a tool.
- **Threads.** City data belongs to the simulation thread, the camera and saving to the main thread. `Commands`
  records which one each command needs.

Not covered yet: transit lines and terrain shaping.

## Contributing

[ROADMAP.md](ROADMAP.md) shows where this goes next: traffic, better planning, other mods, more setups, and Cities: Skylines II.

Pull requests are welcome, from people and their agents alike. [AGENTS.md](AGENTS.md) explains how. Especially useful: other setups (macOS, Linux, native Windows), transit lines, and lessons from your own cities.

## Thanks

Two other projects showed what is possible, and their notes saved us from some mistakes: [csbridge](https://github.com/WilfredGen3e/csbridge) and [Cs1Mayor](https://github.com/MinhChien9/cities-skylines-mayor). No code was taken from them.

This is an unofficial fan project. Cities: Skylines belongs to Colossal Order and Paradox Interactive, who have no part in it.

## License

[MIT](LICENSE).
