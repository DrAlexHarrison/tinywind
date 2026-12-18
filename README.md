# Tinywind

Can four open-weight coding workers build the core of a small browser in a day?

Each worker owns one Python module. The HTML parser returns a document tree, the URL parser resolves links, and the color parser computes CSS colors. A fourth worker combines these parts to paint a grid of pixels. A separate controller runs candidate code offline and keeps changes that add passes without losing any previous passes.

## Reproduce the score

With Python 3.11+ and Docker installed, run `python3 bench.py`. The runner downloads pinned fixtures, verifies their SHA-256 hashes and runs each module in a fresh container. To reuse downloaded fixtures, pass a directory as the first argument.

The score counts exact matches on 6,693 vectors adapted from [web-platform-tests](https://github.com/web-platform-tests/wpt/tree/d86d515640bf6a6721575865ff112bab29da9952). Each row counts once.

* HTML uses 1,206 document trees from the listed .dat files, excluding fragment and scripting modes. Parse errors are unscored.
* URL uses 987 serialized hrefs or expected failures.
* CSS color uses 4,500 literal input and expected output pairs from six computed-color test files. We compare the serialized strings exactly, including cases where a browser harness would allow numeric tolerance.
* Paint uses 36 additional local checks for colored rectangles on a white canvas. These count separately.

This measures a fixed subset of browser behavior. The harness replays data directly without running JavaScript in a browser. Workers receive examples of failures, so the score measures progress on these cases and cannot estimate performance on unseen pages.

The initial commit contains the harness and empty entry points. See scores.csv for measurements.
