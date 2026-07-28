import time
from typing import Any

from .config import MLflowConfig, get_config


class MLflowTracker:
  def __init__(self, config: MLflowConfig | None = None) -> None:
    self.config = config or get_config().mlflow
    self.client = None
    self.experiment_id = None
    self.error = None

    if not self.config.enabled:
      return

    try:
      import mlflow
      from mlflow.tracking import MlflowClient
    except ImportError:
      self.error = "MLflow is not installed."
      return

    try:
      mlflow.set_tracking_uri(self.config.tracking_uri)
      self.client = MlflowClient(tracking_uri=self.config.tracking_uri)
      experiment = self.client.get_experiment_by_name(self.config.experiment_name)
      self.experiment_id = (
        experiment.experiment_id
        if experiment
        else self.client.create_experiment(self.config.experiment_name)
      )
    except Exception as exc:
      self.client = None
      self.experiment_id = None
      self.error = str(exc)

  @property
  def is_enabled(self) -> bool:
    return self.client is not None and self.experiment_id is not None

  def start_run(self, run_name: str, tags: dict[str, str] | None = None) -> tuple[str | None, float]:
    if not self.is_enabled:
      return None, time.perf_counter()

    run = self.client.create_run(
      experiment_id=self.experiment_id,
      tags={
        "service": "backend",
        "app": "demo-ai-interview-assistant",
        **(tags or {}),
      },
      run_name=run_name,
    )
    return run.info.run_id, time.perf_counter()

  def log_params(self, run_id: str | None, params: dict[str, Any]) -> None:
    if not run_id or not self.is_enabled:
      return

    for key, value in params.items():
      self.client.log_param(run_id, key, str(value))

  def log_metrics(self, run_id: str | None, metrics: dict[str, float]) -> None:
    if not run_id or not self.is_enabled:
      return

    for key, value in metrics.items():
      self.client.log_metric(run_id, key, value)

  def log_text(self, run_id: str | None, text: str, artifact_file: str) -> None:
    if not run_id or not self.is_enabled or not text:
      return

    try:
      self.client.log_text(run_id, text, artifact_file)
    except Exception:
      return

  def end_run(self, run_id: str | None, status: str = "FINISHED") -> None:
    if not run_id or not self.is_enabled:
      return

    self.client.set_terminated(run_id, status)
