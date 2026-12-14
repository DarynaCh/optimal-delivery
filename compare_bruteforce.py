import itertools
import json
import math
import random
import sys
import time
from pathlib import Path

ROOT = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(".")
sys.path.insert(0, str(ROOT))
import final_planner


def route_length(route, matrix):
    return sum(matrix[route[i]][route[i + 1]] for i in range(len(route) - 1))


def run_plan(matrix, demand, trucks):
    random.seed(0)
    start = time.perf_counter()
    result = final_planner.plan(matrix, demand, trucks)
    spent = time.perf_counter() - start
    trips = [trip for truck in result for trip in truck]
    return trips, sum(route_length(t, matrix) for t in trips), spent


def partitions(items):
    if not items:
        yield []
        return
    first, rest = items[0], items[1:]
    for part in partitions(rest):
        yield [[first]] + part
        for i in range(len(part)):
            yield part[:i] + [[first] + part[i]] + part[i + 1:]


def brute_force(matrix, demand, trucks):
    start = time.perf_counter()
    points = [i for i in range(1, len(demand)) if demand[i] > 0]
    trip_cost = {}

    def cost(block):
        key = frozenset(block)
        if key not in trip_cost:
            trip_cost[key] = min(route_length([0, *p, 0], matrix) for p in itertools.permutations(block))
        return trip_cost[key]

    best = math.inf
    for part in partitions(points):
        if any(sum(demand[p] for p in block) > max(trucks) for block in part):
            continue
        best = min(best, sum(cost(block) for block in part))
    return best, time.perf_counter() - start


def random_case(seed, n):
    rnd = random.Random(seed)
    pts = [(rnd.uniform(0, 5), rnd.uniform(0, 5)) for _ in range(n + 1)]
    matrix = [[math.dist(a, b) for b in pts] for a in pts]
    if seed % 2:
        matrix = [[d * rnd.uniform(1.0, 1.5) for d in row] for row in matrix]
    trucks = rnd.choice([[150], [150, 200], [150, 200, 100], [100, 100]])
    demand = [0] + [rnd.randint(10, min(120, min(trucks))) for _ in range(n)]
    return matrix, demand, trucks


def check(trips, demand, trucks):
    visited = sorted(p for t in trips for p in t[1:-1])
    assert visited == [i for i in range(1, len(demand)) if demand[i] > 0]
    assert all(t[0] == 0 and t[-1] == 0 for t in trips)
    assert all(sum(demand[p] for p in t) <= max(trucks) for t in trips)


def gap(a, b):
    return 0.0 if b == 0 else (a / b - 1) * 100


def stats(values):
    values = sorted(values)
    exact = sum(v < 1e-6 for v in values)
    return (f"точно {exact:4}/{len(values):<4} ({100 * exact / len(values):3.0f} %) | "
            f"середнє +{sum(values) / len(values):5.2f} % | медіана +{values[len(values) // 2]:5.2f} % | "
            f"95 % задач до +{values[int(0.95 * len(values))]:5.2f} % | найгірше +{values[-1]:5.1f} %")


def main():
    per_size = int(sys.argv[2]) if len(sys.argv) > 2 else 430
    rows = []
    for n in range(2, 9):
        for k in range(per_size):
            matrix, demand, trucks = random_case(n * 100000 + k, n)
            trips, total, plan_time = run_plan(matrix, demand, trucks)
            check(trips, demand, trucks)
            best, bf_time = brute_force(matrix, demand, trucks)
            assert total >= best - 1e-9
            rows.append({"n": n, "trucks": len(trucks), "gap": gap(total, best),
                         "plan_time": plan_time, "bf_time": bf_time})

    print(f"Випадкові задачі: {len(rows)} (2-8 адрес по {per_size}, 1-3 фургони, вага 10-120 кг, "
          f"але не більше найменшого фургона, половина з різними відстанями туди й назад)")
    print()
    print("Загальний пробіг plan проти найменшого можливого (оптимуму):")
    for n in range(2, 9):
        print(f"  {n} адрес: " + stats([r["gap"] for r in rows if r["n"] == n]))
    print("  УСІ    : " + stats([r["gap"] for r in rows]))
    print()
    for t in (1, 2, 3):
        print(f"  фургонів {t}: " + stats([r["gap"] for r in rows if r["trucks"] == t]))
    print()
    print("Час (середній):")
    for n in range(2, 9):
        group = [r for r in rows if r["n"] == n]
        print(f"  {n} адрес: plan {1000 * sum(r['plan_time'] for r in group) / len(group):.2f} мс, "
              f"перебір {1000 * sum(r['bf_time'] for r in group) / len(group):.2f} мс")

    data_file = ROOT / "tests" / "data" / "vynnyky_roads.json"
    orders_file = ROOT / "tests" / "data" / "orders_vynnyky.txt"
    if data_file.exists() and orders_file.exists():
        roads = json.loads(data_file.read_text(encoding="utf-8"))
        lines = [l.strip() for l in orders_file.read_text(encoding="utf-8").splitlines() if l.strip()]
        orders = [l.split(",") for l in lines if not l.startswith("#")]
        trucks = [float(l.split(",")[1]) for l in lines if l.startswith("#")]
        idx = [0] + [roads["points"].index(o[0].strip()) for o in orders]
        matrix = [[roads["distance_m"][i][j] / 1000 for j in idx] for i in idx]
        demand = [0] + [float(o[2]) for o in orders]
        trips, total, plan_time = run_plan(matrix, demand, trucks)
        best, bf_time = brute_force(matrix, demand, trucks)
        print()
        print(f"Винники (8 замовлень, фургони {[int(t) for t in trucks]} кг, відстані по дорогах):")
        print(f"  plan:    {total:.2f} км, {1000 * plan_time:.0f} мс")
        print(f"  перебір: {best:.2f} км, {bf_time:.2f} с")


if __name__ == "__main__":
    main()
