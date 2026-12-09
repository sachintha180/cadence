import json
import math
import statistics
from pathlib import Path

toy = json.loads((Path(__file__).parent / "toy.json").read_text())
unit = toy["unit"]
r = [v * unit for v in toy["energies"]]
F = len(r)


def close(a, b, tol=1e-9):
    assert abs(a - b) < tol, (a, b)


p10 = sorted(r)[math.floor(0.1 * F)]
close(p10, 0.0002)
tau = max(0.001, 2.5 * p10)
close(tau, 0.001)

speech = [v >= tau for v in r]
assert F == 20 and sum(speech) == 9
close(sum(speech) / F, 0.45)

runs = []
n = 0
for s in speech + [True]:
    if s:
        if n:
            runs.append(n)
        n = 0
    else:
        n += 1
assert runs == [9, 2], runs
assert sum(1 for n in runs if n >= 8) == 1

mean = sum(r) / F
close(mean, 0.0024, 5e-5)
assert round(mean, 4) == 0.0024

means = [v * unit for v in toy["chunk_means"]]
for a, b in zip(means, [0.0024, 0.0029, 0.0019]):
    close(a, b, 1e-12)
close(statistics.mean(means), 0.0024)
assert round(statistics.pstdev(means), 4) == 0.0004

cols = list(zip(*toy["grid"]))
sds = [f"{statistics.pstdev(c):.1f}" for c in cols]
assert sds == ["1.0", "2.0", "0.0", "3.0"], sds
assert f"{sum(statistics.pstdev(c) for c in cols) / len(cols):.1f}" == "1.5"

print("check_example: all toy-chunk values match")
