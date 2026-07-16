"""Build a folium map of attractions and hotels, optionally with the
origin -> destination travel route drawn on it."""
import folium
from geopy.distance import geodesic

from src.planner.schemas import TravelPlan
from src.utils.geocode import geocode


def _resolve_coords(name: str, lat: float | None, lng: float | None,
                    destination: str) -> tuple[float, float] | None:
    if lat is not None and lng is not None and (lat, lng) != (0.0, 0.0):
        return (lat, lng)
    return geocode(f"{name}, {destination}")


def get_route(origin: str, destination: str):
    """Geocode both endpoints. Returns (origin_coords, dest_coords, distance_km)
    or None if either end cannot be resolved."""
    o = geocode(origin)
    d = geocode(destination)
    if not o or not d:
        return None
    return (o, d, geodesic(o, d).kilometers)


def build_trip_map(plan: TravelPlan, route=None,
                   origin_name: str = "") -> folium.Map | None:
    """City map with attraction/hotel markers. If `route` (from get_route)
    is given, also draws the origin -> destination flight path."""
    points: list[tuple[float, float]] = []
    markers = []

    for a in plan.attractions:
        coords = _resolve_coords(a.name, a.latitude, a.longitude, plan.destination)
        if coords:
            points.append(coords)
            markers.append((coords, a.name, a.description, "red", "star"))

    for h in plan.hotels:
        coords = _resolve_coords(h.name, h.latitude, h.longitude, plan.destination)
        if coords:
            points.append(coords)
            markers.append((coords, h.name,
                            f"{h.category} - {h.price_per_night:,.0f} {plan.budget.currency}/night",
                            "blue", "bed"))

    if not points:
        center = geocode(plan.destination)
        if not center:
            return None
        points = [center]

    center_lat = sum(p[0] for p in points) / len(points)
    center_lng = sum(p[1] for p in points) / len(points)
    trip_map = folium.Map(location=[center_lat, center_lng], zoom_start=12, tiles="OpenStreetMap")

    for (coords, title, desc, color, icon) in markers:
        folium.Marker(
            location=coords,
            tooltip=title,
            popup=folium.Popup(f"<b>{title}</b><br>{desc}", max_width=280),
            icon=folium.Icon(color=color, icon=icon, prefix="fa"),
        ).add_to(trip_map)

    bounds = list(points)

    if route:
        o_coords, _, dist_km = route
        dest_center = (center_lat, center_lng)
        folium.Marker(
            location=o_coords,
            tooltip=f"Origin: {origin_name}",
            popup=f"<b>{origin_name}</b><br>Trip starts here",
            icon=folium.Icon(color="green", icon="plane", prefix="fa"),
        ).add_to(trip_map)
        folium.PolyLine(
            [o_coords, dest_center],
            color="#2b8cbe", weight=3, opacity=0.8, dash_array="10",
            tooltip=f"{origin_name} → {plan.destination}: {dist_km:,.0f} km",
        ).add_to(trip_map)
        bounds.append(o_coords)

    if len(bounds) > 1:
        trip_map.fit_bounds([[min(p[0] for p in bounds), min(p[1] for p in bounds)],
                             [max(p[0] for p in bounds), max(p[1] for p in bounds)]])
    return trip_map
