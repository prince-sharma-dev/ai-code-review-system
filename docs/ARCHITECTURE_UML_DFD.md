# Architecture, Data-Flow Diagrams & UML Workflow Models

## 1. Level-1 Data-Flow Diagram (DFD)

```mermaid
flowchart TD
    User([Developer / Student]) -->|Credentials| Auth[1.0 Auth Service]
    Auth -->|Session Token| User
    User -->|Code + Language| Val[2.0 Input Validator]
    Val -->|Normalized Code| Static[3.0 Static AST Analyzer]
    Static -->|Issues + Score| AI[4.0 AI Advisor]
    AI -->|Enriched Report| Store[(5.0 SQLite History DB)]
    AI -->|Severity + Recommendations| User
    Store -->|Past Reviews| User
```

## 2. UML Review State Model

```mermaid
stateDiagram-v2
    [*] --> Submitted
    Submitted --> ValidationFailed: Empty / Unsupported Lang
    ValidationFailed --> [*]
    Submitted --> Validated: Schema & Size OK
    Validated --> StaticAnalyzed: AST / Heuristic Pass
    StaticAnalyzed --> AIEnriched: Recommendations Generated
    AIEnriched --> Persisted: Saved to SQLite
    Persisted --> [*]
```
