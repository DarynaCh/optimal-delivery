import heapq
import json
import sys


#читаю json
def load_data(path):
    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    return data


#дороги в граф
def build_graph(nodes, edges):
    graph = {}
    for node in nodes:
        graph[node] = {}
    for e in edges:
        u = e["from"]
        v = e["to"]
        w = e["distance"]
        graph[u][v] = w
        graph[v][u] = w
    return graph


#дейкстра найкоротші відстані від start
def dijkstra(graph, start):
    dist = {}
    prev = {}
    for v in graph:
        dist[v] = float("inf")
        prev[v] = None
    dist[start] = 0
    heap = [(0, start)]

    while heap:
        d, u = heapq.heappop(heap)
        if d > dist[u]:
            continue
        for v, w in graph[u].items():
            if d + w < dist[v]:
                dist[v] = d + w
                prev[v] = u
                heapq.heappush(heap, (dist[v], v))
    return dist, prev


#таблиця відстаней між складом і адресами
def distance_table(graph, points):
    table = {}
    for a in points:
        dist, prev = dijkstra(graph, a)
        table[a] = {}
        for b in points:
            table[a][b] = dist[b]
    return table


#товари в одну адресу в одну зупинку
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


#все разом json в дані для алгоритмів
def prepare(path):
    data = load_data(path)
    depot = data["depot"]
    graph = build_graph(data["nodes"], data["edges"])
    stops = make_stops(data["items"], depot)

    points = [depot] + list(stops)
    table = distance_table(graph, points)

    return {
        "depot": depot,
        "stops": stops,
        "points": points,
        "dist": table,
        "trucks": data["trucks"],
    }


if __name__ == "__main__":
    if len(sys.argv) > 1:
        path = sys.argv[1]
    else:
        path = "example.json"

    result = prepare(path)
    print("склад:", result["depot"])
    print("зупинки:", result["stops"])
    print("точки:", result["points"])
    print("відстані:")
    for a in result["points"]:
        print(" ", a, result["dist"][a])
