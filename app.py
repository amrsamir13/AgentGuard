import html, re, datetime as dt
import pandas as pd, plotly.express as px, streamlit as st
import demo
from agentguard.core import TOOLS, Denied

st.set_page_config(page_title="AgentGuard", layout="wide")
st.markdown("""<style>
.block-container{padding-top:2.5rem}
.card,.step{background:#131c2e;border:1px solid #22304a;border-radius:10px;padding:14px 18px;margin-bottom:10px}
.card b{display:block;font-size:1.8rem;color:#67d8ef}
.step{border-left:4px solid #22b8cf;animation:in .5s both}
.DENY{border-left-color:#f06a6a}.REQUIRE_HUMAN_APPROVAL{border-left-color:#e8b04b}.ALLOW{border-left-color:#3ecf8e}
@keyframes in{from{opacity:0;transform:translateY(8px)}}
.stButton button{border:1px solid #22b8cf;border-radius:8px}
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

PAGES = ["Executive Overview", "Agent Inventory", "Identity & Access", "Tool Registry", "Delegation Management",
         "Attack Simulation Lab", "Runtime Security", "AI Governance Center", "Risk Register", "Audit & Evidence", "Guided Demo"]
st.sidebar.markdown("## AGENTGUARD\nAI Agent Security & Governance Control Plane")
page = st.sidebar.radio("Navigation", PAGES, label_visibility="collapsed")
if st.sidebar.button("Reset demo data"):
    demo.reset(); st.rerun()
st.sidebar.caption("Fictional data. Local prototype: no user authentication.")
st.title(page)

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
    for i, (t, d) in enumerate([
        ("Meet the enterprise (30s)", "Agent Inventory: six agents, owners, risk, one already suspended."),
        ("Identity and permissions (30s)", "Identity & Access and Tool Registry: deny by default."),
        ("Unauthorized access (60s)", "Attack Simulation Lab: run Unauthorized HR access."),
        ("The decision (30s)", "Walk the timeline and reason: the tool never executed."),
        ("Evidence (45s)", "Audit & Evidence: open the event, run the tamper test."),
        ("Governance (45s)", "Governance Center and Risk Register: say what is not implemented.")], 1):
        st.markdown(f'<div class="step"><b>{i}. {t}</b><br>{d}</div>', unsafe_allow_html=True)
