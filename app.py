import streamlit as st
import folium
import geopandas as gpd
import pandas as pd
import numpy as np
import networkx as nx
import pickle
import math

from pathlib import Path
from html import escape
from shapely.geometry import Point, LineString
from scipy.spatial import cKDTree
from streamlit_folium import st_folium
from folium.plugins import MarkerCluster

# CONFIGURAREA APLICATIEI

st.set_page_config(
    page_title="GeoAccess",
    page_icon="G",
    layout="wide",
    initial_sidebar_state="expanded"
)

folder = Path(__file__).parent / "data" / "processed"

st.markdown("""
<style>
:root {color-scheme:light;}
.stApp, [data-testid="stHeader"] {background:#FCFAF7; color:#344B50;}
.stApp, .stApp p, .stApp label, .stApp h1, .stApp h2, .stApp h3, .stApp button, .stApp input, .stApp [data-baseweb="select"] {font-family:"Palatino Linotype", Palatino, Alegreya, Georgia, serif; color:#344B50;}
.block-container {max-width:1500px; padding-top:3.5rem;}
.geo-hero {background:#99CED3; color:#344B50; padding:26px 32px; border-radius:16px; margin-bottom:24px;}
.geo-hero h1 {margin:0; padding:0; font-size:2.5rem; font-weight:500;}
.geo-hero p {margin:6px 0 0;}
.geo-kicker {font-size:.75rem; letter-spacing:.14em; color:#344B50;}
[data-testid="stMetric"] {background:#DCEEF0; border:1px solid #344B5015; border-radius:16px; padding:14px 16px;}
[data-testid="stHorizontalBlock"] > div:nth-child(3n+2) [data-testid="stMetric"] {background:#F2CBD9;}
[data-testid="stHorizontalBlock"] > div:nth-child(3n+3) [data-testid="stMetric"] {background:#F5F5AD;}
[data-testid="stMetricValue"], [data-testid="stMetricLabel"] {color:#344B50; font-family:"Palatino Linotype",Palatino,Georgia,serif;}
[data-testid="stSidebar"] {background:#FDF0F5; border-right:1px solid #F2CBD9;}
[data-baseweb="select"] > div, [data-baseweb="input"] {background:#FFFCF7; border-radius:10px;}
.stButton button, .stDownloadButton button, [data-testid="stFormSubmitButton"] button {background:#99CED3; color:#344B50; border:1px solid #659FA3; border-radius:12px;}
.stButton button:hover, .stDownloadButton button:hover {background:#F2CBD9; color:#344B50; border-color:#D995AE;}
[data-testid="stTabs"] button {color:#344B50;}
[data-testid="stTabs"] button[aria-selected="true"] {background:#DCEEF0; border-radius:10px 10px 0 0;}
iframe {border-radius:16px;}
/* Butoane radio si checkboxuri */
[data-testid="stRadio"] input:checked + div,
[data-testid="stCheckbox"] input:checked + div {
    background-color: #659FA3 !important;
    border-color: #659FA3 !important;
}

/* Etichetele obiectivelor selectate */
[data-baseweb="tag"] {
    background-color: #99CED3 !important;
    color: #344B50 !important;
}

[data-baseweb="tag"] span {
    color: #344B50 !important;
}

/* Slider */
[data-baseweb="slider"] [role="slider"] {
    background-color: #659FA3 !important;
    border-color: #659FA3 !important;
}

[data-baseweb="slider"] div {
    color: #344B50 !important;
}

/* Taburi */
[data-baseweb="tab-highlight"] {
    background-color: #659FA3 !important;
}

[data-testid="stTabs"] button[aria-selected="true"] {
    background-color: #DCEEF0 !important;
    color: #344B50 !important;
    border-radius: 10px 10px 0 0;
}

/* Conturul elementelor selectate */
[data-testid="stTabs"] button:focus,
[data-testid="stTabs"] button:focus-visible {
    outline: none !important;
    box-shadow: none !important;
}

/* Butoane principale */
button[kind="primary"] {
    background-color: #99CED3 !important;
    border-color: #659FA3 !important;
    color: #344B50 !important;
    border-radius: 12px !important;
}

/* Mesaje de succes */
[data-testid="stAlertContainer"] {
    border-radius: 12px !important;
}
</style>
<div class="geo-hero"><div class="geo-kicker">GIS · BUCUREȘTI–ILFOV</div><h1>GeoAccess</h1><p>Platformă interactivă de analiză a accesibilității teritoriale</p></div>
""", unsafe_allow_html=True)

