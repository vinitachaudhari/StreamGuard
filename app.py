"""StreamGuard monitoring console.  Launch:  streamlit run app.py
Local demonstration of API-resilience and monitoring concepts - NOT a production observability service."""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "src"))

import pandas as pd  # noqa: E402
import plotly.express as px  # noqa: E402
import streamlit as st  # noqa: E402

from streamguard import analytics  # noqa: E402
from streamguard.ingest import run_ingestion  # noqa: E402
from streamguard.store import Store  # noqa: E402
from streamguard.utils import load_config  # noqa: E402

st.set_page_config(page_title="StreamGuard", page_icon="🛡️", layout="wide")
INK, GREEN, AMBER, RED, BLUE = "#0F172A", "#16A34A", "#D97706", "#DC2626", "#2563EB"
STATUS_COLORS = {"success": GREEN, "degraded": AMBER, "failed": RED, "partial": AMBER}
st.markdown(f"""<style>
.block-container {{padding-top:1.2rem; max-width:1300px}}
.card {{background:{INK};color:#E2E8F0;border-radius:10px;padding:14px 18px}}
.card .l {{font-size:.7rem;letter-spacing:.08em;text-transform:uppercase;color:#94A3B8}}
.card .v {{font-size:1.6rem;font-weight:700}}
.pill {{display:inline-block;padding:2px 10px;border-radius:999px;font-size:.78rem;font-weight:600;color:#fff}}
</style>""", unsafe_allow_html=True)


def card(col, label, value, sub=""):
    col.markdown(f'<div class="card"><div class="l">{label}</div><div class="v">{value}</div>'
                 f'<div class="l">{sub}</div></div>', unsafe_allow_html=True)


def pill(status: str) -> str:
    color = {"healthy": GREEN, "success": GREEN, "degraded": AMBER, "partial": AMBER,
             "failing": RED, "failed": RED}.get(status, "#64748B")
    return f'<span class="pill" style="background:{color}">{status}</span>'


store = Store()
cfg = load_config()

if store.run_count() == 0:
    st.info("No run history yet. Executing 5 SIMULATED ingestion runs (offline, seeds 1-5) to populate the console...")
    with st.spinner("Running simulated ingestion..."):
        for s in range(1, 6):
            run_ingestion(store, cfg, seed=s)
    st.success("Seed history created from real simulated runs. Reload the page if tables look empty.")

st.sidebar.markdown("## 🛡️ StreamGuard\nAPI reliability console")
page = st.sidebar.radio("Section", ["Live Demo", "Source Health", "Ingestion Runs", "Data Quality", "Failure Investigation"])
st.sidebar.caption("Offline simulation mode is the default. All data is synthetic; failures are scripted, "
                   "not real outages.")

runs, srun = store.table("runs", "ORDER BY started_at"), store.table("source_runs")
attempts, rejects = store.table("attempts"), store.table("rejects")

if page == "Live Demo":
    st.title("Live Demo")
    st.caption("Triggers a real ingestion run against simulated sources with scripted failure scenarios. "
               "Retries, timeouts and backoff are genuinely executed (sleep is scaled down for speed).")
    c1, c2, c3 = st.columns([1, 1, 2])
    seed = c1.number_input("Seed (controls intermittent failures)", min_value=0, max_value=10_000, value=int(store.run_count()) + 1)
    live = c2.checkbox("Also call live public API (USGS, needs internet)", value=False)
    if c3.button("▶ Run ingestion now", type="primary"):
        with st.spinner("Ingesting 8 sources concurrently (max 4 workers)..."):
            r = run_ingestion(store, cfg, seed=int(seed), include_live=live)
        st.session_state["last"] = r
    r = st.session_state.get("last")
    if r is None:
        st.info("Press **Run ingestion now** to execute a run and inspect each source.")
    else:
        k = st.columns(5)
        card(k[0], "Run status", r["status"].upper()); card(k[1], "New records", r["records_new"])
        card(k[2], "Duplicates skipped", r["records_duplicate"]); card(k[3], "Rejected", r["records_rejected"])
        card(k[4], "Peak concurrency", r["max_concurrency"], f"{r['elapsed_s']}s wall time")
        if r["status"] != "success":
            st.warning("Some sources failed or degraded. The run continued and stored everything it safely could.")
        st.subheader("Per-source outcome vs. documented expectation")
        for s in r["results"]:
            with st.expander(f"{s.source} — {s.status} — {len(s.attempts)} attempt(s)"):
                st.markdown(pill(s.status), unsafe_allow_html=True)
                st.write(f"**Expected:** {s.expected}")
                st.write(f"**Result:** {s.failure_reason or 'ok'}  ·  valid {len(s.valid)} · rejected {len(s.rejects)} · "
                         f"simulated elapsed {s.simulated_elapsed_s}s")
                st.dataframe(pd.DataFrame([a.__dict__ for a in s.attempts]), hide_index=True, use_container_width=True)

