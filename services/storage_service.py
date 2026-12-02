"""Versioned JSON exchange. Parse and validate before exposing the new network."""
from dataclasses import asdict, fields
import json
from pathlib import Path
from core.checks import ValidationError, identifier
from core.models import Location, Network, Road
from services.validation_service import validate_network
from settings import MAX_JSON_BYTES, MAX_LOCATIONS, MAX_ROADS


def _unique_fields(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValidationError("Duplicate JSON field.")
        result[key] = value
    return result


def _records(rows, model, limit):
    if type(rows) is not list or len(rows) > limit:
        raise ValidationError(f"Expected a list of at most {limit} {model.__name__.lower()} records.")
    expected = {field.name for field in fields(model)}
    result = {}
    for row in rows:
        if not isinstance(row, dict) or set(row) != expected:
            raise ValidationError(f"Invalid fields in a {model.__name__.lower()} record.")
        identifier(row["id"])
        if row["id"] in result:
            raise ValidationError(f"Duplicate {model.__name__.lower()} ID.")
        result[row["id"]] = model(**row)
    return result


def import_network(json_bytes: bytes) -> Network:
    """Load a complete schema v1 document, rejecting duplicate or malformed records."""
    if not isinstance(json_bytes, bytes) or len(json_bytes) > MAX_JSON_BYTES:
        raise ValidationError("Upload a JSON file of up to 2 MB.")
    try:
        data = json.loads(json_bytes.decode("utf-8-sig"), object_pairs_hook=_unique_fields)
    except ValidationError:
        raise
    except (ValueError, RecursionError) as exc:
        raise ValidationError("Upload a valid UTF-8 JSON document.") from exc
    if not isinstance(data, dict) or set(data) != {"locations", "roads", "schema_version"}:
        raise ValidationError("Expected schema_version, locations and roads.")
    if type(data["schema_version"]) is not int or data["schema_version"] != 1:
        raise ValidationError("Only schema version 1 is supported.")
    network = Network(_records(data["locations"], Location, MAX_LOCATIONS),
                      _records(data["roads"], Road, MAX_ROADS))
    validate_network(network)
    return network


def export_network(network: Network) -> bytes:
    """Serialize the current network, including closures, to standard UTF-8 JSON."""
    validate_network(network)
    data = {"schema_version": 1, "locations": [asdict(x) for x in network.locations.values()],
            "roads": [asdict(x) for x in network.roads.values()]}
    return json.dumps(data, indent=2, allow_nan=False).encode("utf-8")


def load_sample_network() -> Network:
    """Read a fresh, independent copy of the illustrative Colombo network."""
    path = Path(__file__).resolve().parents[1] / "data" / "sample_network.json"
    return import_network(path.read_bytes())
