"""Integration tests for FastAPI ingestion, CSV/JSON upload, rules CRUD, and error handling."""

from __future__ import annotations


def test_valid_and_duplicate_call_ingestion(client) -> None:
    payload = {
        "call_id": "API-CALL-001",
        "agent_id": "agent-1",
        "customer_id": "cust_anon_77",
        "call_timestamp": "2026-12-01T06:00:00Z",
        "timezone": "Asia/Kolkata",
        "channel": "voice_outbound",
        "consent_status": "granted",
        "turns": [
            {
                "turn_number": 1,
                "speaker": "AGENT",
                "text": "I guarantee that your investment will generate 20% returns.",
                "timestamp": "2026-12-01T06:00:05Z",
            }
        ],
    }
    resp = client.post("/api/v1/calls/ingest", json=payload)
    assert resp.status_code == 201
    data = resp.json()
    assert data["call_id"] == "API-CALL-001"
    assert data["is_violating"] is True
    assert data["final_gate_action"] == "REWRITE"
    assert data["turns"][0]["original_text"] != data["turns"][0]["remediated_text"]

    # Duplicate single ingestion returns 409 Conflict
    dup = client.post("/api/v1/calls/ingest", json=payload)
    assert dup.status_code == 409


def test_invalid_call_ingestion_returns_422(client) -> None:
    bad_payload = {
        "call_id": "BAD-001",
        "agent_id": "agent-1",
        "customer_id": "cust-1",
        "call_timestamp": "2026-12-01T06:00:00Z",
        "turns": [
            {"turn_number": 1, "speaker": "AGENT", "text": "   ", "timestamp": "2026-12-01T06:00:05Z"}
        ],
    }
    resp = client.post("/api/v1/calls/ingest", json=bad_payload)
    assert resp.status_code == 422


def test_bulk_ingestion_and_upload_csv_json(client) -> None:
    bulk_payload = {
        "skip_duplicates": True,
        "calls": [
            {
                "call_id": "BULK-1",
                "agent_id": "a1",
                "customer_id": "c1",
                "call_timestamp": "2026-12-01T06:00:00Z",
                "consent_status": "granted",
                "turns": [{"turn_number": 1, "speaker": "AGENT", "text": "Hello, recorded line.", "timestamp": "2026-12-01T06:00:02Z"}],
            },
            {
                "call_id": "BULK-1",
                "agent_id": "a1",
                "customer_id": "c1",
                "call_timestamp": "2026-12-01T06:00:00Z",
                "consent_status": "granted",
                "turns": [{"turn_number": 1, "speaker": "AGENT", "text": "Duplicate.", "timestamp": "2026-12-01T06:00:02Z"}],
            },
        ],
    }
    res = client.post("/api/v1/calls/bulk", json=bulk_payload)
    assert res.status_code == 201
    assert res.json()["ingested_count"] == 1
    assert res.json()["skipped_duplicates"] == 1

    csv_body = (
        "call_id,agent_id,customer_id,call_timestamp,turn_number,speaker,text,turn_timestamp\n"
        "CSV-1,a2,c2,2026-12-01T06:00:00Z,1,AGENT,Your PAN ABCDE1234F is linked.,2026-12-01T06:00:05Z\n"
    )
    up = client.post("/api/v1/calls/upload", files={"file": ("calls.csv", csv_body.encode("utf-8"), "text/csv")})
    assert up.status_code == 201
    assert up.json()["ingested_count"] == 1

    detail = client.get("/api/v1/calls/CSV-1")
    assert detail.status_code == 200
    assert detail.json()["is_violating"] is True


def test_rules_crud_and_api_error_handling(client) -> None:
    rules_resp = client.get("/api/v1/rules")
    assert rules_resp.status_code == 200
    assert len(rules_resp.json()) >= 5

    create_resp = client.post(
        "/api/v1/rules",
        json={
            "rule_id": "INV-TEST-999",
            "name": "Test Custom Keyword Rule",
            "description": "Blocks prohibited test phrase.",
            "category": "custom",
            "severity": "HIGH",
            "gate_action": "REWRITE",
            "enabled": True,
            "is_warning_only": False,
            "parameters": {"keywords": ["forbidden magic phrase"]},
        },
    )
    assert create_resp.status_code == 201

    upd = client.put("/api/v1/rules/INV-TEST-999", json={"enabled": False})
    assert upd.status_code == 200
    assert upd.json()["enabled"] is False

    assert client.get("/api/v1/calls/DOES-NOT-EXIST").status_code == 404
    assert client.put("/api/v1/rules/NO-SUCH-RULE", json={"enabled": False}).status_code == 404

    bad_csv = "call_id,speaker\n1,AGENT\n"
    bad_up = client.post("/api/v1/calls/upload", files={"file": ("bad.csv", bad_csv.encode("utf-8"), "text/csv")})
    assert bad_up.status_code == 422


def test_analytics_endpoints_reflect_real_db_state(client) -> None:
    client.post(
        "/api/v1/calls/ingest",
        json={
            "call_id": "ANA-1",
            "agent_id": "a1",
            "customer_id": "c1",
            "call_timestamp": "2026-12-01T06:00:00Z",
            "consent_status": "granted",
            "turns": [
                {
                    "turn_number": 1,
                    "speaker": "AGENT",
                    "text": "I guarantee that your investment will generate 20% returns.",
                    "timestamp": "2026-12-01T06:00:02Z",
                }
            ],
        },
    )
    summary = client.get("/api/v1/analytics/summary")
    assert summary.status_code == 200
    sdata = summary.json()
    assert sdata["total_calls_audited"] == 1
    assert sdata["violating_calls"] == 1
    assert sdata["ledger_verified"] is True

    viol = client.get("/api/v1/analytics/violations")
    assert viol.status_code == 200
    assert any(x["name"] == "INV-SEM-001" for x in viol.json()["by_rule"])
