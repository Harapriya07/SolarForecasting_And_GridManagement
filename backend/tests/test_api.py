def test_root_and_health(client):
    assert client.get("/").status_code == 200
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    assert response.json()["database"] == "connected"

def test_clusters_and_generation(client):
    assert client.get("/api/v1/clusters").json()[0]["code"] == "test_cluster"
    response = client.get("/api/v1/forecasts/generation?cluster_code=test_cluster")
    assert response.status_code == 200 and len(response.json()) == 1

def test_injection_filter(client):
    response = client.get("/api/v1/forecasts/injection?consumption_scenario=LOW")
    assert response.status_code == 200
    assert response.json()[0]["net_injection_kw"] == 0.2

def test_events_recommendations_and_summary(client):
    assert len(client.get("/api/v1/variability/events").json()) == 1
    assert client.get("/api/v1/variability/metrics").status_code == 200
    assert len(client.get("/api/v1/recommendations?priority=low").json()) == 1
    summary = client.get("/api/v1/dashboard/summary").json()
    assert summary["record_counts"]["injection_forecasts"] == 1
    assert summary["injection_status_counts"]["EXPORT"] == 1

def test_unknown_cluster_returns_404(client):
    assert client.get("/api/v1/forecasts/injection?cluster_code=missing").status_code == 404
