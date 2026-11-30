
from typing import Any
from fastapi import APIRouter, Query
from app.schemas.integration import DataAvailabilityOut, RowsOut, SummaryOut
from app.services.phase_outputs import (
    aggregate_csv, filtered_csv, available_files, data_root, summary_counts
)

router = APIRouter(tags=["phase-08-11-integration"])

def filters(
    feeder_id: str | None = None,
    pv_capacity_kwp: float | None = Query(default=None, gt=0),
    consumption_scenario: str | None = None,
    start: str | None = None,
    end: str | None = None,
):
    return dict(feeder_id=feeder_id, pv_capacity_kwp=pv_capacity_kwp,
                consumption_scenario=consumption_scenario, start=start, end=end)

@router.get("/integration/data-availability", response_model=DataAvailabilityOut)
def data_availability():
    return {"available": available_files(), "data_root": str(data_root())}

@router.get("/feeders")
def feeders():
    rows = filtered_csv("phase08_generation", limit=1000)
    ids = sorted({str(r.get("feeder_id")) for r in rows if r.get("feeder_id") is not None})
    return {"feeders": ids, "data_classification": "hypothetical_feeder_scenario"}

@router.get("/feeders/registry", response_model=RowsOut)
def feeder_registry():
    # Return the dedicated registry; do not infer installed capacity from scenario timeseries.
    from app.services.phase_outputs import _json_safe
    import pandas as pd
    path = data_root() / "phase_08_feeder_aggregation/data/output/feeder_rooftop_registry.csv"
    if not path.exists():
        return {"rows": [], "limit": 500, "offset": 0, "count": 0}
    df = pd.read_csv(path)
    return {"rows": _json_safe(df.to_dict(orient="records")), "limit": 500, "offset": 0, "count": len(df)}

@router.get("/feeders/summary", response_model=SummaryOut)
def feeder_summary(feeder_id: str | None = None, pv_capacity_kwp: float | None = Query(default=None, gt=0), consumption_scenario: str | None = None, start: str | None = None, end: str | None = None):
    gen = aggregate_csv("phase08_generation", group_by=["feeder_id", "pv_scenario_kwp"])
    inj = aggregate_csv(
    "phase08_injection",
    group_by=[
        "feeder_id",
        "pv_capacity_scenario_kwp",
        "consumption_scenario",
    ],
)
    return {"data": {"generation": gen, "injection": inj},
            "data_classification": "hypothetical_feeder_scenario"}

@router.get("/feeders/generation", response_model=RowsOut)
def feeder_generation(
    feeder_id: str | None = None, pv_capacity_kwp: float | None = Query(default=None, gt=0),
    consumption_scenario: str | None = None, start: str | None = None, end: str | None = None,
    limit: int = Query(500, ge=1, le=1000), offset: int = Query(0, ge=0)):
    rows = filtered_csv("phase08_generation", feeder_id=feeder_id, pv_capacity_kwp=pv_capacity_kwp,
                        consumption_scenario=consumption_scenario, start=start, end=end,
                        limit=limit, offset=offset)
    return {"rows": rows, "limit": limit, "offset": offset, "count": len(rows)}

@router.get("/feeders/injection", response_model=RowsOut)
def feeder_injection(
    feeder_id: str | None = None, pv_capacity_kwp: float | None = Query(default=None, gt=0),
    consumption_scenario: str | None = None, start: str | None = None, end: str | None = None,
    limit: int = Query(500, ge=1, le=1000), offset: int = Query(0, ge=0)):
    rows = filtered_csv("phase08_injection", feeder_id=feeder_id, pv_capacity_kwp=pv_capacity_kwp,
                        consumption_scenario=consumption_scenario, start=start, end=end,
                        limit=limit, offset=offset)
    return {"rows": rows, "limit": limit, "offset": offset, "count": len(rows)}

@router.get("/feeders/variability", response_model=RowsOut)
def feeder_variability(
    feeder_id: str | None = None, pv_capacity_kwp: float | None = Query(default=None, gt=0),
    consumption_scenario: str | None = None, start: str | None = None, end: str | None = None,
    limit: int = Query(500, ge=1, le=1000), offset: int = Query(0, ge=0)):
    rows = filtered_csv("phase08_variability", feeder_id=feeder_id, pv_capacity_kwp=pv_capacity_kwp,
                        consumption_scenario=consumption_scenario, start=start, end=end,
                        limit=limit, offset=offset)
    return {"rows": rows, "limit": limit, "offset": offset, "count": len(rows)}

