# AgentGuard
AI Agent Security & Governance Control Plane: a local portfolio demo, not production software.

## Run
    pip install -r requirements.txt
    streamlit run app.py
Tests: `python -m unittest -v`. The 3-5 minute script is on the Guided Demo page.

## Architecture
```mermaid
flowchart LR
  UI[Streamlit app.py] --> S[demo.py: seed and scenarios] --> C[agentguard/core.py]
  UI --> C --> DB[(SQLite + hash-chained audit)]
```
## Limits
No human authentication (approver identity is simulated). Demo agent keys are stored in plaintext in demo_keys.json.
All tools and data are fictional. Audit log is tamper-evident, not immutable. Governance mappings are self-assessed.
No ABAC or OPA. Single local user.
The expired-delegation event carries the simulated timestamp (+61 s).
Not included: PDF export, screenshots.
