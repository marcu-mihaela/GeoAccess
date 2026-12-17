# GeoAccess

**Interactive GIS platform for territorial accessibility analysis in Bucharest–Ilfov, Romania.**

Developed by Mihaela Marcu as part of the master's programme in Spatial Planning and GIS for Sustainable Development at the Technical University of Civil Engineering Bucharest (UTCB).

## Features

- Interactive maps and configurable spatial buffers (1–10 km).
- Four origin selection methods: predefined locations, map selection, GPS coordinates and address geocoding.
- Six categories of points of interest: education, healthcare, retail, public services, recreation and public transport.
- Geometric distance and road network accessibility analysis.
- Shortest-path routing using Dijkstra's algorithm on a directed road graph.
- Nearest-node matching using SciPy cKDTree.
- Accessibility indicators, density, detour ratios and comparative charts.
- Comparative analysis of Bucharest, Bragadiru, Chiajna, Otopeni, Popești-Leordeni and Berceni.
- CSV export of analytical results.

## Technologies

Python · Streamlit · GeoPandas · Folium · NetworkX · SciPy · Shapely · Pandas · NumPy · GeoPackage

## Methodology

Spatial calculations use the Romanian Stereo 70 coordinate reference system (EPSG:3844). Features are selected through spatial intersection with a circular buffer. Road distances are estimated using weighted shortest paths and straight-line connections to the nearest network nodes.

## Run locally

From the project directory, with a compatible Python environment:

```bash
pip install -r requirements.txt
python -m streamlit run app.py
```

The application requires the processed datasets and serialized road graph in `data/processed/`. The preprocessing scripts are included for reference; regenerating the datasets requires the original source files.

## Data sources and limitations

Data: © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright), distributed through [Geofabrik](https://download.geofabrik.de/) under the Open Database License (ODbL). Address geocoding uses Nominatim.

Routes are estimates, not live navigation instructions. Traffic conditions and all turn restrictions are not modelled. Polygon representative points may not correspond to actual entrances. The circular buffer is a selection area, not a road-network isochrone. OSM records may contain multiple representations of the same facility.

## Author

Mihaela Marcu — GIS and Data Science student.
