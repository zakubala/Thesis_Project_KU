#!/usr/bin/env bash
set -euo pipefail

if [[ $# -ne 5 ]]; then
  echo "Usage: $0 MIN_LON MIN_LAT MAX_LON MAX_LAT SYRACUSE|WROCLAW" >&2
  exit 2
fi

API_KEY="YOUR_API_KEY_HERE"
MIN_LON="$1"
MIN_LAT="$2"
MAX_LON="$3"
MAX_LAT="$4"
PLACE="$5"
FORMAT="geotiff"
RESOLUTION=30

case "$PLACE" in
  SYRACUSE|Syracuse|syracuse)
    PLACE_NAME="syracuse"
    TARGET_SRS="EPSG:32618"
    ;;
  WROCLAW|Wroclaw|wroclaw)
    PLACE_NAME="wroclaw"
    TARGET_SRS="EPSG:32633"
    ;;
  *)
    echo "Unsupported place '$PLACE'; use SYRACUSE or WROCLAW." >&2
    exit 2
    ;;
esac

SLOPE_FILE="${PLACE_NAME}_slope_pct.tif"
TEMP_DIR="$(mktemp -d)"
trap 'rm -rf -- "$TEMP_DIR"' EXIT

DEM_FILE="$TEMP_DIR/dem_output.tif"
UTM_DEM_FILE="$TEMP_DIR/dem_utm.tif"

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
  -o "$DEM_FILE"


# Keep only the slope raster; the downloaded and reprojected DEMs are temporary.
gdalwarp -t_srs "$TARGET_SRS" -r bilinear "$DEM_FILE" "$UTM_DEM_FILE"
gdaldem slope "$UTM_DEM_FILE" "$SLOPE_FILE" -p

echo "Percent slope raster saved to $SLOPE_FILE"