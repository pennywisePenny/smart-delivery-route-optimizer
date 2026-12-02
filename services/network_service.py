"""Copy-on-write network edits. A rejected change cannot damage the active network."""
from dataclasses import replace
from core.checks import ValidationError
from core.models import Location, Network, Road
from services.validation_service import validate_network


def _checked(network: Network) -> Network:
    validate_network(network)
    return network


def add_location(network: Network, location: Location) -> Network:
    """Return a network with a new validated location."""
    if location.id in network.locations:
        raise ValidationError("Location ID already exists.")
    return _checked(Network(network.locations | {location.id: location}, network.roads.copy()))


def update_location(network: Network, location_id: str, changes: dict) -> Network:
    """Edit a location while retaining its stable identifier."""
    if location_id not in network.locations or changes.keys() - {"name", "latitude", "longitude", "location_type"}:
        raise ValidationError("Choose an existing location and editable fields.")
    location = replace(network.locations[location_id], **changes)
    return _checked(Network(network.locations | {location_id: location}, network.roads.copy()))


def delete_location(network: Network, location_id: str) -> Network:
    """Cascade deletion to all roads attached to the selected vertex."""
    if location_id not in network.locations:
        raise ValidationError("Choose an existing location.")
    return Network({k: v for k, v in network.locations.items() if k != location_id},
                   {k: r for k, r in network.roads.items() if location_id not in (r.source_id, r.destination_id)})


def add_road(network: Network, road: Road) -> Network:
    """Add a bidirectional road after checking endpoints, distance and uniqueness."""
    if road.id in network.roads:
        raise ValidationError("Road ID already exists.")
    return _checked(Network(network.locations.copy(), network.roads | {road.id: road}))


def update_road(network: Network, road_id: str, changes: dict) -> Network:
    """Update the distance or closure state of an existing road."""
    if road_id not in network.roads or changes.keys() - {"distance_km", "is_closed"}:
        raise ValidationError("Choose an existing road and editable fields.")
    road = replace(network.roads[road_id], **changes)
    return _checked(Network(network.locations.copy(), network.roads | {road_id: road}))


def delete_road(network: Network, road_id: str) -> Network:
    """Remove the road between its two endpoints."""
    if road_id not in network.roads:
        raise ValidationError("Choose an existing road.")
    return Network(network.locations.copy(), {k: r for k, r in network.roads.items() if k != road_id})


def set_road_closed(network: Network, road_id: str, closed: bool) -> Network:
    """Set the closure state for both directions of travel."""
    return update_road(network, road_id, {"is_closed": closed})


def set_closures(network: Network, closed_ids: set[str]) -> Network:
    """Apply the full desired set of closures as one atomic edit."""
    if closed_ids - network.roads.keys():
        raise ValidationError("Choose existing roads.")
    return Network(network.locations.copy(), {k: replace(r, is_closed=k in closed_ids)
                                              for k, r in network.roads.items()})


def reopen_all_roads(network: Network) -> Network:
    """Return an equivalent network with every road open."""
    return set_closures(network, set())
