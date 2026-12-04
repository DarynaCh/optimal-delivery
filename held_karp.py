"""
The Held–Karp's algorithm
"""

DIST = {
    0:   {0: 0,  "A": 10, "B": 12, "C": 8,  "D": 15},
    "A": {0: 10, "A": 0,  "B": 5,  "C": 14, "D": 9},
    "B": {0: 12, "A": 5,  "B": 0,  "C": 16, "D": 6},
    "C": {0: 8,  "A": 14, "B": 16, "C": 0,  "D": 13},
    "D": {0: 15, "A": 9,  "B": 6,  "C": 13, "D": 0},
}

def route_length(route,dist):
    """
    calculates route's length
    """
    summary_dist = 0
    for i in range(len(route)-1):
        summary_dist += dist[route[i]][route[i+1]]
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
        rest = lst[:i] + lst[i+1:]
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
        return 0,[warehouse,warehouse]
    table = {}
    from_which_shop = {}
    for shop in stops:
        table[frozenset([shop]),shop] = dist[warehouse][shop]
        from_which_shop[frozenset([shop]),shop] = warehouse
    for _ in range(len(stops)-1):
        new_table = {}
        for (visited_shops, current_shop), distance in table.items():
            for shop in stops:
                if shop in visited_shops:
                    continue
                new_vis_shops = (visited_shops | {shop},shop)
                new_distance = distance + dist[current_shop][shop]

                if new_vis_shops not in new_table or new_distance < new_table[new_vis_shops]:
                    new_table[new_vis_shops] = new_distance
                    from_which_shop[new_vis_shops] = current_shop
        table = new_table
    best_distance = 10**100
    best_last_shop = ''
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
        previous_shop = from_which_shop[(visited_shops_now,current_position)]
        visited_shops_now = visited_shops_now - {current_position}
        current_position = previous_shop
    list_route = list_route[::-1]
    list_route.append(warehouse)
    list_route = [warehouse] + list_route
    return (best_distance, list_route)



if __name__ == "__main__":
    print("  A, B, D:   ", best_way(0, ["A", "B", "D"], DIST))
    print("  A, B, C, D:", best_way(0, ["A", "B", "C", "D"], DIST))

    print("  A, B, D:   ", held_karp(0, ["A", "B", "D"], DIST))
    print("  A, B, C, D:", held_karp(0, ["A", "B", "C", "D"], DIST))
