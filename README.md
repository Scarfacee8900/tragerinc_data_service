# Tragerinc Customer Service API (v1.0.0)
**Enterprise Data Orchestration Layer for Energy Analytics**

## 🚀 High-Performance "Not Legacy" Architecture
This API serves as the core data engine for Tragerinc Energy. It is designed to handle large-scale CSV datasets with sub-second response times using modern Python concurrency patterns.

### Key Engineering Highlights:
- **Parallel Startup Orchestration**: Uses `ThreadPoolExecutor` and `ExitStack` to concurrently load multiple CSV data sources, eliminating sequential I/O bottlenecks during system boot.
- **Zero-Tolerance Initialization**: A hardened startup routine that defaults to empty DataFrames if source files are corrupted, ensuring the service remains alive under failure modes.
- **Asynchronous Thread Offloading**: Utilizes `run_in_threadpool` to offload CPU-intensive Pandas operations (filtering, sorting, and masking) away from the main ASGI event loop, maintaining high API responsiveness.
- **Vectorized Data Masking**: Implements high-speed Pandas masking for ticket status filtering (Open/Closed) and `idxmax` for efficient temporal lookups.
- **Serialization Resilience**: Integrated `clean_df` utility that sanitizes Pandas NaNs into JSON-compliant `None` types, preventing Pydantic validation failures during data transmission.

## 🛠 Tech Stack
- **API Framework**: FastAPI (Asynchronous REST)
- **Data Engine**: Pandas (Vectorized Transformations)
- **Concurrency**: Starlette Concurrency & Concurrent Futures
- **Data Validation**: Pydantic v2 (Strict Schema Enforcement)

## 📡 Core Endpoints


| Category | Endpoint | Method | Description |
| :--- | :--- | :--- | :--- |
| **System** | / | GET | Service health check with time-aware greetings. |
| **Profiles** | /customers | GET | Retrieves all sanitized customer records. |
| **Profiles** | /customer/{id} | GET | Optimized single-record lookup. |
| **Energy** | /energy_usage/{id} | GET | Historical consumption records (Sorted Newest-First). |
| **Energy** | /most_recent_energy_usage/{id} | GET | O(1) lookup for the latest billing record. |
| **Tickets** | /support_tickets_open/{id} | GET | Filtered list of unresolved service tickets. |

## 🧪 Testing with PowerShell

### 1. Check Energy Analytics
`powershell
Invoke-RestMethod -Uri "http://localhost:8000/most_recent_energy_usage/CUST001"
`

### 2. Verify Open Tickets (Vectorized Masking)
`powershell
Invoke-RestMethod -Uri "http://localhost:8000/support_tickets_open/CUST001"
`

## ⚙️ Launch Instructions
1. **Activate Environment**: .\myenv1\Scripts\Activate
2. **Install Core Engine**: pip install fastapi pandas uvicorn numpy
3. **Start Service**: uvicorn main:app --reload --port 8000

---
*Built with a focus on maximum efficiency and zero-tolerance reliability.*
