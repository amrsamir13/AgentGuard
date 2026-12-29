# AgentGuard

**AI Agent Security & Governance Control Plane** — a local portfolio prototype demonstrating authorization and governance controls around fictional AI agents.

> This is a learning/demo project, not production security software. It does not connect to real enterprise agents, tools, identity providers or company data.

## What it demonstrates

- Agent identities, ownership and lifecycle status.
- Per-agent tool permissions and deny-by-default authorization.
- Delegation with expiry and revocation.
- Tool authorization decisions: `ALLOW`, `DENY` and `REQUIRE_HUMAN_APPROVAL`.
- Runtime policy-event review and simulated human approvals.
- Hash-chained local audit evidence.
- Illustrative mappings to NIST AI RMF, ISO/IEC 42001, OWASP Agentic guidance, NIST SP 800-207 and COBIT 2019.

## Run locally

The original demo bundle is currently stored in the repository as `agentguard-demo.zip`. Extract it, then run the complete project inside the extracted `agentguard/` directory:

```bash
unzip -o agentguard-demo.zip
cp app.py agentguard/app.py
cd agentguard
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

The `cp` step puts the redesigned root-level interface into the extracted project folder, where the demo module and security-core package live. Open the local Streamlit URL printed in the terminal. In GitHub Codespaces, open the forwarded port shown for Streamlit (normally 8501).

Run the test suite from the extracted project directory:

```bash
python -m unittest discover -v
```

## Project structure in the demo bundle

```text
agentguard/
├── app.py                 # Streamlit interface
├── demo.py                # Fictional data and scenario setup
├── agentguard/
│   └── core.py            # Authorization engine and audit chain
├── tests/
│   ├── test_core.py
│   └── test_demo.py
├── docs/
│   └── ARCHITECTURE.md
└── requirements.txt
```

## How a request is evaluated

1. An agent requests a registered tool.
2. The core checks its credential, lifecycle status, tool registration and permission/delegation chain.
3. The core returns an authorization decision.
4. The event is written to the local audit log.

The interface is a view over the existing core. It must not be treated as the security boundary itself.

## Known limitations

- Human approver identity is simulated; there is no human authentication.
- Demo agent keys are stored in plaintext in `demo_keys.json`.
- All agents, owners, tools and records are fictional.
- The audit chain is tamper-evident, not immutable. A person able to rewrite both the database and saved head could forge history.
- Prompt injection is not eliminated. The authorization boundary can prevent an unauthorized tool action, but an agent may still misuse tools it legitimately has.
- Framework mappings are illustrative self-assessments, not compliance claims or certification.
- This is a single-user local prototype without production deployment, external identity integration or enterprise monitoring.

## Architecture

```mermaid
flowchart LR
  UI[Streamlit UI] --> D[Demo scenarios and data]
  D --> C[Authorization core]
  C --> DB[(SQLite audit log)]
  C --> DEC[Allow / Deny / Human approval]
```

## Development note

The `ui-redesign` branch refreshes the Streamlit navigation, visual language and plain-language explanations. The complete source bundle still needs to be expanded into the repository root before the repository itself is a self-contained clone-and-run project.
