import json
from datetime import datetime, timezone
from typing import Any

from sqlalchemy.orm import Session

from app.connectors.sql_connectors import SQLAlchemyConnector, build_sqlalchemy_uri
from app.core.crypto import decrypt_secret
from app.models.datasource import DataSource


def get_connector_for_datasource(ds: DataSource) -> SQLAlchemyConnector:
    """Instantiate a pooled read-only SQLAlchemyConnector from an encrypted DataSource."""
    raw_password = decrypt_secret(ds.encrypted_password or "")
    raw_uri = decrypt_secret(ds.encrypted_connection_uri or "")
    uri = build_sqlalchemy_uri(
        db_type=ds.db_type if ds.db_type not in {"csv", "excel"} else "sqlite",
        host=ds.host,
        port=ds.port,
        database_name=ds.database_name,
        username=ds.username,
        password=raw_password,
        connection_uri=raw_uri or None,
    )
    return SQLAlchemyConnector(cache_key=f"{ds.workspace_id}:{ds.id}", db_type=ds.db_type, uri=uri)


def check_datasource_health(db: Session, ds: DataSource) -> dict[str, Any]:
    """Run live connection test and persist health status."""
    connector = get_connector_for_datasource(ds)
    ok, msg = connector.test_connection()
    ds.health_status = "healthy" if ok else "unhealthy"
    ds.last_checked_at = datetime.now(timezone.utc)
    ds.last_error = None if ok else msg
    db.commit()
    db.refresh(ds)
    return {"healthy": ok, "message": msg, "health_status": ds.health_status}


def discover_and_cache_schema(db: Session, ds: DataSource, refresh: bool = False) -> list[dict[str, Any]]:
    """Return cached or freshly discovered table/column schema for a DataSource."""
    if ds.schema_cache_json and not refresh:
        try:
            return json.loads(ds.schema_cache_json)
        except json.JSONDecodeError:
            pass

    connector = get_connector_for_datasource(ds)
    tables = connector.discover_schema()
    serialized = [{"name": t.name, "columns": t.columns} for t in tables]
    ds.schema_cache_json = json.dumps(serialized)
    db.commit()
    return serialized
