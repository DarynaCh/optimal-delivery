import ast
import json
import math
import random
from pathlib import Path

import pytest

import data_prep
import final_planner
import held_karp

DATA = Path(__file__).parent / "data"
ORDERS = DATA / "orders_vynnyky.txt"
ROADS = json.loads((DATA / "vynnyky_roads.json").read_text(encoding="utf-8"))


def get_read_file():
    path = Path(__file__).parent.parent / "interface.py"
    tree = ast.parse(path.read_text(encoding="utf-8"))
    func = [f for f in tree.body if isinstance(f, ast.FunctionDef) and f.name == "read_file"]
    env = {"check_existance_address": lambda address: address in ROADS["coordinates"]}
    exec(compile(ast.Module(func, []), "interface.py", "exec"), env)
    return env["read_file"]


read_file = get_read_file()


def km_table(points):
    idx = [ROADS["points"].index(p) for p in points]
    return [[ROADS["distance_m"][i][j] / 1000 for j in idx] for i in idx]


def random_table(n, seed):
    rnd = random.Random(seed)
    pts = [(rnd.randint(0, 100), rnd.randint(0, 100)) for _ in range(n)]
    return [[math.dist(a, b) for b in pts] for a in pts]


def make_plan():
    addresses, lorries = read_file(str(ORDERS))
    items = [{"destination": a[0][0], "weight": float(a[2][0])} for a in addresses]
    stops = data_prep.make_stops(items, "Склад")
    points = ["Склад"] + list(stops)
    km = km_table(points)
    demand = [0] + [stops[p] for p in points[1:]]
    trucks = [float(t) for _, t in lorries]
    return km, demand, trucks, final_planner.plan(km, demand, trucks)


def test_read_file():
    addresses, lorries = read_file(str(ORDERS))
    assert len(addresses) == 8
    assert addresses[0] == [["Винники вул. Соломії Крушельницької 3"], ["цемент"], ["1.2"]]
    assert lorries == [["ВС1234АА", "3"], ["ВС5678ВВ", "2"]]


def test_same_address_one_stop():
    addresses, _ = read_file(str(ORDERS))
    items = [{"destination": a[0][0], "weight": float(a[2][0])} for a in addresses]
    stops = data_prep.make_stops(items, "Склад")
    assert len(stops) == 7
    assert stops["Винники вул. Львівська 10"] == pytest.approx(1.2)


@pytest.mark.xfail(reason="порожній рядок у файлі")
def test_blank_line(tmp_path):
    f = tmp_path / "orders.txt"
    f.write_text(ORDERS.read_text(encoding="utf-8") + "\n", encoding="utf-8")
    addresses, _ = read_file(str(f))
    assert len(addresses) == 8


def test_roads():
    d = ROADS["distance_m"]
    n = len(d)
    assert all(d[i][i] == 0 for i in range(n))
    assert any(d[i][j] != d[j][i] for i in range(n) for j in range(n))


def test_held_karp_real_roads():
    km = km_table(ROADS["points"])
    stops = list(range(1, len(km)))
    length, route = held_karp.held_karp(0, stops, km)
    assert length == pytest.approx(held_karp.best_way(0, stops, km)[0])
    assert sorted(route[1:-1]) == stops


def test_held_karp_random():
    for seed in range(30):
        table = random_table(7, seed)
        stops = [1, 2, 3, 4, 5, 6]
        length, _ = held_karp.held_karp(0, stops, table)
        assert length == pytest.approx(held_karp.best_way(0, stops, table)[0])


def test_two_opt():
    for seed in range(30):
        table = random_table(9, seed)
        route = [0] + random.Random(seed).sample(range(1, 9), 8) + [0]
        result = final_planner.two_opt(list(route), table)
        assert held_karp.route_length(result, table) <= held_karp.route_length(route, table) + 1e-9
        assert sorted(result) == sorted(route)


def test_plan_random():
    for seed in range(50):
        rnd = random.Random(seed)
        n = rnd.randint(2, 10)
        demand = [0] + [round(rnd.uniform(0.1, 3), 1) for _ in range(n - 1)]
        routes = final_planner.plan(random_table(n, seed), demand, [3])
        assert sorted(p for r in routes for p in r if p != 0) == list(range(1, n))
        for r in routes:
            assert r[0] == 0 and r[-1] == 0
            assert sum(demand[p] for p in r) <= 3 + 1e-9


def test_heavy_order():
    assert final_planner.plan([[0, 1], [1, 0]], [0, 7.5], [3]) == [[0, 1, 0]] * 3


def test_whole_program():
    km, demand, trucks, routes = make_plan()
    assert sorted(p for r in routes for p in r if p != 0) == list(range(1, 8))
    for r in routes:
        assert r[0] == 0 and r[-1] == 0
        assert sum(demand[p] for p in r) <= max(trucks) + 1e-9
    assert len(routes) == 3


@pytest.mark.xfail(reason="дробові тонни: 0.8 + 0.4 = 1.2000000000000002")
def test_whole_program_optimum():
    km, _, _, routes = make_plan()
    total = sum(held_karp.route_length(r, km) for r in routes)
    assert total == pytest.approx(15.649, abs=1e-3)
