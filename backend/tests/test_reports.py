from app.services.export_service import (
    export_csv_bytes,
    export_excel_bytes,
    export_json_bytes,
    export_pdf_bytes,
)


def test_export_formats_csv_json_excel_pdf():
    cols = ["region", "revenue"]
    rows = [{"region": "NA", "revenue": 1500}, {"region": "EU", "revenue": 900}]

    csv_b = export_csv_bytes(cols, rows)
    assert b"region,revenue" in csv_b

    json_b = export_json_bytes(cols, rows)
    assert b'"row_count": 2' in json_b

    xlsx_b = export_excel_bytes(cols, rows)
    assert xlsx_b[:2] == b"PK"

    pdf_b = export_pdf_bytes("Q4 Revenue", cols, rows, "Summary")
    assert pdf_b[:4] == b"%PDF"


def test_export_rbac_and_schedule_api(client):
    client.post(
        "/api/v1/auth/register",
        json={"email": "rep@querycraft.io", "full_name": "Reporter", "password": "StrongPassword123!"},
    )
    tok = client.post(
        "/api/v1/auth/login",
        json={"email": "rep@querycraft.io", "password": "StrongPassword123!"},
    ).json()["access_token"]
    h = {"Authorization": f"Bearer {tok}"}
    org = client.post("/api/v1/workspaces/organizations", json={"name": "RepOrg"}, headers=h).json()
    ws = client.post("/api/v1/workspaces", json={"organization_id": org["id"], "name": "RepWS"}, headers=h).json()
    wh = {**h, "X-Workspace-Id": ws["id"]}

    exp = client.post(
        "/api/v1/reports/export",
        json={"title": "Test", "export_format": "csv", "columns": ["a"], "rows": [{"a": 1}]},
        headers=wh,
    )
    assert exp.status_code == 200
    assert b"a" in exp.content

    sched = client.post(
        "/api/v1/reports/schedules",
        json={"name": "Weekly Brief", "sql_text": "SELECT 1", "export_format": "pdf", "recipients": ["cfo@corp.io"]},
        headers=wh,
    )
    assert sched.status_code == 201
    run = client.post(f"/api/v1/reports/schedules/{sched.json()['id']}/run", headers=wh)
    assert run.status_code == 200
    assert run.json()["delivery"]["delivered"] is True
