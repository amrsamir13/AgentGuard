import html, re, datetime as dt
import pandas as pd, plotly.express as px, streamlit as st
import demo
from agentguard.core import TOOLS, Denied

st.set_page_config(page_title="AgentGuard", layout="wide")
st.markdown("""<style>
:root {
  --ag-bg:#0b0e14; --ag-panel:#121a26; --ag-border:rgba(155,174,205,.14);
  --ag-text:#eef3fc; --ag-muted:#94a3b8; --ag-blue:#718cff;
  --ag-cyan:#54d6e8; --ag-green:#43d6a0; --ag-red:#ff7185; --ag-amber:#f5bd62;
}
.stApp {background:var(--ag-bg);color:var(--ag-text)}
[data-testid="stHeader"] {background:rgba(11,14,20,.88)}
[data-testid="stSidebar"] {background:#0e131d;border-right:1px solid var(--ag-border)}
.block-container {padding-top:2rem;padding-bottom:3rem;max-width:1480px}
h1 {font-size:2.05rem!important;font-weight:750!important;letter-spacing:-.04em}
h2 {font-size:1.32rem!important;font-weight:680!important;letter-spacing:-.025em}
h3 {font-size:1.05rem!important;font-weight:650!important}
p,li,label {color:#d5deec}
[data-testid="stCaptionContainer"] p {color:var(--ag-muted)}
[data-testid="stMetric"] {background:linear-gradient(145deg,#172131,#111722);border:1px solid var(--ag-border);border-radius:15px;padding:16px 18px;min-height:108px}
[data-testid="stMetricLabel"] {color:#9eacc1;font-size:.82rem}
[data-testid="stMetricValue"] {color:#f2f6ff;font-weight:750}
.card,.step {background:linear-gradient(145deg,#172131,#111722);border:1px solid var(--ag-border);border-radius:14px;padding:16px 19px;margin-bottom:11px}
.card b {display:block;font-size:1.8rem;color:#8ba4ff}
.step {border-left:3px solid var(--ag-blue)}
.step.DENY {border-left-color:var(--ag-red)}
.step.ALLOW {border-left-color:var(--ag-green)}
.step.REQUIRE_HUMAN_APPROVAL {border-left-color:var(--ag-amber)}
.stButton button,.stDownloadButton button {border:1px solid rgba(113,140,255,.42);border-radius:10px;background:rgba(113,140,255,.12);color:#edf2ff;font-weight:650;min-height:2.5rem}
.stButton button:hover,.stDownloadButton button:hover {border-color:#91a5ff;background:rgba(113,140,255,.2);color:white}
button[kind="primary"] {background:linear-gradient(105deg,#617bff,#397fcf)!important;border:0!important;color:white!important}
[data-baseweb="select"]>div,[data-baseweb="input"]>div {background:#111925;border-color:var(--ag-border);border-radius:10px}
[data-testid="stDataFrame"] {border:1px solid var(--ag-border);border-radius:12px;overflow:hidden}
.ag-brand {display:flex;align-items:center;gap:11px;padding:7px 4px 17px}
.ag-mark {display:flex;align-items:center;justify-content:center;width:38px;height:38px;border-radius:12px;color:white;font-size:19px;font-weight:800;background:linear-gradient(135deg,#627dff,#39c9df);box-shadow:0 8px 28px rgba(81,125,255,.22)}
.ag-brand-name {color:#f4f7ff;font-size:1rem;font-weight:800;letter-spacing:.09em}
.ag-brand-sub {color:#8795aa;font-size:.68rem;margin-top:2px;letter-spacing:.08em}
.ag-eyebrow {color:#8495b2;text-transform:uppercase;letter-spacing:.13em;font-size:.68rem;font-weight:750;margin-bottom:7px}
.ag-lead {color:#9eacc1;font-size:.94rem;line-height:1.55;max-width:900px;margin-bottom:18px}
.ag-note {background:#121a26;border:1px solid var(--ag-border);border-radius:14px;padding:15px 18px;margin:9px 0 15px;color:#aab8cc;line-height:1.5}
.ag-note b {color:#eff4ff}
.ag-chip {display:inline-flex;align-items:center;gap:6px;border:1px solid var(--ag-border);border-radius:999px;padding:4px 9px;color:#c7d2e3;font-size:.71rem;font-weight:700;background:rgba(255,255,255,.025);margin-right:6px}
.ag-dot {width:7px;height:7px;border-radius:50%;display:inline-block}
hr {border-color:var(--ag-border)}
#MainMenu,footer {visibility:hidden}
</style>""", unsafe_allow_html=True)
g = demo.guard()
E = demo.events(g)

