"""
MedFed Experiment: Normal vs Simulated Malicious Client
Run: python experiments/malicious_client.py
"""
import sys
import json
import asyncio
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "backend"))

from app.federated.server import FederatedServer, TrainingConfig
from app.logging_config import setup_logging

setup_logging()


async def main():
    server = FederatedServer()
    results = {}

    for malicious in [False, True]:
        label = "malicious" if malicious else "normal"
        print(f"\nRunning {label} clients...")
        config = TrainingConfig(
            dataset_type="tabular", strategy="fedavg",
            num_clients=3, num_rounds=5, local_epochs=2, batch_size=32,
            learning_rate=0.001, dp_enabled=True, secure_aggregation=True,
            anomaly_detection=True, simulate_malicious=malicious, malicious_client_id=2,
        )
        session = await server.start_training(config)
        while session.status not in ("completed", "failed", "stopped"):
            await asyncio.sleep(2)

        rounds = [r for r in session.round_metrics if "global_accuracy" in r]
        final = rounds[-1] if rounds else {}
        security_events = session.security_events
        results[label] = {
            "simulate_malicious": malicious,
            "final_accuracy": final.get("global_accuracy"),
            "security_events": len(security_events),
            "suspicious_clients": list(set(e.get("client_id") for e in security_events)),
        }
        print(f"{label}: acc={final.get('global_accuracy', 0):.4f}, events={len(security_events)}")

    print("\nMALICIOUS CLIENT EXPERIMENT:")
    print(json.dumps(results, indent=2))

    output = Path(__file__).parent.parent / "results" / "malicious_client.json"
    output.parent.mkdir(exist_ok=True)
    output.write_text(json.dumps(results, indent=2))


if __name__ == "__main__":
    asyncio.run(main())
