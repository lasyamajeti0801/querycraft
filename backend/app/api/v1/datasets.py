import json
import uuid
from pathlib import Path

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.connectors.file_connector import (
    load_dataframe_from_file,
    persist_dataframe_to_sqlite,
    sanitize_table_name,
)
from app.core.config import get_settings
from app.core.tenant import TenantContext, get_tenant_context, require_workspace_roles
from app.db.session import get_db
from app.models.datasource import DataSource, Dataset, DatasetVersion
from app.schemas.datasource import DatasetResponse, DatasetVersionResponse
from app.services.data_profiler import profile_dataframe

router = APIRouter(prefix="/datasets", tags=["Datasets"])


@router.post("/upload", response_model=DatasetResponse, status_code=201)
async def upload_dataset(
    name: str = Form(...),
    dataset_id: str | None = Form(default=None),
    file: UploadFile = File(...),
    tenant: TenantContext = Depends(require_workspace_roles(["admin", "manager", "analyst"])),
    db: Session = Depends(get_db),
):
    """Upload a CSV or Excel file, profile columns, and create/update a versioned SQLite analytical table."""
    filename = (file.filename or "").lower()
    if filename.endswith(".csv"):
        source_format = "csv"
    elif filename.endswith(".xlsx") or filename.endswith(".xls"):
        source_format = "excel"
    else:
        raise HTTPException(status_code=400, detail="Only .csv, .xlsx, and .xls files are supported")

    settings = get_settings()
    ws_dir = Path(settings.upload_dir) / tenant.workspace.id
    ws_dir.mkdir(parents=True, exist_ok=True)
    saved_path = ws_dir / f"{uuid.uuid4().hex}_{Path(file.filename or 'upload').name}"

    content = await file.read()
    if len(content) > settings.max_upload_size_mb * 1024 * 1024:
        raise HTTPException(status_code=413, detail="Uploaded file exceeds max size limit")
    saved_path.write_bytes(content)

    try:
        df = load_dataframe_from_file(str(saved_path), source_format)
        profile = profile_dataframe(df)
    except Exception as exc:
        saved_path.unlink(missing_ok=True)
        raise HTTPException(status_code=400, detail=f"Failed to parse dataset: {exc}") from exc

    sqlite_path = str(ws_dir / "datasets.sqlite")
    table_name = sanitize_table_name(name)

    if dataset_id:
        ds_rec = db.scalar(
            select(Dataset).where(Dataset.id == dataset_id, Dataset.workspace_id == tenant.workspace.id)
        )
        if not ds_rec:
            raise HTTPException(status_code=404, detail="Dataset not found for new version")
        ds_rec.current_version += 1
        table_name = ds_rec.table_name
    else:
        # Register a queryable SQLite DataSource backing workspace datasets
        backing_ds = db.scalar(
            select(DataSource).where(
                DataSource.workspace_id == tenant.workspace.id,
                DataSource.name == "Workspace Datasets Store",
            )
        )
        if not backing_ds:
            backing_ds = DataSource(
                workspace_id=tenant.workspace.id,
                name="Workspace Datasets Store",
                db_type="sqlite",
                database_name=sqlite_path,
                read_only_enforced=True,
                health_status="healthy",
                created_by=tenant.user.id,
            )
            db.add(backing_ds)
            db.flush()

        ds_rec = Dataset(
            workspace_id=tenant.workspace.id,
            name=name.strip(),
            table_name=table_name,
            source_format=source_format,
            current_version=1,
            row_count=profile["row_count"],
            column_count=profile["column_count"],
            datasource_id=backing_ds.id,
            created_by=tenant.user.id,
        )
        db.add(ds_rec)
        db.flush()

    persist_dataframe_to_sqlite(df, sqlite_path, table_name)
    ds_rec.row_count = profile["row_count"]
    ds_rec.column_count = profile["column_count"]
    if ds_rec.datasource_id:
        backing = db.get(DataSource, ds_rec.datasource_id)
        if backing:
            backing.schema_cache_json = None  # invalidate cached schema

    ver = DatasetVersion(
        workspace_id=tenant.workspace.id,
        dataset_id=ds_rec.id,
        version_number=ds_rec.current_version,
        file_path=str(saved_path),
        sqlite_path=sqlite_path,
        row_count=profile["row_count"],
        column_count=profile["column_count"],
        profile_json=json.dumps(profile),
        uploaded_by=tenant.user.id,
    )
    db.add(ver)
    db.commit()
    db.refresh(ds_rec)
    return ds_rec


@router.get("", response_model=list[DatasetResponse])
def list_datasets(tenant: TenantContext = Depends(get_tenant_context), db: Session = Depends(get_db)):
    """List uploaded datasets in the active workspace."""
    return list(
        db.scalars(
            select(Dataset).where(Dataset.workspace_id == tenant.workspace.id).order_by(Dataset.created_at.desc())
        ).all()
    )


@router.get("/{dataset_id}/versions", response_model=list[DatasetVersionResponse])
def list_dataset_versions(
    dataset_id: str,
    tenant: TenantContext = Depends(get_tenant_context),
    db: Session = Depends(get_db),
):
    """Return version history and profiling summaries for a dataset."""
    versions = db.scalars(
        select(DatasetVersion)
        .where(DatasetVersion.dataset_id == dataset_id, DatasetVersion.workspace_id == tenant.workspace.id)
        .order_by(DatasetVersion.version_number.desc())
    ).all()
    return [
        DatasetVersionResponse(
            id=v.id,
            dataset_id=v.dataset_id,
            version_number=v.version_number,
            row_count=v.row_count,
            column_count=v.column_count,
            profile=json.loads(v.profile_json),
            created_at=v.created_at,
        )
        for v in versions
    ]


@router.delete("/{dataset_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_dataset(
    dataset_id: str,
    tenant: TenantContext = Depends(require_workspace_roles(["admin", "manager", "analyst"])),
    db: Session = Depends(get_db),
):
    """Delete a dataset and its version records."""
    ds_rec = db.scalar(
        select(Dataset).where(Dataset.id == dataset_id, Dataset.workspace_id == tenant.workspace.id)
    )
    if not ds_rec:
        raise HTTPException(status_code=404, detail="Dataset not found")
    db.delete(ds_rec)
    db.commit()
