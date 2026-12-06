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
