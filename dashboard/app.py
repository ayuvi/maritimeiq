"""MaritimeIQ operational intelligence dashboard."""

import os

import httpx
import pandas as pd
import plotly.express as px
import streamlit as st


API_URL = os.getenv(
    "MARITIMEIQ_API_URL",
    "http://127.0.0.1:8002"
).rstrip("/")


st.set_page_config(
    page_title="MaritimeIQ",
    page_icon="⚓",
    layout="wide",
)


st.markdown("""
<style>
.block-container {
    padding-top: 1.5rem;
    padding-bottom: 2rem;
}
[data-testid="stMetric"] {
    border: 1px solid rgba(128,128,128,.25);
    border-radius: 12px;
    padding: 16px;
}
</style>
""", unsafe_allow_html=True)


def api_get(endpoint):

    response = httpx.get(
        API_URL + endpoint,
        timeout=30
    )

    response.raise_for_status()

    return response.json()


def rupiah(value):
    return "Rp" + f"{value:,.0f}".replace(",", ".")


with st.sidebar:

    st.title("⚓ MaritimeIQ")

    st.caption(
        "Maritime Operations Intelligence"
    )

    st.divider()

    st.markdown("**Arunika Maritim Group**")

    st.caption("Shipping · Terminal · Logistics")

    if st.button(
        "Refresh dashboard",
        width="stretch"
    ):
        st.rerun()

    st.divider()

    st.caption("Environment: Synthetic data")
    st.caption("Version: 1.1.0")


st.title("Maritime Executive Intelligence")

st.caption(
    "Integrated analytics, operational risk "
    "monitoring and AI-powered insights."
)


try:

    data = api_get("/dashboard")

    status = api_get("/status")

    alerts = api_get("/alerts/operasional")

    published_id = data["publication"]["run_id"]

    if not (
        published_id == status["published_run_id"]
        == alerts["published_run_id"]
    ):
        st.warning(
            "Data snapshot changed during refresh. "
            "Please refresh again."
        )
        st.stop()

except Exception:

    st.error(
        "MaritimeIQ backend is unavailable. "
        "Please check the FastAPI server."
    )

    st.stop()


st.caption(
    f"Data snapshot: {status['data_per']} WIB"
)


if status["using_last_known_good"]:

    st.warning(
        "Latest pipeline failed. "
        "Displaying the previous validated snapshot."
    )

elif status["latest_pipeline_status"] == "success":

    st.success("Trusted data snapshot available")

else:

    st.warning("Latest pipeline status unknown")


overview, risk, assistant, reliability = st.tabs([
    "Executive Overview",
    "Risk Monitoring",
    "AI Assistant",
    "Data Reliability",
])


with overview:

    st.subheader("Key Operational Indicators")

    c1, c2, c3, c4 = st.columns(4)

    c1.metric(
        "Unique Containers",
        data["containers"]["total_containers"]
    )

    c2.metric(
        "Alerted Containers",
        data["risks"]["alerted_containers"]
    )

    c3.metric(
        "Estimated D&D Cost",
        rupiah(data["risks"]["estimated_cost_rp"])
    )

    on_time = data["voyage"]["on_time_percent"]

    c4.metric(
        "Voyage Punctuality",
        f"{on_time:.2f}%"
        if on_time is not None else "N/A"
    )

    st.divider()

    st.subheader("Executive Risk Summary")

    overdue_records = sum(
        int(row["risk_records"])
        for row in data["risk_breakdown"]
        if row["status"] == "lewat free time"
    )

    near_expiry = max(
        0,
        int(alerts["total_alerts"]) - overdue_records
    )

    total_voyages = int(data["voyage"]["total_voyages"])
    on_time_voyages = int(data["voyage"]["on_time"])
    delayed_voyages = total_voyages - on_time_voyages

    summary_1, summary_2, summary_3, summary_4 = st.columns(4)

    summary_1.metric(
        "Container Volume (TEU)",
        data["containers"]["total_teu"]
    )

    summary_2.metric(
        "Near Free Time (0-2 days)",
        near_expiry
    )

    summary_3.metric(
        "Overdue Risk Records",
        overdue_records
    )

    summary_4.metric(
        "Delayed Voyages",
        f"{delayed_voyages} / {total_voyages}"
    )

    st.caption(
        "Risk counts refer to validated operational records. "
        "Financial estimates are synthetic, not actual invoices."
    )

    st.subheader("Management Priorities")

    coo, cfo, ceo = st.columns(3)

    with coo:
        st.markdown("**COO — Operational Risk**")

        if overdue_records:
            st.warning(
                f"Prioritize {overdue_records} overdue risk records "
                f"and monitor {near_expiry} near-expiry records."
            )
        else:
            st.success("No overdue risk records detected.")

    with cfo:
        st.markdown("**CFO — Financial Exposure**")
        st.info(
            f"Review estimated D&D exposure of "
            f"{rupiah(data['risks']['estimated_cost_rp'])}."
        )

    with ceo:
        st.markdown("**CEO — Service Performance**")

        if total_voyages:
            st.info(
                f"{on_time_voyages} of {total_voyages} voyages "
                f"are on time or early. "
                f"Review {delayed_voyages} delayed voyages."
            )
        else:
            st.info("No voyage performance records available.")

    st.divider()

    left, right = st.columns(2)

    with left:

        st.subheader("Terminal Discharge")

        terminal = pd.DataFrame(data["terminal"])

        fig = px.bar(
            terminal,
            x="terminal",
            y="total_boxes",
            text_auto=True,
            hover_data=["total_teu"],
            labels={
                "terminal": "Terminal",
                "total_boxes": "Discharged boxes"
            },
            color_discrete_sequence=["#3978B9"]
        )

        st.plotly_chart(
            fig,
            width="stretch"
        )

    with right:

        st.subheader("Container Status")

        container_status = pd.DataFrame(
            data["container_status"]
        )

        fig = px.pie(
            container_status,
            names="status_terakhir",
            values="total",
            hole=0.5
        )

        st.plotly_chart(
            fig,
            width="stretch"
        )

    st.subheader("Warehouse Peak Utilization")

    warehouse = pd.DataFrame(data["warehouse"])

    fig = px.bar(
        warehouse,
        x="gudang",
        y="max_utilisasi_persen",
        text_auto=True,
        labels={
            "gudang": "Warehouse",
            "max_utilisasi_persen": "Peak utilization (%)"
        },
        color_discrete_sequence=["#249A8B"]
    )

    st.plotly_chart(
        fig,
        width="stretch"
    )


