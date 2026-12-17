"""
MedFed Experiment: Federated Learning With vs Without Differential Privacy
Run: python experiments/dp_comparison.py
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

    for dp_enabled in [False, True]:
        label = "with_dp" if dp_enabled else "without_dp"
        print(f"\nRunning {label}...")
        config = TrainingConfig(
            dataset_type="tabular", strategy="fedavg",
            num_clients=3, num_rounds=5, local_epochs=2, batch_size=32,
            learning_rate=0.001, dp_enabled=dp_enabled,
            dp_noise_multiplier=1.0, dp_max_grad_norm=1.0, dp_delta=1e-5,
            secure_aggregation=False, anomaly_detection=False,
        )
        session = await server.start_training(config)
        while session.status not in ("completed", "failed", "stopped"):
            await asyncio.sleep(2)

        rounds = [r for r in session.round_metrics if "global_accuracy" in r]
        final = rounds[-1] if rounds else {}
        results[label] = {
            "dp_enabled": dp_enabled,
            "final_accuracy": final.get("global_accuracy"),
            "final_loss": final.get("global_loss"),
            "final_f1": final.get("global_f1"),
        }
        print(f"{label}: acc={final.get('global_accuracy', 0):.4f}")

    print("\nDP COMPARISON:")
    print(json.dumps(results, indent=2))

    output = Path(__file__).parent.parent / "results" / "dp_comparison.json"
    output.parent.mkdir(exist_ok=True)
    output.write_text(json.dumps(results, indent=2))
    print(f"Results saved to {output}")


if __name__ == "__main__":
    asyncio.run(main())
