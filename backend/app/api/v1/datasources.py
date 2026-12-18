from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.connectors.sql_connectors import invalidate_connector_pool
from app.core.crypto import encrypt_secret
from app.core.tenant import TenantContext, get_tenant_context, require_workspace_roles
from app.db.session import get_db
from app.models.datasource import DataSource
from app.schemas.datasource import DataSourceCreate, DataSourceResponse
from app.services.auth_service import record_audit_event
from app.services.schema_service import check_datasource_health, discover_and_cache_schema

router = APIRouter(prefix="/datasources", tags=["Data Sources"])


@router.post("", response_model=DataSourceResponse, status_code=201)
def create_datasource(
    payload: DataSourceCreate,
    tenant: TenantContext = Depends(require_workspace_roles(["admin", "manager"])),
    db: Session = Depends(get_db),
):
    """Register a new database connection with encrypted credentials."""
    ds = DataSource(
        workspace_id=tenant.workspace.id,
        name=payload.name.strip(),
        db_type=payload.db_type.lower(),
        host=payload.host,
        port=payload.port,
        database_name=payload.database_name,
        username=payload.username,
        encrypted_password=encrypt_secret(payload.password or ""),
        encrypted_connection_uri=encrypt_secret(payload.connection_uri or ""),
        read_only_enforced=True,
        created_by=tenant.user.id,
    )
    db.add(ds)
    db.flush()
    record_audit_event(
        db,
        action="datasource.create",
        resource_type="datasource",
        user_id=tenant.user.id,
        workspace_id=tenant.workspace.id,
        resource_id=ds.id,
    )
    db.commit()
    db.refresh(ds)
    return ds


@router.get("", response_model=list[DataSourceResponse])
def list_datasources(tenant: TenantContext = Depends(get_tenant_context), db: Session = Depends(get_db)):
    """List data sources belonging exclusively to the active workspace."""
    return list(
        db.scalars(
            select(DataSource)
            .where(DataSource.workspace_id == tenant.workspace.id)
            .order_by(DataSource.created_at.desc())
        ).all()
    )


@router.post("/{datasource_id}/test")
def test_datasource(
    datasource_id: str,
    tenant: TenantContext = Depends(get_tenant_context),
    db: Session = Depends(get_db),
):
    """Test live connectivity and update connection health status."""
    ds = db.scalar(
        select(DataSource).where(DataSource.id == datasource_id, DataSource.workspace_id == tenant.workspace.id)
    )
    if not ds:
        raise HTTPException(status_code=404, detail="Data source not found")
    return check_datasource_health(db, ds)


@router.get("/{datasource_id}/schema")
def get_datasource_schema(
    datasource_id: str,
    refresh: bool = False,
    tenant: TenantContext = Depends(get_tenant_context),
    db: Session = Depends(get_db),
):
    """Discover and return tables and columns for the connected data source."""
    ds = db.scalar(
        select(DataSource).where(DataSource.id == datasource_id, DataSource.workspace_id == tenant.workspace.id)
    )
    if not ds:
        raise HTTPException(status_code=404, detail="Data source not found")
    try:
        tables = discover_and_cache_schema(db, ds, refresh=refresh)
        return {"datasource_id": ds.id, "db_type": ds.db_type, "tables": tables}
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Schema discovery failed: {exc}") from exc


@router.delete("/{datasource_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_datasource(
    datasource_id: str,
    tenant: TenantContext = Depends(require_workspace_roles(["admin", "manager"])),
    db: Session = Depends(get_db),
):
    """Delete a workspace data source and dispose its connection pool."""
    ds = db.scalar(
        select(DataSource).where(DataSource.id == datasource_id, DataSource.workspace_id == tenant.workspace.id)
    )
    if not ds:
        raise HTTPException(status_code=404, detail="Data source not found")
    invalidate_connector_pool(f"{ds.workspace_id}:{ds.id}")
    db.delete(ds)
    db.commit()
