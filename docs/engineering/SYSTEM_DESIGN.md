# System design

```mermaid
flowchart LR
    R[React translator] --> A[FastAPI]
    A --> T[Translation provider adapters]
    A --> D[(Application database)]
    R --> Q[Authenticated optional quality estimate]
    Q --> M[Checksum-pinned structural artifact]
    P[Offline research CLI] --> B[Aggregate benchmark JSON]
    B --> L[React Research Lab]
```

The research CLI runs outside the serving image. The QE API is opt-in and loads an approved JSON structural artifact lazily. Research checkpoints stay outside the API. Routing replay runs offline. Health, authorization, application persistence and provider behavior retain their existing APIs. Advanced GPU inference would need validated artifacts, an independent load test, bounded worker queues and a rollback drill.

SARR is a research-only path from prepared groups through base learners, fusion, calibration and cutoff selection. Its publisher validates evidence scope and common classical artifact identity before writing the static sandbox bundle. The browser consumes that bundle independently of live provider availability. Recorded routing is independent of the authenticated structural inference endpoint.
