# © 2026 The MITRE Corporation. All Rights Reserved.

"""Exercise the real tracking backend used by the evaluation setup."""

from mlflow import MlflowClient


def test_sqlite_tracking_backend_records_evaluation_metrics(tmp_path):
    client = MlflowClient(tracking_uri=f"sqlite:///{tmp_path / 'mlflow.db'}")
    experiment_id = client.create_experiment("evaluation-compatibility")
    run = client.create_run(experiment_id)
    client.log_metric(run.info.run_id, "reward", 0.5)
    client.log_metric(run.info.run_id, "score", -1)
    client.set_terminated(run.info.run_id)

    saved = client.get_run(run.info.run_id)
    assert saved.data.metrics == {"reward": 0.5, "score": -1}
    assert saved.info.status == "FINISHED"