with risk:

    st.subheader("Demurrage & Detention Monitoring")

    c1, c2, c3 = st.columns(3)

    c1.metric(
        "Total Risk Records",
        data["risks"]["risk_records"]
    )

    c2.metric(
        "Alert Records",
        alerts["total_alerts"]
    )

    c3.metric(
        "Estimated Alert Cost",
        rupiah(alerts["total_estimated_cost_rp"])
    )

    st.caption(
        "Alert criteria: free time remaining <= 2 days, "
        "including overdue records. "
        "All monetary values are synthetic estimates."
    )

    st.subheader("Financial Exposure Breakdown")

    demurrage_cost = sum(
        float(row["estimated_cost_rp"] or 0)
        for row in data["risk_breakdown"]
        if row["jenis_risiko"] == "demurrage"
    )

    detention_cost = sum(
        float(row["estimated_cost_rp"] or 0)
        for row in data["risk_breakdown"]
        if row["jenis_risiko"] == "detention"
    )

    total_exposure = demurrage_cost + detention_cost

    detention_share = (
        detention_cost / total_exposure * 100
        if total_exposure else 0
    )

    fin1, fin2, fin3 = st.columns(3)

    fin1.metric(
        "Estimated Demurrage",
        rupiah(demurrage_cost)
    )

    fin2.metric(
        "Estimated Detention",
        rupiah(detention_cost)
    )

    fin3.metric(
        "Detention Share",
        f"{detention_share:.1f}%"
    )

    st.caption(
        "Financial exposure covers all validated risk records. "
        "Estimates are for simulation and prioritization only."
    )

    if total_exposure and detention_cost > demurrage_cost:
        st.info(
            "Detention is the larger component of estimated "
            "financial exposure. Prioritize reviewing empty returns."
        )

    breakdown = pd.DataFrame(
        data["risk_breakdown"]
    )

    left, right = st.columns(2)

    with left:

        fig = px.bar(
            breakdown,
            x="jenis_risiko",
            y="risk_records",
            color="status",
            barmode="stack",
            text_auto=True
        )

        st.plotly_chart(
            fig,
            width="stretch"
        )

    with right:

        fig = px.pie(
            breakdown,
            names="jenis_risiko",
            values="estimated_cost_rp",
            hole=0.5
        )

        st.plotly_chart(
            fig,
            width="stretch"
        )

    st.subheader("Operational Alert Details")

    alert_df = pd.DataFrame(alerts["alerts"])

    if not alert_df.empty:

        if "hari_tersisa" in alert_df.columns:

            remaining = pd.to_numeric(
                alert_df["hari_tersisa"],
                errors="coerce"
            )

            severity = st.selectbox(
                "Risk severity",
                ["All", "Overdue", "Near expiry (0-2 days)"],
                key="risk_severity"
            )

            if severity == "Overdue":
                alert_df = alert_df[remaining < 0]

            elif severity == "Near expiry (0-2 days)":
                alert_df = alert_df[remaining.between(0, 2)]

        sort_cols = [
            column for column in [
                "estimasi_biaya_rp",
                "hari_tersisa"
            ]
            if column in alert_df.columns
        ]

        if sort_cols:
            alert_df = alert_df.sort_values(
                sort_cols,
                ascending=[
                    column != "estimasi_biaya_rp"
                    for column in sort_cols
                ]
            )

        st.caption(
            "Prioritized by estimated cost and remaining free time "
            "where available."
        )

        selected_risk = st.selectbox(
            "Risk type",
            ["All"] + sorted(
                alert_df["jenis_risiko"]
                .dropna().unique().tolist()
            )
        )

        if selected_risk != "All":

            alert_df = alert_df[
                alert_df["jenis_risiko"]
                == selected_risk
            ]

        st.dataframe(
            alert_df,
            width="stretch",
            hide_index=True
        )

        st.download_button(
            "Download alert report",
            data=alert_df.to_csv(index=False),
            file_name="maritimeiq_alerts.csv",
            mime="text/csv"
        )

    else:

        st.info("No operational alerts")


