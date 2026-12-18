# Historical tests and retained evidence

The removal of tracked test implementations in [PR #39](https://github.com/The-Interdependency/uchc/pull/39) remains in effect. Historical extraction and release evidence is retained at its exact source revision; old test files are not restored to the active package or run by the current package gate.

The surviving English inter-scale geometry test remains separately runnable with
the current grids producer:

```sh
python -m pytest human/english/tests/test_inter_scale_geometry.py
```

Tests are not a substitute for geometric construction or inference evidence.
See [active and archived verification](../docs/graduation/verification-scope.md).