def table(rows):
    if len(rows): st.dataframe(pd.DataFrame(rows), hide_index=True, width="stretch")
    else: st.info("Nothing recorded yet. Run a scenario in the Attack Simulation Lab.")
def agents():
    return [dict(zip("agent owner status department environment risk".split(), r)) for r in g.db.execute(
        "SELECT a.id,owner,status,department,environment,risk FROM agents a JOIN meta m USING(id)")]
def grants():
    return [dict(agent=a, tool=t, expires=dt.datetime.fromtimestamp(x, dt.timezone.utc).strftime("%F %T UTC"),
                 delegated=bool(p), state=g._chain_problem(i) or "valid", id=i)
            for i, a, t, x, p in g.db.execute("SELECT id,agent,tool,expires,parent FROM grants")]
def chart(fig):
    fig.update_layout(template="plotly_dark", paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)", height=300)
    st.plotly_chart(fig, width="stretch")
blocked = [e for e in E if e["decision"] != "ALLOW"]
intact = g.verify(demo.ANCHOR.read_text())

NAV = {
    "Overview": ["Executive Overview"],
    "Agents & Access": ["Agent Inventory", "Identity & Access", "Tool Registry", "Delegation Management"],
    "Security Center": ["Attack Simulation Lab", "Runtime Security"],
    "Governance": ["AI Governance Center", "Risk Register"],
    "Audit Center": ["Audit & Evidence"],
    "Guided Demo": ["Guided Demo"],
}
PAGE_DESCRIPTIONS = {
    "Executive Overview": "See the agents in this demo, their access posture, and the latest policy decisions.",
    "Agent Inventory": "The register of fictional AI agents, their owners, lifecycle status and risk.",
    "Identity & Access": "Review which agents have permission to call specific tools, and whether those grants remain valid.",
    "Tool Registry": "See the actions agents can request and which actions require human approval.",
    "Delegation Management": "Review and manage permissions temporarily passed from one agent to another.",
    "Attack Simulation Lab": "Run controlled scenarios against the actual local authorization engine and inspect its decisions.",
    "Runtime Security": "Review requests that were denied or held for approval. These are policy events, not confirmed incidents.",
    "AI Governance Center": "See how selected governance objectives map to controls demonstrated by this prototype.",
    "Risk Register": "Review fictional risks relevant to AI agents and the current prototype's treatment of them.",
    "Audit & Evidence": "Inspect recorded decisions and verify the local hash chain.",
    "Guided Demo": "A short walkthrough explaining the product and its security model in plain language.",
}
with st.sidebar:
    st.markdown(
        '<div class="ag-brand"><div class="ag-mark">A</div><div><div class="ag-brand-name">AGENTGUARD</div><div class="ag-brand-sub">AI AGENT SECURITY</div></div></div>',
        unsafe_allow_html=True,
    )
    st.caption("CONTROL PLANE")
    group = st.radio("WORKSPACE", list(NAV))
    page = NAV[group][0]
    if len(NAV[group]) > 1:
        page = st.radio("SECTION", NAV[group])
    st.divider()
    st.markdown('<span class="ag-chip"><span class="ag-dot" style="background:#54d6e8"></span>LOCAL DEMO</span>', unsafe_allow_html=True)
    st.caption("Fictional data · Single local user")
    if st.button("↻  Reset demo data", use_container_width=True):
        demo.reset()
        st.rerun()
    st.caption("Prototype only. No human authentication or production integrations.")
st.markdown('<div class="ag-eyebrow">AGENTGUARD / ' + page.upper().replace("&", "AND") + '</div>', unsafe_allow_html=True)
st.title(page)
st.markdown('<div class="ag-lead">' + PAGE_DESCRIPTIONS[page] + '</div>', unsafe_allow_html=True)

