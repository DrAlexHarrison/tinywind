# Targeted repairs

This branch starts at a9313a4. The 24-hour experiment continues on main. The measurements in scores.csv belong to that experiment.

A Qwen4 35B patch removed a second percentage conversion from HSL parsing. The exact-match color score grew from 814 to 3,234 of 4,500. Many cases exercise that same conversion.

For URL review, Qwen4 35B with thinking disabled proposed six inputs. Tinywind disagreed with Node's URL implementation on five. All five involved percent decoding. With thinking enabled, Qwen wrote a fix that also rejected lone percent signs and incomplete escapes. The lead removed that extra validation after eight previously passing tests failed. The corrected patch raised the URL score from 299 to 317 of 987.

Run `python3 test_regressions.py` with Docker running to check these cases. The benchmark procedure is in README.md.
