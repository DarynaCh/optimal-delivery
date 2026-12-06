# Проста програма доставки
# Запуск: python simple_delivery.py example.json

import heapq
import json
import sys


# Робимо граф зі списку доріг
# Приклад: graph["A"]["B"] = 3 означає дорогу від A до B довжиною 3
def build_graph(nodes, edges):
    graph = {}
    for node in nodes:
        graph[node] = {}
    for e in edges:
        u = e["from"]
        v = e["to"]
        w = e["distance"]
        graph[u][v] = w
        graph[v][u] = w  # дорога в обидва боки
    return graph


# Алгоритм Дейкстри
# dist[v] це найкоротша відстань від start до v
# prev[v] це вершина, з якої ми прийшли у v
def dijkstra(graph, start):
    dist = {}
    prev = {}
    for v in graph:
        dist[v] = float("inf")
        prev[v] = None
    dist[start] = 0
    heap = [(0, start)]

    while heap:
        d, u = heapq.heappop(heap)  # беремо найближчу вершину
        if d > dist[u]:
            continue  # цей запис застарів, пропускаємо
        for v, w in graph[u].items():
            if d + w < dist[v]:  # знайшли коротший шлях до v
                dist[v] = d + w
                prev[v] = u
                heapq.heappush(heap, (dist[v], v))
    return dist, prev


# Відновлюємо шлях від start до end за допомогою prev
def get_path(prev, start, end):
    path = []
    v = end
    while v is not None:
        path.append(v)
        if v == start:
            break
        v = prev[v]
    path.reverse()
    return path


# Один рейс вантажівки
# Їдемо щоразу до найближчої адреси, а в кінці повертаємось на склад
def make_trip(graph, depot, cargo):
    to_visit = set()
    for item in cargo:
        to_visit.add(item["destination"])

    current = depot
    stops = []
    route = [depot]
    length = 0

    while to_visit:
        dist, prev = dijkstra(graph, current)
        nxt = min(to_visit, key=lambda v: dist[v])  # найближча адреса
        route += get_path(prev, current, nxt)[1:]
        length += dist[nxt]
        stops.append(nxt)
        to_visit.remove(nxt)
        current = nxt

    # повертаємось на склад
    dist, prev = dijkstra(graph, current)
    route += get_path(prev, current, depot)[1:]
    length += dist[depot]
    return stops, route, length


def main():
    if len(sys.argv) > 1:
        path = sys.argv[1]
    else:
        path = "example.json"

    with open(path, encoding="utf-8") as f:
        data = json.load(f)

    depot = data["depot"]
    graph = build_graph(data["nodes"], data["edges"])

    # Пробний рейс: везем усі товари одним рейсом
    # Вантажопідйомність поки не перевіряємо, це буде робити plan
    stops, route, length = make_trip(graph, depot, data["items"])
    print("Пробний рейс")
    print("  Зупинки:", ", ".join(stops))
    print("  Маршрут:", ", ".join(route))
    print("  Довжина:", length)


if __name__ == "__main__":
    main()
