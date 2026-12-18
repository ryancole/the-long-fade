# Book One as an RTS: Design Notes

An adaptation of Book One as a real-time strategy campaign: hero-led, with small armies. These are early design notes, not series lore. Nothing here changes the book.

## Shape of the Game

- **Hero-led, small armies.** Each side fields a few heroes and a handful of regular troops, counted in twos and threes, not dozens. This keeps the book's scale (a platoon of about 30) and makes every loss matter: the book's deaths happen in the game too.
- **Two factions, one campaign.** Missions alternate between the Concordat mission and the Stayers, then come together at the end.
- **Senn is never playable.** His chapters become the briefings between missions: his office, his orders, and a light-delay countdown as the order crosses to Earth.

## The Factions

| | Concordat mission | Stayers (the Commonweal) |
|---|---|---|
| **Base** | Site Kestrel, built around the dropship | Prinston: farms, glass houses, the Fingers |
| **Regular troops** | Squads in assist frames, tracked carriers, drones, sentries | Militia with muzzle-loaders, scouts, runners from the other villages |
| **Resources** | Power cells, and **oxygen**, which caps army size | Grain and timber, and **people**, who are hard to replace |
| **Strengths** | Firepower, drone vision, resupply by air | They know the land: tall grass hides units, ruins give cover |
| **Weaknesses** | **Earth's gravity**: units tire, slow down and need oxygen. Anything carried home counts against the dropship's 40 kg return budget | Old weapons and a small population; every loss counts |

## Mechanics From the Book

- **Light delay.** Senn's orders arrive on a visible countdown. When one lands, it rewrites the mission's objectives.
- **Gravity and oxygen.** Concordat units have stamina. Marching, fighting and carrying drain it; oxygen restores it. Long marches are a resource problem.
- **Weather.** Storms ground drones and hide movement; floods cut off routes. This is how the Stayers even the odds.
- **Drone sight cones.** The box must never be seen. Stayer missions have a stealth layer: move it, hide it, keep it out of sight.
- **Tall grass.** Stayer units in grass are hidden until something comes close or a drone passes over.
- **Losses carry over.** Named soldiers who die stay dead for the rest of the campaign, as in the book.

## Heroes

### Concordat

- **Sgt. Aurel Danek:** squad leader.
  - *Rally:* briefly restores stamina to nearby squads.
  - *Steady* (passive): his units take fewer losses when he is near.
  - Earth wears on him like everyone else: he has to stop and catch his breath.
- **Spc. Teo Lasker:** tech.
  - Repairs carriers and sentries.
  - *Hack:* blinds an enemy drone.
  - In mission 8, he has to survive.
- **Analyst Noor Seline:** support.
  - *Bug:* plants a listening device that reveals the fog of war around it.
  - Marks targets.
  - An ally early on, an enemy hero once Danek defects.
- **Capt. Severin Adeyemi:** commander.
  - *Resupply:* calls in oxygen by air from the dropship.
  - An enemy hero in missions 7 and 8.

### Stayers

- **Tob Wend:** not a fighter.
  - Carries the box. If he is caught with it, the mission is lost.
  - Hides in tall grass and reads the land.
  - Decodes the engravings between missions; each decoding is a reward screen.
- **Brannoch:** speaker for Prinston.
  - *Muster:* calls up militia from the other villages.
  - His loyalty shifts at the start of mission 7, when the Commonweal decides to hand the box over.
- **Wil Crane:** sharpshooter.
  - Long range, slow reload, deadly from high ground.
  - Holds the barn loft like a tower in mission 7, and dies there.
- **Marrit Fen:** healer.
  - Her tincture slows bleeding but doesn't cure. Stayer medicine stays limited, as in the book.

## The Campaign

| # | Mission | Side | Chapters | Objective | Ends with |
|---|---|---|---|---|---|
| 1 | **After the Storm** | Stayers | 1, 4, 6 | Economy tutorial: rebuild Prinston's fields after the storm while keeping Tob and the box out of drone sight | Offworlders arrive in the square. Tob's first decoding is the reward screen |
| 2 | **Descent** | Concordat | 2, 3, 5 | Base tutorial: build Kestrel around the dropship, learn the oxygen mechanic, sweep the grid squares | A ruin floor collapses during the sweep, and Tenn is lost |
| 3 | **Friction** | Concordat | 7 | Survey four grid squares in grass country while Stayers harass from cover. Bonus objective: don't fire on the farms | Marsh is killed by a single shot nobody saw |
| 4 | **The Searches** | Stayers | 8, 9 | A shell game: soldiers search barn by barn, and you keep moving the box ahead of them. You can't win a straight fight | You win by confessing under the Fingers. Cutscene: Seline's bug heard it all |
| 5 | **The Trade** | Concordat | 10–12 | Escort: get Danek's squad 12 km to Prinston with the medicine case before the oxygen runs out | The refusal. On the way back, Lasker shows Danek the specimen case |
| 6 | **The Grave** | Concordat (Danek alone) | 13–15 | Night stealth: Danek reaches Prinston alone, avoiding Seline's microdrones | Tob shows him the rubbing, and Danek recognizes the map of Mars |
| 7 | **The Raid** | Concordat, then defector | 16–18 | Assault Prinston with all three squads. Wil Crane holds the barn loft | Senn's order lands on its countdown and **Danek defects mid-battle**: your army turns hostile, and you keep only Danek and Lasker, now protecting the villagers. Win by reaching the box first |
| 8 | **The Signal** | Defector and Stayers | 19–21 | Hold the dropship's systems bay until the transmission to Wendell finishes, while the platoon closes in. Tob's militia makes a distraction outside the wire | Victory is surrendering on your own terms. Ending: the dropship lifts off, Tob watches, and Wendell decodes (chapters 22–24, epilogue) |

### Why this order works

- The player learns both factions' economies before missions start mixing them.
- Tob's decoding runs through missions 1, 4 and the briefings, so the player pieces the man-made collapse together the way the reader does.
- The defection in mission 7 is the set piece: the army you built over five missions turns on you.
- Mission 8 puts both heroes on the same side for the first time.

## Departures From the Book

Changes made for play. The book stays as written.

- **Mission 1** turns Tob's quiet days into an economy tutorial.
- **Brannoch's Muster** and militia from the other villages make the Stayer side bigger than it is on the page.
- **Mission 6** turns Danek's walk to the grave into a stealth mission against Seline's microdrones.
- **Mission 8:** in the book, Tob only watches from the edge of things (chapter 22). Here his militia creates a distraction outside Kestrel's wire, so the two sides finally fight together.

## Open Questions

- Is there a skirmish or multiplayer mode beyond the campaign? If so, the factions need balancing beyond the story's scale.
- How are Senn's briefings presented: a playable desk screen, or cinematics?
- Does Wendell get a playable epilogue (for example, a decoding puzzle), or a cinematic?
