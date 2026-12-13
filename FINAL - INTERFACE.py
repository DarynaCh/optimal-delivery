import streamlit as st
import pandas as pd
from geopy.geocoders import Nominatim
from geopy.distance import geodesic
from geopy.extra.rate_limiter import RateLimiter
import os
import tempfile
import folium
from streamlit_folium import st_folium
import json  # апішки
import urllib.request  # тож
from final_planner import plan

WAREHOUSE = (49.820161, 24.146288)
st.title("Оптимальна доставка")
file_delivery = st.file_uploader(
    "Вкладіть текстовий файл,де данні записані в такому форматі: Адреса, товар, вага. Вкінці файлу має бути інформація про вантажівки у форматі: #Номер вантажівки, вантажопідйомність"
)
if file_delivery is None:
    st.stop()
geolocator = Nominatim(user_agent="optimal-delivery-app-karina-2026", timeout=10)
geocode = RateLimiter(geolocator.geocode, min_delay_seconds=1)


@st.cache_data(show_spinner="Шукаю адресу...")
def geocode_cached(address):
    location = geocode(address)
    if location is None:
        return None
    return (location.latitude, location.longitude)


def check_existance_address(user_input):
    try:
        return geocode_cached(user_input) is not None
    except Exception:
        st.error("Помилка сервісу перевірки адрес!")
        return False


def get_coordinates(address):
    if address == "Склад":
        return (49.820161, 24.146288)
    coords = geocode_cached(address)
    if coords is None:
        raise ValueError(f"Адресу не знайдено: {address}")
    return coords


def read_file(file_path):
    result_address = []
    lorries = []
    with open(file_path, "r", encoding="UTF_8") as file:
        for line in file:
            if not line.startswith("#"):
                clear_line = line.strip(" .,;")
                address, goods, kg = clear_line.split(",")
                address = address.lstrip("м. ")
                goods = goods.strip()
                kg = kg.strip()
                if check_existance_address(address) and "Винники" in address:
                    result_address.append([[address], [goods], [kg]])
            else:
                line = line.lstrip("#")
                clear_line = line.strip()
                try:
                    number_lorry, t = clear_line.split(",")
                    number_lorry = number_lorry.strip()
                    t = t.strip()
                except Exception:
                    continue
                lorries.append([number_lorry, t])
    return (result_address, lorries)


with tempfile.NamedTemporaryFile(delete=False) as tmp:
    tmp.write(file_delivery.getvalue())
    tmp_path = tmp.name
address, lorry = read_file(tmp_path)
os.remove(tmp_path)
button_create_table = st.button("Оформити замовлення")


def create_table_loc(loc):
    location = []
    tovar = []
    vaga = []
    for i in loc:
        location.append(i[0])
        tovar.append(i[1])
        vaga.append(i[2])
    table_data = {"Місто": location, "Товар": tovar, "Вага": vaga}
    table = pd.DataFrame(table_data)
    st.dataframe(table)


locations = []
for i in address:
    locations.append(i[0][0])


def create_table_lorry(l):
    number_car = []
    t = []
    for i in l:
        number_car.append(i[0])
        t.append(i[1])
    table_data = {"Номер вантажівки": number_car, "Вантажопідйомність": t}
    table = pd.DataFrame(table_data)
    st.dataframe(table)


coordinates = {}

def make_matrix(coords_list):
    """Відстані між усіма точками по дорогах (км). Склад першим."""
    coords = ";".join(f"{lon},{lat}" for lat, lon in coords_list)
    url = f"https://routing.openstreetmap.de/routed-car/table/v1/driving/{coords}?annotations=distance"
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    data = json.loads(urllib.request.urlopen(req, timeout=10).read())
    matrix = []
    for row in data["distances"]:
        matrix.append([d / 1000 for d in row])  # метри -> км
    return matrix
def define_km(a, b):
    distance = geodesic(get_coordinates(a), get_coordinates(b)).km
    return round(float(distance), 2)
def print_plan(routes, trucks, places, matrix):
    print("\n=== Розподіл вантажівок ===")
    total = 0
    for number, trips in enumerate(routes):
        truck_number, capacity = trucks[number]
        print(f"\nВантажівка {truck_number} (вантажопідйомність {capacity}):")
        if not trips:
            print("  без рейсів")
            continue
        truck_km = 0
        for t, route in enumerate(trips, 1):
            km = sum(matrix[route[k]][route[k + 1]] for k in range(len(route) - 1))
            truck_km += km
            path = " -> ".join(places[i] for i in route)
            print(f"  Рейс {t}: {path}  ({km:.2f} км)")
        print(f"  Разом: {truck_km:.2f} км")
        total += truck_km
    print(f"\nУсього: {total:.2f} км")

@st.cache_data(show_spinner="Рахую відстані по дорогах...")
def road_matrix(coords_tuple):
    return make_matrix(list(coords_tuple))

def km_table(a):
    places = ["Склад"] + a
    coords_list = [WAREHOUSE] + [get_coordinates(p) for p in a]
    matrix = road_matrix(tuple(coords_list))
    table = pd.DataFrame(matrix, index=places, columns=places).round(2)
    st.dataframe(table)

if button_create_table:
    st.session_state.created = True
if st.session_state.get("created", False):
    create_table_loc(address)
    create_table_lorry(lorry)
    if st.button("Показати кілометраж"):
        km_table(locations)


