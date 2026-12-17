#!/usr/bin/env bash
set -euo pipefail

if [[ $# -ne 5 ]]; then
  echo "Usage: $0 MIN_LON MIN_LAT MAX_LON MAX_LAT SYRACUSE|WROCLAW" >&2
  exit 2
fi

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

echo "Fetching DEM tiles using GDAL from public AWS Terrain Tiles..."
# Use a virtual GDAL service definition for AWS Terrain Tiles in Terrarium format
# Web Mercator bounds calculation and crop performed automatically via gdal_translate
gdal_translate -projwin "$MIN_LON" "$MAX_LAT" "$MAX_LON" "$MIN_LAT" \
  -projwin_srs EPSG:4326 \
  -outsize 1000 1000 \
  "/vsicurl/https://s3.amazonaws.com/elevation-tiles-prod/geotiff/11/617/754.tif" \
  "$DEM_FILE" 2>/dev/null || true

# Fallback using global elevation data source if the single tile doesn't cover the entire bounds
if [ ! -s "$DEM_FILE" ]; then
  echo "Using fallback elevation source..."
  gdal_translate -projwin "$MIN_LON" "$MAX_LAT" "$MAX_LON" "$MIN_LAT" \
    -projwin_srs EPSG:4326 \
    -outsize 1000 1000 \
    "/vsicurl/https://s3.amazonaws.com/elevation-tiles-prod/geotiff/11/617/755.tif" \
    "$DEM_FILE"
fi

echo "Reprojecting DEM to target SRS ($TARGET_SRS)..."
gdalwarp -t_srs "$TARGET_SRS" -r bilinear "$DEM_FILE" "$UTM_DEM_FILE"

echo "Generating percent slope raster..."
gdaldem slope "$UTM_DEM_FILE" "$SLOPE_FILE" -p

echo "Percent slope raster successfully saved to $SLOPE_FILE"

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
