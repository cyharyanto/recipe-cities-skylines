# Lessons from live play

From a rural town that grew from nothing to 2,800 people and a river city begun with this skill, December 2026, game 1.21.2-f5.

Each entry says how we know: **live** (seen in the running game), **code** (known from how the game works inside,
not yet tried), **saves** (measured in a player's saved cities) or **csbridge** (that project's `docs/LESSONS.md`, not checked by us).

## Planning
- Agree on the shape before the first road. We began after one broad answer, and farms, the seaside and the final size
  only came up when roads already stood. The player asked for a conversation and a plan first. (live)
- Show and ask inside the game. A map sent to the terminal made the player switch windows, which they had asked to avoid. (live)
- Buy land early in a new city, the player advises: it makes room, and four neighbouring tiles cost only 3,000 to 3,900 at 1,400 people. They differ a lot: from 12 to
  92% gentle land. (live)
- Look past the border. Our land had almost no fertile soil, but the tile next to it was full of it. (live)

- Know which streets go on before you zone. Homes across the ends of a first quarter closed both ways into the next one within ten weeks. A year later one plain rectangle of homes closed three more
  streets, and two homes had to go. A tool that freed every open street end was no cure: it missed a street that only the plan knew about, and it cannot tell a quiet dead end from a street that waits
  for its next part. Decide what each one is for, zone around it, and look again before time runs. (live)
- Free the ground along the street's own direction, with `keep`. For a lane that ran diagonally, a square drawn by hand missed one small house by half a metre, and the next block had to be entered from
  another side. (live)
- Count households, not buildings, and look before you explain. Two stages were planned at 60 homes each. The map showed 34 and 15 buildings, so the assistant told the player that each small house holds one
  family. `inspect` says otherwise: one to five households live in a small house, and the stages had 59 and 30. Estimate a new stage from the households along the streets that already stand. (live)