def road_between(a, b):
    """Точки дороги між a і b. Кожна точка це (широта, довгота)."""
    url = (
        f"https://routing.openstreetmap.de/routed-car/route/v1/driving/"
        f"{a[1]},{a[0]};{b[1]},{b[0]}?overview=full&geometries=geojson"
    )
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    data = json.loads(urllib.request.urlopen(req, timeout=10).read())
    points = []
    for lon, lat in data["routes"][0]["geometry"]["coordinates"]:
        points.append((lat, lon))
    return points


def make_matrix(coords_list):
    """Відстані між усіма точками по дорогах (км). Склад першим."""
    coords = ";".join(f"{lon},{lat}" for lat, lon in coords_list)
    url = f"https://routing.openstreetmap.de/routed-car/table/v1/driving/{coords}?annotations=distance"
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    data = json.loads(urllib.request.urlopen(req, timeout=10).read())
    matrix = []
    for row in data["distances"]:
        matrix.append([d / 1000 for d in row])  # метри -> км
    return matrix


if st.session_state.get("created", False):
    st.subheader("Карта")

    # координати адрес шукаємо один раз і запамятовуєм
    if "map_points" not in st.session_state:
        st.session_state.map_points = {}
    for place in locations:
        if place not in st.session_state.map_points:
            try:
                st.session_state.map_points[place] = get_coordinates(place)
            except Exception:
                st.warning(f"Не вдалося знайти на карті: {place}")

    if st.button("Побудувати оптимальні маршрути"):
        missing = []
        for place in locations:
            if place not in st.session_state.map_points:
                missing.append(place)
        if missing:
            st.error(f"Немає координат для: {missing}")
        else:
            coords_list = [WAREHOUSE]
            for place in locations:
                coords_list.append(st.session_state.map_points[place])

            demand = [0]
            for item in address:
                demand.append(float(item[2][0]))  # вага з рядка файлу

            capacities = []
            for lor in lorry:
                capacities.append(float(lor[1]))  # вантажопідйомність кожної вантажівки
            try:
                matrix = make_matrix(coords_list)
                routes = plan(matrix, demand, capacities)
                print_plan(routes, lorry, ["Склад"] + locations, matrix)   # <-- цей рядок

                st.session_state.plan_result = {
                    "routes": routes,
                    "coords": coords_list,
                    "matrix": matrix,
                    "demand": demand,
                    "places": ["Склад"] + locations,
                    "trucks": lorry,
                }
            except Exception as e:
                st.error(f"Не вдалося побудувати маршрути: {e}")

    # оце вже карта
    m = folium.Map(location=WAREHOUSE, zoom_start=12)
    folium.Marker(WAREHOUSE, tooltip="Склад", icon=folium.Icon(color="red")).add_to(m)
    for place in locations:
        if place in st.session_state.map_points:
            folium.Marker(
                st.session_state.map_points[place],
                tooltip=place,
                icon=folium.Icon(color="blue"),
            ).add_to(m)

    # вже не пробнік
    result = st.session_state.get("plan_result")
    if result:
        colors = [
            "blue",
            "green",
            "orange",
            "purple",
            "darkred",
            "cadetblue",
            "black",
            "pink",
        ]
        if "roads" not in st.session_state:
            st.session_state.roads = {}

        drivers = result["routes"]

        # підписи для вибору: номери вантажівок
        labels = []
        for number in range(len(drivers)):
            labels.append(lorry[number][0])
        choice = st.selectbox("Показати маршрут", ["Усі"] + labels)

        for number, trips in enumerate(drivers):
            if choice not in ("Усі", labels[number]):
                continue  # цей водій не вибраний тому пропускаємо

            for route in trips:
                route_coords = []
                for idx in route:
                    route_coords.append(result["coords"][idx])

                for k in range(len(route_coords) - 1):
                    start = route_coords[k]
                    finish = route_coords[k + 1]
                    try:
                        if (start, finish) not in st.session_state.roads:
                            st.session_state.roads[(start, finish)] = road_between(
                                start, finish
                            )
                        line = st.session_state.roads[(start, finish)]
                        folium.PolyLine(
                            line,
                            color=colors[number % len(colors)],
                            weight=5,
                            opacity=0.8,
                        ).add_to(m)
                    except Exception:
                        st.warning("Не вдалося отримати частину маршруту")

    st_folium(m, height=500, use_container_width=True, returned_objects=[])

    if result:
        # назви точок і ваги за номером (індекс 0 це склад)
        places = ["Склад"] + locations
        weights = [0]
        for item in address:
            weights.append(float(item[2][0]))

        rows = []
        for number, trips in enumerate(result["routes"]):
            for trip_number, route in enumerate(trips, start=1):
                names = []
                load = 0
                length = 0
                for k, idx in enumerate(route):
                    names.append(places[idx])
                    load += weights[idx]
                    if k > 0:
                        length += result["matrix"][route[k - 1]][idx]
                rows.append(
                    {
                        "Вантажівка": lorry[number][0],
                        "Вантажопідйомність": lorry[number][1],
                        "Захід": trip_number,
                        "Завантаження": load,
                        "Довжина (км)": round(length, 1),
                        "Маршрут": " → ".join(names),
                    }
                )

        st.subheader("Маршрути вантажівок")
        st.dataframe(
            pd.DataFrame(rows),
            hide_index=True,
            use_container_width=True,
            column_config={"Маршрут": st.column_config.TextColumn(width="large")},
        )