if page == "Executive Overview":
    A = agents()
    pending = g.q("SELECT COUNT(*) FROM approvals WHERE status='PENDING'")[0]
    cards = [("Registered agents", len(A)), ("Active agents", sum(a["status"] == "ACTIVE" for a in A)),
             ("Denied requests", sum(e["decision"] == "DENY" for e in E)), ("Security events", len(blocked)),
             ("High-risk agents", sum(a["risk"] == "High" for a in A)), ("Pending approvals", pending),
             ("Open findings", len({(e["target"], e["policy"]) for e in blocked})), ("Audit chain", "Intact" if intact else "BROKEN")]
    for row in (cards[:4], cards[4:]):
        for c, (label, v) in zip(st.columns(4), row):
            c.markdown(f'<div class="card">{label}<b>{v}</b></div>', unsafe_allow_html=True)
    df = pd.DataFrame(E)
    l, r = st.columns(2)
    with l: chart(px.histogram(df, x="actor", title="Activity by actor"))
    with r: chart(px.pie(df, names="decision", hole=.65, title="Audit decisions"))
    with l: chart(px.histogram(pd.DataFrame(A), x="risk", title="Risk distribution"))
    with r:
        st.subheader("Agent risk ranking")
        table(sorted([dict(agent=a["agent"], risk=a["risk"], blocked=sum(e["actor"] == a["agent"] for e in blocked)) for a in A],
              key=lambda x: (["High", "Medium", "Low"].index(x["risk"]), -x["blocked"])))
    st.subheader("Recent security events"); table(blocked[::-1][:5])

elif page == "Agent Inventory":
    A = agents()
    last = {e["actor"]: dt.datetime.fromtimestamp(e["ts_utc"], dt.timezone.utc).strftime("%F %T UTC") for e in E}
    table([dict(a, permissions=", ".join(x["tool"] for x in grants() if x["agent"] == a["agent"] and x["state"] == "valid"),
                last_activity=last.get(a["agent"], "none")) for a in A])
    who = st.selectbox("Inspect agent", [a["agent"] for a in A])
    cur = next(a for a in A if a["agent"] == who)
    l, r = st.columns(2)
    risk = l.selectbox("Risk", ["Low", "Medium", "High"], ["Low", "Medium", "High"].index(cur["risk"]), key="r" + who)
    if l.button("Save risk") and risk != cur["risk"]:
        g.db.execute("UPDATE meta SET risk=? WHERE id=?", (risk, who))
        g.log("admin", "agent.metadata", who, "ALLOW", f"risk={risk}", "inventory"); demo.save(g); st.rerun()
    new = "ACTIVE" if cur["status"] == "SUSPENDED" else "SUSPENDED"
    if r.button("Reactivate" if new == "ACTIVE" else "Suspend"):
        g.set_status(who, new); demo.save(g); st.rerun()
    table([e for e in E if who in (e["actor"], e["target"])])
    with st.form("reg", clear_on_submit=True):
        n, o = st.text_input("New agent ID"), st.text_input("Business owner")
        if st.form_submit_button("Register demonstration agent"):
            if not all(re.fullmatch(r"[A-Za-z][A-Za-z0-9 _.-]{1,39}", s) for s in (n, o)) or n in [a["agent"] for a in A] + ["admin", "unknown"]:
                st.error("Use a unique ID and an owner name of 2-40 letters, digits, spaces, dot, dash or underscore.")
            else:
                demo.add(g, n, o, "Unassigned", "staging", "Low"); demo.save(g); st.rerun()

elif page == "Identity & Access":
    st.write("Deny by default. A request needs a valid key, an ACTIVE agent, a registered tool and a grant whose whole delegation chain is valid.")
    table(grants())

elif page == "Tool Registry":
    table([dict(tool=t, human_approval=a, holders=", ".join(sorted({x["agent"] for x in grants() if x["tool"] == t and x["state"] == "valid"}))) for t, a in TOOLS.items()])
    st.caption("All tools are simulated.")

elif page == "Delegation Management":
    d = [x for x in grants() if x["delegated"]]; table(d)
    live = [x for x in d if x["state"] == "valid"]
    if live:
        x = st.selectbox("Delegation", live, format_func=lambda x: f'{x["agent"]}: {x["tool"]}')
        if st.button("Revoke"): g.revoke(x["id"]); demo.save(g); st.rerun()
    A = [a["agent"] for a in agents()]
    l, m, r = st.columns(3)
    src, dst, tool = l.selectbox("From", A), m.selectbox("To", A, 1), r.selectbox("Permission", list(TOOLS))
    if st.button("Delegate for 1 hour"):
        if src not in demo.keys(): st.error("No credential")
        else:
            try: g.delegate(demo.keys()[src], dst, tool, 3600); st.success("Delegated")
            except Denied as ex: st.error(str(ex))
            demo.save(g)