def adauga_fundal(harta):
    folium.TileLayer(
        tiles="OpenStreetMap",
        name="Fundal gri",
        overlay=False,
        control=False,
        max_zoom=19
    ).add_to(harta)

    harta.get_root().header.add_child(
        folium.Element("""
        <style>
            .leaflet-tile-pane {
                filter: grayscale(100%);
            }
        </style>
        """)
    )

# COORDONATELE LOCALITATILOR

coordonate = {
    "București": [44.4268, 26.1025],
    "Bragadiru": [44.3711, 25.9789],
    "Chiajna": [44.4600, 25.9800],
    "Otopeni": [44.5500, 26.0667],
    "Popești-Leordeni": [44.3833, 26.1667],
    "Berceni": [44.3142, 26.1856]
}

# CLASIFICAREA OBIECTIVELOR

categorii = {
    "Educație": {
        "school": "Școală",
        "kindergarten": "Grădiniță",
        "college": "Colegiu",
        "university": "Universitate"
    },
    "Sănătate": {
        "hospital": "Spital",
        "clinic": "Clinică",
        "doctors": "Cabinet medical",
        "pharmacy": "Farmacie",
        "dentist": "Cabinet stomatologic"
    },
    "Comerț": {
        "supermarket": "Supermarket",
        "mall": "Centru comercial",
        "convenience": "Magazin de proximitate"
    },
    "Servicii publice": {
        "town_hall": "Primărie",
        "police": "Poliție",
        "post_office": "Oficiu poștal",
        "fire_station": "Pompieri",
        "library": "Bibliotecă"
    },
    "Recreere": {
        "park": "Parc",
        "playground": "Loc de joacă",
        "sports_centre": "Centru sportiv",
        "pitch": "Teren sportiv",
        "swimming_pool": "Piscină"
    },
    "Transport public": {
        "bus_stop": "Stație de autobuz",
        "tram_stop": "Stație de tramvai",
        "railway_station": "Stație feroviară",
        "railway_halt": "Haltă feroviară",
        "bus_station": "Autogară"
    }
}

culori = {
    "Educație": "blue",
    "Sănătate": "red",
    "Comerț": "purple",
    "Servicii publice": "gray",
    "Recreere": "green",
    "Transport public": "orange"
}

simboluri = {
    "Educație": "graduation-cap",
    "Sănătate": "medkit",
    "Comerț": "shopping-cart",
    "Servicii publice": "institution",
    "Recreere": "tree",
    "Transport public": "bus"
}

# INCARCAREA DATELOR

@st.cache_data
def incarca_date(nume):
    return gpd.read_file(
        folder / f"{nume}.gpkg"
    ).to_crs(epsg=3844)


# INCARCAREA RETELEI RUTIERE

@st.cache_resource
def incarca_retea():

    with open(
        folder / "retea_auto.pkl", "rb"
    ) as fisier:

        G = pickle.load(fisier)

    componenta = max(
        nx.weakly_connected_components(G),
        key=len
    )

    G = G.subgraph(componenta)

    noduri = list(G.nodes)

    arbore = cKDTree(
        np.asarray(noduri)
    )

    return G, noduri, arbore


# CALCULAREA DISTANTELOR PE RETEA

@st.cache_data(max_entries=12)
def distante_retea(nod_initial):

    G, _, _ = incarca_retea()

    return nx.single_source_dijkstra_path_length(
        G,
        nod_initial,
        weight="length"
    )


# MENIUL LATERAL

st.sidebar.header("Parametri de analiză")

localitate = st.sidebar.selectbox(
    "Localitate de orientare", list(coordonate.keys())
)

metoda_origine = st.sidebar.radio(
    "Punct de referință",
    ["Centru prestabilit", "Selectare pe hartă",
     "Coordonate GPS", "Căutare după adresă"]
)

lat, lon = coordonate[localitate]
nume_origine = localitate

if metoda_origine == "Selectare pe hartă":
    st.subheader("Alege punctul de referință")
    st.caption("Apasă pe harta de mai jos pentru a muta originea analizei.")
    cheie = "origine_harta_" + localitate
    lat, lon = st.session_state.get(cheie, (lat, lon))
    selector = folium.Map(location=[lat, lon], zoom_start=13,
                          tiles=None)
    adauga_fundal(selector)
    folium.Marker([lat, lon], tooltip="Origine selectată").add_to(selector)
    click = st_folium(selector, height=350, use_container_width=True,
                      key="selector_" + localitate,
                      returned_objects=["last_clicked"])
    if click and click.get("last_clicked"):
        punct = click["last_clicked"]
        nou = (float(punct["lat"]), float(punct["lng"]))
        if nou != (lat, lon):
            st.session_state[cheie] = nou
            st.rerun()
    nume_origine = "Punct selectat pe hartă"

