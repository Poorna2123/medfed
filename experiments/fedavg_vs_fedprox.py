"""
MedFed Experiment: FedAvg vs FedProx
Runs both strategies and compares final metrics.
Run: python experiments/fedavg_vs_fedprox.py
"""
import sys
import json
import asyncio
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "backend"))

from app.config import settings
from app.federated.server import FederatedServer, TrainingConfig
from app.logging_config import setup_logging

setup_logging()


async def main():
    server = FederatedServer()
    results = {}

    for strategy in ["fedavg", "fedprox"]:
        print(f"\n{'='*50}")
        print(f"Running {strategy.upper()} ...")
        config = TrainingConfig(
            dataset_type="tabular",
            strategy=strategy,
            num_clients=3,
            num_rounds=5,
            local_epochs=2,
            batch_size=32,
            learning_rate=0.001,
            dp_enabled=False,
            secure_aggregation=False,
            anomaly_detection=False,
        )
        session = await server.start_training(config)
        # Wait for completion
        while session.status not in ("completed", "failed", "stopped"):
            await asyncio.sleep(2)

        rounds = [r for r in session.round_metrics if "global_accuracy" in r]
        final = rounds[-1] if rounds else {}
        results[strategy] = {
            "final_accuracy": final.get("global_accuracy"),
            "final_loss": final.get("global_loss"),
            "final_f1": final.get("global_f1"),
            "rounds": len(rounds),
            "status": session.status,
        }
        print(f"{strategy}: acc={final.get('global_accuracy', 0):.4f}, loss={final.get('global_loss', 0):.4f}")

    print("\n" + "="*50)
    print("COMPARISON RESULTS")
    print(json.dumps(results, indent=2))

    output = Path(__file__).parent.parent / "results" / "fedavg_vs_fedprox.json"
    output.parent.mkdir(exist_ok=True)
    output.write_text(json.dumps(results, indent=2))
    print(f"\nResults saved to {output}")


if __name__ == "__main__":
    asyncio.run(main())