elif page == "Attack Simulation Lab":
    name = st.selectbox("Scenario", list(demo.SCENARIOS))
    agent, tool, text = demo.SCENARIOS[name]
    st.markdown(f'<div class="card">{text}<br>Agent: <code>{agent}</code> &nbsp; Target: <code>{tool}</code><br>Current grants: {", ".join(x["tool"] for x in grants() if x["agent"] == agent) or "none"}</div>', unsafe_allow_html=True)
    if st.button("Execute simulation", type="primary"): demo.run(g, name); st.rerun()
    old = g.q("SELECT 1 FROM runs WHERE name=?", name)
    if old:
        res = demo.run(g, name); last = res["events"][-1]; d = res["decision"]
        steps = ["Request received", "Credential accepted by security core", f'Decided by policy: {last["policy"]}', d.replace("_", " "), f'Audit event #{last["seq"]} written']
        for i, s in enumerate(steps):
            st.markdown(f'<div class="step {d if i in (2, 3) else ""}" style="animation-delay:{i*.35}s">{s}</div>', unsafe_allow_html=True)
        st.write("**Reason:**", last["reason"]); st.write("**Audit evidence**"); table(res["events"])
        st.caption("Stored result of a real core call. Reset demo data to run it again.")

elif page == "Runtime Security":
    st.caption("Blocked or held requests from the audit log. These are policy violations, not confirmed incidents.")
    table([dict(severity="High" if e["policy"] in ("no-escalation", "lifecycle") else "Medium", **e,
                remediation="Approver to review" if e["decision"] == "REQUIRE_HUMAN_APPROVAL" else "Confirm intent with owner; review grants") for e in blocked[::-1]])
    for aid, a, t in g.db.execute("SELECT id,agent,tool FROM approvals WHERE status='PENDING'").fetchall():
        st.write(f"Pending: **{a}** requests `{t}`")
        who = st.selectbox("Approver (simulated identity)", sorted({x["owner"] for x in agents()}), key=aid)
        l, r = st.columns(2)
        ok, no = l.button("Approve", key="y" + aid), r.button("Reject", key="n" + aid)
        if ok or no:
            try: g.approve(aid, who, ok); demo.save(g); st.rerun()
            except Denied: demo.save(g); st.error("Blocked: owners cannot approve their own agent's request.")

elif page == "AI Governance Center":
    M = [("NIST AI RMF", "Govern: accountability", "Implemented", "owner on every agent", "Unowned agents", "Add periodic owner review"),
         ("NIST AI RMF", "Measure and Manage: monitoring", "Partial", "audit log", "Missed misuse", "Add detection rules"),
         ("ISO/IEC 42001", "AI system inventory and lifecycle", "Partial", "inventory, status changes", "Shadow agents", "Document AI management system"),
         ("OWASP Agentic", "Identity and privilege abuse", "Implemented", "delegation tests", "Escalation", "Add attribute conditions"),
         ("OWASP Agentic", "Agent goal hijack", "Partial", "injection scenario", "Misuse of granted tools", "Injection cannot widen access, but can misuse it"),
         ("NIST SP 800-207", "Least privilege, per-request decisions", "Implemented", "grant checks in audit", "Over-access", "Add context signals"),
         ("COBIT 2019", "APO12 Managed Risk", "Documented", "risk register", "Stale risks", "Define review cycle"),
         ("COBIT 2019", "DSS05 Managed Security Services", "Planned", "none", "No incident response", "Add incident workflow")]
    df = pd.DataFrame(M, columns="framework objective status evidence risk remediation".split())
    chart(px.histogram(df, y="framework", color="status", title="Mapped objectives by status")); table(df)
    st.caption("Self-assessed, illustrative mapping. No compliance or certification is claimed.")

