# ---- ваше: товари в одну адресу в одну зупинку
def make_stops(items, depot):
    stops = {}
    for item in items:
        place = item["destination"]
        if place == depot:
            continue
        if place not in stops:
            stops[place] = 0
        stops[place] += item["weight"]
    return stops


def two_opt(route, matrix):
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
                if (new - old) < best_delta:
                    best_delta = new - old
                    best_move = i, j
        if best_move:
            improved = True
            route[best_move[0] : best_move[1]] = route[best_move[0] : best_move[1]][
                ::-1
            ]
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


def my_permutations(lst):
    """
    function returns all possible permutations
    """
    if len(lst) <= 1:
        return [lst]
    result = []
    for i in range(len(lst)):
        first = lst[i]
        rest = lst[:i] + lst[i + 1 :]
        for p in my_permutations(rest):
            result.append([first] + p)
    return result


def best_way(warehouse, stops, dist):
    """
    function finds the best way for the delivering
    """
    all_variants = my_permutations(stops)
    best_len = 10**100
    best_route = []
    for lst in all_variants:
        lst = [warehouse] + lst
        lst.append(warehouse)
        route = route_length(lst, dist)
        best_len = min(best_len, route)
        if best_len == route:
            best_route = lst
    return (best_len, best_route)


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
    best_distance = 10**100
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


def savings(demand, matrix, caps):
    points = [i for i in range(1, len(demand)) if demand[i] > 0]
    routes = {i: [i] for i in points}
    loads = {i: demand[i] for i in points}
    where = list(range(len(demand)))
    pairs = sorted(
        [
            (matrix[i][0] + matrix[0][j] - matrix[i][j], i, j)
            for i in points
            for j in points
            if i != j
        ],
        reverse=True,
    )

    for gain, i, j in pairs:
        if gain <= 0 and len(routes) <= len(caps):
            break
        a, b = where[i], where[j]
        if a == b or routes[a][-1] != i or routes[b][0] != j:
            continue
        weight = loads[a] + loads[b]
        if weight > max(caps):
            continue
        for p in routes[b]:
            where[p] = a
        routes[a] += routes.pop(b)
        loads[a] = weight
        del loads[b]
    return list(routes.values())


def optimize_route(route, matrix):
    if len(route) <= 3:
        return route
    if len(route) <= 14:
        return held_karp(0, route[1:-1], matrix)[1]
    return two_opt(route, matrix)


def plan(matrix, demand, trucks):
    cap = max(trucks)
    demand, origin, matrix = split_cargo(demand, matrix, cap)
    trips = savings(demand, matrix, [cap] * len(demand))
    routes = [[0] + r + [0] for r in trips]
    caps = [cap] * len(routes)
    best = sum(route_length(r, matrix) for r in routes)
    while True:
        routes = two_opt_star(routes, demand, caps, matrix)
        routes = [optimize_route(r, matrix) for r in routes]
        now = sum(route_length(r, matrix) for r in routes)
        if now >= best:
            break
        best = now
    return [[origin[i] for i in r] for r in routes if len(r) > 2]
