import random


def route_length(route, dist):
    total = 0

    for i in range(len(route) - 1):
        total += dist[route[i]][route[i + 1]]

    return total


def greedy_routes(dist, m):
    unvisited = set(range(1, len(dist)))
    routes = [[0] for _ in range(m)]

    while unvisited:
        for route in routes:
            if unvisited:
                nearest = min(unvisited, key=lambda j: dist[route[-1]][j])
                route.append(nearest)
                unvisited.remove(nearest)

    for route in routes:
        route.append(0)

    return routes


def two_opt(route, dist):
    while True:
        best_delta = 0
        best_move = None

        for i in range(1, len(route) - 2):
            delta_reverse = 0

            for j in range(i + 2, len(route)):
                a, b = route[j - 2], route[j - 1]

                delta_reverse += dist[b][a] - dist[a][b]

                old = dist[route[i - 1]][route[i]] + dist[route[j - 1]][route[j]]
                new = dist[route[i - 1]][route[j - 1]] + dist[route[i]][route[j]]

                delta = new - old + delta_reverse

                if delta < best_delta:
                    best_delta = delta
                    best_move = i, j

        if best_move is None:
            return route

        i, j = best_move
        route[i:j] = route[i:j][::-1]


def two_opt_star(routes, dist):
    improved = True

    while improved:
        improved = False

        for r, _ in enumerate(routes):
            for s in range(r + 1, len(routes)):
                a, b = routes[r], routes[s]

                for i in range(1, len(a)):
                    for j in range(1, len(b)):
                        old = dist[a[i - 1]][a[i]] + dist[b[j - 1]][b[j]]
                        new = dist[a[i - 1]][b[j]] + dist[b[j - 1]][a[i]]

                        if new < old:
                            a[i:], b[j:] = b[j:], a[i:]
                            improved = True
                            break

                    if improved:
                        break
                if improved:
                    break
            if improved:
                break
    return routes


n = 500
m = 5

dist = [[0 if i == j else random.randint(1, 200) for j in range(n)] for i in range(n)]

routes = greedy_routes(dist, m)


def optimize(routes, dist):
    while True:
        old = sum(route_length(r, dist) for r in routes)

        for route in routes:
            two_opt(route, dist)

        two_opt_star(routes, dist)

        new = sum(route_length(r, dist) for r in routes)

        if new == old:
            return routes


sum_ = 0
sum_old = 0
for _ in range(50):
    dist = [
        [0 if i == j else random.randint(1, 100) for j in range(n)] for i in range(n)
    ]

    routes = greedy_routes(dist, m)
    old = sum(route_length(r, dist) for r in routes)

    optimize(routes, dist)
    new = sum(route_length(r, dist) for r in routes)
    sum_old += old
    sum_ += new

print("Average improvement:", sum_ / 50, sum_old / 50)
