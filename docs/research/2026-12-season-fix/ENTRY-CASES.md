# Zone entries: where they go missing, and three rulings needed

Ten hand-tagged games from the [Big Data Cup 2026](https://github.com/bigdatacup/Big-Data-Cup-2026),
1,482 tagged entries. The league feed was imitated by keeping shots, goals, draws
and penalties and thinning the rest (50 draws).

## What happens to 100 real entries
| Outcome | Share |
|---|---|
| Found within 10 seconds | 33 |
| No trace: the next logged event is in another zone, or over 20 seconds later | 39 |
| Hidden: the last logged event was already in that zone, so the exit was never seen | 21 |
| Logged, but more than 10 seconds off | 7 |

By type, found: carried 35%, passed 36%, dumped 30%.

A shot within 15 seconds follows 48% of carried entries, 47% of passed ones and
21% of dump-ins. Carry or dump is therefore the detail most worth having, and
it is the one the league feed does not record.

A model that spread expected entries over the gaps failed its test (r = -0.02
against tagged totals). The totals sit between 58 and 90 a game for every team,
and ten games are too few to learn what separates them.

## Rulings needed (real sequences, first period)
1. **Dump, then the goalie plays it.** 17:51 Team A dumps in from center. 17:49
   Team B's goalie stops it behind the net and moves it. Is that an entry, a
   failed entry, or neither? The taggers call it an entry.
2. **Carried over the line, dumped in the same second.** 06:20 Team F's #43 is
   tagged as carrying it in and as dumping it, at the same spot. Team L has it
   at the end boards at 06:16. Carry or dump?
3. **What counts as a rush?** 10:12 Team A recovers the puck deep in its own end.
   10:08 it carries over the blue line. 10:05 it shoots. That is seven seconds
   from the recovery and three from the line. The code now needs an event in the
   neutral or own zone within five seconds, which this shot would miss.

## Rulings (Brendan, 2026-12-24) and what they change
Counted on the 1,482 tagged entries; code in `staged/2026-12-rush/code/entry_rulings.py`.

1. **Goalie plays the dump-in: failed entry, or neither.** It touches 109 of 609
   dump-ins. Successful entries fall from 74.1 to 68.7 per team per game. If those
   count as failed, 92.6% of entries succeed. The carried share rises from 48.7% to
   52.5%. A shot followed within 15 seconds 20.2% of the time, about the same as
   other dump-ins (20.8%). "Failed" and "neither" differ only in the success rate.
2. **Carried and dumped in the same second: a carry, or both.** It happens 6 times.
   The carried share is 52.5% as carries, 52.1% if set apart as "both" and 52.3% as
   dumps. Too rare to matter; counted as a carry.
3. **Rush: the All Three Zones article.** Tested as §27 and failed on league data; see
   [the results](../2026-12-rush/RESULTS.md).
