"""Tests for SHA-256 hash-chained audit ledger, tamper detection, and restoration."""

from __future__ import annotations


def test_sha256_ledger_verification_and_tamper_detection(client) -> None:
    for idx in range(1, 3):
        resp = client.post(
            "/api/v1/calls/ingest",
            json={
                "call_id": f"LEDGER-CALL-{idx}",
                "agent_id": "agent-1",
                "customer_id": f"cust_{idx}",
                "call_timestamp": "2026-12-01T06:00:00Z",
                "consent_status": "granted",
                "turns": [
                    {
                        "turn_number": 1,
                        "speaker": "AGENT",
                        "text": f"Standard compliant utterance number {idx}.",
                        "timestamp": "2026-12-01T06:00:04Z",
                    }
                ],
            },
        )
        assert resp.status_code == 201

    verify_ok = client.get("/api/v1/audit/verify")
    assert verify_ok.status_code == 200
    vdata = verify_ok.json()
    assert vdata["verified"] is True
    assert vdata["records_verified"] == 2
    assert vdata["first_corrupted_seq"] is None

    # Simulate tampering at seq=1
    tamper = client.post(
        "/api/v1/audit/tamper-simulation",
        json={"seq": 1, "tampered_text": "Altered transcript"},
    )
    assert tamper.status_code == 200
    tdata = tamper.json()
    assert tdata["tampered_seq"] == 1
    assert tdata["verify_result"]["verified"] is False
    assert tdata["verify_result"]["first_corrupted_seq"] == 1
    assert tdata["verify_result"]["first_corrupted_call_id"] == "LEDGER-CALL-1"

    # Restore restores integrity
    restored = client.post("/api/v1/audit/restore")
    assert restored.status_code == 200
    assert restored.json()["verified"] is True
