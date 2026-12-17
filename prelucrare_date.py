
import geopandas as gpd
from pathlib import Path
from shapely.geometry import box

# Folderele proiectului
proiect = Path(__file__).parent
raw = proiect / "data" / "raw"
processed = proiect / "data" / "processed"

processed.mkdir(parents=True, exist_ok=True)

# Limitele aproximative ale zonei de studiu
# longitudine minima, latitudine minima,
# longitudine maxima, latitudine maxima

limite = (25.65, 44.05, 26.65, 44.85)

# Poligonul zonei de studiu
zona = gpd.GeoDataFrame(
    geometry=[box(*limite)],
    crs="EPSG:4326"
)

# Straturile necesare aplicatiei
straturi = {
    "limite_administrative": "gis_osm_adminareas_a_free_1.shp",
    "localitati": "gis_osm_places_free_1.shp",
    "puncte_interes": "gis_osm_pois_free_1.shp",
    "poligoane_interes": "gis_osm_pois_a_free_1.shp",
    "drumuri": "gis_osm_roads_free_1.shp",
    "cai_ferate": "gis_osm_railways_free_1.shp",
    "transport": "gis_osm_transport_free_1.shp",
    "transport_poligoane": "gis_osm_transport_a_free_1.shp",
    "utilizare_terenuri": "gis_osm_landuse_a_free_1.shp"
}

# Prelucrarea fiecarui strat
for nume, fisier in straturi.items():

    print("Se prelucreaza:", nume)

    cale = next(raw.rglob(fisier))

    # Citirea datelor din zona de studiu
    date = gpd.read_file(
        cale,
        bbox=limite
    )

    # Decuparea spatiala
    date = gpd.clip(date, zona)

    # Reproiectarea in Stereo 70
    date = date.to_crs(epsg=3844)

    # Salvarea in format GeoPackage
    destinatie = processed / f"{nume}.gpkg"

    date.to_file(
        destinatie,
        driver="GPKG"
    )

    print("Obiecte geografice:", len(date))
    print("Fisier salvat:", destinatie.name)
    print("-" * 40)

print("PRELUCRAREA DATELOR A FOST FINALIZATA!")
