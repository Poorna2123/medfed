<<<<<<< HEAD
# MedFed

## Privacy-Preserving Federated Learning for Secure Collaborative Healthcare AI

> **"Secure Healthcare AI Without Sharing Patient Data"**

> ⚠ **MedFed is an academic prototype using public datasets and simulated healthcare clients. It is not connected to real hospitals and does not provide medical diagnosis.**

---

## Project Overview

MedFed is a complete web-based academic platform that demonstrates how multiple simulated healthcare institutions can collaboratively train AI models using **Federated Learning** — without directly sharing raw patient data.

The platform implements:
- Federated Learning (FedAvg + FedProx)
- Differential Privacy (Gaussian mechanism)
- Secure Aggregation (simulation)
- Anomaly/Malicious Client Detection
- JWT Authentication + Role-Based Access Control
- Healthcare prediction (diabetes readmission, chest X-ray classification)
- Real-time training dashboard with WebSocket updates
- Reproducible experiments

---

## Problem Statement

Healthcare AI requires large, diverse datasets. But patient data is sensitive and regulated (HIPAA, GDPR). Traditional centralized ML requires pooling data — creating privacy risks. Federated Learning solves this by keeping data local and only sharing protected model updates.

---

## Architecture

```
                    MedFed Web Dashboard
                           │
                    React Frontend (Vite)
                           │
                    FastAPI Backend
                     /         \
              Auth/RBAC       API Layer
                     \         /
              Federated Learning Server
                           │
            ┌──────────────┼──────────────┐
            │              │              │
      Hospital Alpha   Hospital Beta  Hospital Gamma
      Local Dataset    Local Dataset  Local Dataset
      Local Training   Local Training Local Training
            │              │              │
            └──────────────┼──────────────┘
                           │
                Differential Privacy (client-side)
                           │
                  Update Validation
                           │
                 Anomaly Detection
                           │
              Secure Aggregation (simulated)
                           │
                  FedAvg / FedProx
                           │
                    Global Model
                           │
          ┌────────────────┼────────────────┐
      Prediction      Performance       Security
      Interface        Analytics        Dashboard
```

---

## Features

| Feature | Status |
|---------|--------|
| Federated Learning (FedAvg) | ✅ |
| Federated Learning (FedProx) | ✅ |
| Differential Privacy | ✅ |
| Secure Aggregation (Simulation) | ✅ |
| Anomaly/Malicious Client Detection | ✅ |
| JWT Authentication | ✅ |
| Role-Based Access Control | ✅ |
| Diabetes Readmission Prediction | ✅ |
| Chest X-Ray Classification | ✅ |
| Real-Time Training Dashboard | ✅ |
| WebSocket Live Updates | ✅ |
| Experiment Management | ✅ |
| Audit Logging | ✅ |
| MongoDB Persistence | ✅ |

---

## Datasets

### Dataset 1 — Diabetes 130-US Hospitals (Experiment 1)
- **Source:** https://www.kaggle.com/datasets/brandao/diabetes
- **Type:** Structured / Tabular
- **Task:** Readmission prediction (<30 days)
- **Place at:** `data/diabetes/diabetic_data.csv`

### Dataset 2 — Chest X-Ray Pneumonia (Experiment 2)
- **Source:** https://www.kaggle.com/datasets/paultimothymooney/chest-xray-pneumonia
- **Type:** Medical Image (JPEG)
- **Task:** Normal vs Pneumonia classification
- **Place at:** `data/chest_xray/train/NORMAL/`, `data/chest_xray/train/PNEUMONIA/`, etc.

> ⚠ **These datasets are from different sources and do not contain verified patient-level linkage. They are treated as separate federated experiments.**

---

## Technology Stack

| Layer | Technology |
|-------|-----------|
| Frontend | React 18, Vite, Tailwind CSS, Recharts, Lucide React |
| Backend | Python 3.10+, FastAPI, Uvicorn, Pydantic v2 |
| ML | PyTorch, Scikit-learn, Pandas, NumPy |
| Federated Learning | Flower (flwr), FedAvg, FedProx |
| Privacy | Opacus (optional), Manual Gaussian DP |
| Image Model | ResNet18 Transfer Learning (ImageNet) |
| Database | MongoDB (Motor async driver) |
| Auth | JWT, bcrypt/passlib |
| Real-time | WebSocket |

---

## Installation (Windows)

### Prerequisites
- Python 3.10+
- Node.js 18+
- MongoDB Community Server
- Git

### 1. Clone / Setup
```powershell
cd C:\Users\poorn\OneDrive\Desktop\medfed
```

### 2. Backend Setup
```powershell
cd backend
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
```

### 3. Configure Environment
```powershell
Copy-Item .env.example .env
# Edit .env and set your values
notepad .env
```

### 4. Start MongoDB
```powershell
# Start MongoDB service (if installed as service)
Start-Service MongoDB

# Or run manually
mongod --dbpath C:\data\db
```