@router.get("/cloud/summary", response_model=SummaryOut)
def cloud_summary(feeder_id: str | None = None, pv_capacity_kwp: float | None = Query(default=None, gt=0), consumption_scenario: str | None = None, start: str | None = None, end: str | None = None):
    metrics = aggregate_csv("phase09_metrics", group_by=["feeder_id", "pv_scenario_kwp", "consumption_scenario"])
    impacts = aggregate_csv("phase09_impact", group_by=["feeder_id", "pv_scenario_kwp", "consumption_scenario"])
    return {"data": {"metrics": metrics, "impact": impacts}, "data_classification": "synthetic_cloud_transient_simulation"}

@router.get("/cloud/events", response_model=RowsOut)
def cloud_events(
    feeder_id: str | None = None, pv_capacity_kwp: float | None = Query(default=None, gt=0),
    consumption_scenario: str | None = None, start: str | None = None, end: str | None = None,
    limit: int = Query(500, ge=1, le=1000), offset: int = Query(0, ge=0)):
    rows = filtered_csv("phase09_events", feeder_id=feeder_id, pv_capacity_kwp=pv_capacity_kwp,
                        consumption_scenario=consumption_scenario, start=start, end=end,
                        limit=limit, offset=offset)
    return {"rows": rows, "limit": limit, "offset": offset, "count": len(rows)}

@router.get("/cloud/impact", response_model=RowsOut)
def cloud_impact(
    feeder_id: str | None = None, pv_capacity_kwp: float | None = Query(default=None, gt=0),
    consumption_scenario: str | None = None, start: str | None = None, end: str | None = None,
    limit: int = Query(500, ge=1, le=1000), offset: int = Query(0, ge=0)):
    rows = filtered_csv("phase09_impact", feeder_id=feeder_id, pv_capacity_kwp=pv_capacity_kwp,
                        consumption_scenario=consumption_scenario, start=start, end=end,
                        limit=limit, offset=offset)
    return {"rows": rows, "limit": limit, "offset": offset, "count": len(rows)}

@router.get("/cloud/attenuation", response_model=RowsOut)
def cloud_attenuation(
    feeder_id: str | None = None,
    start: str | None = None,
    end: str | None = None,
    limit: int = Query(500, ge=1, le=1000),
    offset: int = Query(0, ge=0),
):
    rows = filtered_csv(
        "phase09_attenuation",
        feeder_id=feeder_id,
        start=start,
        end=end,
        limit=limit,
        offset=offset,
    )
    return {
        "rows": rows,
        "limit": limit,
        "offset": offset,
        "count": len(rows),
    }

@router.get("/voltage/summary", response_model=SummaryOut)
def voltage_summary(feeder_id: str | None = None, pv_capacity_kwp: float | None = Query(default=None, gt=0), consumption_scenario: str | None = None, start: str | None = None, end: str | None = None):
    metrics = aggregate_csv("phase10_metrics", feeder_id=feeder_id, pv_capacity_kwp=pv_capacity_kwp, consumption_scenario=consumption_scenario, start=start, end=end, group_by=["feeder_id", "pv_scenario_kwp", "consumption_scenario"])
    return {"data": {"metrics": metrics}, "data_classification": "assumption_driven_voltage_risk_screening"}

@router.get("/voltage/timeseries", response_model=RowsOut)
def voltage_timeseries(
    feeder_id: str | None = None, pv_capacity_kwp: float | None = Query(default=None, gt=0),
    consumption_scenario: str | None = None, start: str | None = None, end: str | None = None,
    limit: int = Query(500, ge=1, le=1000), offset: int = Query(0, ge=0)):
    rows = filtered_csv("phase10_timeseries", feeder_id=feeder_id, pv_capacity_kwp=pv_capacity_kwp,
                        consumption_scenario=consumption_scenario, start=start, end=end,
                        limit=limit, offset=offset)
    return {"rows": rows, "limit": limit, "offset": offset, "count": len(rows)}

@router.get("/voltage/events", response_model=RowsOut)
def voltage_events(
    feeder_id: str | None = None, pv_capacity_kwp: float | None = Query(default=None, gt=0),
    consumption_scenario: str | None = None, start: str | None = None, end: str | None = None,
    limit: int = Query(500, ge=1, le=1000), offset: int = Query(0, ge=0)):
    rows = filtered_csv("phase10_events", feeder_id=feeder_id, pv_capacity_kwp=pv_capacity_kwp,
                        consumption_scenario=consumption_scenario, start=start, end=end,
                        limit=limit, offset=offset)
    return {"rows": rows, "limit": limit, "offset": offset, "count": len(rows)}

@router.get("/voltage/sensitivity", response_model=RowsOut)
def voltage_sensitivity(
    feeder_id: str | None = None, pv_capacity_kwp: float | None = Query(default=None, gt=0),
    consumption_scenario: str | None = None, limit: int = Query(500, ge=1, le=1000), offset: int = Query(0, ge=0)):
    rows = filtered_csv("phase10_sensitivity", feeder_id=feeder_id, pv_capacity_kwp=pv_capacity_kwp,
                        consumption_scenario=consumption_scenario, limit=limit, offset=offset)
    return {"rows": rows, "limit": limit, "offset": offset, "count": len(rows)}