elif page == "Source Health":
    st.title("Source Health")
    h = analytics.source_health(srun)
    if h.empty:
        st.info("No data yet - run an ingestion on the Live Demo page.")
    else:
        k = st.columns(4)
        card(k[0], "Sources", len(h)); card(k[1], "Healthy", int((h.health == "healthy").sum()))
        card(k[2], "Degraded", int((h.health == "degraded").sum())); card(k[3], "Failing", int((h.health == "failing").sum()))
        st.write("")
        for _, row in h.iterrows():
            a, b, c, d = st.columns([2, 1, 1, 4])
            a.markdown(f"**{row.source}**"); b.markdown(pill(row.health), unsafe_allow_html=True)
            c.write(f"{row.success_rate}% ok"); d.caption(row.last_failure or "no failures on last run")
        st.plotly_chart(px.bar(h, x="source", y="success_rate", color="health", title="Success rate by source (all stored runs)",
                               color_discrete_map={"healthy": GREEN, "degraded": AMBER, "failing": RED}), use_container_width=True)
        st.dataframe(h, hide_index=True, use_container_width=True)

elif page == "Ingestion Runs":
    st.title("Ingestion Runs")
    if runs.empty:
        st.info("No runs recorded.")
    else:
        k = st.columns(4)
        card(k[0], "Runs", len(runs)); card(k[1], "Fully successful", int((runs.status == "success").sum()))
        card(k[2], "Records stored", int(store.table("records").shape[0])); card(k[3], "Avg wall time", f"{runs.elapsed_s.mean():.2f}s")
        ft = analytics.failure_trend(srun)
        st.plotly_chart(px.bar(ft, x="started_at", y="sources", color="status", title="Sources by outcome per run",
                               color_discrete_map=STATUS_COLORS), use_container_width=True)
        st.plotly_chart(px.line(analytics.retry_trend(srun), x="started_at", y="retries", markers=True, title="Retries per run"),
                        use_container_width=True)
        sel = st.selectbox("Drill into a run", runs.run_id.tolist()[::-1])
        st.dataframe(srun[srun.run_id == sel].drop(columns=["run_id", "expected"]), hide_index=True, use_container_width=True)
        st.dataframe(runs, hide_index=True, use_container_width=True)
        st.download_button("Download run history (CSV)", runs.to_csv(index=False).encode(), "runs.csv", "text/csv")
        st.download_button("Download normalized records (CSV)", store.table("records").to_csv(index=False).encode(),
                           "records.csv", "text/csv")

elif page == "Data Quality":
    st.title("Data Quality")
    dq, reasons = analytics.data_quality(srun, rejects)
    if dq.empty:
        st.info("No data yet.")
    else:
        st.plotly_chart(px.bar(dq, x="source", y=["valid", "rejected", "duplicates_skipped"], barmode="stack",
                               title="Records by validation outcome"), use_container_width=True)
        st.dataframe(dq, hide_index=True, use_container_width=True)
        st.subheader("Why records were rejected")
        st.dataframe(reasons, hide_index=True, use_container_width=True)
        src = st.selectbox("Sample rejected records from", ["(all)"] + sorted(rejects.source.unique().tolist()))
        view = rejects if src == "(all)" else rejects[rejects.source == src]
        st.dataframe(view.head(200), hide_index=True, use_container_width=True)

else:
    st.title("Failure Investigation")
    q = st.text_input("Search errors (source, type, message)")
    f1, f2 = st.columns(2)
    src = f1.selectbox("Source", [""] + sorted(srun.source.unique().tolist()) if not srun.empty else [""])
    kinds = f2.multiselect("Kind", ["attempt_failure", "rejected_record"], default=["attempt_failure", "rejected_record"])
    log = analytics.error_log(attempts, rejects, q, src, kinds)
    st.caption(f"{len(log):,} matching entries (credentials are redacted before storage)")
    if log.empty:
        st.success("No matching errors.")
    else:
        st.plotly_chart(px.histogram(log, x="type", color="source", title="Errors by type"), use_container_width=True)
        st.dataframe(log, hide_index=True, use_container_width=True)
        st.download_button("Download error log (CSV)", log.to_csv(index=False).encode(), "error_log.csv", "text/csv")
