source: https://github.com/Zmalski/NHL-API-Reference/issues/87

Shift charts completely missing · Issue #87 · Zmalski/NHL-API-Reference

1. 1 more breadcrumb items
2. NHL-API-Reference

## Repository navigation

# Shift charts completely missing #87

Open

Shift charts completely missing#87

## Description

AndrewPocoroba

opened on Mar 9, 2026

I'm finding that some shift charts are totally missing, making it impossible to calculate advanced stats.

shift chart:
https://api.nhle.com/stats/rest/en/shiftcharts?cayenneExp=gameId=2025020171

playbyplay proving there is "some" data on this game.
https://api-web.nhle.com/v1/gamecenter/2025020171/play-by-play

I'm investigating why, and work arounds. Please let me know if you have any. Perhaps this is intentional to persuade us to pay for data.

I'll point out, this DOES have shift information. So it's somewhere.
http://shiftchart.com/game/2025-10-30-islanders-hurricanes

👀React with 👀1Reacted by Peter Hassett

## Activity
1. ### AndrewPocoroba commented on Mar 14, 2026

   AndrewPocoroba

   on Mar 14, 2026

   Author

   More actions

   Did some debugging, and literally a whole block of sequential games are missing data. This is consistent in both 2025, and 2024.

   edit: It's currently populating, so I may be back for a second edit, but 2023 has all shiftdata for regular and playoff games. So it may be that seasons before this will have complete shift data too.

2025:
   Calling API: https://api.nhle.com/stats/rest/en/shiftcharts?cayenneExp=gameId=2025020108
   ⚠️ No shift data found for game 2025020108 - recorded in GameMissingShiftData
   Calling API: https://api.nhle.com/stats/rest/en/shiftcharts?

cayenneExp=gameId=2025020107
   ⚠️ No shift data found for game 2025020107 - recorded in GameMissingShiftData
   Calling API: https://api.nhle.com/stats/rest/en/shiftcharts?cayenneExp=gameId=2025020106

⚠️ No shift data found for game 2025020106 - recorded in GameMissingShiftData
   Calling API: https://api.nhle.com/stats/rest/en/shiftcharts?cayenneExp=gameId=2025020105
   ⚠️ No shift data found for game 2025020105 - recorded in GameMissingShiftData

Calling API: https://api.nhle.com/stats/rest/en/shiftcharts?cayenneExp=gameId=2025020104
   ⚠️ No shift data found for game 2025020104 - recorded in GameMissingShiftData
   Calling API: https://api.nhle.com/stats/rest/en/shiftcharts?

cayenneExp=gameId=2025020103
   ⚠️ No shift data found for game 2025020103 - recorded in GameMissingShiftData
   Calling API: https://api.nhle.com/stats/rest/en/shiftcharts?cayenneExp=gameId=2025020102

⚠️ No shift data found for game 2025020102 - recorded in GameMissingShiftData
   Calling API: https://api.nhle.com/stats/rest/en/shiftcharts?cayenneExp=gameId=2025020101
   ⚠️ No shift data found for game 2025020101 - recorded in GameMissingShiftData

Calling API: https://api.nhle.com/stats/rest/en/shiftcharts?cayenneExp=gameId=2025020100
   ⚠️ No shift data found for game 2025020100 - recorded in GameMissingShiftData
   Calling API: https://api.nhle.com/stats/rest/en/shiftcharts?

cayenneExp=gameId=2025020099
   ⚠️ No shift data found for game 2025020099 - recorded in GameMissingShiftData
   Calling API: https://api.nhle.com/stats/rest/en/shiftcharts?cayenneExp=gameId=2025020098

⚠️ No shift data found for game 2025020098 - recorded in GameMissingShiftData
   Calling API: https://api.nhle.com/stats/rest/en/shiftcharts?cayenneExp=gameId=2025020097
   ⚠️ No shift data found for game 2025020097 - recorded in GameMissingShiftData

Calling API: https://api.nhle.com/stats/rest/en/shiftcharts?cayenneExp=gameId=2025020096
   ⚠️ No shift data found for game 2025020096 - recorded in GameMissingShiftData
   Calling API: https://api.nhle.com/stats/rest/en/shiftcharts?