@router.get("/grid-actions/summary", response_model=SummaryOut)
def grid_action_summary():
    selected = aggregate_csv("phase11_selected", group_by=["selected_action"])
    impact = aggregate_csv("phase11_impact", group_by=["action_type"])
    return {"data": {"selected_actions": selected, "impact": impact},
            "data_classification": "assumption_driven_grid_action_simulation"}

@router.get("/grid-actions/selected", response_model=RowsOut)
def grid_action_selected(
    feeder_id: str | None = None, pv_capacity_kwp: float | None = Query(default=None, gt=0),
    consumption_scenario: str | None = None, start: str | None = None, end: str | None = None,
    limit: int = Query(500, ge=1, le=1000), offset: int = Query(0, ge=0)):
    rows = filtered_csv("phase11_selected", feeder_id=feeder_id, pv_capacity_kwp=pv_capacity_kwp,
                        consumption_scenario=consumption_scenario, start=start, end=end,
                        limit=limit, offset=offset)
    return {"rows": rows, "limit": limit, "offset": offset, "count": len(rows)}

@router.get("/grid-actions/candidates", response_model=RowsOut)
def grid_action_candidates(
    feeder_id: str | None = None, pv_capacity_kwp: float | None = Query(default=None, gt=0),
    consumption_scenario: str | None = None, start: str | None = None, end: str | None = None,
    limit: int = Query(500, ge=1, le=1000), offset: int = Query(0, ge=0)):
    rows = filtered_csv("phase11_candidates", feeder_id=feeder_id, pv_capacity_kwp=pv_capacity_kwp,
                        consumption_scenario=consumption_scenario, start=start, end=end,
                        limit=limit, offset=offset)
    return {"rows": rows, "limit": limit, "offset": offset, "count": len(rows)}

@router.get("/grid-actions/impact", response_model=RowsOut)
def grid_action_impact(
    feeder_id: str | None = None, pv_capacity_kwp: float | None = Query(default=None, gt=0),
    consumption_scenario: str | None = None, start: str | None = None, end: str | None = None,
    limit: int = Query(500, ge=1, le=1000), offset: int = Query(0, ge=0)):
    rows = filtered_csv("phase11_impact", feeder_id=feeder_id, pv_capacity_kwp=pv_capacity_kwp,
                        consumption_scenario=consumption_scenario, start=start, end=end,
                        limit=limit, offset=offset)
    return {"rows": rows, "limit": limit, "offset": offset, "count": len(rows)}

@router.get("/grid-actions/battery", response_model=RowsOut)
def grid_action_battery(
    feeder_id: str | None = None, pv_capacity_kwp: float | None = Query(default=None, gt=0),
    consumption_scenario: str | None = None, start: str | None = None, end: str | None = None,
    limit: int = Query(500, ge=1, le=1000), offset: int = Query(0, ge=0)):
    rows = filtered_csv("phase11_battery", feeder_id=feeder_id, pv_capacity_kwp=pv_capacity_kwp,
                        consumption_scenario=consumption_scenario, start=start, end=end,
                        limit=limit, offset=offset)
    return {"rows": rows, "limit": limit, "offset": offset, "count": len(rows)}

@router.get("/grid-actions/candidates/violations", response_model=RowsOut)
def grid_action_violations(
    feeder_id: str | None = None, pv_capacity_kwp: float | None = Query(default=None, gt=0),
    consumption_scenario: str | None = None, limit: int = Query(500, ge=1, le=1000), offset: int = Query(0, ge=0)):
    rows = filtered_csv("phase11_violations", feeder_id=feeder_id, pv_capacity_kwp=pv_capacity_kwp,
                        consumption_scenario=consumption_scenario, limit=limit, offset=offset)
    return {"rows": rows, "limit": limit, "offset": offset, "count": len(rows)}

@router.get("/grid-actions/conditions", response_model=RowsOut)
def grid_action_conditions(
    feeder_id: str | None = None, pv_capacity_kwp: float | None = Query(default=None, gt=0),
    consumption_scenario: str | None = None, start: str | None = None, end: str | None = None,
    limit: int = Query(500, ge=1, le=1000), offset: int = Query(0, ge=0)):
    rows = filtered_csv("phase11_conditions", feeder_id=feeder_id, pv_capacity_kwp=pv_capacity_kwp,
                        consumption_scenario=consumption_scenario, start=start, end=end,
                        limit=limit, offset=offset)
    return {"rows": rows, "limit": limit, "offset": offset, "count": len(rows)}
