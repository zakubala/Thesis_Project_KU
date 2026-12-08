#!/usr/bin/env bash
set -euo pipefail

API_KEY="YOUR_API_KEY_HERE"
MIN_LON="$1"
MIN_LAT="$2"
MAX_LON="$3"
MAX_LAT="$4"
FORMAT="geotiff"
RESOLUTION=30

# Closed GeoJSON polygon: SW -> SE -> NE -> NW -> SW
GEOJSON=$(cat <<EOF
{"type":"Polygon","coordinates":[[[${MIN_LON},${MIN_LAT}],[${MAX_LON},${MIN_LAT}],[${MAX_LON},${MAX_LAT}],[${MIN_LON},${MAX_LAT}],[${MIN_LON},${MIN_LAT}]]]}
EOF
)

curl -s -H "X-API-Key: $API_KEY" \
  "https://www.observearth.com/api/dem" \
  --data-urlencode "geometry=$GEOJSON" \
  --data-urlencode "outputFormat=$FORMAT" \
  --data-urlencode "resolution=$RESOLUTION" \
  -o dem_output.tif

# Reproject DEM to Syracuse UTM (meters) and compute percent slope raster
gdalwarp -t_srs EPSG:32618 -r bilinear dem_output.tif dem_utm.tif
gdaldem slope dem_utm.tif slope_pct.tif -p

echo "DEM data saved to dem_output.tif"