# Where this goes next

Each entry says what should be true for the player. The ways to get there are examples; a better one is welcome. Pick one, and open a pull request as [AGENTS.md](AGENTS.md) describes.

## Next

**Loans are proven in a running city.** Taking and repaying one passes its tests but has not been used in a live game.

**A fresh assistant can play from this repository alone.** So far the only assistant that has played is the one that wrote it. *For example: a few test cities described in plain words, played with and without the skill, and graded with the judges.*

**A city can keep growing for decades without losing its balance.** This is the heart of the recipe: homes, jobs, services, roads and money grow together, in steps the city can carry. Players of large cities say it is the hardest part. *For example: each step is sized by the tightest limit, drawn on the map with its price, built after the player agrees, and followed by a check before the next one. The check-up gives the figures; the assistant sizes the step and places it on the map.*

**A new quarter looks as if it had always belonged to the city.** Growth keeps the architecture: the block size, the street types and their trees, the kind and height of the buildings, how close homes are to a park and a station. *For example: a proposal that is laid out from the style of a chosen quarter. `style` measures what the assistant named; it cannot tell yet which trees the player chose for a street.*

**The player knows what to add before a city outgrows it.** The check-up says what is missing for more people, but not yet which buildings would cover it, what they cost, or how a phase of offices differs from one of homes.

## Traffic

**People and goods keep moving as the city grows, and the assistant sees a jam before the player does.** Today it can open the traffic view, but it has no numbers for it.

- Congestion is measured road by road, and the watcher reports it like it reports power.
- The cause is named before anything is rebuilt: a missing link, too many crossings, or one road that carries everything.
- Road types, junctions and one-way streets are changed with little demolition.
- Buses, trams, metro and trains can be planned and run, with lines that people use.

## Better city planning

**A city keeps a clear shape from its first road to its last district.**

- The plan has a clear order of roads: highway, main roads, streets, lanes.
- Services are placed by who they reach, measured before they are built.
- Growth is planned ahead: schools before the shops lack educated staff, power before a blackout.
- More kinds of city are understood, such as a port, a mountain town, a dense centre or a university town, each with an example brief.
- Terrain can be shaped, and shores and hills are used rather than avoided.
- The plan and the city are compared from time to time, and differences are shown to the player.

**The player can ask "what if", and sees the consequences of the consequences before anything is built.** Today a plan knows its price, its upkeep and the next limit. That is the first order. What surprises players comes later: in one city new homes brought tax and workers (first), the newcomers had little schooling because their houses were simple (second), and shops that had improved meanwhile found no staff and closed (third).

- A question compares at least two choices, one of them "leave it as it is", over the coming months and years.
- Each effect is followed to what it causes next, to the second order at least and the third where it matters: people and their ages, schooling and jobs, traffic, land value, money, happiness. Loops that strengthen or calm themselves are named.
- Every link says where it comes from (the game's code, measured in saves, or a guess) and when it would show. A chain is only as sure as its weakest link.
- The answer names the choice that goes wrong most gently, and the first sign to watch for if the forecast is wrong.
- The rules a forecast rests on are said openly, and checked first against what this very city did. Mods change how people age, travel and pay; where a rule does not hold, the assistant sets it, or gives no forecast.
- Forecasts are kept and compared with what the city really did. One that is no better than "it goes on as before" is not shown.
- *For example: a helper that simulates the city as a society, beside the planner and the city doctor. Or the game itself answers: a copy of the save runs ahead with each choice.*

The [game mechanics page of Cs1Mayor](https://github.com/MinhChien9/cities-skylines-mayor/blob/main/docs/game-mechanics.md) inspired this entry. It collects the rules of the game, number by number; this entry asks what follows when those rules act on each other. Nothing is copied from it.

## Working beside other mods

**The assistant works in the game that players really have, with their mods and expansions.** So far it has only been tried alone.

- It knows which mods are active and says when one changes what it can rely on.
- Popular mods for traffic, road building and placement are used where they do the job better. *For example: TM:PE for junction rules and lanes.*
- Custom buildings and roads from the Workshop can be chosen by how they look and what they do.
- Expansions such as parks, industries and campuses are used when the player owns them.

## More players and more setups

**Someone without this exact computer can play too.** Tested so far: Windows with WSL2 and Claude Code.

- It works on macOS, Linux, and Windows without WSL.
- It works with other assistants, including those that a running program cannot wake.
- Installing takes one step, for example through the Steam Workshop.

## Cities: Skylines II

**The same conversation builds a city in the second game.** It is a different game with its own code, so the mod would be a new one. What should carry over: describing a city in words, proposing from the map, the button that only the player can press, the way of working, and as much of the command line as possible. The first question to answer is which parts of a city its official modding tools let a mod change.
