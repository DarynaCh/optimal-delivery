# cd "C:\Users\Acer\Desktop\комп. проєкт"
# cd "C:\Users\lidia\OneDrive\Документи\programming_hw"
# streamlit run main_interface.py
# cd "C:\Users\Acer\Desktop\комп. проєкт"
# streamlit run main_interface.py

#interface
import streamlit as st #Streamlit — бібліотека для створення вебзастосунків за допомогою Python.
import pandas as pd #Pandas — бібліотека для роботи з табличними даними
#map
import folium  #Folium — бібліотека для створення інтерактивних карт у Python
from streamlit_folium import st_folium #відображає Folium-карти як інтерактивний елемент
from geopy.geocoders import Nominatim
from geopy.distance import geodesic


st.set_page_config(page_title="Оптимальна доставка", layout="wide")
st.title("Оптимальна доставка замовлень")

st.subheader("Оформлення замовлення")
trucks = st.number_input("Кількість вантажівок", min_value=1, max_value=50, value=3, step=1)
capacity = st.number_input("Вантажопідйомність (т)", min_value=1, max_value=50, value=3, step=1)


st.subheader("Місця призначення")
VYNNYKY = (49.8200, 24.1350)
geolocator = Nominatim(user_agent="vynnyky-delivery-app")
COLS = ["Адреса", "Тип товару", "Тонаж (т)", "lat", "lon"]
WAREHOUSE = (49.822982, 24.152106)

#st.session_state - збереження даних між перезапусками коду в Streamlit
if "points" not in st.session_state:
    st.session_state.points = []
if "last_click" not in st.session_state:
    st.session_state.last_click = None
if "ver" not in st.session_state:
    st.session_state.ver = 0


def make_matrix(points):
    # склад іде за 0 індексом бтв
    coords = [WAREHOUSE]
    for p in points:
        coords.append((p["lat"], p["lon"]))

    matrix = []
    for a in coords:
        row = []
        for b in coords:
            row.append(round(geodesic(a, b).km, 2))
        matrix.append(row)
    return matrix


# Таблиця
def check_address(b):
    if b:
        try:
            loc = geolocator.geocode(manual, language = 'uk', timeout = 10)
        except Exception:
            loc = None
        if loc is None:
            st.error("Введіть адресу!")
        elif "Винники" not in loc.address:
            st.error("Такої адреси у Винниках не знайдено")
        else:
            st.session_state.points.append(
                {"Адреса": loc.address, "Тип товару": "", "Тонаж (т)": 0.0, "lat": loc.latitude, "lon": loc.longitude}
            )
            st.session_state.ver += 1
            st.rerun()
with st.form('manual_form', clear_on_submit=True):
    manual = st.text_input("Адреса (ввід вручну)", placeholder ="За таким шаблоном: вулиця номер будинку, місто")
    submitted = st.form_submit_button('+')
    check_address(submitted)
df = pd.DataFrame(st.session_state.points, columns=COLS)
edited = st.data_editor(
    df,
    key=f"points_table_{st.session_state.ver}",
    hide_index=True,
    column_order=["Адреса", "Тип товару", "Тонаж (т)"],
    column_config={
        "Тонаж (т)": st.column_config.NumberColumn(
            "Тонаж (т)", min_value=0.0, max_value=10, step=0.1
        ),
    },
)

b1, b2, _ = st.columns([1, 1, 4])
if b1.button("Видалити останню колонку") and st.session_state.points:
    st.session_state.points.pop()
    st.session_state.ver += 1
    st.rerun()
if b2.button("Очистити все"):
    st.session_state.points = []
    st.session_state.ver += 1
    st.rerun()
st.session_state.points = edited.to_dict("records")

if st.button("Завершити замовлення"):
    points = st.session_state.points
    if len(points) == 0:
        st.error("Додайте хоча б один пункт призначення")
    else:
        total = 0
        weights_ok = True
        too_heavy = False
        for p in points:
            total += p["Тонаж (т)"]
            if p["Тонаж (т)"] <= 0:
                weights_ok = False
            if p["Тонаж (т)"] > capacity:
                too_heavy = True

        if not weights_ok:
            st.error("У кожного пункту вага має бути більшою за 0")
        elif too_heavy:
            st.error("Є вантаж, більший за вантажопідйомність однієї вантажівки")
        elif total > trucks * capacity:
            st.error("Вантажі не поміщаються у вантажівки")
        else:
            addresses = ["Склад"]
            weights = [0]
            for p in points:
                addresses.append(p["Адреса"])
                weights.append(p["Тонаж (т)"])

            graph = {
                "trucks": trucks,
                "capacity": capacity,
                "addresses": addresses,
                "weights": weights,
                "matrix": make_matrix(points),
            }
            st.session_state.graph = graph
            st.success("Замовлення збережено!")
            st.session_state.routes = [[0] + list(range(1, len(addresses))) + [0]]

if "routes" in st.session_state:
    graph = st.session_state.graph
    st.subheader("Маршрути для водіїв")
    for number, route in enumerate(st.session_state.routes, start=1):
        st.write(f"**Вантажівка {number}**")
        rows = []
        for step, i in enumerate(route):
            rows.append({
                "Крок": step,
                "Адреса": graph["addresses"][i],
                "Вага (т)": graph["weights"][i],
            })
        st.dataframe(pd.DataFrame(rows), hide_index=True)

st.caption("Клікніть на карті, щоб додати місце призначення.")

# Карта з маркерами вже доданих точок
m = folium.Map(location=VYNNYKY, zoom_start=14)
folium.Marker(WAREHOUSE, icon=folium.Icon(color='red')).add_to(m)
for p in st.session_state.points:
    folium.Marker([p["lat"], p["lon"]], tooltip=p["Адреса"]).add_to(m)

out = st_folium(m, height=500, use_container_width=True,
                returned_objects=["last_clicked"])

# Обробка кліку
click = out.get("last_clicked") if out else None
if click and click != st.session_state.last_click:
    st.session_state.last_click = click
    lat, lon = click["lat"], click["lng"]
    #перетворення координат на адресу
    try:
        loc = geolocator.reverse((lat, lon), language="uk")
        address = loc.address if loc else f"{lat:.5f}, {lon:.5f}"
        if "Винники" not in address:
            st.warning("Служба доставки працює лише на території Винників!")
        else:
            st.session_state.points.append(
                    {"Адреса": address, "Тип товару": "", "Тонаж (т)": 0.0, "lat": lat, "lon": lon}
                )
            st.session_state.ver += 1
            st.rerun()

    except Exception as e:
        st.warning("Не вдалося визначити адресу. Спробуйте ще раз.")
        st.write(e)
