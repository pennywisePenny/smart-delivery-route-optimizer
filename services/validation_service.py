"""Validate complete candidate networks before committing a change."""
from core.checks import ValidationError, finite, identifier, weight
from core.models import Location, Network, Road
from settings import MAX_LOCATIONS, MAX_NAME, MAX_ROADS

LOCATION_TYPES = ("Warehouse", "Customer", "Junction")


def validate_location(location: Location) -> None:
    """Check identifiers, display names, categories and coordinate bounds."""
    identifier(location.id)
    if not isinstance(location.name, str) or not location.name.strip():
        raise ValidationError("Location name is required.")
    if len(location.name.strip()) > MAX_NAME:
        raise ValidationError(f"Keep location names within {MAX_NAME} characters.")
    if location.location_type not in LOCATION_TYPES:
        raise ValidationError("Select a valid location type.")
    finite(location.latitude, "Latitude")
    finite(location.longitude, "Longitude")
    if not -90 <= location.latitude <= 90:
        raise ValidationError("Latitude must be between -90 and 90.")
    if not -180 <= location.longitude <= 180:
        raise ValidationError("Longitude must be between -180 and 180.")


def validate_road(road: Road, network: Network) -> None:
    """Validate a road against its network's locations."""
    for value in (road.id, road.source_id, road.destination_id):
        identifier(value)
    if road.source_id not in network.locations or road.destination_id not in network.locations:
        raise ValidationError("Both road endpoints must exist.")
    if road.source_id == road.destination_id:
        raise ValidationError("Choose two different road endpoints.")
    weight(road.distance_km)
    if type(road.is_closed) is not bool:
        raise ValidationError("Road closure status must be true or false.")


def validate_network(network: Network) -> None:
    """Validate uniqueness and referential integrity in linear time."""
    if len(network.locations) > MAX_LOCATIONS or len(network.roads) > MAX_ROADS:
        raise ValidationError(f"Networks support up to {MAX_LOCATIONS} locations and {MAX_ROADS} roads.")
    names, pairs = set(), set()
    for key, location in network.locations.items():
        validate_location(location)
        if key != location.id:
            raise ValidationError("Location ID mismatch.")
        name = location.name.strip().casefold()
        if name in names:
            raise ValidationError("Location names must be unique.")
        names.add(name)
    for key, road in network.roads.items():
        validate_road(road, network)
        if key != road.id:
            raise ValidationError("Road ID mismatch.")
        pair = frozenset((road.source_id, road.destination_id))
        if pair in pairs:
            raise ValidationError("A road already exists between these locations.")
        pairs.add(pair)


def validate_speed(speed_kmh: float) -> None:
    """Require positive finite assumed speed."""
    finite(speed_kmh, "Travel speed")
    if speed_kmh <= 0:
        raise ValidationError("Travel speed must be greater than zero.")


def validate_route_request(network: Network, origin_id: str, destination_id: str) -> None:
    """Check that the requested locations are in the current network."""
    if not network.locations:
        raise ValidationError("Add a location before calculating a route.")
    if origin_id not in network.locations or destination_id not in network.locations:
        raise ValidationError("Select an existing origin and destination.")
