from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import pandas as pd
from django.conf import settings

from mlcore.preprocessing.data_cleaner import DataCleaner
from mlcore.repositories import ArtifactRepository, DatasetRepository
from mlcore.services.pipeline_run_support import (
    build_run_pipeline_use_case,
    mark_run_failed,
    media_relative_path,
    short_error_message,
)
from mlcore.services.run_pipeline_use_case import RunPipelineUseCase


@dataclass(frozen=True)
class CsvPipelineUploadResult:
    run: Any | None
    raw_artifact: Any | None
    pipeline_result: Any | None
    error_message: str


class CsvPipelineUploadUseCase:
    INITIATED_BY_WEB = "web_csv_upload"
    INITIATED_BY_CLI = "cli_csv"

    def __init__(
        self,
        artifact_repository: ArtifactRepository | None = None,
        dataset_repository: DatasetRepository | None = None,
        run_pipeline_use_case: RunPipelineUseCase | None = None,
    ) -> None:
        self.artifact_repository = artifact_repository or ArtifactRepository(settings.MEDIA_ROOT)
        self.dataset_repository = dataset_repository or DatasetRepository()
        self.run_pipeline_use_case = run_pipeline_use_case or build_run_pipeline_use_case(
            self.artifact_repository,
            self.dataset_repository,
        )

    def execute(
        self,
        csv_file: Any,
        symbol: str,
        interval: str,
        start_date: Any,
        end_date: Any,
        target_horizon: int,
        train_baseline: bool = True,
        train_catboost: bool = True,
        *,
        initiated_by: str,
    ) -> CsvPipelineUploadResult:
        run = None
        raw_artifact = None
        try:
            run = self._create_run(
                symbol=symbol,
                interval=interval,
                start_date=start_date,
                end_date=end_date,
                target_horizon=target_horizon,
                initiated_by=initiated_by,
            )
            raw_df = self._ohlcv_columns_only(pd.read_csv(csv_file))
            raw_df = self._rows_in_date_range(raw_df, start_date=start_date, end_date=end_date)
            raw_artifact = self._save_raw_dataset(run, raw_df, symbol=symbol)
            pipeline_result = self.run_pipeline_use_case.execute(
                run,
                raw_df,
                train_baseline=train_baseline,
                train_catboost=train_catboost,
            )
            return CsvPipelineUploadResult(
                run=run,
                raw_artifact=raw_artifact,
                pipeline_result=pipeline_result,
                error_message="",
            )
        except Exception as exc:
            error_message = short_error_message(exc)
            if run is not None:
                mark_run_failed(run, error_message)
            return CsvPipelineUploadResult(
                run=run,
                raw_artifact=raw_artifact,
                pipeline_result=None,
                error_message=error_message,
            )

    @staticmethod
    def _create_run(
        symbol: str,
        interval: str,
        start_date: Any,
        end_date: Any,
        target_horizon: int,
        initiated_by: str,
    ) -> Any:
        from runs.models import PipelineRun

        return PipelineRun.objects.create(
            name=f"Manual CSV upload {symbol} {interval}",
            status=PipelineRun.Status.CREATED,
            symbols_json=[symbol],
            interval=interval,
            start_date=start_date,
            end_date=end_date,
            target_horizon=target_horizon,
            initiated_by=initiated_by,
        )

    @staticmethod
    def _ohlcv_columns_only(raw_df: pd.DataFrame) -> pd.DataFrame:
        # Trainers use every numeric column, so extra uploaded columns (e.g. a future
        # close) would become model features. Missing columns are left for the cleaner
        # to report.
        columns = [column for column in DataCleaner.REQUIRED_COLUMNS if column in raw_df.columns]
        return raw_df.loc[:, columns]

    @staticmethod
    def _rows_in_date_range(raw_df: pd.DataFrame, start_date: Any, end_date: Any) -> pd.DataFrame:
        # The run stores start/end date, so the data it trains on must match them.
        # Both bounds are optional; end_date includes its whole day. Naive timestamps count as UTC.
        if (start_date is None and end_date is None) or "timestamp" not in raw_df.columns:
            return raw_df

        timestamps = pd.to_datetime(raw_df["timestamp"], errors="coerce", format="mixed", utc=True)
        keep = pd.Series(True, index=raw_df.index)
        if start_date is not None:
            keep &= timestamps >= pd.Timestamp(start_date, tz="UTC")
        if end_date is not None:
            keep &= timestamps < pd.Timestamp(end_date, tz="UTC") + pd.Timedelta(days=1)

        filtered = raw_df.loc[keep].reset_index(drop=True)
        if filtered.empty:
            raise ValueError(
                f"CSV has no rows between start date {start_date or '-'} "
                f"and end date {end_date or '-'}."
            )
        return filtered

    def _save_raw_dataset(self, run: Any, raw_df: pd.DataFrame, symbol: str) -> Any:
        from runs.models import DatasetArtifact

        raw_path = self.artifact_repository.dataset_path(
            DatasetArtifact.ArtifactType.RAW,
            run.id,
            symbol=symbol,
            extension="csv",
        )
        self.dataset_repository.save(raw_df, raw_path)
        return DatasetArtifact.objects.create(
            run=run,
            artifact_type=DatasetArtifact.ArtifactType.RAW,
            symbol=symbol,
            file_path=media_relative_path(raw_path),
            row_count=len(raw_df),
        )
