import ast
import itertools
import json
import math
import random
import types
import urllib.request
from pathlib import Path

import pytest

import final_planner

DATA = Path(__file__).parent / "data"
ORDERS = DATA / "orders_vynnyky.txt"
ROADS = json.loads((DATA / "vynnyky_roads.json").read_text(encoding="utf-8"))
WAREHOUSE = tuple(ROADS["coordinates"]["Склад"])


def get_function(name, env):
    path = Path(__file__).parent.parent / "FINAL - INTERFACE.py"
    tree = ast.parse(path.read_text(encoding="utf-8"))
    func = [f for f in tree.body if isinstance(f, ast.FunctionDef) and f.name == name]
    exec(compile(ast.Module(func, []), path.name, "exec"), env)
    return env[name]


class FakeAnswer:
    def __init__(self, data):
        self.data = data

    def read(self):
        return json.dumps(self.data).encode()


def fake_urlopen(request, timeout=None):
    lonlat = [(lon, lat) for lat, lon in (ROADS["coordinates"][p] for p in ROADS["points"])]
    part = request.full_url.split("/driving/")[1].split("?")[0]
    idx = [lonlat.index(tuple(map(float, c.split(",")))) for c in part.split(";")]
    return FakeAnswer({"distances": [[ROADS["distance_m"][i][j] for j in idx] for i in idx]})


fake_urllib = types.SimpleNamespace(
    request=types.SimpleNamespace(Request=urllib.request.Request, urlopen=fake_urlopen)
)

read_file = get_function("read_file", {"check_existance_address": lambda a: True})
make_matrix = get_function("make_matrix", {"json": json, "urllib": fake_urllib})


def make_plan():
    addresses, lorries = read_file(str(ORDERS))
    coords = [WAREHOUSE] + [tuple(ROADS["coordinates"][a[0][0]]) for a in addresses]
    matrix = make_matrix(coords)
    demand = [0] + [float(a[2][0]) for a in addresses]
    trucks = [float(t) for _, t in lorries]
    return matrix, demand, trucks, final_planner.plan(matrix, demand, trucks)


def check_plan(result, demand, trucks):
    assert len(result) == len(trucks)
    visited = []
    for capacity, truck_trips in zip(trucks, result):
        for trip in truck_trips:
            assert trip[0] == 0 and trip[-1] == 0
            assert sum(demand[p] for p in trip) <= capacity
            visited += trip[1:-1]
    assert sorted(visited) == [i for i in range(1, len(demand)) if demand[i] > 0]


def random_table(n, seed, symmetric=True):
    rnd = random.Random(seed)
    pts = [(rnd.randint(0, 100), rnd.randint(0, 100)) for _ in range(n)]
    table = [[math.dist(a, b) for b in pts] for a in pts]
    if not symmetric:
        table = [[d * rnd.uniform(1, 1.5) for d in row] for row in table]
    return table


def brute_force(stops, table):
    return min(final_planner.route_length([0, *p, 0], table) for p in itertools.permutations(stops))


def test_read_file():
    addresses, lorries = read_file(str(ORDERS))
    assert len(addresses) == 8
    assert addresses[0] == [["Винники Соломії Крушельницької 3"], ["Холодильник"], ["65"]]
    assert lorries == [["AA1234BB", "150"], ["BC5678KM", "200"], ["AE9012OP", "100"]]


def test_only_vynnyky(tmp_path):
    f = tmp_path / "orders.txt"
    f.write_text("Львів Городоцька 5, Диван, 40\nВинники Сонячна 9, Шафа, 30\n", encoding="utf-8")
    addresses, _ = read_file(str(f))
    assert [a[0][0] for a in addresses] == ["Винники Сонячна 9"]


@pytest.mark.xfail(reason="порожній рядок у файлі")
def test_blank_line(tmp_path):
    f = tmp_path / "orders.txt"
    f.write_text(ORDERS.read_text(encoding="utf-8") + "\n", encoding="utf-8")
    addresses, _ = read_file(str(f))
    assert len(addresses) == 8


def test_make_matrix():
    coords = [tuple(ROADS["coordinates"][p]) for p in ROADS["points"]]
    matrix = make_matrix(coords)
    assert len(matrix) == 8
    assert matrix[0][1] == pytest.approx(1.6191)
    assert matrix[2][4] != matrix[4][2]


def test_held_karp():
    for seed in range(30):
        table = random_table(7, seed, symmetric=seed % 2 == 0)
        stops = [1, 2, 3, 4, 5, 6]
        length, route = final_planner.held_karp(0, stops, table)
        assert length == pytest.approx(brute_force(stops, table))
        assert route[0] == 0 and route[-1] == 0 and sorted(route[1:-1]) == stops


def test_two_opt():
    random.seed(0)
    for seed in range(30):
        n = 9 if seed < 20 else 25
        table = random_table(n, seed)
        route = [0] + random.Random(seed).sample(range(1, n), n - 1) + [0]
        result = final_planner.two_opt(list(route), table)
        assert sorted(result) == sorted(route)
        assert result[0] == 0 and result[-1] == 0


def test_split_cargo():
    table = [[0, 5], [5, 0]]
    weights, origin, matrix = final_planner.split_cargo([0, 25], table, 10)
    assert weights == [0, 5, 10, 10]
    assert origin == [0, 1, 1, 1]
    assert matrix[1][2] == 0 and matrix[0][3] == 5


def test_plan_zero_weights():
    table = [[0, 1, 1], [1, 0, 1], [1, 1, 0]]
    assert final_planner.plan(table, [0, 0, 0], [10, 10]) == [[], []]


@pytest.mark.xfail(reason="без фургонів plan падає замість None")
def test_plan_no_trucks():
    table = [[0, 1, 1], [1, 0, 1], [1, 1, 0]]
    assert final_planner.plan(table, [0, 1, 1], []) is None


def test_heavy_order():
    assert final_planner.plan([[0, 5], [5, 0]], [0, 25], [10]) == [[[0, 1, 0]] * 3]


def test_plan_random():
    random.seed(0)
    for seed in range(60):
        rnd = random.Random(seed)
        n = rnd.randint(2, 12)
        trucks = rnd.choice([[150], [150, 200, 100], [100, 100]])
        demand = [0] + [rnd.randint(1, min(trucks)) for _ in range(n - 1)]
        table = random_table(n, seed, symmetric=seed % 2 == 0)
        check_plan(final_planner.plan(table, demand, trucks), demand, trucks)


def test_plan_uses_both_trucks():
    table = [[0, 10, 10], [10, 0, 20], [10, 20, 0]]
    result = final_planner.plan(table, [0, 10, 10], [10, 10])
    assert len(result[0]) == 1 and len(result[1]) == 1


@pytest.mark.xfail(reason="дробова вага: 0.1 + 0.2 + 2.7 > 3")
def test_full_truck():
    near = [[0, 1, 1, 1], [1, 0, 0.01, 0.01], [1, 0.01, 0, 0.01], [1, 0.01, 0.01, 0]]
    result = final_planner.plan(near, [0, 0.1, 0.2, 2.7], [3])
    assert len(result[0]) == 1


def test_whole_program():
    random.seed(0)
    matrix, demand, trucks, result = make_plan()
    assert len(matrix) == 9
    check_plan(result, demand, trucks)
