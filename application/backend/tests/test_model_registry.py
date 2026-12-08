from pathlib import Path

from ml.model_registry import get_model_registry


def test_registry_versions_are_content_addressed_and_checkpoints_exist():
    registry = get_model_registry()

    assert registry["registry_version"] == 1
    models = {model["key"]: model for model in registry["models"]}
    assert set(models) == {"classification", "detection", "segmentation"}
    for model in models.values():
        assert model["available"] is True
        assert model["lifecycle"] == "active"
        assert len(model["sha256"]) == 64
        assert model["version"] == f"sha256:{model['sha256']}"
        assert model["size_bytes"] > 0
        assert not Path(model["checkpoint"]).is_absolute()


def test_detector_runtime_availability_is_independent_of_report_metric_provenance():
    from ml.evaluation import _detector_checkpoint_is_loadable

    checkpoint = Path(__file__).resolve().parents[2] / "ml" / "models" / "damage_detector_india_yolo11n.pt"
    assert _detector_checkpoint_is_loadable(checkpoint) is True