cayenneExp=gameId=2025020095
   ⚠️ No shift data found for game 2025020095 - recorded in GameMissingShiftData
   Calling API: https://api.nhle.com/stats/rest/en/shiftcharts?cayenneExp=gameId=2025020094

⚠️ No shift data found for game 2025020094 - recorded in GameMissingShiftData
   Calling API: https://api.nhle.com/stats/rest/en/shiftcharts?cayenneExp=gameId=2025020093
   ⚠️ No shift data found for game 2025020093 - recorded in GameMissingShiftData

Calling API: https://api.nhle.com/stats/rest/en/shiftcharts?cayenneExp=gameId=2025020092
   ⚠️ No shift data found for game 2025020092 - recorded in GameMissingShiftData
   Calling API: https://api.nhle.com/stats/rest/en/shiftcharts?

cayenneExp=gameId=2025020091
   ⚠️ No shift data found for game 2025020091 - recorded in GameMissingShiftData
   Calling API: https://api.nhle.com/stats/rest/en/shiftcharts?cayenneExp=gameId=2025020090

⚠️ No shift data found for game 2025020090 - recorded in GameMissingShiftData
   Calling API: https://api.nhle.com/stats/rest/en/shiftcharts?cayenneExp=gameId=2025020089
   ⚠️ No shift data found for game 2025020089 - recorded in GameMissingShiftData

Calling API: https://api.nhle.com/stats/rest/en/shiftcharts?cayenneExp=gameId=2025020088
   ⚠️ No shift data found for game 2025020088 - recorded in GameMissingShiftData
   Calling API: https://api.nhle.com/stats/rest/en/shiftcharts?

cayenneExp=gameId=2025020087
   ⚠️ No shift data found for game 2025020087 - recorded in GameMissingShiftData
   Calling API: https://api.nhle.com/stats/rest/en/shiftcharts?cayenneExp=gameId=2025020086

⚠️ No shift data found for game 2025020086 - recorded in GameMissingShiftData
   Calling API: https://api.nhle.com/stats/rest/en/shiftcharts?cayenneExp=gameId=2025020085
   ⚠️ No shift data found for game 2025020085 - recorded in GameMissingShiftData

Calling API: https://api.nhle.com/stats/rest/en/shiftcharts?cayenneExp=gameId=2025020084
   ⚠️ No shift data found for game 2025020084 - recorded in GameMissingShiftData
   Calling API: https://api.nhle.com/stats/rest/en/shiftcharts?

cayenneExp=gameId=2025020083
   ⚠️ No shift data found for game 2025020083 - recorded in GameMissingShiftData
   Calling API: https://api.nhle.com/stats/rest/en/shiftcharts?cayenneExp=gameId=2025020082

⚠️ No shift data found for game 2025020082 - recorded in GameMissingShiftData
   Calling API: https://api.nhle.com/stats/rest/en/shiftcharts?cayenneExp=gameId=2025020081
   ⚠️ No shift data found for game 2025020081 - recorded in GameMissingShiftData

Calling API: https://api.nhle.com/stats/rest/en/shiftcharts?cayenneExp=gameId=2025020080
   ⚠️ No shift data found for game 2025020080 - recorded in GameMissingShiftData
   Calling API: https://api.nhle.com/stats/rest/en/shiftcharts?

cayenneExp=gameId=2025020079
   ⚠️ No shift data found for game 2025020079 - recorded in GameMissingShiftData
   Calling API: https://api.nhle.com/stats/rest/en/shiftcharts?cayenneExp=gameId=2025020078

⚠️ No shift data found for game 2025020078 - recorded in GameMissingShiftData
   Calling API: https://api.nhle.com/stats/rest/en/shiftcharts?cayenneExp=gameId=2025020077
   ⚠️ No shift data found for game 2025020077 - recorded in GameMissingShiftData

Calling API: https://api.nhle.com/stats/rest/en/shiftcharts?cayenneExp=gameId=2025020076
   ⚠️ No shift data found for game 2025020076 - recorded in GameMissingShiftData
   Calling API: https://api.nhle.com/stats/rest/en/shiftcharts?

