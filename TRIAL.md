# Targeted repairs

This branch starts at a9313a4. The 24-hour experiment continues on main. The measurements in scores.csv belong to that experiment.

A Qwen4 35B patch removed a second percentage conversion from HSL parsing. The exact-match color score grew from 814 to 3,234 of 4,500. Many cases exercise that same conversion.

For URL review, Qwen4 35B with thinking disabled proposed six inputs. Tinywind disagreed with Node's URL implementation on five. All five involved percent decoding. With thinking enabled, Qwen wrote a fix that also rejected lone percent signs and incomplete escapes. The lead removed that extra validation after eight previously passing tests failed. The corrected patch raised the URL score from 299 to 317 of 987.

Run `python3 test_regressions.py` with Docker running to check these cases. The benchmark procedure is in README.md.

## Comparing test generation with code review

The Chrome comparison starts from fc119d7. In a small trial, a fixed set of six HTML strings and six colors found four exact-output differences. Qwen4 35B with thinking off supplied six inputs per component and found three differences. The model found a crash involving a stray end tag inside a paragraph. Two other model settings did not return usable cases within the request limits.

The expanded generator combined ordinary tags, delimiters, whitespace, color units and opacity values. Chrome and the starting code disagreed on 87 of 200 HTML inputs and 63 of 162 colors. Many of these failures shared a cause. Fixed cases are included in the expanded set. The model cases can overlap with it.

The lead wrote the HTML repairs and corrected the worker's hue helper, RGB rounding and alpha serialization. The proposed whole-component edits did not pass review. The first repairs matched Chrome on 22 of 24 additional examples, up from 3. A later repair handled the final two. All of these inputs are regression cases now. General HTML parsing, including tables and complex nesting, remains incomplete.

### Reproduce locally

Use Docker, a local Google Chrome installation and Python 3.11 or newer. Install the optional Python dependency with `python3 -m pip install playwright`. Chrome runs headless with an offline browser context. No model key or external test service is required.

- `python3 compare_chrome.py --baseline` reads the original four modules from Git history. Use a checkout containing fc119d7.
- `python3 compare_chrome.py` reads the current files. Add `--json` for each differing input, Chrome output and engine output.
- `python3 bench.py` measures the separate pinned WPT subset. The Chrome repairs raised the score from 3,740 of 6,693 at fc119d7 to 4,901 at bfdd1b3. HTML passed 283 of 1,206, CSS color 4,301 of 4,500 and URLs 317 of 987. All 36 separate rectangle checks passed. These are experimental branch results, excluded from the main run.

Chrome 159.0.8154.58 supplied the reference results. Exact CSS serialization can change across browsers and versions. The alpha conversion follows [CSS Color 4 section 16.1.1](https://drafts.csswg.org/css-color-4/#serializing-alpha-values).

## Testing with provider defaults

The first comparison started at bfdd1b3. Three independent workers repaired the same path function. DeepSeek V4.1 Flash 1214, Qwen4 35B and GLM 5.3 Flash passed 23 focused cases and 611 additional checks each. The latter include 584 path combinations checked against Node and 27 checks for preserving previous behavior. The cases overlap in what they test. Each patch gained 12 of the 987 URL checks without losing a pass. This branch uses the first complete passing function, from DeepSeek.

On this task, an earlier client limit of 6,200 output tokens had stopped both DeepSeek and GLM before they returned code. I repeated the original prompt without a client output limit or a short reply timeout. Times to the three passing replies, including local checks before sending, were about 49 seconds, 196 seconds and 265 seconds respectively. A follow-up with GLM 5.3 Flash through a second provider also passed, in 84 seconds. Two other candidates, Gemma 4 31B and Nemotron 3 Ultra, each passed 20 of 23 focused tests. Both added WPT passes but mishandled empty segments. These are individual observations. The free services can vary in speed and availability.

URL checks rose from 317 to 329. The other components are unchanged, bringing the total to 4,913 of 6,693. Run `python3 test_regressions.py` for examples. The scores in scores.csv continue to describe the separate unattended run.

## Can a free reviewer catch a mistake in a free patch?

DeepSeek V4.1 Flash 1214 rewrote the renderer for empty blocks with inline CSS. It passed all 36 existing checks and 44 new checks. I spotted missing border handling while reading the patch. Eight additional cases exposed three lost matches with Chrome.

I then gave the original and revised files to a fresh DeepSeek request without mentioning the suspected failures. I asked for inline styles where the original matched Chrome and the revision differed. Offline Chrome supplied the reference pixels. Two of the three returned styles confirmed regressions, one for box sizing and one for borders. The original failed on the third, so I excluded it from the repair request.

A third request included the revised source and both confirmed inputs. I compared all three versions on 102 examples, including 36 original checks and 66 distinct styles rendered in a 4 by 3 viewport. The original passed 61, the first patch 93 and the repair 100. The repair kept every original pass. In a separate set of 24 combinations of box sizing, padding, dimensions, margin and solid borders that the worker never saw, those scores were 5, 6 and 24. This measures a narrow slice of CSS. It does not measure reviewer accuracy on other changes.

I corrected the remaining two failures in the 102 cases. Both predated the experiment. An invalid later background color could replace a valid one, and declaration priority was ignored. With those changes the published code passed 102 of 102 and 24 of 24. These are local pixel checks, separate from the WPT count. Run `python3 test_paint.py` for selected regression examples and a link check. More complex layout, opacity, the full cascade and non-solid border patterns remain outside this trial.
