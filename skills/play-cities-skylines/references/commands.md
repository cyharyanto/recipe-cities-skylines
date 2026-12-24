# Commands

Coordinates are metres, x east and z north, 0,0 at the map centre. A tile is 1920 m; a zoning cell is 8 m.

Always available:

    status (also: which side traffic drives on) | tiles | survey X1 Z1 X2 Z2 [step=80]
    networks [filter] | buildings [filter]              names, prices, unlocked or not; unlocked=yes lists only what can be built now
    current X Z [reach=300]                             which way the water near a spot runs
    problems                                            every warning icon: buildings, poles, pipes, roads
    loans                                               each bank's offer, its full cost, and what is owed
    inspect ID | milestone                              a building's state and what it needs to improve; the next goal, and what each locked zone and feature waits for
    milestone-window open|next|previous|close           the game's own window with all that each milestone opens; `shot` reads it. Close it again: the view is the player's
    resources Fertility X1 Z1 X2 Z2 [step=120]          also Forest, Oil, Ore, Pollution, Wind; 0 to 255, wind in percent
    districts | trees [filter]
    map-people X1 Z1 X2 Z2                              for each building: its kind and level, homes lived in, ages, people without work, jobs filled and in all
    map-traffic X1 Z1 X2 Z2 [least=0]                   for each street: how full it is in percent, as in the Traffic view, and its noise
    reach LandValue X1 Z1 X2 Z2 [step=80]               what the game spreads over the land: FireDepartment, PoliceDepartment, HealthCare, EducationElementary, PublicTransport,
                                                        Entertainment, NoisePollution, CrimeRate ... More is more; each kind has its own scale, so compare spots, not kinds
    stats | history                                     every vital sign today; and over the life of the city, from its save
    sketch-line COLOUR WIDTH X Z X Z ... | sketch-area ... | sketch-note X Z "TEXT" | sketch-clear      paint only, nothing is built;
                                                        green, blue, yellow, pine, brown, teal, white or pink
    overlay Electricity [WindPower] | overlay None                  opens or closes an info view (`city.py overlay` photographs it)
    map-roads X1 Z1 X2 Z2 | map-buildings X1 Z1 X2 Z2   ids, for removal; one-way roads and highways are listed the way their traffic runs
    test-road ... | test-place ...                      the game's verdict, price and weekly upkeep, without building
    lines                                               every transport line: stops, vehicles, riders, who waits, and what keeps it from running
    levers | view                                       every budget (day/night) and tax; where the player is looking
    map-zones X1 Z1 X2 Z2                               how many cells of each zone lie in each square of 80 m
    test-line Bus X Z X Z ...                           where its stops would come to stand, and its upkeep, without making it
    look X Z [size=800] [turn=0] [tilt=60] | shot
    say TEXT                                            a line in the chat box
    ask one|many QUESTION ANSWER ANSWER ...             a question with 2 to 6 answers to click; tabs between them, so use `city.py ask`
    ask-screen                                          asks the player for the screen; they can take it back with a button; until their yes, look, shot, overlay, milestone-window, picture and sketches are refused
    doing [TEXT]                                        the status line above it; without text, that you wait for the player

Only while unlocked:

    road "Basic Road" X1 Z1 X2 Z2 [bend=X,Z] [h1=0] [h2=0]     also pipes, power lines, tracks
    place "Wind Turbine" X Z [angle=0]                         roadside buildings snap and turn to the road
    ... replace=yes                                     for road, place and upgrade-road (and their tests), after the player agreed to lose
                                                        the buildings that the refusal named
    zone ResidentialLow X1 Z1 X2 Z2                            Unzoned clears; zoned cells are not repainted
    upgrade-road ID "Gravel Road"                       changes one stretch in place
    plant "NAME" X1 Z1 X2 Z2 [spacing=16]               trees, 10 each; an area without width is a neat row
    district "Name" X1 Z1 X2 Z2                         paints a new district
    policy DISTRICT Farming on|off                      district 0 is the whole city
    line Bus X Z X Z ...                                calls at each point in turn and begins again; also Tram, Trolleybus, Metro, Train, Monorail, Ferry
    remove-line ID
    remove-road ID | remove-building ID | buy-tile X Z
    take-loan BANK | repay-loan BANK                    BANK is 1 to 3
    tax Residential 9 | budget Electricity 100 | time 0..3 | save
    close-milestone                                     only the milestone window; any other window is the player's to answer