cayenneExp=gameId=2025020075
   ⚠️ No shift data found for game 2025020075 - recorded in GameMissingShiftData
   Calling API: https://api.nhle.com/stats/rest/en/shiftcharts?cayenneExp=gameId=2025020074

⚠️ No shift data found for game 2025020074 - recorded in GameMissingShiftData
   Calling API: https://api.nhle.com/stats/rest/en/shiftcharts?cayenneExp=gameId=2025020073
   ⚠️ No shift data found for game 2025020073 - recorded in GameMissingShiftData

Calling API: https://api.nhle.com/stats/rest/en/shiftcharts?cayenneExp=gameId=2025020072
   ⚠️ No shift data found for game 2025020072 - recorded in GameMissingShiftData
   Calling API: https://api.nhle.com/stats/rest/en/shiftcharts?

cayenneExp=gameId=2025020071
   ⚠️ No shift data found for game 2025020071 - recorded in GameMissingShiftData
   Calling API: https://api.nhle.com/stats/rest/en/shiftcharts?cayenneExp=gameId=2025020070

⚠️ No shift data found for game 2025020070 - recorded in GameMissingShiftData
   Calling API: https://api.nhle.com/stats/rest/en/shiftcharts?cayenneExp=gameId=2025020069
   ⚠️ No shift data found for game 2025020069 - recorded in GameMissingShiftData

Calling API: https://api.nhle.com/stats/rest/en/shiftcharts?cayenneExp=gameId=2025020068
   ⚠️ No shift data found for game 2025020068 - recorded in GameMissingShiftData
   Calling API: https://api.nhle.com/stats/rest/en/shiftcharts?

cayenneExp=gameId=2025020067
   ⚠️ No shift data found for game 2025020067 - recorded in GameMissingShiftData
   Calling API: https://api.nhle.com/stats/rest/en/shiftcharts?cayenneExp=gameId=2025020066

⚠️ No shift data found for game 2025020066 - recorded in GameMissingShiftData
   Calling API: https://api.nhle.com/stats/rest/en/shiftcharts?cayenneExp=gameId=2025020065
   ⚠️ No shift data found for game 2025020065 - recorded in GameMissingShiftData

Calling API: https://api.nhle.com/stats/rest/en/shiftcharts?cayenneExp=gameId=2025020064
   ⚠️ No shift data found for game 2025020064 - recorded in GameMissingShiftData
   Calling API: https://api.nhle.com/stats/rest/en/shiftcharts?

cayenneExp=gameId=2025020063
   ⚠️ No shift data found for game 2025020063 - recorded in GameMissingShiftData
   Calling API: https://api.nhle.com/stats/rest/en/shiftcharts?cayenneExp=gameId=2025020062

⚠️ No shift data found for game 2025020062 - recorded in GameMissingShiftData
   Calling API: https://api.nhle.com/stats/rest/en/shiftcharts?cayenneExp=gameId=2025020061
   ⚠️ No shift data found for game 2025020061 - recorded in GameMissingShiftData

Calling API: https://api.nhle.com/stats/rest/en/shiftcharts?cayenneExp=gameId=2025020060
   ⚠️ No shift data found for game 2025020060 - recorded in GameMissingShiftData
   Calling API: https://api.nhle.com/stats/rest/en/shiftcharts?

cayenneExp=gameId=2025020059
   ⚠️ No shift data found for game 2025020059 - recorded in GameMissingShiftData
   Calling API: https://api.nhle.com/stats/rest/en/shiftcharts?cayenneExp=gameId=2025020058

⚠️ No shift data found for game 2025020058 - recorded in GameMissingShiftData
   Calling API: https://api.nhle.com/stats/rest/en/shiftcharts?cayenneExp=gameId=2025020057
   ⚠️ No shift data found for game 2025020057 - recorded in GameMissingShiftData

2024:
   Calling API: https://api.nhle.com/stats/rest/en/shiftcharts?cayenneExp=gameId=2024021291
   ⚠️ No shift data found for game 2024021291 - recorded in GameMissingShiftData
   Calling API: https://api.nhle.com/stats/rest/en/shiftcharts?

