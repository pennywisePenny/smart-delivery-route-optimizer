"""Visit scheduled stops in stable priority order."""
from collections.abc import Callable
from core.checks import ValidationError
from core.models import DeliveryPlan, DeliveryStop, RouteResult
from settings import MAX_STOPS


def plan_deliveries(origin: str, stops: list[DeliveryStop],
                    route_between: Callable[[str, str], RouteResult]) -> DeliveryPlan:
    """Accumulate successful legs and retain the uncompleted suffix on failure."""
    if not 1 <= len(stops) <= MAX_STOPS:
        raise ValidationError(f"Select between 1 and {MAX_STOPS} delivery stops.")
    if any(type(s.priority) is not int or s.priority not in (1, 2, 3)
           or type(s.input_order) is not int or s.input_order < 0 for s in stops):
        raise ValidationError("Each stop needs a valid priority and input order.")
    ordered = [s.location_id for s in sorted(stops, key=lambda s: (s.priority, s.input_order))]
    if origin in ordered or len(ordered) != len(set(ordered)):
        raise ValidationError("Select unique stops different from the starting location.")
    plan = DeliveryPlan(True, ordered, [], [], [], [origin], 0.0, 0.0, None)
    for index, stop in enumerate(ordered):
        leg = route_between(plan.combined_path[-1], stop)
        if not leg.reachable:
            plan.completed = False
            plan.failed_stop = stop
            plan.remaining_stops = ordered[index:]
            break
        plan.completed_stops.append(stop)
        plan.legs.append(leg)
        plan.combined_path.extend(leg.path[1:])
        plan.total_distance_km += leg.total_distance_km
        plan.total_time_minutes += leg.estimated_time_minutes
    return plan
