import random
import math

# def make_stops(items, depot):
#     stops = {}
#     for item in items:
#         place = item["destination"]
#         if place == depot:
#             continue
#         if place not in stops:
#             stops[place] = 0
#         stops[place] += item["weight"]
#     return stops


def two_opt(route, matrix):
    temp = 100.0
    cooling = 0.995
    improved = True
    while improved:
        improved = False
        best_delta = 0
        best_move = None
        for i in range(1, len(route) - 2):
            delta_reverse = 0
            for j in range(i + 2, len(route)):
                delta_reverse += (
                    matrix[route[j - 1]][route[j - 2]]
                    - matrix[route[j - 2]][route[j - 1]]
                )
                old = matrix[route[i - 1]][route[i]] + matrix[route[j - 1]][route[j]]
                new = (
                    matrix[route[i - 1]][route[j - 1]]
                    + matrix[route[i]][route[j]]
                    + delta_reverse
                )

                delta = new - old
                if delta < best_delta or (
                    delta > 0 and temp > 1e-4 and random.random() < math.exp(-delta / temp)
                ):
                    best_delta = new - old
                    best_move = i, j
        if best_move:
            improved = True
            route[best_move[0] : best_move[1]] = route[best_move[0] : best_move[1]][
                ::-1
            ]
        temp *= cooling
    return route


def two_opt_star(routes, demand, limitation, dist):
    improved = True
    while improved:
        weights = [sum(demand[x] for x in route) for route in routes]
        improved = False
        for r, _ in enumerate(routes):
            for s in range(r + 1, len(routes)):
                a, b = routes[r], routes[s]
                weightr = len(routes[r]) * [0]
                weightr[0] = demand[routes[r][0]]
                for i in range(1, len(a)):
                    weightr[i] = demand[routes[r][i]] + weightr[i - 1]
                    weight_s = len(routes[s]) * [0]
                    weight_s[0] = demand[routes[s][0]]
                    for j in range(1, len(b)):
                        weight_s[j] = demand[routes[s][j]] + weight_s[j - 1]
                        old = (
                            dist[routes[r][i - 1]][routes[r][i]]
                            + dist[routes[s][j - 1]][routes[s][j]]
                        )
                        new = (
                            dist[routes[r][i - 1]][routes[s][j]]
                            + dist[routes[s][j - 1]][routes[r][i]]
                        )

                        new_weightr = weightr[i - 1] + (weights[s] - weight_s[j - 1])
                        new_weights = weight_s[j - 1] + (weights[r] - weightr[i - 1])

                        if (
                            new < old
                            and new_weightr <= limitation[r]
                            and new_weights <= limitation[s]
                        ):
                            routes[r][i:], routes[s][j:] = routes[s][j:], routes[r][i:]
                            improved = True
                            break
                    if improved:
                        break
                if improved:
                    break
            if improved:
                break
    return routes


def route_length(route, dist):
    """
    calculates route's length
    """
    summary_dist = 0
    for i in range(len(route) - 1):
        summary_dist += dist[route[i]][route[i + 1]]
    return summary_dist


# def my_permutations(lst):
#     """
#     function returns all possible permutations
#     """
#     if len(lst) <= 1:
#         return [lst]
#     result = []
#     for i in range(len(lst)):
#         first = lst[i]
#         rest = lst[:i] + lst[i + 1 :]
#         for p in my_permutations(rest):
#             result.append([first] + p)
#     return result


# def best_way(warehouse, stops, dist):
#     """
#     function finds the best way for the delivering
#     """
#     all_variants = my_permutations(stops)
#     best_len = float("inf")
#     best_route = []
#     for lst in all_variants:
#         lst = [warehouse] + lst
#         lst.append(warehouse)
#         route = route_length(lst, dist)
#         best_len = min(best_len, route)
#         if best_len == route:
#             best_route = lst
#     return (best_len, best_route)


