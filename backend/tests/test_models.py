"""
MedFed Model Tests
"""
import numpy as np
import pytest
import torch


def test_tabular_model_forward():
    from app.models.tabular_model import TabularMLP
    model = TabularMLP(input_dim=20, hidden_dims=[64, 32])
    x = torch.randn(8, 20)
    out = model(x)
    assert out.shape == (8, 2)


def test_tabular_model_get_set_params():
    from app.models.tabular_model import TabularMLP
    model = TabularMLP(input_dim=10, hidden_dims=[32])
    params = model.get_parameters()
    assert len(params) > 0
    model2 = TabularMLP(input_dim=10, hidden_dims=[32])
    model2.set_parameters(params)
    for p1, p2 in zip(model.get_parameters(), model2.get_parameters()):
        np.testing.assert_array_almost_equal(p1, p2)


def test_tabular_trainer_train_eval():
    from app.models.tabular_model import TabularMLP, TabularTrainer
    model = TabularMLP(input_dim=10, hidden_dims=[32])
    trainer = TabularTrainer(model, learning_rate=0.01, batch_size=16)
    X = np.random.randn(100, 10).astype(np.float32)
    y = np.random.randint(0, 2, 100).astype(np.int64)
    history = trainer.train(X, y, epochs=2)
    assert len(history["loss"]) == 2
    metrics = trainer.evaluate(X, y)
    assert 0 <= metrics["accuracy"] <= 1
    assert "f1" in metrics


def test_fedavg():
    from app.federated.fedavg import fedavg_aggregate
    params_a = [np.ones((4, 4), dtype=np.float32)]
    params_b = [np.ones((4, 4), dtype=np.float32) * 3]
    result = fedavg_aggregate([(params_a, 1), (params_b, 1)])
    np.testing.assert_array_almost_equal(result[0], np.ones((4, 4)) * 2)


def test_dp_clip_and_noise():
    from app.privacy.differential_privacy import ManualDPTrainer, DifferentialPrivacyConfig
    cfg = DifferentialPrivacyConfig(enabled=True, noise_multiplier=0.5, max_grad_norm=1.0)
    trainer = ManualDPTrainer(cfg)
    update = [np.random.randn(10, 5).astype(np.float32)]
    noised, info = trainer.clip_and_noise_update(update)
    assert len(noised) == 1
    assert noised[0].shape == (10, 5)
    assert "clip_factor" in info


def test_anomaly_detector_zscore():
    from app.security.anomaly_detector import AnomalyDetector
    detector = AnomalyDetector(strategy="zscore")
    # Client 0 is normal, client 1 is a large outlier
    updates = {
        0: [np.random.randn(10).astype(np.float32) * 0.1],
        1: [np.random.randn(10).astype(np.float32) * 100.0],  # outlier
    }
    anomalies = detector.detect_round_anomalies(updates, round_num=1)
    norms = {a.client_id: a.update_norm for a in anomalies}
    assert norms[1] > norms[0]


def test_client_splitter_tabular():
    from app.datasets.client_splitter import TabularClientSplit
    X = np.random.randn(300, 10).astype(np.float32)
    y = np.random.randint(0, 2, 300).astype(np.int64)
    splitter = TabularClientSplit(X, y, n_clients=3, strategy="iid")
    X0, y0 = splitter.get_client_data(0)
    X1, y1 = splitter.get_client_data(1)
    assert len(X0) + len(X1) <= 300
    assert X0.shape[1] == 10


def test_update_validator():
    from app.security.update_validator import UpdateValidator
    validator = UpdateValidator(max_norm=1e6)
    update = [np.random.randn(5, 5).astype(np.float32)]
    validator.set_reference_shapes(update)
    result = validator.validate(update, client_id=0)
    assert result.valid
    nan_update = [np.full((5, 5), np.nan, dtype=np.float32)]
    result_nan = validator.validate(nan_update, client_id=0)
    assert not result_nan.valid