with assistant:

    st.subheader("MaritimeIQ AI Assistant")

    st.caption(
        "Ask questions in Bahasa Indonesia or English. "
        "Answers use validated Gold data."
    )

    with st.expander("Example questions"):

        st.markdown("""
- Di mana posisi terakhir kontainer ABCU1234560?
- Berapa estimasi biaya demurrage saat ini?
- Terminal mana yang paling sibuk?
- Bagaimana ketepatan kedatangan kapal?
- Berapa kontainer yang mendekati free time?

- CEO: Berikan ringkasan kondisi operasional dan tiga prioritas manajemen.
- COO: Identifikasi risiko container yang perlu ditangani terlebih dahulu.
- CFO: Berapa estimasi total financial exposure demurrage dan detention?
- Board: Jelaskan performa voyage, terminal, dan risiko utama berdasarkan data.
- Data Engineer: Jelaskan sumber data dan keterbatasan analisis yang digunakan.

""")

    if "messages" not in st.session_state:
        st.session_state.messages = []

    if st.button("Clear conversation"):
        st.session_state.messages = []
        st.rerun()

    for message in st.session_state.messages:

        with st.chat_message(message["role"]):

            st.markdown(message["content"])

            if message.get("trace"):

                with st.expander("SQL trace"):
                    for trace in message["trace"]:
                        st.code(
                            trace["sql"],
                            language="sql"
                        )
                        st.caption(trace["status"])

    question = st.chat_input(
        "Tanyakan kondisi operasional MaritimeIQ...",
        max_chars=2000
    )

    if question and question.strip():

        st.session_state.messages.append({
            "role": "user",
            "content": question
        })

        with st.chat_message("user"):
            st.markdown(question)

        with st.chat_message("assistant"):

            try:

                with st.spinner(
                    "Analyzing trusted maritime data..."
                ):

                    response = httpx.post(
                        API_URL + "/agent",
                        json={"question": question},
                        timeout=130
                    )

                    response.raise_for_status()

                    result = response.json()

                st.markdown(result["answer"])

                st.caption(
                    f"Response time: "
                    f"{result['duration_seconds']}s"
                )

                with st.expander("SQL trace"):

                    for trace in result["sql_trace"]:

                        st.code(
                            trace["sql"],
                            language="sql"
                        )

                        st.caption(trace["status"])

                st.session_state.messages.append({
                    "role": "assistant",
                    "content": result["answer"],
                    "trace": result["sql_trace"],
                })

            except Exception:

                st.error(
                    "AI request failed. "
                    "Please check backend availability."
                )


with reliability:

    st.subheader("Trusted Data & Pipeline Status")

    c1, c2 = st.columns(2)

    c1.metric(
        "Latest Pipeline",
        status["latest_pipeline_status"].upper()
    )

    c2.metric(
        "Last-Known-Good",
        "ACTIVE"
        if status["using_last_known_good"]
        else "STANDBY"
    )

    st.write("**Published Run ID**")
    st.code(status["published_run_id"])

    st.write("**Data Snapshot**")
    st.write(status["data_per"])

    st.write("**Publication Time**")
    st.write(status["published_at"])

    if status["latest_pipeline_error"]:

        st.warning(status["latest_pipeline_error"])

    st.divider()

    st.subheader("Data Reliability Controls")

    control_1, control_2, control_3 = st.columns(3)

    control_1.metric(
        "Serving Availability",
        "AVAILABLE" if status["serving_available"]
        else "UNAVAILABLE"
    )

    control_2.metric(
        "Data Source",
        "Previous validated snapshot"
        if status["using_last_known_good"]
        else "Published Gold"
    )

    control_3.metric(
        "Quality Gate",
        "PASSED"
        if status["latest_pipeline_status"] == "success"
        else "FAILED"
        if status["latest_pipeline_status"] == "failed"
        else "UNKNOWN"
    )

    if status["using_last_known_good"]:
        st.warning(
            "The latest publication attempt failed. "
            "The previous validated data remains available."
        )

    st.caption(
        "The snapshot timestamp represents the source data period, "
        "not a live tracking timestamp. Publication time represents "
        "when validated data was made available."
    )

    st.divider()

    st.subheader("Validated Architecture")

    st.markdown("""
- Contract-driven REST, CSV and Excel ingestion.
- Bronze, Silver and Gold architecture.
- Strict dbt quality gate.
- Atomic Gold publication.
- Last-known-good snapshot preservation.
- Read-only analytical database access.
- SQL Guard for AI-generated queries.
""")

    st.caption(
        "MaritimeIQ is an educational prototype "
        "using synthetic data, not a live tracking system."
    )