cayenneExp=gameId=2024021290
   ⚠️ No shift data found for game 2024021290 - recorded in GameMissingShiftData
   Calling API: https://api.nhle.com/stats/rest/en/shiftcharts?cayenneExp=gameId=2024021289

⚠️ No shift data found for game 2024021289 - recorded in GameMissingShiftData
   Calling API: https://api.nhle.com/stats/rest/en/shiftcharts?cayenneExp=gameId=2024021288
   ⚠️ No shift data found for game 2024021288 - recorded in GameMissingShiftData

Calling API: https://api.nhle.com/stats/rest/en/shiftcharts?cayenneExp=gameId=2024021287
   ⚠️ No shift data found for game 2024021287 - recorded in GameMissingShiftData
   Calling API: https://api.nhle.com/stats/rest/en/shiftcharts?

cayenneExp=gameId=2024021286
   ⚠️ No shift data found for game 2024021286 - recorded in GameMissingShiftData
   Calling API: https://api.nhle.com/stats/rest/en/shiftcharts?cayenneExp=gameId=2024021285

⚠️ No shift data found for game 2024021285 - recorded in GameMissingShiftData
   Calling API: https://api.nhle.com/stats/rest/en/shiftcharts?cayenneExp=gameId=2024021284
   ⚠️ No shift data found for game 2024021284 - recorded in GameMissingShiftData

Calling API: https://api.nhle.com/stats/rest/en/shiftcharts?cayenneExp=gameId=2024021283
   ⚠️ No shift data found for game 2024021283 - recorded in GameMissingShiftData
   Calling API: https://api.nhle.com/stats/rest/en/shiftcharts?

cayenneExp=gameId=2024021282
   ⚠️ No shift data found for game 2024021282 - recorded in GameMissingShiftData
   Calling API: https://api.nhle.com/stats/rest/en/shiftcharts?cayenneExp=gameId=2024021281

⚠️ No shift data found for game 2024021281 - recorded in GameMissingShiftData
   Calling API: https://api.nhle.com/stats/rest/en/shiftcharts?cayenneExp=gameId=2024021280
   ⚠️ No shift data found for game 2024021280 - recorded in GameMissingShiftData

Calling API: https://api.nhle.com/stats/rest/en/shiftcharts?cayenneExp=gameId=2024021279
   ⚠️ No shift data found for game 2024021279 - recorded in GameMissingShiftData
   Calling API: https://api.nhle.com/stats/rest/en/shiftcharts?

cayenneExp=gameId=2024021278
   ⚠️ No shift data found for game 2024021278 - recorded in GameMissingShiftData
   Calling API: https://api.nhle.com/stats/rest/en/shiftcharts?cayenneExp=gameId=2024021277

⚠️ No shift data found for game 2024021277 - recorded in GameMissingShiftData
   Calling API: https://api.nhle.com/stats/rest/en/shiftcharts?cayenneExp=gameId=2024021276
   ⚠️ No shift data found for game 2024021276 - recorded in GameMissingShiftData

Calling API: https://api.nhle.com/stats/rest/en/shiftcharts?cayenneExp=gameId=2024021275
   ⚠️ No shift data found for game 2024021275 - recorded in GameMissingShiftData
   Calling API: https://api.nhle.com/stats/rest/en/shiftcharts?

cayenneExp=gameId=2024021274
   ⚠️ No shift data found for game 2024021274 - recorded in GameMissingShiftData
   Calling API: https://api.nhle.com/stats/rest/en/shiftcharts?cayenneExp=gameId=2024021273

⚠️ No shift data found for game 2024021273 - recorded in GameMissingShiftData
   Calling API: https://api.nhle.com/stats/rest/en/shiftcharts?cayenneExp=gameId=2024021272
   ⚠️ No shift data found for game 2024021272 - recorded in GameMissingShiftData

Calling API: https://api.nhle.com/stats/rest/en/shiftcharts?cayenneExp=gameId=2024021271
   ⚠️ No shift data found for game 2024021271 - recorded in GameMissingShiftData
   Calling API: https://api.nhle.com/stats/rest/en/shiftcharts?

