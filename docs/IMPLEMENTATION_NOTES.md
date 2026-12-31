# Implementation notes, 31 December 2026

Changed `.github/scripts/generate_stats.py` (retries, language count, stars removed), added `test_generate_stats.py` (9 tests, passing), added a test step to `update-stats.yml`, updated the card's alt text. The retry also covers GitHub rate limits sent as 403. No migrations, no cost. Remaining: confirm the claims listed as not checked in `AUDIT.md`.
