"""Helpers shared by the pipeline use cases: service wiring and PipelineRun status updates."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from django.conf import settings
from django.utils import timezone

from mlcore.repositories import ArtifactRepository, DatasetRepository, ModelRepository

MAX_ERROR_MESSAGE_LENGTH = 1000


def build_run_pipeline_use_case(
    artifact_repository: ArtifactRepository,
    dataset_repository: DatasetRepository,
) -> Any:
    # Imported here: run_pipeline_use_case and run_persistence_service import this module.
    from mlcore.services.baseline_training_service import BaselineTrainingService
    from mlcore.services.catboost_training_service import CatBoostTrainingService
    from mlcore.services.dataset_preparation_service import DatasetPreparationService
    from mlcore.services.full_pipeline_service import FullPipelineService
    from mlcore.services.run_persistence_service import RunPersistenceService
    from mlcore.services.run_pipeline_use_case import RunPipelineUseCase

    model_repository = ModelRepository()
    full_pipeline_service = FullPipelineService(
        dataset_preparation_service=DatasetPreparationService(
            artifact_repository=artifact_repository,
            dataset_repository=dataset_repository,
        ),
        baseline_training_service=BaselineTrainingService(
            artifact_repository=artifact_repository,
            model_repository=model_repository,
        ),
        catboost_training_service=CatBoostTrainingService(
            artifact_repository=artifact_repository,
            model_repository=model_repository,
        ),
        dataset_repository=dataset_repository,
    )
    return RunPipelineUseCase(
        full_pipeline_service=full_pipeline_service,
        persistence_service=RunPersistenceService(),
    )


def media_relative_path(path: str | Path) -> str:
    """Path stored on artifact rows: relative to MEDIA_ROOT when inside it, else as given."""
    path = Path(path)
    try:
        return path.resolve().relative_to(Path(settings.MEDIA_ROOT).resolve()).as_posix()
    except ValueError:
        return path.as_posix()


def short_error_message(exc: BaseException) -> str:
    message = str(exc) or exc.__class__.__name__
    return message[:MAX_ERROR_MESSAGE_LENGTH]


def mark_run_failed(run: Any, error_message: str) -> None:
    run.refresh_from_db()
    if run.status == run.Status.FAILED:
        # RunPipelineUseCase already recorded this failure.
        return
    run.status = run.Status.FAILED
    if run.started_at is None:
        run.started_at = timezone.now()
    run.finished_at = timezone.now()
    run.error_message = error_message
    run.save(update_fields=["status", "started_at", "finished_at", "error_message"])
