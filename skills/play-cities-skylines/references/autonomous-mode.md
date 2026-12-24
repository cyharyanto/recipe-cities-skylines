# Autonomous mode

The player hands you the city for a long time. **What must hold:** when they look in again, after an hour or after twenty years of the game, they find one coherent city that has come closer to what they
wanted, they can see what you did and why, and nothing happened that they would have wanted to decide.

## Before you begin: the charter

Write it into the city's brief (`cities/NAME.md`, "Charter"), show it in the game in a few sentences, and begin when the player agrees:

- **Goal:** what the city should become, in their words, and how both of you will see that it has.
- **Horizon:** until when. A date in the game, a size, a time on their clock, or "until I stop you". Say that a long run uses up their plan or credit while they are away.
- **Yours to decide:** normally stages within the plan, services, parks, budgets, and the bank down to a reserve that you name.
- **Theirs to decide:** ask about removing homes, loans, buying land, a new kind of industry, changing the character of a quarter. They may give you any of these; without a word they stay theirs.
- **How often you report:** normally one short message for each stage.

If building is locked, they click the button first. A long run also needs a computer that stays awake, the game open, and auto-compact on.

## The round

1. **Remember.** Read the charter, the plan and the last entries of the log. They count, not what you recall.
2. **Look.** `status`, `problems`, `checkup`, a picture. Did the last step do what you wrote down that it would? If not, find out why before anything new; that is a job for the city doctor.
3. **Choose** the next step from all seven outcomes in `growing.md`, not only from the loudest warning. "Nothing yet, let it live" is often right. A larger step is a job for the city planner.
4. **Write down** in the log what you do, why it serves the goal, what you expect and by when, and what the land around it is kept for.
5. **Build:** save, test, build, look, zone last.
6. **Let time run** with `settle`, in the background. Write what came of it beside what you expected.
7. **Tell** the player in one or two sentences, and go on without waiting.

Keep something running that wakes you, such as `settle` or `ear.py`. A turn that ends without it ends the mode, and nobody notices.

## Keeping it one city

Each step can be sensible and the whole still drift. So about once a year of the game, and whenever two steps in a row did not do what you expected, stop building and step back:

- Look at the whole city from above, and at each quarter close by. Would the player recognise it from the charter?
- Read the log from the beginning. Are you still going to the goal, or only answering the last problem?
- Compare with the city of a year ago: ages, work, money, traffic, happiness, the land kept free. What gets slowly worse?
- Let a helper look with fresh eyes. Give it the charter and the city, and not your opinion.

You may change the way, and write down why. The goal and the limits change only with the player.

## When the player speaks or stops you

- **A message comes before the next step.** `settle` pauses for it. Finish or undo the piece in hand so that nothing is half connected, answer, and do what they ask. If it changes the goal or a limit, write
  that into the charter. Then go on, unless they want to play themselves.
- **The button ends the mode at once.** Send nothing that changes the city. Say where things stand, and what is unfinished. When they allow building again, ask whether you should go on by yourself.
- **If they paused the game or built something**, they had a reason. Take it as part of the city, look at what it tells you, and ask if it is not clear.

## When to stop by yourself

Pause the city, save, and tell the player in the game, when:

- the goal or the horizon is reached;
- the next sensible step belongs to the player. Ask with `ask`, and meanwhile do only what does not depend on the answer; if nothing is left, wait with the clock stopped;
- the city gets worse and two attempts to help did not. Say what you tried, and name the save from before it began;
- the bank reaches the reserve and the city does not earn;
- the game, the mod or a tool behaves in a way you do not understand.

A paused, saved city is always a good place to stop. A running one that nobody watches never is.

## The log

In `cities/NAME-log.md`, newest last, a few lines for each step:

    ## 14 March 2031, stage 6: homes along the upper lane
    Why: seniors 24%, families wanted (goal: a town for all ages). Not the west, because the interchange needs it.
    Expect: about 60 households in 8 weeks, power below 80%, happiness back at 80.
    Save before: "Claude 2026-12-24 145700". Cost 14,200, bank 41,000.
    Came: 52 households after 9 weeks, power 74%, happiness 82. Fewer, because the slope left gaps.
