import inspect

import matplotlib
import numpy as np
import pytest

matplotlib.use("Agg")

from ProstateProject import ProstateProject
from main import create_synthetic_trus, run_synthetic_demo
import utils


def test_from_array_validates_image_and_spacing():
    project = ProstateProject.from_array(
        np.zeros((8, 9, 10), dtype=np.float32),
        spacing=(1.5, 0.5, 0.5),
    )

    assert project.image.shape == (8, 9, 10)
    np.testing.assert_allclose(project.spacing, (1.5, 0.5, 0.5))

    with pytest.raises(ValueError, match="three-dimensional"):
        ProstateProject.from_array(np.zeros((8, 9)))
    with pytest.raises(ValueError, match="positive finite"):
        ProstateProject.from_array(np.zeros((8, 9, 10)), spacing=(1, 0, 1))


def test_multiscale_default_is_not_mutable():
    default = inspect.signature(
        ProstateProject.compute_3d_sato_at_scale
    ).parameters["multi_scale"].default
    assert default is None


def test_slice_metric_excludes_target_from_background():
    image = np.ones((10, 10), dtype=float)
    image[3:5, 3:5] = 10.0

    cnr, background_noise = utils.calculate_slice_metric_roi(
        image,
        (3, 5, 3, 5),
        bg_padding=2,
    )

    assert cnr > 1_000_000
    assert background_noise == pytest.approx(0.0)


def test_3d_metric_excludes_target_from_background():
    volume = np.ones((60, 60, 60), dtype=float)
    volume[20:50, 40:50, 42:50] = 10.0

    metrics = utils.calculate_urethra_3d_metrics(volume, spacing=(1, 1, 1))

    assert metrics["Target_Pixels"] == 30 * 10 * 8
    assert metrics["Background_Noise"] == pytest.approx(0.0)
    assert metrics["CNR"] > 1_000_000


def test_paired_ttest_distinguishes_improvement_from_worsening():
    baseline = np.array([1.0, 1.2, 1.4, 1.7, 2.1, 2.4])
    improved = np.array([0.5, 0.8, 0.7, 0.9, 1.1, 1.0])
    worsened = baseline + np.array([0.4, 0.6, 0.8, 0.5, 0.7, 1.0])

    improvement = utils.paired_ttest_direction(
        improved,
        baseline,
        lower_is_better=True,
    )
    worsening = utils.paired_ttest_direction(
        worsened,
        baseline,
        lower_is_better=True,
    )

    assert improvement["interpretation"] == "improvement"
    assert improvement["mean_change"] < 0
    assert worsening["interpretation"] == "worsening"
    assert worsening["mean_change"] > 0


def test_empty_connectivity_and_point_cloud_are_safe(monkeypatch):
    empty = np.zeros((8, 9, 10), dtype=float)
    assert utils.calculate_connectivity_metrics(empty, (1, 1, 1)) == {
        "LCR": 0,
        "Frag_Count": 0,
        "Max_Length_mm": 0,
    }

    monkeypatch.setattr(utils.plt, "show", lambda: None)
    figure = utils.visualize_features_3d_isotropic(
        empty,
        spacing=(1, 1, 1),
        threshold=0.4,
    )
    assert figure is not None


def test_synthetic_demo_runs_without_medical_data(monkeypatch):
    # Keep the smoke test fast while still exercising the real Hessian path.
    project = create_synthetic_trus(shape=(10, 14, 14), seed=3)
    response = project.compute_3d_sato_at_scale(
        project.image,
        sigma_mm=0.7,
        alpha=0.5,
        multi_scale=[0.7, 1.0],
    )

    assert response.shape == project.image.shape
    assert np.all(np.isfinite(response))
    assert 0 <= response.min() <= response.max() <= 1

    # The public helper uses a larger phantom; replace only its generator to
    # confirm the CLI-facing orchestration remains data-free and deterministic.
    monkeypatch.setattr("main.create_synthetic_trus", lambda: project)
    demo_project, demo_response, metrics = run_synthetic_demo(show=False)
    assert demo_project is project
    assert demo_response.shape == project.image.shape
    assert "LCR" in metrics