elif metoda_origine == "Coordonate GPS":
    lat = st.sidebar.number_input("Latitudine", -90.0, 90.0,
                                  float(lat), format="%.6f", key="lat_" + localitate)
    lon = st.sidebar.number_input("Longitudine", -180.0, 180.0,
                                  float(lon), format="%.6f", key="lon_" + localitate)
    nume_origine = "Coordonate personalizate"

elif metoda_origine == "Căutare după adresă":
    with st.sidebar.form("cautare_adresa"):
        adresa = st.text_input("Adresă completă (inclusiv localitatea)")
        cauta = st.form_submit_button("Caută adresa")
    if cauta:
        st.session_state.pop("origine_adresa", None)
        if adresa.strip():
            try:
                import json
                from urllib.parse import urlencode
                from urllib.request import Request, urlopen
                parametri = urlencode({"q": adresa + ", România", "format": "jsonv2",
                    "limit": 5, "countrycodes": "ro", "viewbox": "25.75,44.80,26.55,44.10",
                    "bounded": 1})
                cerere = Request("https://nominatim.openstreetmap.org/search?" + parametri,
                                 headers={"User-Agent": "GeoAccess-UTCB-Educational/1.0"})
                with urlopen(cerere, timeout=15) as raspuns:
                    gasite = json.load(raspuns)
                st.session_state["origine_adresa"] = gasite
                if not gasite:
                    st.sidebar.warning("Adresa nu a fost găsită.")
            except Exception as eroare:
                st.sidebar.error(f"Căutarea nu a reușit: {eroare}")
    gasite = st.session_state.get("origine_adresa", [])
    if not gasite:
        st.info("Introdu o adresă în meniul lateral pentru a începe analiza.")
        st.stop()
    ales = st.sidebar.selectbox("Rezultatul căutării", range(len(gasite)),
        format_func=lambda i: gasite[i]["display_name"])
    rezultat_adresa = gasite[ales]
    lat, lon = float(rezultat_adresa["lat"]), float(rezultat_adresa["lon"])
    nume_origine = rezultat_adresa["display_name"]
    st.sidebar.caption("Geocodare: Nominatim / OpenStreetMap")

# Verificare aproximativă a domeniului regional, nu a limitei administrative.
if not (44.10 <= lat <= 44.80 and 25.75 <= lon <= 26.55):
    st.error("Punctul este în afara domeniului aproximativ București–Ilfov.")
    st.stop()

st.sidebar.caption(f"Origine: {lat:.6f}, {lon:.6f}")

mod_analiza = st.sidebar.radio(
    "Metoda de analiză",
    [
        "Distanță geometrică",
        "Distanță pe rețeaua rutieră"
    ]
)

analiza_rutiera = (
    mod_analiza == "Distanță pe rețeaua rutieră"
)

raza = st.sidebar.slider(
    "Raza de selecție (km)",
    min_value=1,
    max_value=10,
    value=3
)

categorie = st.sidebar.selectbox(
    "Categoria obiectivelor",
    list(categorii.keys())
)

clase = categorii[categorie]

subcategorii = st.sidebar.multiselect(
    "Tipuri de obiective",
    options=list(clase.keys()),
    default=list(clase.keys()),
    format_func=lambda x: clase[x]
)

include_poligoane = st.sidebar.checkbox(
    "Include obiectivele poligonale",
    value=True
)

# SELECTAREA DATELOR

if categorie == "Transport public":

    puncte = incarca_date("transport")

    poligoane = incarca_date(
        "transport_poligoane"
    )

else:

    puncte = incarca_date("puncte_interes")

    poligoane = incarca_date(
        "poligoane_interes"
    )

puncte = puncte[
    puncte["fclass"].isin(subcategorii)
].copy()

puncte["reprezentare"] = "Punct"

if include_poligoane:

    poligoane = poligoane[
        poligoane["fclass"].isin(subcategorii)
    ].copy()

    poligoane["reprezentare"] = "Poligon"

    obiective = gpd.GeoDataFrame(
        pd.concat(
            [puncte, poligoane],
            ignore_index=True
        ),
        geometry="geometry",
        crs="EPSG:3844"
    )

else:

    obiective = puncte.copy()

# ELIMINAREA GEOMETRIILOR VIDE

obiective = obiective[
    obiective.geometry.notna()
    & ~obiective.geometry.is_empty
].copy()

