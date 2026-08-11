import sys
import os
import json
import asyncio

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

import streamlit as st
import pandas as pd
import plotly.express as px
import websocket

st.set_page_config(page_title="Parallel News Analyst Dashboard", layout="wide")

# Reads WS_URL from environment (set in docker-compose.yml for container-to-
# container communication via the "api" service name), falling back to
# localhost for local (non-Docker) development - unchanged behavior from
# Part 10A when running outside Docker.
WS_URL = os.environ.get("WS_URL", "ws://127.0.0.1:8000/ws/analyze")


def run_pipeline_sync(progress_placeholder) -> list:
    """
    Connects to the FastAPI WebSocket endpoint, updates a Streamlit
    placeholder live as progress messages arrive, and returns the final
    list of report dicts once the 'complete' stage is received.

    Uses the synchronous websocket-client library (already used in Phase 9's
    test_websocket.py) rather than an async client, since Streamlit's
    execution model is simpler to reason about with a blocking call here.
    """
    reports = []
    result_holder = {"reports": None, "error": None}

    def on_message(ws, message):
        data = json.loads(message)
        stage = data.get("stage")
        msg = data.get("message")
        progress_placeholder.info(f"**[{stage}]** {msg}")

        if stage == "complete":
            result_holder["reports"] = data.get("reports", [])
            ws.close()
        elif stage == "error":
            result_holder["error"] = msg
            ws.close()

    def on_error(ws, error):
        result_holder["error"] = str(error)

    ws = websocket.WebSocketApp(WS_URL, on_message=on_message, on_error=on_error)
    ws.run_forever()

    if result_holder["error"]:
        st.error(f"Pipeline error: {result_holder['error']}")
        return []

    return result_holder["reports"] or []


def build_dataframe(reports: list) -> pd.DataFrame:
    """Flattens the nested FinalReport JSON structure into a flat DataFrame for charting."""
    rows = []
    for r in reports:
        sentiment = r.get("sentiment") or {}
        bias = r.get("bias") or {}
        summary = r.get("summary") or {}
        fact_check = r.get("fact_check") or {}

        rows.append({
            "title": r.get("title", "Untitled"),
            "article_url": r.get("article_url", ""),
            "sentiment_label": sentiment.get("sentiment_label", "unknown"),
            "sentiment_score": sentiment.get("sentiment_score", 0.0),
            "bias_label": bias.get("bias_label", "unknown"),
            "bias_score": bias.get("bias_score", 0.0),
            "summary_text": summary.get("summary", ""),
            "key_points": summary.get("key_points", []),
            "credibility_score": fact_check.get("credibility_score", 0.0),
            "similar_articles_found": fact_check.get("similar_articles_found", 0),
        })
    return pd.DataFrame(rows)


def render_dashboard(df: pd.DataFrame):
    st.subheader("Overview")
    col1, col2, col3 = st.columns(3)
    col1.metric("Total Articles", len(df))
    col2.metric("Avg Credibility Score", f"{df['credibility_score'].mean():.2f}" if len(df) else "N/A")
    col3.metric("Avg Sentiment Score", f"{df['sentiment_score'].mean():.2f}" if len(df) else "N/A")

    chart_col1, chart_col2 = st.columns(2)

    with chart_col1:
        st.markdown("**Sentiment Distribution**")
        sentiment_counts = df["sentiment_label"].value_counts().reset_index()
        sentiment_counts.columns = ["sentiment_label", "count"]
        fig_sentiment = px.pie(sentiment_counts, names="sentiment_label", values="count", hole=0.4)
        st.plotly_chart(fig_sentiment, use_container_width=True)

    with chart_col2:
        st.markdown("**Bias Distribution**")
        bias_counts = df["bias_label"].value_counts().reset_index()
        bias_counts.columns = ["bias_label", "count"]
        fig_bias = px.bar(bias_counts, x="bias_label", y="count", color="bias_label")
        st.plotly_chart(fig_bias, use_container_width=True)

    st.markdown("**Credibility Score by Article**")
    fig_cred = px.bar(
        df,
        x="title",
        y="credibility_score",
        color="credibility_score",
        color_continuous_scale="RdYlGn",
        range_color=[0, 1]
    )
    fig_cred.update_layout(xaxis_tickangle=-30)
    st.plotly_chart(fig_cred, use_container_width=True)

    st.subheader("Article Details")
    for _, row in df.iterrows():
        with st.expander(f"{row['title']}"):
            c1, c2, c3 = st.columns(3)
            c1.write(f"**Sentiment:** {row['sentiment_label']} ({row['sentiment_score']:.2f})")
            c2.write(f"**Bias:** {row['bias_label']} ({row['bias_score']:.2f})")
            c3.write(f"**Credibility:** {row['credibility_score']:.2f} ({row['similar_articles_found']} corroborating sources)")
            st.write(f"**Summary:** {row['summary_text']}")
            if row["key_points"]:
                st.write("**Key Points:**")
                for kp in row["key_points"]:
                    st.write(f"- {kp}")
            st.write(f"[Read original article]({row['article_url']})")


def main():
    st.title("📰 Parallel Multi-Agent News Analyst")
    st.caption("Live sentiment, bias, summary, and cross-source fact-check analysis")

    if "reports" not in st.session_state:
        st.session_state["reports"] = None

    if st.button("Run Analysis", type="primary"):
        progress_placeholder = st.empty()
        with st.spinner("Running pipeline..."):
            reports = run_pipeline_sync(progress_placeholder)
        st.session_state["reports"] = reports
        progress_placeholder.empty()

    if st.session_state["reports"]:
        df = build_dataframe(st.session_state["reports"])
        render_dashboard(df)
    else:
        st.info("Click 'Run Analysis' to fetch and analyze the latest news articles.")


if __name__ == "__main__":
    main()