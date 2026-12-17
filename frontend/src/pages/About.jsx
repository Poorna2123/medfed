import { Shield, RefreshCw, Lock, Brain, AlertTriangle, Users, Database } from 'lucide-react'

const Section = ({ title, children }) => (
  <div className="glass-card p-6">
    <h2 className="text-lg font-bold text-slate-100 mb-3">{title}</h2>
    <div className="text-sm text-slate-400 leading-relaxed space-y-2">{children}</div>
  </div>
)

export default function About() {
  return (
    <div className="animate-fade-in space-y-6 max-w-4xl">
      {/* Header */}
      <div>
        <h1 className="text-4xl font-black text-gradient mb-2">MedFed</h1>
        <p className="text-lg text-slate-300 font-semibold">Privacy-Preserving Federated Learning for Secure Collaborative Healthcare AI</p>
        <p className="text-slate-400 mt-2">Simulated Federated Healthcare Environment — For Educational and Research Purposes Only</p>
      </div>

      <Section title="What is Federated Learning?">
        <p>
          Federated Learning (FL) is a machine learning approach where a model is trained across multiple decentralized
          devices or servers holding local data samples, without exchanging the raw data itself.
          Instead of sending private data to a central server, each participant trains a model locally and
          only shares model updates (gradients or parameters) with an aggregation server.
        </p>
        <p>
          The central server aggregates these updates using algorithms like <strong className="text-primary-300">FedAvg</strong> or
          <strong className="text-primary-300"> FedProx</strong> to produce an improved global model, which is then redistributed
          to all participants for the next round.
        </p>
      </Section>

      <Section title="Why Healthcare Data Privacy Matters">
        <p>
          Electronic Health Records (EHR), medical imaging, and clinical data contain highly sensitive personal information.
          Regulations such as HIPAA (USA) and GDPR (EU) impose strict requirements on how patient data can be shared.
          Traditional centralized machine learning requires pooling data — a significant privacy and regulatory barrier.
        </p>
        <p>
          Federated learning allows institutions to collaboratively train AI models without ever sharing raw patient data,
          enabling larger and more diverse training datasets while maintaining patient privacy.
        </p>
      </Section>

      <Section title="How MedFed Works">
        <ol className="list-decimal list-inside space-y-2">
          <li>Each simulated hospital holds a private partition of the training dataset.</li>
          <li>The global model is distributed to all hospital clients.</li>
          <li>Each client trains locally for a fixed number of epochs.</li>
          <li>Local updates are protected with Differential Privacy noise injection.</li>
          <li>Updates are validated and checked for anomalies before aggregation.</li>
          <li>Secure Aggregation (simulated) prevents the server from seeing individual updates.</li>
          <li>FedAvg or FedProx aggregates the updates into a new global model.</li>
          <li>The improved global model is redistributed for the next round.</li>
        </ol>
      </Section>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-5">
        <Section title="🔐 Differential Privacy">
          <p>
            Differential Privacy (DP) adds carefully calibrated random noise to model updates before they leave the
            client. This provides a mathematical privacy guarantee that the updates cannot be used to reconstruct
            individual training samples.
          </p>
          <p>
            MedFed uses a Gaussian mechanism with configurable noise multiplier σ and clipping threshold C.
            The privacy cost is tracked as an (ε, δ)-DP guarantee, where smaller ε means stronger privacy.
          </p>
        </Section>

        <Section title="🛡 Secure Aggregation">
          <p>
            Secure Aggregation (SecAgg) prevents the server from learning individual client model updates.
            Clients exchange pairwise cancelling random masks, so the server can only see the sum of updates —
            not any individual contribution.
          </p>
          <p>
            MedFed implements an <strong className="text-amber-400">academic simulation</strong> of this protocol
            to demonstrate the concept. Production deployments would use cryptographic SecAgg protocols.
          </p>
        </Section>

        <Section title="⚖ FedAvg">
          <p>
            Federated Averaging (McMahan et al., 2017) is the standard FL aggregation algorithm.
            The server computes a weighted average of client model parameters, where each client's
            weight is proportional to its dataset size.
          </p>
        </Section>

        <Section title="⚖ FedProx">
          <p>
            Federated Proximal (Li et al., 2020) adds a proximal term to each client's local objective function.
            This term penalizes local models that deviate too far from the global model, reducing client drift
            in heterogeneous (non-IID) federated settings.
          </p>
        </Section>
      </div>

      <Section title="Simulated Hospitals">
        <p>
          MedFed uses <strong className="text-amber-400">simulated hospital clients</strong> that are Python processes
          holding data partitions of public Kaggle datasets. These do not represent real hospitals.
          The simulation demonstrates the federated learning protocol in a controlled academic environment.
        </p>
        <p>
          Each hospital partition is created using Dirichlet distribution (non-IID) to simulate realistic
          heterogeneous data distributions across institutions.
        </p>
      </Section>

      <Section title="Dataset Limitations">
        <div className="bg-amber-950/30 border border-amber-900/40 rounded-xl p-3">
          <p className="text-amber-300 font-semibold mb-1">Important Notice</p>
          <ul className="list-disc list-inside space-y-1">
            <li>The Diabetes 130-US Hospitals dataset (Kaggle) and the Chest X-Ray dataset (Kaggle) are <strong>separate datasets from different sources</strong>.</li>
            <li>They do <strong>not</strong> contain verified patient-level linkage.</li>
            <li>They are treated as <strong>separate federated experiments</strong> (Experiment 1 and Experiment 2).</li>
            <li>Do not combine these datasets at the patient level.</li>
          </ul>
        </div>
      </Section>

      <Section title="System Limitations">
        <ul className="list-disc list-inside space-y-1">
          <li>This is an <strong>academic prototype</strong> — not a production healthcare system.</li>
          <li>Secure aggregation is simulated, not cryptographically secure.</li>
          <li>Privacy accounting is approximate (simplified RDP).</li>
          <li>All hospitals run in a single process (simulation).</li>
          <li>No real patient data is used.</li>
          <li>Model predictions are <strong>not medical diagnoses</strong>.</li>
        </ul>
      </Section>

      <div className="glass-card p-5 border-primary-900/40 bg-primary-950/20">
        <p className="text-sm text-primary-300 font-semibold mb-1">Academic Disclaimer</p>
        <p className="text-xs text-slate-400">
          MedFed is an academic prototype using public datasets and simulated healthcare clients.
          It is not connected to real hospitals and does not provide medical diagnosis.
          All predictions are for educational and research purposes only and should not be used
          for clinical decision-making. For Educational and Research Purposes Only.
        </p>
      </div>
    </div>
  )
}