# PUNCTUL DE REFERINTA

centru = gpd.GeoSeries(
    [Point(lon, lat)],
    crs="EPSG:4326"
).to_crs(epsg=3844).iloc[0]

# ANALIZA BUFFER

buffer = centru.buffer(raza * 1000)

rezultate = obiective[
    obiective.intersects(buffer)
].copy()

rezultate = rezultate.reset_index(drop=True)

# CALCULAREA DISTANTELOR GEOMETRICE

rezultate["distanta_m"] = (
    rezultate.geometry.distance(centru)
)

rezultate["tip"] = rezultate["fclass"].map(clase)

rezultate["name"] = (
    rezultate["name"].fillna("Fără denumire")
)

# PUNCTE REPREZENTATIVE PENTRU OBIECTIVE

rezultate["punct_referinta"] = (
    rezultate.geometry.representative_point()
)

rezultate["distanta_directa_punct_m"] = (
    gpd.GeoSeries(
        rezultate["punct_referinta"],
        crs="EPSG:3844"
    ).distance(centru)
)

# ANALIZA PE RETEAUA RUTIERA

if analiza_rutiera and len(rezultate) > 0:

    with st.spinner(
        "Se calculează accesibilitatea rutieră..."
    ):

        G, noduri, arbore = incarca_retea()

        dist_initiala, index_initial = arbore.query(
            [centru.x, centru.y]
        )

        nod_initial = noduri[index_initial]

        distante = distante_retea(nod_initial)

        coord_obiective = np.array([
            [punct.x, punct.y]
            for punct in rezultate["punct_referinta"]
        ])

        distante_finale, indici_finali = arbore.query(
            coord_obiective
        )

        rezultate["nod_destinatie"] = [
            noduri[i]
            for i in indici_finali
        ]

        rezultate["distanta_retea_m"] = [
            distante.get(nod, np.nan)
            for nod in rezultate["nod_destinatie"]
        ]

        rezultate["racord_initial_m"] = dist_initiala

        rezultate["racord_final_m"] = distante_finale

        rezultate["distanta_totala_m"] = (
            rezultate["distanta_retea_m"]
            + rezultate["racord_initial_m"]
            + rezultate["racord_final_m"]
        )

        rezultate["indice_ocolire"] = (
            rezultate["distanta_totala_m"]
            / rezultate["distanta_directa_punct_m"]
            .replace(0, np.nan)
        )

        rezultate = rezultate.sort_values(
            "distanta_totala_m",
            na_position="last"
        )

    coloana_distanta = "distanta_totala_m"

else:

    rezultate = rezultate.sort_values(
        "distanta_m"
    )

    coloana_distanta = "distanta_m"

rezultate = rezultate.reset_index(drop=True)

# INDICATORI STATISTICI

st.header("Sinteza accesibilității")

suprafata = math.pi * raza ** 2

numar = len(rezultate)

densitate = numar / suprafata

col1, col2, col3, col4 = st.columns(4)

col1.metric("Punct de referință", localitate if metoda_origine == "Centru prestabilit" else "Personalizat")
st.caption(f"Origine: {nume_origine} | {lat:.6f}, {lon:.6f}")

col2.metric("Înregistrări OSM", numar)

col3.metric(
    "Suprafață teoretică",
    f"{suprafata:.2f} km²"
)

col4.metric(
    "Densitate",
    f"{densitate:.2f}/km²"
)

col5, col6 = st.columns(2)

valide = rezultate[
    rezultate[coloana_distanta].notna()
]

if len(valide) > 0:

    col5.metric(
        "Distanța minimă",
        f"{valide[coloana_distanta].min():.0f} m"
    )

    col6.metric(
        "Distanța medie",
        f"{valide[coloana_distanta].mean():.0f} m"
    )

else:

    col5.metric("Distanța minimă", "—")
    col6.metric("Distanța medie", "—")

if analiza_rutiera and numar > 0:

    col7, col8, col9 = st.columns(3)

    col7.metric(
        "Obiective accesibile pe graf",
        len(valide)
    )

    col8.metric(
        "Obiective fără traseu",
        numar - len(valide)
    )

    indice_mediu = valide["indice_ocolire"].mean()

    col9.metric(
        "Indice mediu de ocolire",
        f"{indice_mediu:.2f}"
        if pd.notna(indice_mediu)
        else "—"
    )

# SELECTAREA TRASEULUI

destinatie = None

