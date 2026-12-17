"""
MedFed Federated Learning Server
Orchestrates the entire federated training process.
"""
import asyncio
import logging
import time
import uuid
from datetime import datetime, timezone
from typing import Any, Callable, Dict, List, Optional

import numpy as np
from app.config import settings
from app.datasets.client_splitter import TabularClientSplit, ImageClientSplit
from app.datasets.diabetes_loader import DiabetesDataLoader
from app.datasets.xray_loader import XRayDataLoader
from app.datasets.preprocessing import compute_class_weights, stratified_split
from app.federated.client import FederatedClient
from app.federated.fedavg import fedavg_aggregate
from app.federated.fedprox import fedprox_aggregate
from app.federated.secure_aggregation import simulate_secure_aggregation
from app.models.tabular_model import TabularMLP, TabularTrainer, create_tabular_model
from app.models.image_model import XRayResNet, XRayTrainer, create_image_model
from app.privacy.differential_privacy import DifferentialPrivacyConfig, PrivacyAccountant
from app.security.anomaly_detector import AnomalyDetector
from app.security.update_validator import UpdateValidator

logger = logging.getLogger(__name__)


class TrainingConfig:
    def __init__(self, **kwargs):
        self.session_id: str = kwargs.get("session_id", str(uuid.uuid4()))
        self.dataset_type: str = kwargs.get("dataset_type", "tabular")
        self.strategy: str = kwargs.get("strategy", "fedavg")
        self.num_clients: int = kwargs.get("num_clients", 3)
        self.num_rounds: int = kwargs.get("num_rounds", 10)
        self.local_epochs: int = kwargs.get("local_epochs", 2)
        self.batch_size: int = kwargs.get("batch_size", 32)
        self.learning_rate: float = kwargs.get("learning_rate", 0.001)
        self.dp_enabled: bool = kwargs.get("dp_enabled", False)  # off by default for stability
        self.dp_noise_multiplier: float = kwargs.get("dp_noise_multiplier", 1.0)
        self.dp_max_grad_norm: float = kwargs.get("dp_max_grad_norm", 1.0)
        self.dp_delta: float = kwargs.get("dp_delta", 1e-5)
        self.secure_aggregation: bool = kwargs.get("secure_aggregation", True)
        self.anomaly_detection: bool = kwargs.get("anomaly_detection", True)
        self.fedprox_mu: float = kwargs.get("fedprox_mu", 0.01)
        self.partition_strategy: str = kwargs.get("partition_strategy", "iid")
        self.simulate_malicious: bool = kwargs.get("simulate_malicious", False)
        self.malicious_client_id: int = kwargs.get("malicious_client_id", 2)


class TrainingSession:
    def __init__(self, config: TrainingConfig):
        self.config = config
        self.session_id = config.session_id
        self.status = "initialized"
        self.current_round = 0
        self.global_model = None
        self.round_metrics: List[dict] = []
        self.client_metrics: List[dict] = []
        self.security_events: List[dict] = []
        self.start_time: Optional[float] = None
        self.end_time: Optional[float] = None
        self.error: Optional[str] = None
        self.progress_callbacks: List[Callable] = []
        self._stop_requested = False

    def add_progress_callback(self, cb: Callable):
        self.progress_callbacks.append(cb)

    def _notify(self, event: dict):
        for cb in self.progress_callbacks:
            try:
                cb(event)
            except Exception:
                pass

    def to_dict(self) -> dict:
        return {
            "session_id": self.session_id,
            "status": self.status,
            "current_round": self.current_round,
            "total_rounds": self.config.num_rounds,
            "dataset_type": self.config.dataset_type,
            "strategy": self.config.strategy,
            "round_metrics": self.round_metrics,
            "client_metrics": self.client_metrics,
            "security_events": self.security_events,
            "start_time": self.start_time,
            "end_time": self.end_time,
            "error": self.error,
            "dp_enabled": self.config.dp_enabled,
            "secure_aggregation": self.config.secure_aggregation,
        }