## Whole jobs

`scripts/city.py` also does complete jobs, with the order and the checks built in. Prefer them to doing the steps by hand.

    city.py street "Gravel Road" X,Z X,Z ... zone=ResidentialLow goes-on=end    tests all of it, then road, pipe, and zoning last;
                                                                    goes-on= start, end, both or none: from where you will continue it, so that no home closes it;
                                                                    pipe=NAME where the pipe is another than Water Pipe
    city.py keep X,Z X,Z                                            after zoning: frees the ground ahead of a street that will go on, along its own direction; a point on it,
                                                                    then its end or the crossing where it goes on. It changes nothing where a building stands
    city.py map OUT.svg [proposal.json]                             the land from above, with a proposal drawn on it;
                                                                    "main-roads": ["NAME*"] in the proposal draws those thicker
    city.py show proposal.json                                      opens the map in the game and paints the plan on the ground
    city.py sketch proposal.json | clear                            the same proposal painted on the ground in the game
    city.py settle [WEEKS] [people=N] [bank=N]                      lets time run until little moves, stops at new trouble, a milestone, or when the player presses their button or pauses the game,
                                                                    pauses and compares; takes up to two minutes, so run it in the background;
                                                                    knowing=NoEducatedWorkers runs on through a warning whose cause is being treated;
                                                                    bank=30000 saves up for the next step
    city.py land                                                    tiles for sale: price, how much slopes less than 4%, water
    city.py level X Z [length]                                      a lane that stays at one height, as points for `street`
    city.py checkup [MORE_PEOPLE]                                   the figures side by side, best and worst years, and what more people would use
    city.py quarters [size=400] [X1 Z1 X2 Z2]                       a table of the city in squares: people, ages, homes, jobs, people without work, the fullest street
    city.py notes | note "TEXT" | note intent "WORDS" | note inspection "TEXT"               the city's notebook: shows it (and warns when an older save is open); adds a step; adds a lasting wish of the player
    city.py levels [X1 Z1 X2 Z2]                                    how many homes, shops, works and offices stand at each level, how happy they are, and what the game says holds them back
    city.py chart traffic|people|seniors|open-jobs|without-work|LandValue|... [show=yes]
                                                                    one figure as a map; show=yes opens it in the game for the player
    city.py style X Z [reach]                                       what stands in a quarter, by name and number
    city.py style X Z [reach] homes=NAME streets=NAME near=NAME     measures what you named: grid, blocks, distances; repeat a word for more names, * stands for anything
    city.py wake [full=85] [demand=70] [street=90] [many=3] [fires=1] [cash=3000] [inspect=13]   what wakes you, and stops `settle`: a capacity in percent, a demand bar, one crowded street (this one only wakes you), buildings with one warning (one is enough for a building that the city itself runs),
                                                                    burning buildings, money in the bank; without=garbage-processing leaves out a capacity that may
                                                                    be full here, as when a landfill takes what the recycling centre cannot; ignore=Pollution,NoCustomers
                                                                    silences warnings that belong to the city the player wants
    city.py price plan.txt                                          tests every road and building in a plan and adds up the cost and the upkeep;
                                                                    says what the bank and the weekly balance become, and when the money is back
    city.py ask "Question" "Answer" "Answer" ... [many=yes]         a question with answers to click in the game; many=yes lets the player tick several
    city.py wire X,Z X,Z ...                                        a power line, moving poles a little where they do not fit
    city.py first 'place "Regular Park"' X,Z X,Z ...                builds at the first spot the game accepts
    city.py sites "Wind Turbine" Wind X1 Z1 X2 Z2 [count]           strongest spots that fit; builds nothing
    city.py problems                                                every warning in the city, however large it is
    city.py overlay Electricity X Z [size] [tilt]                   photographs an info view and closes it again
    scripts/record.py start | wait [45] | note "TEXT" | stop           follows the player and writes down what changes in the city (references/watching-mode.md); `wait` ends when they did
                                                                    something and then paused, and prints it. While it runs, city.py changes nothing
    scripts/record.py read FILE [MINUTES]                             a whole recording, in portions of ten minutes
    scripts/ear.py                                                    waits for the player or an alarm, prints it, ends; run it in the background
    scripts/game_text.py WORDS                                        searches the installed game's own help
    ./install.sh                                                    builds, tests, and installs; refuses while the game runs