if analiza_rutiera and len(valide) > 0:

    st.sidebar.subheader("Vizualizarea traseului")

    optiuni = valide.index.tolist()

    destinatie = st.sidebar.selectbox(
        "Obiectiv de destinație",
        optiuni,
        format_func=lambda i: (
            f"{rezultate.loc[i, 'name']} — "
            f"{rezultate.loc[i, 'distanta_totala_m']:.0f} m"
        )
    )

# CREAREA HARTII

st.header("Harta accesibilității")

harta = folium.Map(
    location=[lat, lon],
    zoom_start=12,
    tiles=None
)

adauga_fundal(harta)

folium.Marker(
    location=[lat, lon],
    tooltip="Punct de referință",
    popup=escape(nume_origine),
    icon=folium.Icon(
        color="darkblue",
        icon="home"
    )
).add_to(harta)

# AFISAREA BUFFERULUI

buffer_wgs = gpd.GeoSeries(
    [buffer],
    crs="EPSG:3844"
).to_crs(epsg=4326)

folium.GeoJson(
    buffer_wgs,
    name="Zona de selecție",
    style_function=lambda x: {
        "color": "#659FA3",
        "fillColor": "#99CED3",
        "weight": 2,
        "fillOpacity": 0.18
    }
).add_to(harta)

# AFISAREA OBIECTIVELOR

cluster = MarkerCluster(
    name=categorie
).add_to(harta)

puncte_harta = rezultate.copy()

puncte_harta["geometry"] = (
    puncte_harta["punct_referinta"]
)

puncte_harta = puncte_harta.to_crs(epsg=4326)

for _, rand in puncte_harta.iterrows():

    denumire = escape(str(rand["name"]))

    popup_text = (
        f"<b>{denumire}</b><br>"
        f"Tip: {rand['tip']}<br>"
        f"Distanță la geometrie: "
        f"{rand['distanta_m']:.0f} m"
    )

    if analiza_rutiera:

        if pd.notna(rand["distanta_totala_m"]):

            popup_text += (
                f"<br>Distanță rutieră estimată: "
                f"{rand['distanta_totala_m']:.0f} m"
                f"<br>Indice de ocolire: "
                f"{rand['indice_ocolire']:.2f}"
            )

        else:

            popup_text += "<br>Traseu indisponibil"

    folium.Marker(
        location=[
            rand.geometry.y,
            rand.geometry.x
        ],
        tooltip=denumire,
        popup=folium.Popup(
            popup_text,
            max_width=350
        ),
        icon=folium.Icon(
            color=culori[categorie],
            icon=simboluri[categorie],
            prefix="fa"
        )
    ).add_to(cluster)

# AFISAREA TRASEULUI MINIM

if destinatie is not None:

    rand = rezultate.loc[destinatie]

    nod_final = rand["nod_destinatie"]

    traseu = nx.shortest_path(
        G,
        source=nod_initial,
        target=nod_final,
        weight="length"
    )

    strat_traseu = folium.FeatureGroup(
        name="Traseu rutier minim"
    )

    if len(traseu) > 1:

        linie = LineString(traseu)

        linie_wgs = gpd.GeoSeries(
            [linie],
            crs="EPSG:3844"
        ).to_crs(epsg=4326).iloc[0]

        folium.PolyLine(
            locations=[
                [y, x]
                for x, y in linie_wgs.coords
            ],
            color="#C56D90",
            weight=5,
            opacity=0.9,
            tooltip="Traseu rutier minim"
        ).add_to(strat_traseu)

    # RACORDURI ESTIMATE IN LINIE DREAPTA

    racorduri = [
        [centru.coords[0], nod_initial],
        [
            nod_final,
            rand["punct_referinta"].coords[0]
        ]
    ]

    for racord in racorduri:

        linie_racord = gpd.GeoSeries(
            [LineString(racord)],
            crs="EPSG:3844"
        ).to_crs(epsg=4326).iloc[0]

        folium.PolyLine(
            locations=[
                [y, x]
                for x, y in linie_racord.coords
            ],
            color="gray",
            weight=3,
            dash_array="6, 8",
            tooltip="Racord estimat"
        ).add_to(strat_traseu)

    strat_traseu.add_to(harta)

    punct_final = puncte_harta.loc[
        destinatie, "geometry"
    ]

    folium.Marker(
        location=[
            punct_final.y,
            punct_final.x
        ],
        tooltip=escape(str(rand["name"])),
        icon=folium.Icon(
            color="beige",
            icon="flag"
        )
    ).add_to(harta)

# INCADRAREA AUTOMATA A HARTII

xmin, ymin, xmax, ymax = buffer_wgs.total_bounds