cayenneExp=gameId=2024021270
   ⚠️ No shift data found for game 2024021270 - recorded in GameMissingShiftData
   Calling API: https://api.nhle.com/stats/rest/en/shiftcharts?cayenneExp=gameId=2024021269

⚠️ No shift data found for game 2024021269 - recorded in GameMissingShiftData
   Calling API: https://api.nhle.com/stats/rest/en/shiftcharts?cayenneExp=gameId=2024021268
   ⚠️ No shift data found for game 2024021268 - recorded in GameMissingShiftData

Calling API: https://api.nhle.com/stats/rest/en/shiftcharts?cayenneExp=gameId=2024021267
   ⚠️ No shift data found for game 2024021267 - recorded in GameMissingShiftData
   Calling API: https://api.nhle.com/stats/rest/en/shiftcharts?

cayenneExp=gameId=2024021266
   ⚠️ No shift data found for game 2024021266 - recorded in GameMissingShiftData
   Calling API: https://api.nhle.com/stats/rest/en/shiftcharts?cayenneExp=gameId=2024021265

⚠️ No shift data found for game 2024021265 - recorded in GameMissingShiftData
   Shift Charts Progress: 1550/72426 | Remaining: 70876 | Elapsed: 324s
   Calling API: https://api.nhle.com/stats/rest/en/shiftcharts?

cayenneExp=gameId=2024021264
   ⚠️ No shift data found for game 2024021264 - recorded in GameMissingShiftData
   Calling API: https://api.nhle.com/stats/rest/en/shiftcharts?cayenneExp=gameId=2024021263

⚠️ No shift data found for game 2024021263 - recorded in GameMissingShiftData
   Calling API: https://api.nhle.com/stats/rest/en/shiftcharts?cayenneExp=gameId=2024021262
   ⚠️ No shift data found for game 2024021262 - recorded in GameMissingShiftData

Calling API: https://api.nhle.com/stats/rest/en/shiftcharts?cayenneExp=gameId=2024021261
   ⚠️ No shift data found for game 2024021261 - recorded in GameMissingShiftData
   Calling API: https://api.nhle.com/stats/rest/en/shiftcharts?

cayenneExp=gameId=2024021260
   ⚠️ No shift data found for game 2024021260 - recorded in GameMissingShiftData
   Calling API: https://api.nhle.com/stats/rest/en/shiftcharts?cayenneExp=gameId=2024021259

⚠️ No shift data found for game 2024021259 - recorded in GameMissingShiftData
   Calling API: https://api.nhle.com/stats/rest/en/shiftcharts?cayenneExp=gameId=2024021258
   ⚠️ No shift data found for game 2024021258 - recorded in GameMissingShiftData

Calling API: https://api.nhle.com/stats/rest/en/shiftcharts?cayenneExp=gameId=2024021257
   ⚠️ No shift data found for game 2024021257 - recorded in GameMissingShiftData
   Calling API: https://api.nhle.com/stats/rest/en/shiftcharts?

cayenneExp=gameId=2024021256
   ⚠️ No shift data found for game 2024021256 - recorded in GameMissingShiftData
   Calling API: https://api.nhle.com/stats/rest/en/shiftcharts?cayenneExp=gameId=2024021255

⚠️ No shift data found for game 2024021255 - recorded in GameMissingShiftData
   Calling API: https://api.nhle.com/stats/rest/en/shiftcharts?cayenneExp=gameId=2024021254
   ⚠️ No shift data found for game 2024021254 - recorded in GameMissingShiftData

Calling API: https://api.nhle.com/stats/rest/en/shiftcharts?cayenneExp=gameId=2024021253
   ⚠️ No shift data found for game 2024021253 - recorded in GameMissingShiftData
   Calling API: https://api.nhle.com/stats/rest/en/shiftcharts?

cayenneExp=gameId=2024021252
   ⚠️ No shift data found for game 2024021252 - recorded in GameMissingShiftData
   Calling API: https://api.nhle.com/stats/rest/en/shiftcharts?cayenneExp=gameId=2024021251