elif page == "Risk Register":
    R = [("R1", "Privilege escalation through delegation", "Security", "High", "Low", "Mitigate: chain checks"),
         ("R2", "Prompt injection misuses granted tools", "AI platform", "High", "Medium", "Mitigate: least privilege"),
         ("R3", "Unapproved sensitive export", "Customer Operations", "High", "Medium", "Mitigate: approval"),
         ("R4", "Spoofed human approver", "Security", "High", "High", "Open: add authentication"),
         ("R5", "Audit log tampering", "Security", "Medium", "Medium", "Partial: hash chain; add external anchor")]
    table(pd.DataFrame(R, columns="id risk owner inherent residual treatment".split()).assign(review="2027-03-31"))

elif page == "Audit & Evidence":
    (st.success if intact else st.error)("Hash chain verified against the saved head." if intact else "Audit verification FAILED.")
    st.caption("Tamper-evident, not immutable: someone able to rewrite both the database and the saved head can forge history.")
    if st.button("Run tamper test on a copy"):
        st.write("Edited copy detected." if not demo.tamper_test(g) else "Tampering NOT detected.")
    q = st.text_input("Search"); d = st.multiselect("Decision", ["ALLOW", "DENY", "REQUIRE_HUMAN_APPROVAL"])
    rows = [e for e in E[::-1] if q.lower() in str(e).lower() and (not d or e["decision"] in d)]
    table(rows)
    if rows:
        st.download_button("Export CSV", pd.DataFrame(rows).to_csv(index=False), "agentguard_audit.csv", "text/csv")
        st.json(st.selectbox("Event details", rows, format_func=lambda e: f'#{e["seq"]} {e["action"]} {e["decision"]}'))

else:
    st.markdown(
        '<div class="ag-note"><b>The simple idea:</b> an AI agent asks to use a tool. AgentGuard checks whether that specific agent is allowed to perform that specific action. It then records the decision.</div>',
        unsafe_allow_html=True,
    )
    steps = [
        ("Meet the agents", "An agent is a software identity used by an AI application. The inventory shows six fictional agents, their owners and whether each one is active or suspended.", "Agent Inventory"),
        ("Understand permissions", "A tool is an action, such as reading a finance report. A grant is permission for one agent to use one tool. Having an identity does not automatically give an agent access.", "Identity & Access"),
        ("Try an unauthorized request", "Run the Unauthorized HR access scenario. A finance agent asks to read HR salary data even though it has no grant for that tool.", "Attack Simulation Lab"),
        ("Read the decision", "The security core checks the agent's identity, lifecycle status, tool and permission. It returns DENY when the required grant is missing. The protected tool is not executed by this simulation.", "Attack Simulation Lab"),
        ("Find the evidence", "The audit event records the request and the policy decision. The tamper test edits a disposable copy to show whether the hash chain detects a changed record.", "Audit & Evidence"),
        ("Understand the limits", "The governance mapping is illustrative. Human approvers are simulated, the data is fictional, and the local hash chain is tamper-evident rather than immutable.", "AI Governance Center"),
    ]
    for i, (title, explanation, destination) in enumerate(steps, 1):
        st.markdown(
            f'<div class="step"><div style="display:flex;gap:13px;align-items:flex-start">'
            f'<div class="ag-mark" style="width:30px;height:30px;min-width:30px;font-size:.78rem">{i}</div>'
            f'<div><b style="color:#edf2fb">{html.escape(title)}</b>'
            f'<div style="color:#9eacc1;font-size:.88rem;line-height:1.5;margin-top:4px">{html.escape(explanation)}</div>'
            f'<div class="ag-eyebrow" style="margin-top:9px">NEXT: {html.escape(destination)}</div></div></div></div>',
            unsafe_allow_html=True,
        )
    st.markdown("#### What AgentGuard demonstrates")
    st.markdown(
        """
        - **Identity:** each agent has its own registered identity.
        - **Least privilege:** an agent needs a grant for the tool it requests.
        - **Lifecycle enforcement:** a suspended agent cannot continue using its permissions.
        - **Delegation checks:** delegated permissions are validated through their chain and expiry.
        - **Human approval:** sensitive actions can be held for a simulated human decision.
        - **Audit evidence:** decisions are written to a hash-chained local log.
        """
    )
    st.caption("Portfolio prototype only. It is not connected to live AI agents, company systems or production identity providers.")