harta.fit_bounds([
    [ymin, xmin],
    [ymax, xmax]
])

folium.LayerControl().add_to(harta)

st_folium(
    harta,
    height=550,
    use_container_width=True,
    returned_objects=[]
)

st.markdown(
    f"**Legendă:** Origine (casă) · **{categorie}** – marcaje tematice · "
    "Contur aqua al zonei de selecție · Cercuri numerotate – grupuri de obiective"
    + (" · Destinație (steag) · Traseu roz · Linie gri întreruptă – racord estimat" if destinatie is not None else "")
)

# REZULTATELE ANALIZEI

tab_rez, tab_comp, tab_met = st.tabs(["Rezultate locale", "Comparație teritorială", "Metodologie"])

with tab_rez:
    st.header("Rezultatele analizei")

    if numar > 0:

        if len(valide) > 0:

            primul = valide.iloc[0]

            st.success(
                f"Cea mai apropiată înregistrare: "
                f"{primul['name']} — "
                f"{primul[coloana_distanta]:.0f} m"
            )

        else:

            st.warning(
                "Nu există trasee disponibile "
                "către obiectivele selectate."
            )

        # DETALIILE TRASEULUI SELECTAT

        if destinatie is not None:

            rand = rezultate.loc[destinatie]

            st.subheader("Analiza traseului selectat")

            st.write(rand["name"])

            a, b, c, d = st.columns(4)

            a.metric(
                "Distanță directă",
                f"{rand['distanta_directa_punct_m']:.0f} m"
            )

            b.metric(
                "Distanță pe rețea",
                f"{rand['distanta_retea_m']:.0f} m"
            )

            c.metric(
                "Distanță totală",
                f"{rand['distanta_totala_m']:.0f} m"
            )

            d.metric(
                "Indice de ocolire",
                f"{rand['indice_ocolire']:.2f}"
            )

            comparatie = pd.DataFrame({
                "Metoda": [
                    "Linie dreaptă",
                    "Pe rețea",
                    "Total estimat"
                ],
                "Distanță (m)": [
                    rand["distanta_directa_punct_m"],
                    rand["distanta_retea_m"],
                    rand["distanta_totala_m"]
                ]
            })

            st.bar_chart(
                comparatie.set_index("Metoda"), color="#99CED3"
            )

        # DISTRIBUTIA OBIECTIVELOR

        st.subheader(
            "Distribuția pe tipuri de obiective"
        )

        distributie = rezultate["tip"].value_counts()

        st.bar_chart(distributie, color="#99CED3")

        # INVENTARUL OBIECTIVELOR

        st.subheader(
            "Inventarul obiectivelor identificate"
        )

        if analiza_rutiera:

            tabel = rezultate[[
                "name",
                "tip",
                "reprezentare",
                "distanta_m",
                "distanta_directa_punct_m",
                "distanta_retea_m",
                "racord_initial_m",
                "racord_final_m",
                "distanta_totala_m",
                "indice_ocolire"
            ]].copy()

            tabel.columns = [
                "Denumire",
                "Tip",
                "Reprezentare",
                "Distanță la geometrie (m)",
                "Distanță directă la punct (m)",
                "Distanță pe rețea (m)",
                "Racord inițial (m)",
                "Racord final (m)",
                "Distanță totală (m)",
                "Indice de ocolire"
            ]

        else:

            tabel = rezultate[[
                "name",
                "tip",
                "reprezentare",
                "distanta_m"
            ]].copy()

            tabel.columns = [
                "Denumire",
                "Tip",
                "Reprezentare",
                "Distanță (m)"
            ]

        tabel = tabel.round(2)

        st.dataframe(
            tabel,
            use_container_width=True,
            hide_index=True
        )

        st.download_button(
            label="Descarcă rezultatele CSV",
            data=tabel.to_csv(
                index=False
            ).encode("utf-8-sig"),
            file_name="geoaccess_rezultate.csv",
            mime="text/csv"
        )

    else:

        st.warning(
            "Nu există obiective din categoria selectată "
            "în zona analizată."
        )

    # METODOLOGIE SI SURSA DATELOR