- Every map has its own milestones. The game scales the population each one needs by the buildable land of the whole map, meaning flat and
  dry, counted by distance from the starting tile. It is worked out when the city begins, so buying tiles does not move it. A map with little
  buildable land reaches its milestones with fewer people, and also has less room to grow. A mod or a scenario can change the targets. (the player's hint, code)
- "Enough power for 6,200 people" was true at 22 degrees. Ten days later it was 14, and use had jumped from 77 to 91%: about 3 MW for each degree in a town of 4,800. Note use and temperature twice, some degrees apart, and
  work out the coldest day of the climate (`stats` has it) before new homes open in autumn. (live)
- Fire budget from 100 to 85%: cover grew weaker by about 27% everywhere, but no street that had cover lost it. Small stations at 400 a week each had eaten the surplus of a town with nine of them. (live, measured on 157 spots)
- After a new landfill or recycling centre, the landfills first fill faster: 10,000 a day instead of 6,150, because more trucks clear what stood at the buildings. Six weeks later it was 5,300, with a fifth more people. Judge such a
  change only after the backlog is gone. (live)
- Open homes, shops and work side by side. Works alone, 600 jobs at once for 220 people without work, stood half empty and pulled happiness from 85 to 79 for four weeks; all three together did not. (live)
- Landfills alone cannot reduce the waste, the player said, and cemeteries are the same: plan for recycling, an incinerator and a crematorium early. A town of 4,300 made 99,600 a week and processed 24,000. (the player, live)
- One full landfill is a message to the whole city, and a warning in the terminal is none to the player. The old landfill was full for ten weeks; the assistant had seen it, told the clock to run on, and said so only
  outside the game, until the player asked. A full landfill takes nothing more, so what counts is the room and the way to the next one. Tell the player in the game what an icon means and what you do about it. (live)
- Say that something works when you saw it work, not when the game accepted it. The player was told that the first bus line ran before any bus had come. (live)
- Keep a bus line short. A loop of 12.8 km got 22 buses, which all set off together from the depot: the road there went from about 40 to 90% full for some weeks, and after six weeks 29 people a week rode while 1,100 waited. Buses cannot turn in the
  street, so stops on both sides make them drive round blocks; compare `length` in `lines` with the way on the map. (live)
- When something that looks right does nothing, read the game's own log (`output_log.txt` in `Cities_Data`) early: it named the wrong kind of line at once, after a long search through causes that were all in order. It also lists the mods that are loaded. (live)
- A line whose stops wait and that has no vehicle after a week will not get one by waiting. Remove it, because the people at its stops go on waiting. (live)
- People choose a way by what it costs them in time, so one bus line can be packed while another drives empty. Judge each line by itself, not transport as a whole. (the player)
- A third way over the highway, beside one crowded gate: after four weeks the gate road read 58, 59 and 63% against 70 before, the road behind it fell by about a third, and the new bridge stayed under 7%. People used the new ramp home and still left by the old gate. (live, one reading before)
- Car parks suit works better than lawns, and the game counts both as parks. (the player)
- Dense works fill one road. Five works streets, 80 m apart, with some 160 factories behind a single gate took that road from 55 to 77% within five weeks. Leave room between groups of plots and give works a second way out. (live; the
  player's advice for every kind of extraction)
- Read the ground before you plan a quarter. Five stages were drawn and two built on a tile that was a third forest, with oil and farmland on the tiles next to it, and nobody had looked; the player asked. (live)
- Police cover alone did not lift the works: after four weeks all 83 factories that got it were still level 1, like 75 others that did not. The idea had looked certain on the map. Change one thing, keep a quarter as it is beside it, and let the
  city say. (live)
- Ask what holds the levels back; nobody warns you. In a town of 5,500 with happiness 85, 239 of 412 older homes had reached level 3 or 4, but not one of 158 factories had left level 1. The game named the reasons: too few services at
  the works, which had no police cover at all, higher land value for the older homes, schooling for the new ones. The player had to ask. (live)
- Saving up is not standing still. While a town of 3,000 saved for its next stage for fifteen weeks, workplace demand rose from 46 to 73 and unemployment from 6 to 13%, because the teenagers of a family quarter finished
  school together. Every report showed it, and the assistant read only the bank. The player had to say: look at demand first, and let figures lead to actions. (live)
- A colour in the Traffic view is not a measurement. The assistant called an avenue the next bottleneck because it had turned orange; `quarters` then showed it at most a third full. Read the
  percentages before you build relief or tell the player. (live)
- So never carry a milestone's number from one map, guide or old save to another: ask `milestone` in the open city, or leaf through
  its `milestone-window`, before you promise what a goal will open. The player was told that 5,000 people would bring offices; nobody had looked, and the city itself says 7,500. On 24 maps of old saves, the first save with
  offices had anything from 7,002 to 89,480 people. That spread mixes the map's scale with when each city was saved, so it predicts nothing for a new one. (live + saves)

## A new map
- Water, power and their info views open only after the first road joins the highway. Build that road first, then look at the river and place the rest. (live)
- Build everything a quarter needs while time stands still, and zone last. A city begun this way reached 440 people in 19 weeks without a
  blackout; the earlier one had two. (live)
- Keep the price of one turbine in the bank, also when something else is urgent. A police station bought with that reserve left five houses
  without power in the first cold week. A budget of 150% carried the city until the turbine could be paid. (live)
- Paying for a step is not the same as affording it. With 15,906 in the bank, a first step of 5,040 looked fine to the assistant, but the
  second would cost nearly twice as much. The player advised saving first. Ask what is left once the whole project is paid, not only its
  first step, and save up with `settle bank=N`. (player's advice)
- Electricity runs short first in a small city: 630 people and their factories used 21 MW, nearly three turbines, when water was at 15%. (live)
- Zone work in portions too. 260 cells of factories at once stood without workers for weeks. (live)
- Raised, bridge and tunnel forms of roads look unlocked from the start. Ask for `networks unlocked=yes`, which leaves them out. (live)

## Power
- A power line does not feed a building because it comes near it. The end pole must stand in the same 38 m grid cell
  as the building's own conductive area, or next to it. An end pole about 50 m from the water tower fed nothing;
  extending it to about 22 m did. (live)
- The same mistake happened twice, the second time at a new hamlet where nothing had been built yet. A line into empty
  land has nothing to end in, so finish it only when the first building stands, and check the pole then. (live)
- An unconnected pole shows its warning on the network node, not on any building. `map-buildings` cannot show it. (live)
- Keep turbines at least 100 m from homes. One at 60 m brought a noise warning. The strongest spot is not the best one if
  people live beside it. Trees between them reduce noise (manual). (live)
- The game lets a road or public building replace homes without a word. A school once took a house this way. The mod now refuses
  and names what would go. Look for another spot first; add `replace=yes` only when the player agreed. (live)
- `first` takes the first spot that fits, not the best one. For a turbine use `sites`; `first` once chose a place with 5 MW
  where 8 were possible nearby. (live)
- Before testing that something is refused, make sure that a success would do no harm. The player may unlock building at any
  moment, also between two commands. (live)
- Leave room for squares and parks before zoning a street. Once homes stand on both sides, nothing fits any more. (live)
- A plot kept for a park, a school or a station needs its own street frontage. Three plots kept in the middle of blocks were useless when the parks
  unlocked, because homes held every street around them. Short gravel lanes saved them, but only small parks fitted: the ordinary park
  takes about 64 m. (live)
- Put a fire house near a remote hamlet from the start. The first farms burned because the only one was across town. (live)
- Read the wind before placing a turbine: `city.py sites "Wind Turbine" Wind ...`. We placed ten by convenience, at 57 to 67%
  wind. The coast had spots at 100%, where a turbine makes 8 MW instead of about 5, for the same price. A view the player has opened is visible in `shot`, so asking them to open one works too. (live)
- Turbine output moves with the weather, and much more than a first look shows. Nine turbines gave 70 MW one week and 43 the next; four gave from
  21 to 25 in another city. Count on about 60% of what they give in good wind, compare use with the lowest reading, and add power at about 80% of it.
  Waiting until use passed capacity caused two blackouts. A city of more than about 1,500 people should not depend on wind alone: suggest a second
  source, with what it costs and what it pollutes. (live)
- Budget does not scale output evenly: at 80% budget, capacity fell from 13,040 to 7,840. A second city confirmed it: from 95 to 80% budget, power fell by 30% within three days, from 131 to 92 MW. In the
  same days a cold spell raised use from 54 to 70 MW. So save on power in small steps, and with the coldest weather in mind. (live, twice)
- A fire budget of 130% instead of 100% carried the cover about 80 m further along the streets, and hardly helped where there was none. A quarter that lies beyond needs its own station. (live, once)
- The weekly balance answers late. After three new buildings and a budget change it fell from 1,272 to 653, and taking the budget back changed nothing: the buildings had caused it. Change one thing, wait
  at least a full week of the game, and take the change back once, before you name a cause. (live)
- `test-place` shows the output a turbine is expected to have at that spot. (live)
- Cold weather raises power use, because homes without a heating network heat with electricity as soon as it is below 20 C, and more with every
  degree. Use rose 19% in five days in one city, and 29% in four days in another, at 1,200 people, while the wind also fell: five turbines gave 37 MW one week and
  31 the next. Judge power by the coldest weather and the weakest wind; `checkup` tells how cold it gets, and you add the margin. (live + code)
- Short of power and cash? Raising the electricity budget to 120% took capacity from 26,480 to 30,720 within days. It
  raises running costs, so treat it as a bridge to the next turbine. (live)

## Water and sewage
- A sewage outlet reads capacity 0 until its tank has filled once. That is a start-up state, not a fault. (live + code)
- Pipes snap to a pump or outlet when the line ends on the building. (live)
- Find out which way the river runs before placing either: `current X Z`, or the arrows in the Water view. In one city the map suggested the
  wrong way, and people would have drunk what they drained. Pump upstream, outlet downstream, with the city between them. (live)
- A pipe serves about 90 m to each side. Measure to the houses on the far side of the last street, not to the street: three buildings 100 m from
  a pipe stayed dry. With streets 80 m apart every second one needs a pipe. The Water view shows the reach before anything is zoned. (live)
- Two pipes cannot cross in one piece, just like streets: lay two parts that meet on the old one. (live)

## Roads and zones
- Never infer which side traffic drives on. `status` says `drives=left` or `right`, and the arrows in the Traffic view show it. From the shape of the ramps
  alone the assistant was sure of the wrong side, told a helper that it was confirmed, and an interchange was drawn with every slip road against the traffic. A mark
  such as "assumed" in a helper's report needs a look at the game before anyone calls it settled. (live)
- A new way in moves the load to what lies behind it. An interchange flowed freely from the first week, and the two-lane street behind it became the busiest spot in
  the city. Widening it to four lanes dissolved the queue within four weeks. Look at the Traffic view behind the new road too, a few weeks after it opens. (live)
- Changing a road to one with the same price costs nothing: `Basic Road` to `Small 4 Lane Road` keeps the width, the buildings, the price and the upkeep. (live)
- Two one-way highway ends can both join one two-way road; the game sorts out the lane directions. (live)
- Smooth lanes: join curves at the midpoints between bend points. (live)
- Zone cells appear only after the batch that built the road. Zoning in the same batch finds few or none. (live)
- Drawing a different road type over an existing road is refused (ObjectCollision). Changing the type needs the game's
  own upgrade path. (live + code)
- Very short roads are allowed on open ground (16 m passed), though a 12 m power line was TooShort. (live)
- Power line poles cannot stand on a road. A refused line usually needs its end moved a few metres. (live)

## Work and education
- "Not enough educated workers" is a rule and not a mood. A building compares the schooling its staff has on average with what its level asks for. A small shop of level 1
  takes anyone; at level 2 it wants 60% with primary and 20% with high school. If the average is more than half a school short, a timer starts, and in
  the end the shop closes for good. Shops improve with land value, so parks can bring this on. (code + live)
- Newcomers bring the schooling that fits the level of the house they move into. A young city of new houses fills with adults who never went to school: 80% of those able to
  work, at 1,600 people. Schools teach only the young, so this lasts for years. (code + saves)
- What helps: a library, which gives young and middle-aged adults a small chance to learn as long as they live near it; good services and parks, which lift the houses; and no
  new shops until people have caught up. An abandoned building can be removed; a simple one grows in its place. (code; the effect of the library is not yet measured)
- A landfill fills in silence. At 2,900 people it took about 57,000 a week, and it was 88% full before anyone looked; no icon had come. Compare its figure over a few weeks and build the next step in time.
  A recycling centre (16,000) that processes 24,000 of 62,000 slowed it by 23% in six weeks, not by the 38% those figures promise. A second landfill (4,000) doubled the room at once. (live, once)
- A landfill or another large building may find no plot in works that are full. A short gravel lane behind them, away from the slip roads, costs a few hundred. Keep such a place free when you lay out the
  works. (live)
- Before adding jobs, ask how many would stay open if everyone worked (`checkup` says it). At 170 such jobs, more homes filled at once and unemployment stayed at 2 to 5%; a new industry would have stood
  empty. (live, once)
- Factories need fire cover as much as homes, and they burn more easily. New works were opened after a look at power, water and jobs only. Two fires followed within weeks, and the `FireSafety` view showed
  not one covered street in the whole works, coal plant included. Look at every service view for workplaces too, before they fill up: afterwards there was no free plot left along ten spots. (live, once)
- Families in small houses do turn an ageing town. 89 households in two portions stopped the fall but not the ageing; after 56 more, births rose from 7 to 12 to 15 a week, and the seniors'
  share went from 26 to 24 to 25% within five months. So births answer at once and the ages only slowly: judge by births first. (live, one city)
- A new quarter can lack a service without any warning. One stood for eleven weeks without fire cover, 800 m from the only fire house; the game shows it only in the `FireSafety`
  view. Look at the service views (`FireSafety`, `Health`, `CrimeRate`, `Education`) of each new quarter before its homes are zoned. (live)
- A helper knows only what it is told. The city doctor advised a second source of power that had stood for weeks, because the brief did not mention it. Write what
  was built into the brief at once. (live)
- A warning that "needs time" needs a look at its cause first. The player asked for that, and the cause was another one. (live)

## Time, money and unlocks
- A milestone window stops time while `paused` still reads False. Read `ForcedSimulationPaused`. (live)
- Setting the speed also unpauses. (live)
- The game's setters do not check milestones; only the player's panels do. We raised taxes before they were
  unlocked. Every changing command must check its own feature, and its service. (live + code)
- Some content-pack buildings have no milestone of their own and look unlocked before their service opens. (live + code)

- Loans open with the first milestone (Little Hamlet, 550 people here). Each bank makes one offer; interest is a share of
  the whole amount, spread over the term, so a longer term does not cost more in total. A loan is the player's debt:
  give the terms and let them choose. (live for the unlock, code for the rest)
- Zoning shops along a finished road when shop demand stood at 50 brought it to 4 within ten days, and added people and jobs. (live)
- Lay pipes along every road before zoning it. The first building on an unpiped stretch opens with a water warning. (live)
- The second milestone here came between 1,073 and 1,130 people and opened the fire house, the police station, a second bank
  and new land. Parks, the cemetery and high school stayed locked. The first fire came within days of it. (live)
- Compare loans by what they cost a week, not by their size. 60,000 over 260 weeks took 254 a week, and 20,000 over 52 weeks took 404. The player
  advised suggesting a loan as leverage for faster growth, and planning first what it will build, so that it pays for itself. (live for the offers)
- Swapping a loan for a bigger one is the player's call. Read the weekly balance again afterwards. (live)

- Farms: paint the district and switch Farming on before zoning Industrial inside it, so that ordinary factories do not come
  first. The first district got number 127, so use the number in the reply. Some buildings
  start as ordinary industry and may be replaced. (live)

## Looking after a grown city

From a look at three large cities, 47,000 to 93,000 people, that their player had built over years.

- "What breaks first if it grows?" says more than "what is wrong now?". A city with two warnings had room for only 6,000 more
  people before water ran out, and its next milestone was 18,000 away. (live)
- Look at ages. Two of them had 26 and 30% seniors and 4% children, with far more deaths than births. (live)
- High unemployment and open jobs go together. More jobs alone may not help; compare who is out of work with where the jobs
  are. (live)
- The worst jams were where many ways meet in one: a single bridge, a tunnel that ends at a corner, a wide road that becomes a
  street, several ramps at one junction. Follow the red back to where it starts. (live)
- A player who has built a city for years wants growth that keeps its architecture, not only its balance. One such city had trees
  on half of its streets, junctions 80 m apart, and a park within about 100 m of most homes; numbers like these can be
  read from the city and kept in a new quarter. (live)
- Plan like a city planner, in the words of a player who has done it for years: build the infrastructure before the homes; leave
  space for expansion, such as a future interchange; and leave space for public transport, so that it fits in nicely later. The
  first suburb built here had homes before power, and every one of them complained. (live)
- Zoning reaches 44 m to both sides of a road and fills what you meant to keep. Clear it (`zone Unzoned`) in every reserved strip
  before time runs. (live)
- A power line at the edge of a new quarter is not enough at first. Young houses stand too far apart to pass power on; 19
  buildings went without for weeks until the gaps had filled. Better: a line through the middle of the blocks before zoning
  did it: in the next city 65 people moved into a new quarter without one power warning. Join the line to a pole that stands: one a few
  metres beside it carries nothing. (live)
- A street cannot be drawn across another one in one piece (`ObjectCollision`). Build it in two parts that meet there. Test a
  layout again street by street while building, because each new one changes what the next may touch. (live)
- A straight row needs about 80 m to the next road for houses back to back; beside a curve it soon runs too close. (live)
- Low density brings families: nine in ten households that move in, against one in ten in high density. A child health centre
  nearby raises births by about half. Good against an ageing city. (code)
- A road type of the same width can be swapped later, for example a tree avenue for one with tram tracks. (code)
- Homes come only as fast as people want to move in. In a city of 59,000, zoning for about 1,700 people took the residential
  demand from 49 to 0 after some fifty houses and 300 people. Zone in portions and wait; a step is finished when it has filled. (live)
- The weekly balance swings widely while a quarter is built, from +114,000 to -5,000 within weeks, and settles after about a
  month. Judge money before and after, not during. (live)
- Test the later phases again after building the first. A health centre, a pole and two houses stood in the way of roads that had
  been free on the drawing. (live)
- Look for the pattern of the streets, not only their type. In one city every quarter was a straight grid, each turned its own way,
  and the curves came from the highway, the railway and the rounded roads around the edge. A suburb of curves alone looked
  foreign; straight rows in line with the next quarter, inside curved avenues, looked right to its player. (live)
- Players choose even the trees along a street. The game keeps that choice for each stretch of road. (code)
- The save keeps the history of most statistics, at most 256 values each, coarser as the city ages. (code)

## Tools around the game
- A listener that a tool runs may end with the tool's time limit. It was then left off while the game was paused, and the player's next message waited an
  answer. Keep the listener itself alive until the game is shut down (`ear.py`), and let only the waiting come and go. (live)
- A player with one screen cannot tell work from silence. Show in the game what goes on, also work that the game cannot see, such as tests; and let that be noticed
  from what really runs, because a status that depends on being remembered will be wrong. The player asked for both. (live)
- Run whatever takes more than a few seconds in the background: `settle`, but also tests, searches and builds. A command in the foreground holds back
  the player's messages until it ends. The player had to say so twice. (live)
- A mouse that rests at the edge of the screen scrolls the view away within a second. `shot` and `overlay` aim again in the moment of the picture;
  a bare `look` followed by `shot` may show another place. (live)
- Say that something is painted or built only after the command said ok. A question with buttons went out before the drawing had worked, and the player answered it at once. (live)
- The map that `show` opens hides the city in your own pictures too. Close it with `picture` before you take one. (live)
- A player's old saves are the best teacher of their style. Ask them to open an early and a late one in the game,
  and look there. What a growing city must keep true, and how one player does it: `growing.md`. (saves)
- A save from a heavily modded game may hold data and buildings that the plain game does not know. Let the game read it, with the mods it was
  built with, and do not save it again. (player's advice)
- Compare a finding with random spots before believing it. Many stations stood on free land, but so does part of any quarter; only the
  difference says something. (saves)
- `map-buildings` stops at 400 rows. Past that, "no warnings" was only true of the part we saw. `city.py problems` reads
  the whole city in pieces. Check the last line of any listing before drawing a conclusion from it. (live)
- `tail -F` on the game's log re-reads the whole file on each change from WSL. Poll it. (live)
- `awk` in a pipe can hold lines back for a long time (mawk). A silent watcher proves nothing until a fake error has
  come through it. (live)

## Built but not yet tried live

`repay-loan` follows the game's own code and passes the offline tests, but nobody has used it in a live game yet.

`line`, `test-line`, `lines` and `remove-line`: the first bus line drawn with them stood complete and got no bus in a month, while over 1,300 people waited. The mod had picked the coach line between cities, which counts as "Bus" too and
which no city depot serves. It now takes only the kinds that a player can draw, and names the kind in its answer. With that, the first city bus came within seconds, and 22 were running after two weeks. Other kinds of line are not tried yet. How they work: a bus stops on the
side of the street where the point lies, so going and coming back need a point on each side. Traffic runs on the side that `status` tells. Buses come from a depot that can reach the line, and a
new line needs some days before the first one. Look at `lines` afterwards: it names what keeps a line from running.

Still missing: terrain shaping, and finding split networks.
