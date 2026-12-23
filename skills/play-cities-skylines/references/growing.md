# How an experienced player grows a city

Measured in 202 saves of one player, 2018 to 2026: some sixty cities, from the first road to 94,000 people. Shares and totals are
the middle value of all saves at that size. How a step was built comes from 18 cities with a row of saves, 106 steps in all.
The numbers describe what worked for one good player; they are a starting point, not a law. `scripts/growth.py NAME`
reads most of this from the saves of the player you are with, but not the pauses and gaps. Their own habits come first.

## The rhythm: release land in stages

The player compares opening a new block to the way real cities release land. The authority plans the whole area, keeps the
corridors, brings in the main roads and pipes, and only then releases one stage of plots. The next stage waits until the city has
taken the last one in. So a city is a row of finished quarters, not one that is always half built. The saves show the same:

1. **Lay it out in one sitting**: about 1 km of streets, a grid of its own that joins the roads already there. The highway
   ramp, main road or rail that the quarter needs comes in the same sitting or before it.
2. **Water before homes.** 97 of 100 buildings on fresh land had a pipe within 100 m before they came. This held in cities of every size.
3. **Services and green before people.** From 5,000 to 45,000 people, about 7 in 10 new buildings on fresh land had a park
   within 300 m before they came, and about 8 in 10 a school within 800 m and a fire house and a police station within 1 km.
4. **Zone only what will fill.** About 99% of zoned land was in use in the typical save, once a city had 5,000 people.
5. **Let it run, and see that it is stable.** The player says this is deliberate. The typical pause between rounds is 9 weeks of
   the game, half of them between 5 and 15, and it is longer after a large round (11) than after a small one (8).
6. **Then release again, large or small.** A round has 1 to 3 km of streets in half of the cases, but one in ten has less than 0.6
   and one in ten more than 4.4. The next is typically twice as large or half as large as the last. So size it to the need, not to a habit.
7. **Not always next door.** 38% of releases begin within 100 m of the one before, and 44% more than 400 m away. One in six starts more
   than 200 m from anything built, to leave room for the district and for a corridor. By the last save, 41% of those gaps had homes or
   shops in them and 26% a new railway or highway; 32% had one from the start.

**Before releasing the next stage**, let time run and check all of these. The saves support the first; the rest is our advice, drawn
from what slipped. Do not wait for the last house: in the saves the last round was typically half filled when the next one opened.

- the city is stable: happiness is back to where it was (in the saves it hardly moved), people still arrive, no new warnings;
- the demand bars ask for what the stage offers;
- water, sewage and power stay under about 80% with the new people counted in (`checkup MORE_PEOPLE`), and schools and jails have room;
- the roads that lead there still flow, and the corridors for later are drawn and unzoned;
- the bank can pay for the whole stage, services included, and keep a reserve.

If one fails, fix that first. In a proposal, call the phases stages and say what opens the next one, so the player sees why it waits.

Growth slows as the city ages: roughly 30% more people a year at 5,000 to 12,000, 17% at 12,000 to 25,000, 8% at 25,000 to
45,000, and 3% after that. A big city that grows slowly is not failing.

## What comes when

| People | Homes: houses / flats | Shops | Factories | Offices | What is new |
|---|---|---|---|---|---|
| under 5,000 | 61 / 0 | 16 | 22 | 0 | power, water and pipes first; school, clinic and rubbish at about 90 buildings, fire and police at about 160, parks at about 230 |
| 5,000 to 12,000 | 59 / 0 | 16 | 21 | 0 | first flats and first offices, near the end of this stage; first real parks |
| 12,000 to 25,000 | 45 / 14 | 17 | 15 | 5 | the first train, tram or metro line; loans paid off |
| 25,000 to 45,000 | 39 / 15 | 18 | 10 | 18 | offices take the growth in jobs; streets get trees |
| over 45,000 | 22 / 25 | 20 | 8 | 18 | five lines and more; two streets in five have trees |

The shares are percentages of zoned land, each the middle value of its stage, so a row need not add up to 100. Services
unlock with milestones, which sets the earliest moment for most of them.

- **Offices take over from industry at about 10,000 people.** In six recent cities the factories
  were then replaced (two), halved (one) or left as they were (three). In some older ones they kept growing.
- **Land is bought late**: about 2,900 people per tile at 5,000 to 12,000, and 7,000 or more past 25,000.
- **For each 1,000 new people**: 1 to 1.5 km of small streets, about 0.4 km of wider ones, 0.8 km of pipe, 1 to 2 parks, and a school for
  every 3,000.
- **Money**: one or two early loans, cash close to zero in the first weeks, all loans repaid by about 10,000 to 20,000 people. Taxes stay at 9%
  for homes, and 9 to 11% for work. After that the city saves more than it spends.

