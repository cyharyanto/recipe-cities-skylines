# Where this goes next

Each entry says what should be true for the player. The ways to get there are examples; a better one is welcome. Pick one, and open a pull request as [AGENTS.md](AGENTS.md) describes.

## Next

**No home disappears without the player knowing.** The game lets a public building replace houses without a word, and today the assistant finds out afterwards. *For example: the mod names what would be replaced, and refuses until the replacement is asked for.*

**The first version is proven in a running city.** Proposals drawn in the game, loans, and changing an existing road have passed their tests but have not been used in a live city.

**A fresh assistant can play from this repository alone.** So far the only assistant that has played is the one that wrote it. *For example: a few test cities described in plain words, played with and without the skill, and graded with the judges.*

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