with tab_comp:
    # ANALIZA COMPARATIVA INTRE LOCALITATI

    st.divider()

    st.header("Analiză comparativă între localități")

    st.write(
        "Compararea accesibilității teritoriale "
        "folosind aceiași parametri de analiză."
    )

    localitati_comparate = st.multiselect(
        "Selectează localitățile pentru comparație",
        options=list(coordonate.keys()),
        default=list(coordonate.keys())
    )

    comparatie_rutiera = st.checkbox(
        "Include analiza pe rețeaua rutieră",
        value=False
    )

    st.caption(
        f"Categoria: {categorie} | "
        f"Raza de selecție: {raza} km"
    )

    if st.button("Realizează analiza comparativă"):

        rezultate_comparative = []

        if not localitati_comparate:

            st.warning(
                "Selectează cel puțin o localitate."
            )

        else:

            progres = st.progress(0)

            mesaj = st.empty()

            if comparatie_rutiera:

                G_comp, noduri_comp, arbore_comp = (
                    incarca_retea()
                )

            for i, nume_localitate in enumerate(
                localitati_comparate
            ):

                mesaj.info(
                    f"Se analizează: {nume_localitate}"
                )

                lat_comp, lon_comp = (
                    coordonate[nume_localitate]
                )

                centru_comp = gpd.GeoSeries(
                    [Point(lon_comp, lat_comp)],
                    crs="EPSG:4326"
                ).to_crs(epsg=3844).iloc[0]

                buffer_comp = centru_comp.buffer(
                    raza * 1000
                )

                selectie = obiective[
                    obiective.intersects(buffer_comp)
                ].copy()

                selectie["distanta"] = (
                    selectie.geometry.distance(
                        centru_comp
                    )
                )

                nr = len(selectie)

                rand_comparativ = {
                    "Localitate": nume_localitate,
                    "Înregistrări OSM": nr,
                    "Densitate (nr/km²)": (
                        nr / suprafata
                    ),
                    "Distanță geometrică minimă (m)": (
                        selectie["distanta"].min()
                    ),
                    "Distanță geometrică medie (m)": (
                        selectie["distanta"].mean()
                    )
                }

                # ANALIZA RUTIERA COMPARATIVA

                if comparatie_rutiera:

                    rand_comparativ.update({
                        "Distanță rutieră minimă (m)": np.nan,
                        "Distanță rutieră medie (m)": np.nan,
                        "Indice mediu de ocolire": np.nan,
                        "Accesibile pe graf (%)": np.nan
                    })

                    if nr > 0:

                        racord_initial, idx_initial = (
                            arbore_comp.query([
                                centru_comp.x,
                                centru_comp.y
                            ])
                        )

                        nod_start = noduri_comp[
                            idx_initial
                        ]

                        distante_comp = distante_retea(
                            nod_start
                        )

                        puncte_comp = (
                            selectie.geometry
                            .representative_point()
                        )

                        coord_comp = np.array([
                            [p.x, p.y]
                            for p in puncte_comp
                        ])

                        racorduri, indici = (
                            arbore_comp.query(coord_comp)
                        )

                        distante_rutiere = np.array([
                            distante_comp.get(
                                noduri_comp[idx],
                                np.nan
                            )
                            for idx in indici
                        ])

                        distante_totale = (
                            distante_rutiere
                            + racord_initial
                            + racorduri
                        )

                        distante_directe = np.array([
                            p.distance(centru_comp)
                            for p in puncte_comp
                        ])

                        accesibile = np.isfinite(
                            distante_totale
                        )

                        indici_ocolire = np.divide(
                            distante_totale,
                            distante_directe,
                            out=np.full(nr, np.nan),
                            where=distante_directe > 0
                        )

                        rand_comparativ[
                            "Accesibile pe graf (%)"
                        ] = (
                            accesibile.sum() / nr * 100
                        )

                        if accesibile.any():

                            rand_comparativ[
                                "Distanță rutieră minimă (m)"
                            ] = np.nanmin(
                                distante_totale
                            )

                            rand_comparativ[
                                "Distanță rutieră medie (m)"
                            ] = np.nanmean(
                                distante_totale
                            )

                        if np.isfinite(
                            indici_ocolire
                        ).any():

                            rand_comparativ[
                                "Indice mediu de ocolire"
                            ] = np.nanmean(
                                indici_ocolire
                            )

                rezultate_comparative.append(
                    rand_comparativ
                )

                progres.progress(
                    (i + 1) / len(localitati_comparate)
                )

            mesaj.empty()
            progres.empty()

            tabel_comparativ = pd.DataFrame(
                rezultate_comparative
            ).round(2)

            st.session_state["comparatie"] = (
                tabel_comparativ
            )

            st.session_state["parametri_comparatie"] = (
                f"Categoria: {categorie} | "
                f"Raza: {raza} km | "
                f"Analiză rutieră: "
                f"{'Da' if comparatie_rutiera else 'Nu'} | "
                f"Poligoane: "
                f"{'Da' if include_poligoane else 'Nu'} | "
                f"Tipuri: "
                f"{', '.join(clase[x] for x in subcategorii)}"
            )

    # AFISAREA REZULTATELOR COMPARATIVE

    if "comparatie" in st.session_state:

        tabel_comparativ = (
            st.session_state["comparatie"]
        )

        st.success(
            "Analiza comparativă a fost finalizată."
        )

        st.caption(
            st.session_state["parametri_comparatie"]
        )

        st.subheader("Tabel comparativ")

        st.dataframe(
            tabel_comparativ,
            use_container_width=True,
            hide_index=True
        )

        date_grafice = tabel_comparativ.set_index(
            "Localitate"
        )

        st.subheader("Numărul obiectivelor")

        st.bar_chart(
            date_grafice["Înregistrări OSM"], color="#99CED3"
        )

        st.subheader("Densitatea obiectivelor")

        st.bar_chart(
            date_grafice["Densitate (nr/km²)"], color="#99CED3"
        )

        st.subheader("Distanțele geometrice medii")

        st.bar_chart(
            date_grafice[
                "Distanță geometrică medie (m)"
            ], color="#99CED3"
        )

        if (
            "Distanță rutieră medie (m)"
            in date_grafice.columns
        ):

            st.subheader(
                "Distanțele rutiere medii estimate"
            )

            st.bar_chart(
                date_grafice[
                    "Distanță rutieră medie (m)"
                ], color="#99CED3"
            )

            st.subheader(
                "Indicele mediu de ocolire"
            )

            st.bar_chart(
                date_grafice[
                    "Indice mediu de ocolire"
                ], color="#99CED3"
            )

        st.download_button(
            label="Descarcă analiza comparativă CSV",
            data=tabel_comparativ.to_csv(
                index=False,
                sep=";",
                decimal=","
            ).encode("utf-8-sig"),
            file_name="geoaccess_comparatie.csv",
            mime="text/csv"
        )



