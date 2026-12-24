# How agents work in this repository

These rules apply to every agent that plays with this recipe or changes it, in any harness. `CLAUDE.md` links here.

- **To play a city:** follow [`SYSTEM.md`](SYSTEM.md) and the [skill](skills/play-cities-skylines/SKILL.md).
- **To change this repository:** follow this file. For an agent that is playing, this begins only when the player asks for developer mode or agrees to it; most players never need it.

## Everything here is public

Files, commit messages, pull requests, issues and logs are public and permanent.

- A player's own cities stay with them: briefs, proposals, pictures, saves, names. Git ignores `cities/` for that reason. Bring only the generic lesson and made-up examples here. The exception is `docs/images/`: a few screenshots for the README, each looked at for private details and shared with the player's yes.
- The game's files and texts are not ours. Never add them, and never code taken from them. Summarise in our own words.
- Nobody who uses this recipe has to take the game apart. No script, page or agent here asks for it, does it, or names a program for it; `scripts/check.sh` refuses such a step.
  None changes a file of the game or its engine either, not even a copy, or opens saved cities outside the game: mods
  can put data of their own into a save, so a reader made for the plain game may fail or misread it. The mod
  works through the game's modding interface and the libraries that every mod is compiled against. Studying how the game works inside, to learn an interface, to find why
  two mods do not get along or to audit one, is common practice among modders; copying or passing on its code, files or builds is not ours to do. What you study stays on your computer, and only
  rules in your own words come here. The game's [user agreement](https://legal.paradoxplaza.com/eula) and your local law come first. It allows making and sharing mods free of charge, so this
  recipe stays free.
- No personal paths, names, credentials or tokens.
- Credit the human author only. No "generated with" lines and no AI co-author trailers.

## How a change gets in

**Always through a pull request.** Never commit or push to `main`, however small the change; GitHub refuses it for everyone.

1. **Start fresh.** Update `main`, then make a branch named after the change: `feat/...`, `fix/...`, `docs/...`.
2. **Read first**: the README, the skill, and `references/lessons.md`. Your idea may already have been tried. [ROADMAP.md](ROADMAP.md) lists what is wanted; when you finish an entry, remove it there.
3. **Keep one purpose per pull request.** Someone reviews it, and a game is hard to debug when five things changed at once.
4. **Change the tool, its test and its text together.** A new command also appears in `references/commands.md`.
5. **Check it** at every level you can reach, and say which ones you reached:

   | Level | Command | Needs |
   |---|---|---|
   | Without the game | `scripts/check.sh` | nothing; CI runs the same |
   | Against the game's code | `./test.sh` | the game installed |
   | In a running city | `./install.sh`, then play | the game closed for installing, and a player who agrees |

6. **Review your own change** before anyone else reads it: look for errors, for ways around the player's permission, and for anything that can be simpler.
7. **Open the pull request** when the person you work with has agreed to publish it. Use the template, in their voice. Title it as a [Conventional Commit](https://www.conventionalcommits.org), for example `feat: draw proposals in the game`; every pull request is squashed into one commit on `main`, with its title as the subject and its text as the message. So write the text for someone reading `git log` in a year: plain paragraphs and lists, no tables, pictures, HTML or leftover template comments. Keep it true until the merge; when the change changes, update the text.
8. **The person merges.** An agent never merges its own pull request.

## What a change has to respect

1. **Structure before advice.** When a mistake can be made impossible by the mod or caught by a tool, do that. Write a warning in the skill only for the rest. A job done by hand twice becomes a tested command.
2. **The key stays with the player.** Every command is classed as observing or changing in `mod/Commands.cs`, and a test fails until someone has decided which. Changing commands check the player's permission and the unlocks that the game's own panels check.
3. **Use the game's own tools and rules** instead of copying them. The private members the mod relies on are listed in `Internals`, so that a game update is noticed when a city loads.
4. **Keep each thread to its own data.** City data belongs to the simulation thread; the camera, the interface and saving to the main thread.
5. **Test properties, not activity**: what must hold for the player, every refusal included.
6. **Say how you know.** Lessons are marked live, code, or with their source. A command counts as working once a live game has answered it.
7. **Write for every reader.** Plain English first, short sentences, technical detail after. Comments explain why, not what.

## Standards this repository follows

- **[Agent Skills](https://agentskills.io/specification)** for `skills/`: the name matches its folder, the description says when to use it, `SKILL.md` stays under 500 lines, details go in `references/`, and everything the skill runs is inside its folder.
- **[Pi recipe format](https://github.com/introspection-org/recipes/blob/main/docs/recipe-format.md)** for the whole repository: `package.json`, `SYSTEM.md`, `agents/`, `prompts/`, `judges/`. Judges use `name` and `ai`; `judge` and `llm` are old spellings.

Read the current standard before you change the parts it covers. `scripts/check.sh` runs both official validators when they are installed, and CI always does.

## Where to learn about modding this game

The community's [Cities: Skylines Modding Guide](https://github.com/ion-tichy/CitiesSkylinesModdingGuide/tree/master/docs/source) (MIT) is the best place to start. It is from 2018, so check what it says
against the game you have. Most useful for this mod:

- [Best practices](https://github.com/ion-tichy/CitiesSkylinesModdingGuide/blob/master/docs/source/modding/Workflow/Best-Practices.rst): a mod that saves its own data and then changes its assembly
  version breaks the player's saves. Ours keeps one name and one version for good and stores nothing in a save, so a city never depends on it. `tests/ModTest.cs` holds us to that.
- [Workflow](https://github.com/ion-tichy/CitiesSkylinesModdingGuide/tree/master/docs/source/modding/Workflow): what each of the game's libraries is for, and how to find mistakes. F7 opens the debug
  panel in the game.
- [Interface pictures](https://github.com/ion-tichy/CitiesSkylinesModdingGuide/tree/master/docs/source/resources): the names of the game's own sprites. Look a name up there before you use it in
  `mod/Chat.cs`; a wrong one shows nothing and gives no error.
- [Folder structure](https://github.com/ion-tichy/CitiesSkylinesModdingGuide/blob/master/docs/source/general/Folder-Structure.rst): where the game keeps its things on Windows, macOS and Linux, for
  whoever brings this recipe to another system.

## Where things are

| To change | Look in |
|---|---|
| What the assistant can do in the game | `mod/Commands.cs` for the list; `GameTools.cs` building; `Land.cs` districts, trees and resources; `Sketch.cs` and `Picture.cs` showing a plan; `Session.cs` permission and saves |
| A whole job with its checks | `town.py` in the skill's `scripts/` |
| The map and proposals | `atlas.py` in the skill's `scripts/` |
| The check-up of a grown city | `mod/Vitals.cs` reads; `checkup.py` in the skill's `scripts/` judges |
| The style of a quarter | `style.py` in the skill's `scripts/` |
| Warnings while playing | `health.py` in the skill's `scripts/` |
| How to play | the skill; lessons and the manual summary are in its `references/` |

The mod is compiled with the C# compiler of .NET 3.5, because the game runs that generation of .NET. Newer C# syntax does not compile.

After a game update: run `./install.sh`, which rebuilds against the new version. If the mod then reports a missing member, find its new place in the game's code and correct `Internals`.
