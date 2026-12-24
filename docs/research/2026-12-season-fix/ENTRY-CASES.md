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
