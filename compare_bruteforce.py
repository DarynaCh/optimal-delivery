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

scores = []
original_balance = final_planner.balance_routes


def remember_score(*args):
    score, result = original_balance(*args)
    scores.append(score)
    return score, result


final_planner.balance_routes = remember_score


def run_plan(matrix, demand, trucks):
    scores.clear()
    random.seed(0)
    start = time.perf_counter()
    routes = final_planner.plan(matrix, demand, trucks)
    return routes, min(scores), time.perf_counter() - start


def route_length(route, matrix):
    return sum(matrix[route[i]][route[i + 1]] for i in range(len(route) - 1))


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

    best_balance = (math.inf, math.inf)
    best_total = math.inf
    for part in partitions(points):
        loads = [sum(demand[p] for p in block) for block in part]
        if max(loads, default=0) > max(trucks):
            continue
        costs = [cost(block) for block in part]
        total = sum(costs)
        best_total = min(best_total, total)
        if total > best_balance[0] * len(trucks) + 1e-9 and total > best_balance[1]:
            continue
        order = sorted(range(len(part)), key=lambda k: -costs[k])
        best_max = [math.inf]
        driven = [0.0] * len(trucks)

        def assign(k):
            if max(driven) >= best_max[0] - 1e-12:
                return
            if k == len(order):
                best_max[0] = max(driven)
                return
            b = order[k]
            for t in range(len(trucks)):
                if trucks[t] >= loads[b]:
                    driven[t] += costs[b]
                    assign(k + 1)
                    driven[t] -= costs[b]

        assign(0)
        candidate = (best_max[0], total)
        if candidate < best_balance:
            best_balance = candidate
    return best_balance, best_total, time.perf_counter() - start


def random_case(seed, n=None):
    rnd = random.Random(seed)
    n = n or rnd.randint(2, 7)
    pts = [(rnd.uniform(0, 5), rnd.uniform(0, 5)) for _ in range(n + 1)]
    matrix = [[math.dist(a, b) for b in pts] for a in pts]
    if seed % 2:
        matrix = [[d * rnd.uniform(1.0, 1.5) for d in row] for row in matrix]
    trucks = rnd.choice([[150], [150, 200], [150, 200, 100], [100, 100]])
    demand = [0] + [rnd.randint(10, min(120, min(trucks))) for _ in range(n)]
    return matrix, demand, trucks


def check(routes, demand, trucks):
    visited = sorted(p for r in routes for p in r[1:-1])
    assert visited == [i for i in range(1, len(demand)) if demand[i] > 0]
    assert all(r[0] == 0 and r[-1] == 0 for r in routes)
    assert all(sum(demand[p] for p in r) <= max(trucks) for r in routes)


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
            seed = n * 100000 + k
            matrix, demand, trucks = random_case(seed, n)
            routes, plan_score, plan_time = run_plan(matrix, demand, trucks)
            check(routes, demand, trucks)
            (best_max, best_sum), best_total, bf_time = brute_force(matrix, demand, trucks)
            assert plan_score[0] >= best_max - 1e-9
            rows.append({
                "n": n,
                "trucks": len(trucks),
                "max_gap": gap(plan_score[0], best_max),
                "sum_gap": gap(plan_score[1], best_sum),
                "total_gap": gap(plan_score[1], best_total),
                "balance_cost": gap(best_sum, best_total),
                "plan_time": plan_time,
                "bf_time": bf_time,
            })

    print(f"Випадкові задачі: {len(rows)} (2-8 адрес по {per_size}, 1-3 фургони, вага 10-120 кг, але не більше найменшого фургона, "
          f"половина з різними відстанями туди й назад)")
    print()
    print("1) Пробіг найзавантаженішого фургона (головний критерій plan) проти оптимуму:")
    for n in range(2, 9):
        print(f"  {n} адрес: " + stats([r["max_gap"] for r in rows if r["n"] == n]))
    print("  УСІ    : " + stats([r["max_gap"] for r in rows]))
    print()
    for t in (1, 2, 3):
        group = [r["max_gap"] for r in rows if r["trucks"] == t]
        print(f"  фургонів {t}: " + stats(group))
    print()
    print("2) Загальний пробіг plan проти найменшого можливого загального пробігу (без балансу):")
    print("  УСІ    : " + stats([r["total_gap"] for r in rows]))
    print("  скільки коштує сам баланс в оптимумі: " + stats([r["balance_cost"] for r in rows]))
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
        routes, plan_score, plan_time = run_plan(matrix, demand, trucks)
        check(routes, demand, trucks)
        (best_max, best_sum), best_total, bf_time = brute_force(matrix, demand, trucks)
        print()
        print(f"Винники (8 замовлень, фургони {[int(t) for t in trucks]} кг, відстані по дорогах):")
        print(f"  plan:    найбільший пробіг фургона {plan_score[0]:.2f} км, разом {plan_score[1]:.2f} км, {1000 * plan_time:.0f} мс")
        print(f"  перебір: найбільший пробіг фургона {best_max:.2f} км, разом {best_sum:.2f} км, {bf_time:.1f} с")
        print(f"  найменший можливий загальний пробіг (без балансу): {best_total:.2f} км")


if __name__ == "__main__":
    main()
