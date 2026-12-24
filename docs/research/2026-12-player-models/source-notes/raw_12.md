source: https://github.com/bigdatacup/Big-Data-Cup-2026

GitHub - bigdatacup/Big-Data-Cup-2026 · GitHub

- - GitHub Universe

1. bigdatacup
2. Big-Data-Cup-2026

## Repository navigation

**Big-Data-Cup-2026**
Public

- You must be signed in to change notification settings
- Fork4 (4)
- Star16 (16)You must be signed in to star a repository

## About

No description, website, or topics provided.

### Resources

### Stars

**16** stars

### Watchers

**0** watching

### Forks

**4** forks

main

## Latest commit

## History
18 Commits
18 Commits

## Folders and files

|Name|Name|Name|Last commit message|Last commit date|
|--|--|--|--|--|
|README.md|README.md|README.md| | |
|legal.md|legal.md|legal.md| | |
|rink_coords.png|rink_coords.png|rink_coords.png| | |

## Repository files navigation

# Big Data Cup Submission Guidelines

## Submission Rules & Guidelines:

Maximum 6 pages, including figures (size limit 10GB on submission)

Format of submission:

- Define your thesis
- Provide a summary of your methodology
- Give an overview of your findings
- Identify key action points from your analysis
- Code may be included as an appendix

## Three Research Areas:

This year's Big Data Cup offers three exciting research areas to explore! Tracking data must be used in any project.

Please identify in the title which area you will be focusing on:

**1. Team Coordination**
How do teams work together? Reveal valuable insights into team strategy and execution. Examples include:

- Zone breakouts
- Forecheck
- Transition play
- Special teams configurations
**2. Skating Ability**
How can skating be evaluated aside from speed? Redefine how skating ability is viewed to offer teams a deeper understanding of player performance. Examples include:

- Skating agility and lateral movement
- Stamina over long shifts and throughout a game

- Movement profile when skating versus without the puck
**3. Player Movement**
How do players' on-puck and off-puck movements influence team dynamics and game outcomes? Develop a better understanding of player actions and their ripple effects on the ice. Examples include:

- Creating space for themselves and teammates while on the puck

- Defensive anticipation and positioning
- Offensive off-puck awareness and positioning

Note: These examples are just starting points. Let your creativity shine!

# Dataset

## Summary

The dataset is comprised of Stathletes-tracked hockey event data, as well as player tracking data generated from broadcast video. The included events have been translated from Stathletes’ raw data to enhance accessibility and interpretability. The various event types include shots, plays, takeaways, puck recoveries, dump ins, dump outs, zone entries, faceoffs and penalties. Event definitions may slightly differ from other sources. For each event, expanded details are provided and the relevant skaters and teams involved are indicated when necessary.

## Downloading the Data

https://github.com/bigdatacup/Big-Data-Cup-2026/releases/tag/Data

**Examples:**

**Event Data:** 2025-10-11.Team A.@.Team D Events.csv

**Shifts Data:** 2025-10-11 Team A @ Team D Shifts.csv

**Tracking Data (by period):** 2025-10-11 Team A @ Team D Tracking_P1.csv

**Camera Orientation Index:** camera_orientations.csv

## Event Data

- Date (e.g. ‘2020-12-23’. Format = ‘yyyy-mm-dd’)
- Home Team (e.g. ‘Team A’)
- Away Team (e.g. ‘Team B’)
- Period (range from 1-3 for regulation, 4+ for overtime)

- Clock (e.g. ‘19:34’. Format = ‘mm:ss’)
- Home Team Skaters (range from 3-6 for home skaters currently on the ice)
- Away Team Skaters (range from 3-6 for away skaters currently on the ice)
- Home Team Goals (current goals scored by the home team at the time of the event)

- Away Team Goals (current goals scored by the away team at the time of the event)
- Team (ID of the team responsible for the event)
- Player (ID of the player responsible for the event)
- Event (type of event, e.g. ‘Play’, ‘Shot’, …)
- X Coordinate (x-coordinate of where an event occurred on the ice, between -100 and 100)

- Y Coordinate (y-coordinate of where an event occurred on the ice, between -42.5 and 42.5)
- - Coordinates are from the perspective of the camera - index of team orientation in camera_orientations.csv
-
- Detail 1-4 (up to 4 supplementary details for each event, varies by event type)

- Player 2 (ID of a secondary player involved in an event, varies by event type)
- X Coordinate 2 (x-coordinate of a secondary event detail, varies by event)
- Y Coordinate 2 (y-coordinate of a secondary event detail, varies by event)

## Tracking Data

Tracking Data Definitions:

1. Image Id: A unique identifier for the game from which the player data was extracted
2. Period: Period of the game
3. Game Clock: Game Clock of the game
4. Player or Puck: “Player” if the row refers to a player, “Puck” if the row refers to the puck

5. Team: One of “Home”, “Away”, or “n/a” (if the puck)
6. Player Id: The ID or jersey number of the tracked player. Every row for a specific Player Id will have the same jersey number. Player Jersey
   Number is blank if the tracked player’s jersey number couldn’t be identified.