### 5. Start Backend
```powershell
cd backend
venv\Scripts\activate
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

### 6. Frontend Setup
```powershell
cd frontend
npm install
npm run dev
```

The app will be at: http://localhost:5173
API docs at: http://localhost:8000/docs

---

## Dataset Placement

```
data/
├── diabetes/
│   └── diabetic_data.csv          ← Download from Kaggle
└── chest_xray/
    ├── train/
    │   ├── NORMAL/
    │   └── PNEUMONIA/
    ├── val/
    │   ├── NORMAL/
    │   └── PNEUMONIA/
    └── test/
        ├── NORMAL/
        └── PNEUMONIA/
```

---

## Demo Accounts

| Role | Email | Password |
|------|-------|----------|
| Admin | admin@medfed.ai | MedFed@Admin2024 |
| Researcher | researcher@medfed.ai | MedFed@Research2024 |
| Hospital Client | hospital@medfed.ai | MedFed@Hospital2024 |

> Change these in production via environment variables: `ADMIN_PASSWORD`, `RESEARCHER_PASSWORD`, `HOSPITAL_PASSWORD`

---

## Federated Training

1. Log in as Researcher or Admin
2. Navigate to **FL Training**
3. Select dataset (Diabetes or Chest X-Ray)
4. Select algorithm (FedAvg or FedProx)
5. Configure rounds, clients, epochs
6. Toggle Differential Privacy, Secure Aggregation, Anomaly Detection
7. Click **Start Federated Training**
8. Monitor real-time progress

---

## Running Experiments

```powershell
cd backend
venv\Scripts\activate

# FedAvg vs FedProx
python ..\experiments\fedavg_vs_fedprox.py

# Differential Privacy comparison
python ..\experiments\dp_comparison.py

# Malicious client detection
python ..\experiments\malicious_client.py
```

Results saved to `results/`

---

## Running Tests

```powershell
cd backend
venv\Scripts\activate
pytest tests/ -v
```

---

## API Documentation

Interactive docs: http://localhost:8000/docs

Key endpoints:
```
POST /api/auth/login          - Login
POST /api/auth/register       - Register
GET  /api/auth/me             - Current user

GET  /api/dashboard/summary   - Dashboard stats
GET  /api/dashboard/metrics   - Training metrics

GET  /api/hospitals           - List hospitals
GET  /api/datasets            - Dataset info

POST /api/training/start      - Start federated training
GET  /api/training/status     - Training status
POST /api/training/stop       - Stop training
WS   /api/training/ws/{id}    - Live WebSocket updates

POST /api/predict/tabular     - Diabetes prediction
POST /api/predict/xray        - X-ray classification

GET  /api/security/summary    - Security status
GET  /api/security/events     - Security events

GET  /api/analytics/performance    - Performance metrics
GET  /api/analytics/comparison     - FedAvg vs FedProx

POST /api/experiments/run     - Run experiment
GET  /api/experiments         - List experiments

GET  /api/audit/logs          - Audit logs (researcher+)
GET  /api/admin/overview      - Admin overview (admin only)
```

---

## Security Architecture

- JWT tokens (HS256, configurable expiry)
- bcrypt password hashing
- RBAC with three roles: Admin, Researcher, Hospital Client
- Backend enforces authorization on every endpoint
- All sensitive routes require authentication
- Audit logging for all significant events

---

## Privacy Architecture

```
LOCAL PATIENT DATA
        ↓
  LOCAL TRAINING
        ↓
  DP NOISE INJECTION (Gaussian mechanism)
        ↓
  UPDATE VALIDATION
        ↓
  ANOMALY DETECTION
        ↓
  SECURE AGGREGATION (simulated masking)
        ↓
     GLOBAL MODEL
```

**Raw patient data NEVER leaves the simulated hospital environment.**

---

## Limitations

1. Secure aggregation is simulated, not cryptographically secure
2. Privacy accounting uses simplified approximation (not full RDP)
3. All hospitals run in a single Python process (simulation)
4. Opacus integration is optional — manual DP is the default
5. No real patient data is used
6. Model predictions are not medical diagnoses

---

## Future Scope

- MIMIC-IV, MIMIC-CXR multimodal datasets
- Transformer architectures for clinical text
- Homomorphic encryption
- Secure Multi-Party Computation (SMPC)
- Blockchain audit trail
- Kubernetes deployment
- SHAP explainability
- Real-world cross-silo FL
- More sophisticated attack detection (model inversion, gradient leakage)

---

## Disclaimer

MedFed provides AI-generated predictions for educational and research purposes only.
These predictions are **not medical diagnoses** and should not be used for clinical decision-making.

**For Educational and Research Purposes Only.**
=======
# medfed
MedFed is a privacy-preserving healthcare AI system that enables multiple simulated hospitals to collaboratively train AI models without sharing raw patient data. It uses Federated Learning, Differential Privacy, Secure Aggregation and anomaly detection for diabetes prediction and chest X-ray classification, with dashboard for monitoring training.
>>>>>>> 02e34ef8417611d367bb798006746b1db4524826