class FederatedServer:
    """
    Orchestrates the complete federated learning pipeline.
    Manages clients, global model, aggregation, and metrics.
    """

    def __init__(self):
        self.active_sessions: Dict[str, TrainingSession] = {}
        self._global_tabular_model: Optional[TabularMLP] = None
        self._global_image_model: Optional[XRayResNet] = None

    def get_session(self, session_id: str) -> Optional[TrainingSession]:
        return self.active_sessions.get(session_id)

    def get_all_sessions(self) -> List[dict]:
        return [s.to_dict() for s in self.active_sessions.values()]

    def get_global_tabular_model(self) -> Optional[TabularMLP]:
        return self._global_tabular_model

    def get_global_image_model(self) -> Optional[XRayResNet]:
        return self._global_image_model

    async def start_training(
        self, config: TrainingConfig, progress_callback: Optional[Callable] = None
    ) -> TrainingSession:
        session = TrainingSession(config)
        if progress_callback:
            session.add_progress_callback(progress_callback)
        self.active_sessions[session.session_id] = session

        # Run in background task
        asyncio.create_task(self._run_training(session))
        return session

    def stop_training(self, session_id: str) -> bool:
        session = self.active_sessions.get(session_id)
        if session:
            session._stop_requested = True
            return True
        return False

    async def _run_training(self, session: TrainingSession):
        config = session.config
        session.status = "preparing"
        session.start_time = time.time()

        try:
            logger.info(f"[Session {session.session_id}] Starting {config.dataset_type} training")
            logger.info(f"  Strategy: {config.strategy}, Rounds: {config.num_rounds}, Clients: {config.num_clients}")

            # Yield immediately so the HTTP response can be sent before heavy work
            await asyncio.sleep(0)

            # Setup DP config
            dp_config = DifferentialPrivacyConfig(
                enabled=config.dp_enabled,
                noise_multiplier=config.dp_noise_multiplier,
                max_grad_norm=config.dp_max_grad_norm,
                delta=config.dp_delta,
            )

            # Initialize anomaly detector and validator
            anomaly_detector = AnomalyDetector(strategy="zscore")
            update_validator = UpdateValidator(max_norm=1e9)  # full params, not deltas

            if config.dataset_type == "tabular":
                await self._run_tabular_training(session, dp_config, anomaly_detector, update_validator)
            elif config.dataset_type == "image":
                await self._run_image_training(session, dp_config, anomaly_detector, update_validator)
            else:
                raise ValueError(f"Unknown dataset_type: {config.dataset_type}")

            session.status = "completed"

        except Exception as e:
            logger.exception(f"Training session {session.session_id} failed")
            session.status = "failed"
            session.error = str(e)
        finally:
            session.end_time = time.time()
            session._notify({"event": "training_finished", "session": session.to_dict()})
            # Persist session summary to MongoDB so it survives restarts
            await self._persist_session(session)

    async def _run_tabular_training(
        self, session: TrainingSession,
        dp_config: DifferentialPrivacyConfig,
        anomaly_detector: AnomalyDetector,
        update_validator: UpdateValidator,
    ):
        config = session.config
        loop = asyncio.get_event_loop()

        # Load dataset
        session._notify({"event": "loading_dataset", "dataset": "tabular"})
        loader = DiabetesDataLoader()
        if not loader.is_available():
            raise FileNotFoundError(
                "Diabetes dataset not found. Place diabetic_data.csv in data/diabetes/"
            )

        # Run heavy CPU/IO work in a thread so the event loop stays free
        loop = asyncio.get_event_loop()
        X, y = await loop.run_in_executor(None, loader.load_and_preprocess)
        n_features = X.shape[1]

        # Split into train/val/test
        X_train, X_val, X_test, y_train, y_val, y_test = await loop.run_in_executor(
            None, lambda: stratified_split(X, y)
        )

        # Partition across clients
        splitter = TabularClientSplit(
            X_train, y_train,
            n_clients=config.num_clients,
            strategy=config.partition_strategy,
        )

        # Initialize global model
        global_model = create_tabular_model(n_features)
        self._global_tabular_model = global_model
        global_params = global_model.get_parameters()
        update_validator.set_reference_shapes(global_params)

        # Create clients
        clients = []
        for i in range(config.num_clients):
            is_malicious = config.simulate_malicious and (i == config.malicious_client_id)
            client = FederatedClient(
                client_id=i,
                hospital_name=settings.HOSPITAL_NAMES[i] if i < len(settings.HOSPITAL_NAMES) else f"Hospital {i}",
                dataset_type="tabular",
                dp_config=dp_config,
                use_fedprox=(config.strategy == "fedprox"),
                fedprox_mu=config.fedprox_mu,
                is_malicious=is_malicious,
            )
            X_client, y_client = splitter.get_client_data(i)
            # Client-level train/val split
            split_idx = int(len(X_client) * 0.8)
            client.set_tabular_data(
                X_client[:split_idx], y_client[:split_idx],
                X_client[split_idx:], y_client[split_idx:],
            )
            import copy
            client.set_global_model(copy.deepcopy(global_model))
            clients.append(client)

        # Global evaluator
        global_trainer = TabularTrainer(global_model, learning_rate=0.001)

        session.status = "training"

        for round_num in range(1, config.num_rounds + 1):
            if session._stop_requested:
                session.status = "stopped"
                break

            session.current_round = round_num
            session._notify({"event": "round_start", "round": round_num})
            logger.info(f"[Session {session.session_id}] Round {round_num}/{config.num_rounds}")

            round_updates = {}
            round_client_metrics = []

            # Local training — run each client in executor to keep event loop responsive
            for client in clients:
                session._notify({
                    "event": "client_training",
                    "round": round_num,
                    "client_id": client.client_id,
                    "hospital_name": client.hospital_name,
                })
                import copy
                client.set_global_model(copy.deepcopy(global_model))

                def _train_client(c=client):
                    return c.train_round(
                        global_params=global_params,
                        round_num=round_num,
                        local_epochs=config.local_epochs,
                        learning_rate=config.learning_rate,
                        batch_size=config.batch_size,
                    )

                update, metrics = await loop.run_in_executor(None, _train_client)

                # Validate update
                val_result = update_validator.validate(update, client.client_id)
                metrics["update_valid"] = val_result.valid
                metrics["validation_reason"] = val_result.reason

                if val_result.valid:
                    round_updates[client.client_id] = update
                else:
                    logger.warning(f"Client {client.client_id} update rejected: {val_result.reason}")

                round_client_metrics.append(metrics)

            # Anomaly detection
            if config.anomaly_detection and round_updates:
                anomalies = anomaly_detector.detect_round_anomalies(round_updates, round_num)
                for anomaly in anomalies:
                    a_dict = anomaly.to_dict()
                    a_dict["hospital_name"] = settings.HOSPITAL_NAMES[anomaly.client_id] if anomaly.client_id < len(settings.HOSPITAL_NAMES) else f"Hospital {anomaly.client_id}"
                    if anomaly.is_anomalous:
                        session.security_events.append({
                            "timestamp": datetime.now(timezone.utc).isoformat(),
                            "type": "anomalous_update",
                            **a_dict,
                        })
                        logger.warning(
                            f"ANOMALY: Client {anomaly.client_id} "
                            f"(norm={anomaly.update_norm:.4f}, score={anomaly.anomaly_score:.2f})"
                        )
                    # Attach anomaly info to client metrics
                    for cm in round_client_metrics:
                        if cm["client_id"] == anomaly.client_id:
                            cm["anomaly_score"] = anomaly.anomaly_score
                            cm["is_anomalous"] = anomaly.is_anomalous

            # Filter out severely anomalous clients from aggregation
            if config.anomaly_detection:
                filtered = {
                    cid: upd for cid, upd in round_updates.items()
                    if not any(
                        e.get("client_id") == cid and e.get("anomaly_score", 0) > 3.0
                        for e in session.security_events
                        if e.get("round_num") == round_num
                    )
                }
                if not filtered:
                    filtered = round_updates  # fallback: use all
            else:
                filtered = round_updates

            # Aggregate
            agg_input = [
                (filtered[cid], clients[cid].get_num_samples())
                for cid in filtered
            ]

            sec_agg_meta = {}
            if config.secure_aggregation:
                new_global_params, sec_agg_meta = simulate_secure_aggregation(agg_input)
            else:
                if config.strategy == "fedprox":
                    new_global_params = fedprox_aggregate(agg_input)
                else:
                    new_global_params = fedavg_aggregate(agg_input)

            # new_global_params IS the new global model (weighted avg of full client params)
            global_params = new_global_params
            global_model.set_parameters(global_params)

            # Evaluate global model (in executor to keep event loop free)
            global_metrics = await loop.run_in_executor(
                None, lambda: global_trainer.evaluate(X_val, y_val)
            )

            round_record = {
                "round_num": round_num,
                "global_accuracy": global_metrics.get("accuracy"),
                "global_loss": global_metrics.get("loss"),
                "global_f1": global_metrics.get("f1"),
                "global_precision": global_metrics.get("precision"),
                "global_recall": global_metrics.get("recall"),
                "global_roc_auc": global_metrics.get("roc_auc"),
                "global_confusion_matrix": global_metrics.get("confusion_matrix"),
                "n_clients_participated": len(filtered),
                "secure_aggregation_meta": sec_agg_meta,
                "timestamp": datetime.now(timezone.utc).isoformat(),
            }

            session.round_metrics.append(round_record)
            session.client_metrics.extend(round_client_metrics)
            session._notify({"event": "round_complete", "round": round_num, "metrics": round_record})
            logger.info(
                f"  Round {round_num} complete: "
                f"acc={global_metrics.get('accuracy', 0):.4f}, "
                f"loss={global_metrics.get('loss', 0):.4f}"
            )

            # Yield to event loop
            await asyncio.sleep(0)

        # Final test evaluation
        if session.status == "training":
            test_metrics = global_trainer.evaluate(X_test, y_test)
            session.round_metrics.append({
                "type": "final_test",
                "test_accuracy": test_metrics.get("accuracy"),
                "test_loss": test_metrics.get("loss"),
                "test_f1": test_metrics.get("f1"),
                "test_precision": test_metrics.get("precision"),
                "test_recall": test_metrics.get("recall"),
                "test_roc_auc": test_metrics.get("roc_auc"),
                "test_confusion_matrix": test_metrics.get("confusion_matrix"),
            })

        # Save model
        self._save_model(global_model, f"tabular_{session.session_id}.pt")

    async def _run_image_training(
        self, session: TrainingSession,
        dp_config: DifferentialPrivacyConfig,
        anomaly_detector: AnomalyDetector,
        update_validator: UpdateValidator,
    ):
        config = session.config
        import copy
        loop = asyncio.get_event_loop()

        session._notify({"event": "loading_dataset", "dataset": "image"})
        xray_loader = XRayDataLoader()
        if not xray_loader.is_available():
            raise FileNotFoundError(
                "Chest X-Ray dataset not found. Place in data/chest_xray/"
            )

        # Load full train dataset and split across clients
        full_train_ds = xray_loader.get_dataset("train")
        val_ds = xray_loader.get_dataset("val")
        test_ds = xray_loader.get_dataset("test")

        splitter = ImageClientSplit(full_train_ds, n_clients=config.num_clients, strategy=config.partition_strategy)

        from torch.utils.data import DataLoader, Subset
        import numpy as np

        # Initialize global model (LightweightCNN — fast on CPU)
        global_model = create_image_model()
        self._global_image_model = global_model
        global_params = global_model.get_parameters()
        update_validator.set_reference_shapes(global_params)

        val_loader = DataLoader(val_ds, batch_size=config.batch_size, shuffle=False, num_workers=0)
        test_loader = DataLoader(test_ds, batch_size=min(config.batch_size, 32), shuffle=False, num_workers=0)

        # MAX_SAMPLES_PER_CLIENT: limit per-round data for fast CPU training
        # Each client uses at most 200 images per round (realistic FL scenario)
        MAX_SAMPLES_PER_CLIENT = 200

        # Create clients with subsampled data
        clients = []
        rng = np.random.default_rng(42)
        for i in range(config.num_clients):
            is_malicious = config.simulate_malicious and (i == config.malicious_client_id)
            client = FederatedClient(
                client_id=i,
                hospital_name=settings.HOSPITAL_NAMES[i] if i < len(settings.HOSPITAL_NAMES) else f"Hospital {i}",
                dataset_type="image",
                dp_config=dp_config,
                use_fedprox=(config.strategy == "fedprox"),
                fedprox_mu=config.fedprox_mu,
                is_malicious=is_malicious,
            )
            client_ds = splitter.get_client_dataset(i)
            # Subsample for fast training
            n = len(client_ds)
            n_use = min(MAX_SAMPLES_PER_CLIENT, n)
            sub_idx = rng.choice(n, size=n_use, replace=False).tolist()
            client_sub_ds = Subset(client_ds, sub_idx)
            c_train_loader = DataLoader(client_sub_ds, batch_size=min(config.batch_size, 32), shuffle=True, num_workers=0)
            client.set_image_loaders(c_train_loader, val_loader)
            client.set_global_model(copy.deepcopy(global_model))
            clients.append(client)
            logger.info(f"  Image client {i}: {n_use}/{n} samples")

        global_trainer = XRayTrainer(global_model)
        session.status = "training"
        loop = asyncio.get_event_loop()

        for round_num in range(1, config.num_rounds + 1):
            if session._stop_requested:
                session.status = "stopped"
                break

            session.current_round = round_num
            session._notify({"event": "round_start", "round": round_num})

            round_updates = {}
            round_client_metrics = []

            for client in clients:
                session._notify({"event": "client_training", "round": round_num, "client_id": client.client_id})
                client.set_global_model(copy.deepcopy(global_model))

                def _train_image_client(c=client):
                    return c.train_round(
                        global_params=global_params,
                        round_num=round_num,
                        local_epochs=config.local_epochs,
                        learning_rate=config.learning_rate,
                        batch_size=config.batch_size,
                    )

                update, metrics = await loop.run_in_executor(None, _train_image_client)

                val_result = update_validator.validate(update, client.client_id)
                metrics["update_valid"] = val_result.valid
                if val_result.valid:
                    round_updates[client.client_id] = update
                round_client_metrics.append(metrics)

            if config.anomaly_detection and round_updates:
                anomalies = anomaly_detector.detect_round_anomalies(round_updates, round_num)
                for anomaly in anomalies:
                    if anomaly.is_anomalous:
                        session.security_events.append({
                            "timestamp": datetime.now(timezone.utc).isoformat(),
                            "type": "anomalous_update",
                            **anomaly.to_dict(),
                        })

            agg_input = [(round_updates[cid], clients[cid].get_num_samples()) for cid in round_updates]
            if config.secure_aggregation:
                new_global_params, _ = simulate_secure_aggregation(agg_input)
            else:
                new_global_params = fedavg_aggregate(agg_input)

            global_params = new_global_params
            global_model.set_parameters(global_params)

            global_metrics = await loop.run_in_executor(
                None, lambda: global_trainer.evaluate(val_loader)
            )

            round_record = {
                "round_num": round_num,
                "global_accuracy": global_metrics.get("accuracy"),
                "global_loss": global_metrics.get("loss"),
                "global_f1": global_metrics.get("f1"),
                "timestamp": datetime.now(timezone.utc).isoformat(),
            }
            session.round_metrics.append(round_record)
            session.client_metrics.extend(round_client_metrics)
            session._notify({"event": "round_complete", "round": round_num, "metrics": round_record})
            await asyncio.sleep(0)

        # Final test evaluation
        if session.status == "training":
            test_metrics = await loop.run_in_executor(
                None, lambda: global_trainer.evaluate(test_loader)
            )
            session.round_metrics.append({
                "type": "final_test",
                "test_accuracy": test_metrics.get("accuracy"),
                "test_loss": test_metrics.get("loss"),
                "test_f1": test_metrics.get("f1"),
                "test_precision": test_metrics.get("precision"),
                "test_recall": test_metrics.get("recall"),
            })

        self._save_model(global_model, f"image_{session.session_id}.pt")

    def _save_model(self, model, filename: str):
        import torch
        try:
            save_path = settings.MODEL_DIR / filename
            settings.MODEL_DIR.mkdir(parents=True, exist_ok=True)
            torch.save(model.state_dict(), save_path)
            logger.info(f"Model saved: {save_path}")
        except Exception as e:
            logger.warning(f"Model save failed: {e}")

    async def _persist_session(self, session: TrainingSession):
        """Save compact session summary to MongoDB for persistence across restarts."""
        try:
            from app.database import get_db
            db = get_db()
            doc = {
                "session_id": session.session_id,
                "status": session.status,
                "dataset_type": session.config.dataset_type,
                "strategy": session.config.strategy,
                "num_rounds": session.config.num_rounds,
                "num_clients": session.config.num_clients,
                "dp_enabled": session.config.dp_enabled,
                "secure_aggregation": session.config.secure_aggregation,
                "start_time": session.start_time,
                "end_time": session.end_time,
                "error": session.error,
                # Store only essential metrics to keep doc size manageable
                "round_metrics": session.round_metrics,
                "client_metrics": session.client_metrics,
                "security_events": session.security_events,
                "total_rounds": session.config.num_rounds,
            }
            await db.training_sessions.replace_one(
                {"session_id": session.session_id}, doc, upsert=True
            )
            logger.info(f"Session {session.session_id} persisted to MongoDB")
        except Exception as e:
            logger.warning(f"Session persistence failed (non-fatal): {e}")

    async def load_sessions_from_db(self):
        """Restore completed sessions from MongoDB on startup."""
        try:
            from app.database import get_db
            db = get_db()
            cursor = db.training_sessions.find(
                {"status": {"$in": ["completed", "failed"]}},
                sort=[("end_time", -1)],
                limit=20
            )
            docs = await cursor.to_list(length=20)
            count = 0
            for doc in docs:
                sid = doc.get("session_id")
                if sid and sid not in self.active_sessions:
                    # Reconstruct a minimal TrainingSession
                    config = TrainingConfig(
                        session_id=sid,
                        dataset_type=doc.get("dataset_type", "tabular"),
                        strategy=doc.get("strategy", "fedavg"),
                        num_rounds=doc.get("num_rounds", 10),
                        num_clients=doc.get("num_clients", 3),
                        dp_enabled=doc.get("dp_enabled", False),
                        secure_aggregation=doc.get("secure_aggregation", True),
                    )
                    restored = TrainingSession(config)
                    restored.status = doc.get("status", "completed")
                    restored.start_time = doc.get("start_time")
                    restored.end_time = doc.get("end_time")
                    restored.error = doc.get("error")
                    restored.round_metrics = doc.get("round_metrics", [])
                    restored.client_metrics = doc.get("client_metrics", [])
                    restored.security_events = doc.get("security_events", [])
                    restored.current_round = doc.get("num_rounds", 0)
                    self.active_sessions[sid] = restored
                    count += 1
            if count:
                logger.info(f"Restored {count} training sessions from MongoDB")
        except Exception as e:
            logger.warning(f"Session restore failed (non-fatal): {e}")


# Global server instance
_federated_server = FederatedServer()


def get_federated_server() -> FederatedServer:
    return _federated_server