with tab_met:
    with st.expander("Metodologia analizei", expanded=True):

        st.write(
            "Analiza utilizează un buffer circular "
            "în sistemul de coordonate Stereo 70 "
            "(EPSG:3844). Obiectivele sunt selectate "
            "prin intersecție spațială cu bufferul."
        )

        st.write(
            "Analiza geometrică determină distanța "
            "minimă dintre punctul de referință "
            "și geometria fiecărui obiectiv."
        )

        st.write(
            "Analiza rutieră utilizează un graf orientat "
            "construit din date OpenStreetMap și "
            "algoritmul Dijkstra, cu lungimea "
            "segmentelor drept pondere."
        )

        st.write(
            "Punctele de origine și destinație sunt "
            "asociate celor mai apropiate noduri "
            "prin intermediul structurii cKDTree."
        )

        st.write(
            "Distanța totală estimată include "
            "distanța pe rețea și racordurile "
            "în linie dreaptă până la noduri."
        )

        st.write(
            "Indicele de ocolire reprezintă raportul "
            "dintre distanța totală estimată și "
            "distanța directă până la același "
            "punct de destinație."
        )
        
        st.write(
            "Densitatea obiectivelor este calculată prin "
            "raportarea numărului de înregistrări OSM "
            "la suprafața bufferului, exprimată în km²."
        )

        st.write(
            "Procentul de accesibilitate pe graf reprezintă "
            "ponderea obiectivelor pentru care poate fi "
            "determinat un traseu între nodul de origine "
            "și nodul de destinație. Acesta nu reflectă "
            "accesibilitatea universală sau calitatea "
            "infrastructurii de transport."
        )
        st.write(
            "Bufferul reprezintă zona de selecție, "
            "nu o izocronă rutieră."
        )

        st.write(
            "Traseele sunt estimative. Punctele "
            "reprezentative ale poligoanelor nu "
            "corespund obligatoriu intrărilor reale. "
            "Nu sunt modelate toate restricțiile "
            "de circulație sau condițiile de trafic."
        )

        st.write("Originea poate fi selectată pe hartă, prin coordonate GPS, prin adresă sau prin centre prestabilite. Comparația între localități utilizează exclusiv centrele prestabilite. Căutarea adreselor necesită internet și utilizează Nominatim. Limita regională este aproximativă.")

        st.write(
            "Unele obiective pot avea reprezentări "
            "multiple în baza de date OpenStreetMap."
        )

st.caption(
    "Sursa datelor: © OpenStreetMap contributors | "
    "Geofabrik | ODbL"
)