⚠️ No shift data found for game 2024021251 - recorded in GameMissingShiftData
   Calling API: https://api.nhle.com/stats/rest/en/shiftcharts?cayenneExp=gameId=2024021250
   ⚠️ No shift data found for game 2024021250 - recorded in GameMissingShiftData

Calling API: https://api.nhle.com/stats/rest/en/shiftcharts?cayenneExp=gameId=2024021249
   ⚠️ No shift data found for game 2024021249 - recorded in GameMissingShiftData
   Calling API: https://api.nhle.com/stats/rest/en/shiftcharts?

cayenneExp=gameId=2024021248
   ⚠️ No shift data found for game 2024021248 - recorded in GameMissingShiftData
   Calling API: https://api.nhle.com/stats/rest/en/shiftcharts?cayenneExp=gameId=2024021247

⚠️ No shift data found for game 2024021247 - recorded in GameMissingShiftData
   Calling API: https://api.nhle.com/stats/rest/en/shiftcharts?cayenneExp=gameId=2024021246
   ⚠️ No shift data found for game 2024021246 - recorded in GameMissingShiftData

Calling API: https://api.nhle.com/stats/rest/en/shiftcharts?cayenneExp=gameId=2024021245
   ⚠️ No shift data found for game 2024021245 - recorded in GameMissingShiftData
   Calling API: https://api.nhle.com/stats/rest/en/shiftcharts?

cayenneExp=gameId=2024021244
   ⚠️ No shift data found for game 2024021244 - recorded in GameMissingShiftData
   Calling API: https://api.nhle.com/stats/rest/en/shiftcharts?cayenneExp=gameId=2024021243

⚠️ No shift data found for game 2024021243 - recorded in GameMissingShiftData
   Calling API: https://api.nhle.com/stats/rest/en/shiftcharts?cayenneExp=gameId=2024021242
   ⚠️ No shift data found for game 2024021242 - recorded in GameMissingShiftData

Calling API: https://api.nhle.com/stats/rest/en/shiftcharts?cayenneExp=gameId=2024021241
   ⚠️ No shift data found for game 2024021241 - recorded in GameMissingShiftData
   Calling API: https://api.nhle.com/stats/rest/en/shiftcharts?

cayenneExp=gameId=2024021240
   ⚠️ No shift data found for game 2024021240 - recorded in GameMissingShiftData
   Calling API: https://api.nhle.com/stats/rest/en/shiftcharts?cayenneExp=gameId=2024021239

⚠️ No shift data found for game 2024021239 - recorded in GameMissingShiftData
   Calling API: https://api.nhle.com/stats/rest/en/shiftcharts?cayenneExp=gameId=2024021238
   ⚠️ No shift data found for game 2024021238 - recorded in GameMissingShiftData

Calling API: https://api.nhle.com/stats/rest/en/shiftcharts?cayenneExp=gameId=2024021237
   ⚠️ No shift data found for game 2024021237 - recorded in GameMissingShiftData
   Calling API: https://api.nhle.com/stats/rest/en/shiftcharts?

cayenneExp=gameId=2024021236
   ⚠️ No shift data found for game 2024021236 - recorded in GameMissingShiftData
   Calling API: https://api.nhle.com/stats/rest/en/shiftcharts?cayenneExp=gameId=2024021235

⚠️ No shift data found for game 2024021235 - recorded in GameMissingShiftData

2. ### RentoSaijo commented on Mar 15, 2026

   RentoSaijo

   on Mar 15, 2026

   More actions

   The HTML report versions exist; you can easily scrape those games via the new development version of my R package.

   👍React with 👍2Reacted by AndrewPocoroba and Kiran Roye

   🚀React with 🚀1Reacted by AndrewPocoroba

3. ### AndrewPocoroba commented on Mar 15, 2026

   AndrewPocoroba

   on Mar 15, 2026

   Author

   More actions

   > The HTML report versions exist; you can easily scrape those games via the new development version of my R package.

   Thanks bud!

## Metadata

## Metadata

### Assignees

No one assigned

### Labels

No labels

No labels

### Projects

No projects

### Milestone

No milestone

### Relationships

None yet

### Development

No branches or pull requests

### Participants