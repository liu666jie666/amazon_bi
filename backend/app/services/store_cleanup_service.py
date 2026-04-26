from typing import Any

from sqlalchemy import delete
from sqlalchemy import func
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.fact import FactProductMonth
from app.models.fact import FactStoreMonth
from app.models.import_job import ImportBatch
from app.models.import_job import ImportBatchAutoListingResult
from app.models.import_job import ImportSheet
from app.models.import_job import RawSourceCell
from app.models.import_job import RawSourceRow
from app.models.import_job import StgAmzStdRow
from app.models.listing import ProductListing
from app.models.store import Store
from app.models.store import StoreUser


class StoreCleanupError(Exception):
    pass


def clean_store_data(
    db: Session,
    *,
    store_id: int,
    delete_store: bool,
) -> dict[str, Any]:
    store = db.scalar(select(Store).where(Store.id == store_id))
    if store is None:
        raise StoreCleanupError("store not found")

    batch_ids = list(
        db.scalars(
            select(ImportBatch.id).where(ImportBatch.store_id == store_id)
        ).all()
    )

    raw_row_ids: list[int] = []
    if batch_ids:
        raw_row_ids = list(
            db.scalars(
                select(RawSourceRow.id).where(RawSourceRow.batch_id.in_(batch_ids))
            ).all()
        )

    deleted_counts: dict[str, int] = {
        "import_batch": 0,
        "import_sheet": 0,
        "raw_source_row": 0,
        "raw_source_cell": 0,
        "stg_amz_std_row": 0,
        "fact_product_month": 0,
        "fact_store_month": 0,
        "product_listing": 0,
        "store_user": 0,
        "import_batch_auto_listing_result": 0,
        "store": 0,
    }

    if raw_row_ids:
        deleted_counts["raw_source_cell"] = (
            db.execute(delete(RawSourceCell).where(RawSourceCell.row_id.in_(raw_row_ids))).rowcount or 0
        )

    if batch_ids:
        deleted_counts["stg_amz_std_row"] = (
            db.execute(delete(StgAmzStdRow).where(StgAmzStdRow.batch_id.in_(batch_ids))).rowcount or 0
        )
        deleted_counts["fact_product_month"] = (
            db.execute(delete(FactProductMonth).where(FactProductMonth.batch_id.in_(batch_ids))).rowcount or 0
        )
        deleted_counts["fact_store_month"] = (
            db.execute(delete(FactStoreMonth).where(FactStoreMonth.batch_id.in_(batch_ids))).rowcount or 0
        )
        deleted_counts["raw_source_row"] = (
            db.execute(delete(RawSourceRow).where(RawSourceRow.batch_id.in_(batch_ids))).rowcount or 0
        )
        deleted_counts["import_sheet"] = (
            db.execute(delete(ImportSheet).where(ImportSheet.batch_id.in_(batch_ids))).rowcount or 0
        )
        deleted_counts["import_batch_auto_listing_result"] = (
            db.execute(delete(ImportBatchAutoListingResult).where(ImportBatchAutoListingResult.batch_id.in_(batch_ids))).rowcount
            or 0
        )
        deleted_counts["import_batch"] = (
            db.execute(delete(ImportBatch).where(ImportBatch.id.in_(batch_ids))).rowcount or 0
        )

    deleted_counts["product_listing"] = (
        db.execute(delete(ProductListing).where(ProductListing.store_id == store_id)).rowcount or 0
    )
    deleted_counts["store_user"] = (
        db.execute(delete(StoreUser).where(StoreUser.store_id == store_id)).rowcount or 0
    )

    if delete_store:
        deleted_counts["store"] = (
            db.execute(delete(Store).where(Store.id == store_id)).rowcount or 0
        )

    remaining_batches = int(
        db.scalar(select(func.count(ImportBatch.id)).where(ImportBatch.store_id == store_id)) or 0
    )
    remaining_listings = int(
        db.scalar(select(func.count(ProductListing.id)).where(ProductListing.store_id == store_id)) or 0
    )

    db.commit()
    return {
        "store_id": store_id,
        "delete_store": delete_store,
        "deleted": deleted_counts,
        "remaining": {
            "import_batch": remaining_batches,
            "product_listing": remaining_listings,
        },
    }
