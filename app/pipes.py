import re

def parse_geo_string(geo_str):
    """
    Parses a string containing coordinates into a dict with float lat and lng.
    Handles formats like:
      - "(-1.286389, 36.817223)"
      - "-1.286389, 36.817223"
      - "Latitude: -1.2863, Longitude: 36.8172"
    """
    if not geo_str or not isinstance(geo_str, str):
        return None
    # Regex looks for integer or decimal values that can start with an optional minus sign
    coord_pattern = r"-?\d+\.\d+|-?\d+"
    matches = re.findall(coord_pattern, geo_str)
    # We need exactly a pair (Lat and Lon) to consider it valid
    if len(matches) == 2:
        try:
            return {
                "lat": float(matches[0]),
                "lng": float(matches[1])
            }
        except ValueError:
            return None
    return None






def register_template_filters(app):
    """
    """
    app.registe_template_filter(parse_geo_string, "parse_geo_string")