## Where things go

Measured in the last saves of 14 large cities, 40,000 to 94,000 people. Distances are typical ones, in a straight line.

- **Nobody lives beside a nuisance.** In 10 of the 13 cities with factories, no home in a sample of 500 stood within 150 m of one, and in the
  other three 5% at most. The typical house is 900 m away. What does stand beside factories is almost always shops, then offices.

  | From this to the nearest home | Typical distance |
  |---|---|
  | rubbish plant or landfill | 430 m; 210 m in the city where it was closest |
  | coal, oil or nuclear power | 540 m; 280 m in the city where it was closest |
  | water treatment and outlets | 590 m |
  | cargo station or harbour | 500 m |
  | fire house, police, cemetery, crematory | 60 to 100 m: these belong in the quarter |

- **Highways pass shops and offices, not houses.** Hardly any house stands within 80 m of one, while in some cities a fifth of the shops and offices do.
  The edge of a quarter along a highway or an industrial area is therefore a place for shops and offices.
- **One kind of zone per block.** Of the ten nearest neighbours of a house, 9 to 10 are houses; among shops and offices 8 are the same kind.
- **Houses on small streets, work on wide ones.** 8% of houses stand on a wide road, against 26% of flats, 32% of offices and 41% of shops.
- **Dense near the station.** Offices are typically 240 m from one, shops 270, flats 320, houses 540.
- **A park for every block.** The typical home has one within 110 m in the newer cities and 160 m in the older ones, and in both more than 9 in 10
  homes have one within 300 m. The newer cities have three times as many, 1.8 for each 1,000 people: small and varied ones, such as playgrounds, flower and fountain
  plazas and sports courts, beside one or more large park areas. The typical home is 200 m from a school.
- **Not found:** more trees along highways where homes are near. Ask the player before assuming it is a habit.

## The cities behind it

The player's models are real cities that were planned rather than left to grow: Melbourne, Singapore and San Francisco. Ask the
player you are with for theirs; a named city says more than a list of wishes. What these three give a plan:

- **Melbourne: stages.** The planning authority of its state sets the order in which land is developed so that infrastructure keeps
  pace, and names what each stage needs ([staging guidance](https://vpa.vic.gov.au/development-staging-guidance/)). In the game: the checks before each release.
- **Singapore: the long view.** Its long-term plan maps land uses and infrastructure for 50 years and beyond, and is reviewed every ten
  ([long-term planning](https://www.ura.gov.sg/Corporate/Planning/Our-Planning-Process/Long-Term-Planning)). In the game: draw the whole district and its corridors first, and look at the plan again every few stages.
- **San Francisco: a park for everyone.** It was the first city in the United States where all residents live within a ten-minute walk, about 800 m, of a park
  ([Trust for Public Land](https://tpl.org/media-room/san-francisco-first-us-city-where-all-residents-live-within-10-minute-walk-park)). This player's cities are far closer than that.

## Room for later

- **Almost nothing is torn down.** One city went from 5,000 to 38,000 people while about 140 of its buildings disappeared. Better: a
  quarter that is right the first time costs less than one that is rebuilt.
- **Stations fit because there was space.** Of 74 stations placed inside grown quarters, 54% stood on a spot that was still free, against
  20% of random spots beside a street there. The player says this space is left on purpose. The numbers support it but cannot prove it.
- **Streets change in place.** About 3 in 100 stretches changed between two saves: most often trees were added, then came wider roads and tram tracks.
  So choose a width that can carry trees or a tram later.

## Where to do better than the saves

The same saves show what slips, also with a careful player. An assistant can watch these all the time.

- **Water and sewage were extended at the last moment**, at about 94 and 97% in use, and power at 86%. Each step then left them about 65% used.
  Copy the size of the step, a third to a half more, but take it at about 80%.
- **Jails and schools were often over their limit**: jails in 49 of 120 saves, schools in 34. `checkup` shows both.
- **Traffic flow fell from 94% to 79%** between the smallest and the largest cities. Lines came late; plan the corridor early and build
  the first line when the flow starts to fall.
- **Cities age.** From about 20,000 people, about a quarter were seniors. Add low homes and child care in every stage, not only at the start.

## How sure this is

- Order is certain: the game numbers everything it builds, and the numbers only rise. Buildings removed before a save leave no trace.
- The share in use at the moment a service grew is an estimate, from capacity in the game's history and use per person at the saves around it.
- Pauses come from 267 rounds in 23 cities, in the years for which the game keeps the history by the week or two. Building that went
  on within two weeks counts as one round. The dates are estimates from how fast the built area grew.
- These cities did well (happiness 80 to 86 in the middle of each stage), but no two were built differently to compare. So this shows
  how a good player builds, not that each habit is the cause.
