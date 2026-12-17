
import geopandas as gpd
import networkx as nx
import math
import pickle
from pathlib import Path

folder = Path(__file__).parent / "data" / "processed"

print("Se incarca reteaua rutiera...")

drumuri = gpd.read_file(folder / "drumuri.gpkg")

# Categorii de drumuri pentru circulatia auto
categorii_auto = [
    "motorway", "motorway_link",
    "trunk", "trunk_link",
    "primary", "primary_link",
    "secondary", "secondary_link",
    "tertiary", "tertiary_link",
    "residential", "living_street",
    "unclassified", "service"
]

# Filtrarea drumurilor
drumuri = drumuri[
    drumuri["fclass"].isin(categorii_auto)
].copy()

# Transformarea MultiLineString in LineString
drumuri = drumuri.explode(index_parts=False)

print("Segmente rutiere:", len(drumuri))

# Crearea grafului orientat
G = nx.MultiDiGraph()
G.graph["crs"] = "EPSG:3844"

print("Se construieste graful...")

for i, drum in enumerate(drumuri.itertuples()):

    if drum.geometry is None or drum.geometry.is_empty:
        continue

    coordonate = list(drum.geometry.coords)

    for a, b in zip(coordonate[:-1], coordonate[1:]):

        nod_a = (a[0], a[1])
        nod_b = (b[0], b[1])

        lungime = math.dist(nod_a, nod_b)

        if lungime == 0:
            continue

        atribute = {
            "length": lungime,
            "name": drum.name,
            "fclass": drum.fclass,
            "maxspeed": drum.maxspeed,
            "layer": drum.layer,
            "bridge": drum.bridge,
            "tunnel": drum.tunnel
        }

        # Sens direct
        if drum.oneway in ["B", "F"]:
            G.add_edge(nod_a, nod_b, **atribute)

        # Sens invers
        if drum.oneway in ["B", "T"]:
            G.add_edge(nod_b, nod_a, **atribute)

    if (i + 1) % 10000 == 0:
        print("Drumuri prelucrate:", i + 1)

print("\nREZULTATE")
print("Numar de noduri:", G.number_of_nodes())
print("Numar de muchii:", G.number_of_edges())

print("Componente conexe:",
      nx.number_weakly_connected_components(G))

# Salvarea grafului
with open(folder / "retea_auto.pkl", "wb") as fisier:
    pickle.dump(G, fisier)

print("\nGraful a fost salvat!")
