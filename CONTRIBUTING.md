# Contributing

1. Fork, create a branch, make changes.
2. Run the self-check: `python -m unittest tests.test_selfcheck -v`
3. Keep the core (correction tables, store) pure standard library; ASR stays an optional extra.
4. Correction-table additions must carry a `risk` level and a note; conservative entries only.
5. Open a pull request with a short description of what changed and why.
