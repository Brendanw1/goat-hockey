# How the report was checked

December 24, 2026. Script: `staged/2026-12-report/code/check.py`. Full log: `staged/2026-12-report/out/check.txt`.

## What was checked
- **Results.** 152 numbers are read from the files the tests wrote, not typed. The script confirms each one appears in both the Word and Markdown copies.
- **Typed numbers.** The script lists the 92 different numbers that were typed. Fifteen key project facts and 14 facts from outside sources are searched for in the file or page they came from. The rest are headings, dates and pass marks. Pass marks were compared with the registrations by reading, not by the script. They agree, but Appendix A shortens some: E4, D2, X2, R4, F3, F4 and P3 each had a second condition that the table leaves out or shortens. The registrations hold the full wording.
- **Sources.** Every source is cited and every citation has an entry. All 27 were opened. Journal details for Berry and Fowler, Audas, Garrido, Plakias, Thomas, Gramacy and Macdonald were compared with Crossref.
- **Layout.** All pages were read in a browser preview.

## What it caught
- The Figure 3 caption said 0.397 for point share. The result file says 0.395. The chart was right. The caption now reads from the file.
- The shot-location article was credited to the wrong author. It is by Aaron Knodell.

## What was not checked
- The models were not rerun for this check. It confirms that the report matches the result files, not that the results would come out the same again.
- Nobody outside the project has reviewed the report.
- Audas and colleagues was read as an abstract only. Macdonald and Gramacy were read as preprints.
- Wiley, Nature, PubMed Central and Edgehalla refuse plain downloads, so the script cannot search them. They were read in a page reader.
- The NHL Records page builds itself in the browser, so the script only confirms that it loads.
- The Word file passed a structure check but has not been viewed in Word. Page breaks may differ from the preview.
- The clip reader has not been graded on real league clips. See `staged/2026-12-goal-tracking/out/review_24_goals.csv`.