7. Rink Location X (Feet), Rink Location Y (Feet)
8. Rink Location Z (Feet): This column is always “1” for players and “0.02” for the puck, other than when a goal is scored. When a goal is scored, it’s the
   “Z” position of the puck (how high off the ice the puck is, in feet).

9. Goal Score: If a goal is scored, this column will be “G” for 1 “Puck” row around when the puck enters the goal. For all other rows, it will be empty.

## Shifts Data

Shifts Data Definitions:

1. Date: Date of the game
2. game_name: ID of the game
3. team_name: ID of the team
4. Player_Id: ID of the player
5. shift_number: Shift number (in increasing order) for each player
6. period: Period of the shift (range from 1-3 for regulation, 4+ for overtime)

7. start_clock: Starting clock time of the shift (e.g. ‘19:34’. Format = ‘mm:ss’)
8. end_clock: Ending clock time of the shift (e.g. ‘19:34’. Format = ‘mm:ss’)
9. shift_length: Duration of the shift (e.g. ‘19:34’. Format = ‘mm:ss’)

## Event Data Definitions

### Shot

Shot attempts that are unsuccessful (block, miss or save)

Players Involved

- Player: Shooter

Coordinates

- X,Y Coordinate: Release location

Event Details

- Detail 1: Shot Type (Deflection, Fan, Slapshot, Snapshot, Wrap around, Wristshot)
- Detail 2: Shot destination (on net, missed or blocked)
- Detail 3: Traffic (true or false)
- Detail 4: One timer (true or false)

### Goal

Shot attempts that are successful (goal)

Players Involved

- Player: Shooter

Coordinates

- X,Y Coordinate: Release location of the puck

Event Details

- Detail 1: Shot Type (Deflection, Fan, Slapshot, Snapshot, Wrap around, Wristshot)
- Detail 2: Shot destination (on net, missed or blocked)
- Detail 3: Traffic (true or false)
- Detail 4: One timer (true or false)

### Play

Pass attempts that are successful

Event Types

- Direct (e.g. a tape-to-tape pass)
- Indirect (e.g. a pass that is rimmed along the boards)

Players Involved

- Player: Passer
- Player 2: Intended pass target

Coordinates

- X,Y Coordinate: Pass release location
- X,Y Coordinate: Pass target location

Event details

Detail 1: Pass Type

- Direct (eg. a tape-to-tape pass)
- Indirect (eg. a pass that is rimmed around the boards)

### Incomplete Play

Pass attempts that are unsuccessful

Event Types

- Direct (e.g. a tape-to-tape pass)
- Indirect (e.g. a pass that is rimmed along the boards)

Players Involved

- Player: Passer
- Player 2: Intended pass target

Coordinates

- X,Y Coordinate: Pass release location
- X,Y Coordinate: Pass target location

Event details

Detail 1: Pass Type

- Direct (eg. a tape-to-tape pass)
- Indirect (eg. a pass that is rimmed around the boards)

### Takeaway

Steals, pass interceptions and won battles that lead to a change in possession

Players Involved

- Player: Skater credited with the takeaway

Coordinates

- X,Y Coordinate: Location where the skater gained possession when taking the puck away

### Puck Recovery

Possession gains initiated by retrieving a loose puck that was created by a missed/blocked/saved shot, an advance (e.g. dump-out/dump-in), a faceoff or a broken play

Players Involved

- Player: Skater who recovered the puck

Coordinates

- X,Y Coordinate: Location where skater gained possession

### Dump In/Out

Actions in which a skater intentionally concedes possession by advancing the puck up ice

Players Involved

- Player: Skater who dumped/advanced the puck

Coordinates

- X,Y Coordinate: Location where skater released the puck

Event details

- Detail 1: Possession Outcome (Retained, Lost)

### Zone Entry

Attempts to move the puck into the offensive zone from the neutral zone

Players Involved

- Player: Entry skater
- Player 2: Targeted defender

Coordinates

- X,Y Coordinate: Point of release for dumps/advances, point where puck crossed the blueline for passes and carries

Event details

- Detail 1: Entry Type (Carried, Dumped, Played)

### Faceoff Win

Faceoffs

Players Involved

- Player: Skater who won the draw
- Player 2: Skater who lost the draw

Coordinates

- X,Y Coordinate: Location of faceoff dot

### Penalty Taken

Infractions

Players Involved

- Player: Skater who took the penalty
- Player 2: Skater who drew the penalty

Coordinates

- X,Y Coordinate: Location of infraction

Event Details

- Detail 1: Infraction Type (e.g. Slashing, Tripping, Roughing, Hooking, ...)

## About

No description, website, or topics provided.

### Resources

### Stars

**16** stars

### Watchers

**0** watching

### Forks

**4** forks

## Releases

## Packages

## Contributors

Generated from bigdatacup/Big-Data-Cup-2025