def held_karp(warehouse, stops, dist):
    """
    function represents the Held–Karp's algorithm
    """
    if not stops:
        return 0, [warehouse, warehouse]
    table = {}
    from_which_shop = {}
    for shop in stops:
        table[frozenset([shop]), shop] = dist[warehouse][shop]
        from_which_shop[frozenset([shop]), shop] = warehouse
    for _ in range(len(stops) - 1):
        new_table = {}
        for (visited_shops, current_shop), distance in table.items():
            for shop in stops:
                if shop in visited_shops:
                    continue
                new_vis_shops = (visited_shops | {shop}, shop)
                new_distance = distance + dist[current_shop][shop]

                if (
                    new_vis_shops not in new_table
                    or new_distance < new_table[new_vis_shops]
                ):
                    new_table[new_vis_shops] = new_distance
                    from_which_shop[new_vis_shops] = current_shop
        table = new_table
    best_distance = float("inf")
    best_last_shop = ""
    for (_, last_shop), distance in table.items():
        distance += dist[last_shop][warehouse]
        best_distance = min(best_distance, distance)
        if best_distance == distance:
            best_last_shop = last_shop
    list_route = []
    visited_shops_now = frozenset(stops)
    current_position = best_last_shop
    while current_position != warehouse:
        list_route.append(current_position)
        previous_shop = from_which_shop[(visited_shops_now, current_position)]
        visited_shops_now = visited_shops_now - {current_position}
        current_position = previous_shop
    list_route = list_route[::-1]
    list_route.append(warehouse)
    list_route = [warehouse] + list_route
    return (best_distance, list_route)


def split_cargo(demand, matrix, max_cap):
    origin, new_demand = list(range(len(matrix))), list(demand)
    for i in range(len(demand)):
        while new_demand[i] > max_cap:
            new_demand[i] -= max_cap
            origin.append(i)
            new_demand.append(max_cap)
    return new_demand, origin, [[matrix[a][b] for b in origin] for a in origin]


def clarke_wright(demand, matrix, cap):
    points = [i for i in range(1, len(demand)) if demand[i] > 0]
    routes = {i: [i] for i in points}
    weights = list(demand)
    where = list(range(len(demand)))
    savings = sorted(
        [
            (matrix[i][0] + matrix[0][j] - matrix[i][j], i, j)
            for i in points
            for j in points
            if i != j
        ],
        reverse=True,
    )
    for gain, i, j in savings:
        if gain <= 0:
            break
        a, b = where[i], where[j]
        if (
            a != b
            and routes[a][-1] == i
            and routes[b][0] == j
            and weights[a] + weights[b] <= cap
        ):
            for p in routes[b]:
                where[p] = a
            routes[a] += routes.pop(b)
            weights[a] += weights[b]
    return list(routes.values())


def optimize_route(route, matrix):
    if len(route) <= 3:
        return route
    if len(route) <= 14:
        return held_karp(0, route[1:-1], matrix)[1]
    return two_opt(route, matrix)


def assign_trips(routes, demand, trucks, matrix, origin):
    result = [[] for _ in trucks]
    distances = [0] * len(trucks)
    routes = sorted(routes, key=lambda r: route_length(r, matrix), reverse=True)
    for route in routes:
        if len(route) <= 2:
            continue
        weight = sum(demand[i] for i in route)
        available = [i for i in range(len(trucks)) if trucks[i] >= weight]
        truck = min(available, key=lambda i: (distances[i], trucks[i]))
        result[truck].append([(origin[i], demand[i]) for i in route])
        distances[truck] += route_length(route, matrix)
    return (max(distances), sum(distances)), result


def balance_routes(routes, demand, trucks, matrix, origin):
    routes = [r for r in routes if len(r) > 2]
    best_score, best_result = assign_trips(routes, demand, trucks, matrix, origin)
    while True:
        best_routes = None
        for k, route in enumerate(routes):
            for i in range(2, len(route) - 1):
                a = route[:i] + [0]
                b = [0] + route[i:]
                candidate = routes[:k] + [a, b] + routes[k + 1 :]
                score, result = assign_trips(candidate, demand, trucks, matrix, origin)
                if score < best_score:
                    best_score = score
                    best_result = result
                    best_routes = candidate
        if best_routes is None:
            return best_score, best_result
        routes = best_routes


def plan(matrix, demand, trucks):
    best_score = (float("inf"), float("inf"))
    best_result = None
    for cap in sorted(set(trucks), reverse=True):
        weights, origin, new_matrix = split_cargo(demand, matrix, cap)
        trips = clarke_wright(weights, new_matrix, cap)
        routes = [[0] + r + [0] for r in trips]
        caps = [cap] * len(routes)
        best = sum(route_length(r, new_matrix) for r in routes)
        while True:
            candidate = [r.copy() for r in routes]
            candidate = two_opt_star(candidate, weights, caps, new_matrix)
            candidate = [optimize_route(r, new_matrix) for r in candidate]
            now = sum(route_length(r, new_matrix) for r in candidate)
            if now >= best:
                break
            routes, best = candidate, now
        score, result = balance_routes(routes, weights, trucks, new_matrix, origin)
        if score < best_score:
            best_score, best_result = score, result
    return best_result
