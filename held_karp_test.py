import random
import time
import matplotlib.pyplot as plt
import math
from held_karp import held_karp, best_way, route_length


def random_dist(n):
    """
    generates random distance
    """
    names = [0] + ["S" + str(i) for i in range(1, n + 1)]
    coords = {p: (random.randint(0, 100), random.randint(0, 100)) for p in names}
    dist = {}
    for a in names:
        dist[a] = {}
        for b in names:
            (x1, y1), (x2, y2) = coords[a], coords[b]
            dist[a][b] = int(((x1 - x2) ** 2 + (y1 - y2) ** 2) ** 0.5)
    return names[1:], dist

def measure(func, warehouse, stops, dist):
    """
    shows how much time function needs to complete its task
    """
    start = time.perf_counter()
    result = func(warehouse, stops, dist)
    end = time.perf_counter()
    return result, end - start

if __name__ == "__main__":

    compare = []
    for n in range(3, 19):
        stops, dist = random_dist(n)
        warehouse = 0
        if n <= 10:
            hk_result, hk_time = measure(held_karp, warehouse, stops, dist)
            bf_result, bf_time = measure(best_way, warehouse, stops, dist)
            compare.append((n, hk_time, bf_time))
            print("Хелд-Карп:", round(hk_time, 4), "с", hk_result, "магазинів:", n)
            print("Перебір:  ", round(bf_time, 4), "с", bf_result, "магазинів:", n)
        else:
            hk_result, hk_time = measure(held_karp, warehouse, stops, dist)
            print("Хелд-Карп:", round(hk_time, 4), "с", hk_result, "магазинів:", n)
            compare.append((n, hk_time, None))

    print()
    print(f"{'n':>3} | {'Перебір, с':>11} | {'Хелд-Карп, с':>12} | {'Швидше у':>9} | {'Маршрутів (n!)':>18}")
    print("-" * 66)
    for n, hk_time, bf_time in compare:
        routes = math.factorial(n)
        if bf_time is None:
            print(f"{n:>3} | {'-':>11} | {hk_time:>12.4f} | {'-':>9} | {routes:>18,}")
        else:
            speedup = bf_time / hk_time
            print(f"{n:>3} | {bf_time:>11.4f} | {hk_time:>12.4f} | {speedup:>8.1f}x | {routes:>18,}")


    hk_n = []
    hk_times = []
    bf_n = []
    bf_times = []
    for n, hk_time, bf_time in compare:
        hk_n.append(n)
        hk_times.append(hk_time)
        if bf_time is not None:
            bf_n.append(n)
            bf_times.append(bf_time)

    plt.plot(bf_n, bf_times, marker="o", label="Перебір")
    plt.plot(hk_n, hk_times, marker="o", label="Хелд-Карп")
    plt.yscale("log")
    plt.xlabel("Кількість магазинів")
    plt.ylabel("Час, с")
    plt.title("Перебір і Хелд-Карп")
    plt.legend()
    plt.savefig("held_karp_time.png")
    plt.show()
