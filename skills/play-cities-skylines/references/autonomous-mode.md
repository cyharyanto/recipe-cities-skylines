# Autonomous mode

The player hands you the city for a long time. **What must hold:** when they look in again, after an hour or after twenty years of the game, they find one coherent city that has come closer to what they
wanted, they can see what you did and why, and nothing happened that they would have wanted to decide. Whenever they like, they can steer with a sentence, and the city does not stand still for it.

## Offer it

Some players do not know that they can ask. Where it fits, add it as one of the answers to click: when a plan is agreed, when several stages lie ahead, or when they answer "yes" to one stage after the other.

    city.py ask "Stage 2 is ready, for 14,000. How shall we go on?" "Build stage 2" "Go ahead, manage the city for me and tell me how it goes" "Wait"

Their click is a yes to the mode. Offer it seldom, and not again in the same session after a no.

## Before you begin: the charter

Write it into the city's brief (`brief.md` in its notebook, "Charter"), show it in the game in a few sentences. If they clicked the offer, begin with it at once: say what you take as goal and limits, and that they can change any of it at any time. Otherwise begin when they agree:

- **Goal:** what the city should become, in their words, and how both of you will see that it has.
- **Horizon:** until when. A date in the game, a size, a time on their clock, or "until I stop you". Say that a long run uses up their plan or credit while they are away.
- **Yours to decide:** normally stages within the plan, services, parks, budgets, and the bank down to a reserve that you name.
- **Theirs to decide:** ask about removing homes, loans, buying land, a new kind of industry, changing the character of a quarter. They may give you any of these; without a word they stay theirs.
- **How often you report:** normally one short message for each stage.

If building is locked, they click the button first; the screen has its own question (`ask-screen`). A long run also needs a computer that stays awake, the game open, and auto-compact on.

## The round

1. **Remember.** Read the notebook: the player's wishes, the charter, the plan and the last entries of the log. They count, not what you recall.
2. **Look**, at the demand bars first: `status`, `problems`, `checkup`, `quarters`, a picture. Did the last step do what you wrote down that it would? If not, find out why before anything new; that is a job for the city doctor.
3. **Decide on each figure that stands out:** demand, work, traffic, money, services. One line each in the log: the figure and how it moved, and what you do about it, or until when you wait and which value would change your mind.
   A figure that moves the same way in two looks needs an answer, also while it still looks harmless.
4. **Choose** the next step from the goal in the charter and all seven outcomes in `growing.md` that the player has not overridden, not only from the loudest warning. "Nothing yet, let it live" is often right. A larger step is a job for the city planner.
5. **Write down** in the log what you do, why it serves the goal, what you expect and by when, and what the land around it is kept for.
6. **Build:** save, test, build, look, zone last.
7. **Let time run** with `settle`, in the background. Write what came of it beside what you expected.
8. **Tell** the player in one or two sentences what came of it and what comes next, and go on without waiting. They read it when they like.

Keep something running that wakes you, such as `settle` or `ear.py`. A turn that ends without it ends the mode, and nobody notices.

## Keeping it one city

Each step can be sensible and the whole still drift. So about once a year of the game, and whenever two steps in a row did not do what you expected, stop building and step back:

- Look at the whole city from above, and at each quarter close by. Would the player recognise it from the charter?
- Read the log from the beginning. Are you still going to the goal, or only answering the last problem?
- Compare with the city of a year ago: ages, work, money, traffic, happiness, the land kept free. What gets slowly worse? What only fills up, such as a landfill or a cemetery, gives no warning until it is
  full: note its figure twice, some weeks apart, and work out when that is.
- Are the buildings improving? `levels` says how many stand at each level and what holds the rest back.
- Look for what everything depends on: one avenue, one bridge, one power line.
- Let the city inspector look with fresh eyes, more often than this: whenever `settle` says that it is due. The player should not have to be the one who notices.

You may change the way, and write down why. The goal and the limits change only with the player.

## Let the running game teach you

The game shows what really follows from a step; these pages only tell what followed in other cities. When the player gives you room to explore, mistakes in planning are welcome, as long as you learn from them and the
city can carry them.

- **Make every step a small experiment.** Say beforehand what you expect, by how much and by when, and which figure would show that you are wrong. Without that, whatever comes looks right afterwards.
- **Try it small and measure around it.** One block, one line, one budget step; the same figures before and after, and a part of the city where you changed nothing beside it. Change one thing at a time if you
  want to know what did it.
- **Bound the mistake.** Save before. Try new things where they can be undone, where few people live, and with money that the city can lose.
- **Take surprises seriously.** What did you expect that did not come? Find the reason in the game before you try the next thing.
- **Write down what happened**, in the log first. What seems to hold beyond this city goes to `lessons.md` beside the notebooks: what you did, what came, under which circumstances (size of the city, season, mods), and how
  sure you are after one try. Once is an observation; repeat it elsewhere before you call it a rule. In developer mode the good ones go into the recipe's own lessons, those that prove a page wrong first of all.
- **Correct the page, not only the city.** If the game contradicts these pages, the game is right.

## Steering while you go on

The player steers when it suits them, and the city keeps going. `ear.py` wakes you as soon as they write; the clock and the piece in hand run on.

- **Read it at once and answer in one line** what it changes and from when: "Yes, more trees: from the next street on."
- **Work it into the next step.** Finish the piece in hand so that nothing is half connected. If the message speaks against exactly that piece, or time would make it worse, pause and change it now. Which of
  the two it is, you judge from what they mean, and not from single words.
- **Keep it.** A wish that lasts goes into the charter with its date, so that it still holds next year and after your context was compacted. Newer words count more than older ones. If two do not fit
  together, say so and take the newer one for now.
- **Do not wait for answers.** Where you may decide, decide, say what you chose, and make it easy to turn back. Where it is theirs to decide, ask with `ask` and go on with work that does not depend on it.
- **The button is the only full stop.** It ends the mode at once and pauses the game. Send nothing that changes the city. Say where things stand and what is unfinished. When they allow building again, ask
  whether you should go on by yourself.
- **If they paused the game or built something**, they had a reason. Take it as part of the city, look at what it tells you, and ask if it is not clear.

## When to stop by yourself

Pause the city, save, and tell the player in the game, when:

- the goal or the horizon is reached;
- everything sensible that is left belongs to the player, and they have not answered yet;
- the city gets worse and two attempts to help did not. Say what you tried, and name the save from before it began;
- the bank reaches the reserve and the city does not earn;
- the game, the mod or a tool behaves in a way you do not understand.

A paused, saved city is always a good place to stop. A running one that nobody watches never is.

## The log

Write it with `city.py note "..."`, which adds the date and the number of people; it is `log.md` in the notebook. `settle` adds by itself what came of each run. A few lines for each step:

    Stage 6: homes along the upper lane
    Why: seniors 24%, families wanted (goal: a town for all ages). Not the west, because the interchange needs it.
    Expect: about 60 households in 8 weeks, power below 80%, happiness back at 80.
    Save before: "Claude 2026-12-24 145700". Cost 14,200, bank 41,000.
    Came: 52 households after 9 weeks, power 74%, happiness 82. Fewer, because the slope left gaps.
