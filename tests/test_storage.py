import json
import pytest
from services.storage_service import export_network, import_network
from services.network_service import set_closures
from services.workspace import Workspace
from core.checks import ValidationError


def test_round_trip(network):
    n = set_closures(network, {"R5"})
    blob = export_network(n)
    assert json.loads(blob)["schema_version"] == 1
    assert import_network(blob) == n


@pytest.mark.parametrize("blob", [b"abc", b"\xff", b" "*2097153, b"[]", b'{"roads":[],"roads":[]}'])
def test_invalid_files(network, blob):
    ws = Workspace(network)
    with pytest.raises(ValidationError):
        ws.replace(import_network(blob))
    assert ws.network == network and ws.revision == 0


@pytest.mark.parametrize("problem", ["version", "boolversion", "missing", "extra", "duplicate-location",
                                     "duplicate-road", "duplicate-name", "closure", "endpoint", "bad-shape",
                                     "weight", "road-pair", "bad-type"])
def test_invalid_document(network, problem):
    d = json.loads(export_network(network))
    loc, roads = d["locations"], d["roads"]
    if problem == "version": d["schema_version"] = 2
    elif problem == "boolversion": d["schema_version"] = True
    elif problem == "missing": del roads[0]["is_closed"]
    elif problem == "extra": loc[0]["extra"] = None
    elif problem == "duplicate-location": loc.append(loc[0])
    elif problem == "duplicate-road": roads.append(roads[0])
    elif problem == "duplicate-name": loc[1]["name"] = loc[0]["name"].upper()
    elif problem == "closure": roads[0]["is_closed"] = "false"
    elif problem == "endpoint": roads[0]["source_id"] = "ZZ"
    elif problem == "bad-shape": d["locations"] = {}
    elif problem == "weight": roads[0]["distance_km"] = float("nan")
    elif problem == "road-pair": roads.append(dict(roads[0], id="duplicate"))
    elif problem == "bad-type": loc[0]["latitude"] = "6.0"
    with pytest.raises(ValidationError):
        import_network(json.dumps(d).encode())
