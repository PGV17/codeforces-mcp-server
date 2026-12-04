"""
dashboard/app.py
----------------
Streamlit dashboard for Codeforces Rating Trajectory & Code Improvement RAG.
"""

import os
import sys
import asyncio
import json
from pathlib import Path
from typing import Dict, Any, List, Optional

import streamlit as st
import plotly.graph_objects as go
import plotly.express as px
import pandas as pd
import numpy as np

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from ai.ingest.fetch import fetch_all
from ai.rag.api import app as rag_app
from ai.rag.retrieve import retrieve_chunks
from ai.rag.generate import generate_improvement_plan, generate_rating_analysis
from ai.rag.schemas import ImprovementPlan, RatingAnalysis
from ai.rag.eval import run_full_evaluation


# --- Configuration -------------------------------------------------------------
RAG_API_URL = os.getenv("RAG_API_URL", "http://localhost:8001")
MCP_SERVER_URL = os.getenv("MCP_SERVER_URL", "http://localhost:8080")
FIXTURES_DIR = Path(__file__).parent.parent / "ai" / "fixtures"

st.set_page_config(
    page_title="Codeforces RAG Dashboard",
    page_icon=":material/insights:",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS
st.markdown("""
<style>
    .metric-card {
        background: #f0f2f6;
        padding: 1rem;
        border-radius: 0.5rem;
        margin: 0.5rem 0;
    }
    .citation-badge {
        background: #e3f2fd;
        color: #1565c0;
        padding: 0.2rem 0.5rem;
        border-radius: 0.3rem;
        font-size: 0.8rem;
        font-family: monospace;
        margin: 0.1rem;
        display: inline-block;
    }
    .pattern-badge {
        background: #fff3e0;
        color: #e65100;
        padding: 0.2rem 0.5rem;
        border-radius: 0.3rem;
        font-size: 0.75rem;
        margin: 0.1rem;
        display: inline-block;
    }
    .verdict-ok { color: #2e7d32; font-weight: bold; }
    .verdict-wa { color: #c62828; font-weight: bold; }
    .verdict-tle { color: #ef6c00; font-weight: bold; }
    .verdict-mle { color: #6a1b9a; font-weight: bold; }
    .verdict-re { color: #b71c1c; font-weight: bold; }
</style>
""", unsafe_allow_html=True)


# --- Session State -------------------------------------------------------------

def init_session_state():
    """Initialize session state variables."""
    if "handle" not in st.session_state:
        st.session_state.handle = ""
    if "mode" not in st.session_state:
        st.session_state.mode = "fixture"
    if "rating_data" not in st.session_state:
        st.session_state.rating_data = None
    if "submissions" not in st.session_state:
        st.session_state.submissions = None
    if "improvement_plan" not in st.session_state:
        st.session_state.improvement_plan = None
    if "retrieved_chunks" not in st.session_state:
        st.session_state.retrieved_chunks = []
    if "eval_report" not in st.session_state:
        st.session_state.eval_report = None


init_session_state()


# --- Helpers -------------------------------------------------------------------

async def load_data(handle: str, mode: str):
    """Load rating history and submissions."""
    result = await fetch_all(handle, mode)
    st.session_state.rating_data = result.rating_history
    st.session_state.submissions = result.submissions
    return result


def format_verdict(verdict: str) -> str:
    """Format verdict with color class."""
    classes = {
        "OK": "verdict-ok",
        "WRONG_ANSWER": "verdict-wa",
        "TIME_LIMIT_EXCEEDED": "verdict-tle",
        "MEMORY_LIMIT_EXCEEDED": "verdict-mle",
        "RUNTIME_ERROR": "verdict-re",
    }
    cls = classes.get(verdict, "")
    return f'<span class="{cls}">{verdict}</span>'


def render_citation_badges(citations: List[str]):
    """Render citation badges."""
    if not citations:
        return ""
    badges = "".join(f'<span class="citation-badge">{c}</span>' for c in citations)
    return badges


def render_pattern_badges(patterns: List[str]):
    """Render failure pattern badges."""
    if not patterns:
        return ""
    badges = "".join(f'<span class="pattern-badge">{p}</span>' for p in patterns)
    return badges


# --- Sidebar -------------------------------------------------------------------

with st.sidebar:
    st.title("Codeforces RAG")
    st.markdown("---")
    
    # Handle input
    handle = st.text_input(
        "Codeforces Handle",
        value=st.session_state.handle,
        placeholder="e.g., tourist, jiangly, Benq"
    ).strip().lower()
    
    # Mode selector
    mode = st.radio(
        "Data Mode",
        ["fixture (offline)", "live (API)"],
        index=0 if st.session_state.mode == "fixture" else 1,
        help="Fixture mode uses offline test data for instant demo"
    )
    mode_value = "fixture" if mode.startswith("fixture") else "live"
    
    # Load button
    if st.button("Load Data", type="primary", use_container_width=True):
        if handle:
            st.session_state.handle = handle
            st.session_state.mode = mode_value
            with st.spinner(f"Loading data for {handle}..."):
                asyncio.run(load_data(handle, mode_value))
            st.success(f"Loaded {len(st.session_state.rating_data)} contests, {len(st.session_state.submissions)} submissions")
            st.rerun()
        else:
            st.error("Please enter a handle")
    
    st.markdown("---")
    
    # Quick stats
    if st.session_state.rating_data:
        ratings = [r["newRating"] for r in st.session_state.rating_data]
        st.metric("Current Rating", ratings[-1] if ratings else "N/A")
        st.metric("Max Rating", max(ratings) if ratings else "N/A")
        st.metric("Contests", len(ratings))
        
        if len(ratings) >= 2:
            trend = "Improving" if ratings[-1] > ratings[0] else "Declining" if ratings[-1] < ratings[0] else "Stable"
            st.metric("Trend", trend)
    
    st.markdown("---")
    st.caption("Built for AI Engineer portfolio demonstration")


# --- Main Tabs -----------------------------------------------------------------

if not st.session_state.handle:
    st.info("Enter a Codeforces handle in the sidebar and click **Load Data** to begin")
    
    # Show demo preview
    st.markdown("### What this dashboard shows")
    col1, col2, col3 = st.columns(3)
    
    with col1:
        st.markdown("""
        **Rating Trajectory**
        - Interactive rating chart with deltas
        - Volatility and trend analysis
        - Major drops/gains highlighted
        - Contest-by-contest breakdown
        """)
    
    with col2:
        st.markdown("""
        **Weakness Analysis**
        - Tag performance heatmap
        - Verdict distribution
        - Failure pattern detection
        - Off-by-one, TLE, MLE, etc.
        """)
    
    with col3:
        st.markdown("""
        **RAG Improvement Plan**
        - Hybrid retrieval (BM25 + CodeBERT)
        - Cross-encoder reranking
        - Schema-validated JSON output
        - Source-cited recommendations
        """)
    
    st.markdown("---")
    st.markdown("### Try with fixture data")
    st.code("tourist  # Grandmaster, 3800+ rating")
    st.code("jiangly  # Legendary Grandmaster")
    st.code("Benq     # Top US competitor")

else:
    # Create tabs
    tab1, tab2, tab3, tab4 = st.tabs([
        "Rating Trajectory",
        "Weakness Analysis",
        "RAG Improvement Plan",
        "Evaluation & Stats"
    ])
    
    # --- Tab 1: Rating Trajectory ----------------------------------------------
    with tab1:
        st.header("Rating Trajectory")
        
        if st.session_state.rating_data:
            ratings = [r["newRating"] for r in st.session_state.rating_data]
            contests = [f"{r['contestId']}: {r['contestName'][:30]}" for r in st.session_state.rating_data]
            deltas = [r["newRating"] - r["oldRating"] for r in st.session_state.rating_data]
            dates = [pd.to_datetime(r["ratingUpdateTimeSeconds"], unit="s") for r in st.session_state.rating_data]
            
            df = pd.DataFrame({
                "contest": contests,
                "rating": ratings,
                "delta": deltas,
                "date": dates,
                "rank": [r["rank"] for r in st.session_state.rating_data],
            })
            
            # Rating chart
            fig = go.Figure()
            fig.add_trace(go.Scatter(
                x=df["date"],
                y=df["rating"],
                mode="lines+markers",
                name="Rating",
                line=dict(color="#1f77b4", width=2),
                marker=dict(size=8),
                hovertemplate="%{x}<br>Rating: %{y}<br>Delta: %{customdata}<extra></extra>",
                customdata=df["delta"]
            ))
            
            # Add max rating line
            max_rating = max(ratings)
            fig.add_hline(y=max_rating, line_dash="dash", line_color="green", 
                         annotation_text=f"Max: {max_rating}")
            
            fig.update_layout(
                title="Rating Over Time",
                xaxis_title="Date",
                yaxis_title="Rating",
                height=500,
                hovermode="x unified"
            )
            st.plotly_chart(fig, use_container_width=True)
            
            # Deltas chart
            col1, col2 = st.columns(2)
            
            with col1:
                fig_delta = go.Figure()
                colors = ["green" if d > 0 else "red" if d < 0 else "gray" for d in deltas]
                fig_delta.add_trace(go.Bar(
                    x=df["contest"],
                    y=df["delta"],
                    marker_color=colors,
                    name="Rating Delta"
                ))
                fig_delta.update_layout(
                    title="Rating Changes per Contest",
                    xaxis_title="Contest",
                    yaxis_title="Delta",
                    height=400
                )
                st.plotly_chart(fig_delta, use_container_width=True)
            
            with col2:
                # Rolling stats
                window = min(5, len(ratings))
                rolling_mean = pd.Series(ratings).rolling(window).mean()
                rolling_std = pd.Series(ratings).rolling(window).std()
                
                fig_rolling = go.Figure()
                fig_rolling.add_trace(go.Scatter(
                    x=df["date"], y=rolling_mean,
                    name=f"{window}-Contest Rolling Mean",
                    line=dict(color="blue")
                ))
                fig_rolling.add_trace(go.Scatter(
                    x=df["date"], y=rolling_std,
                    name=f"{window}-Contest Rolling Std (Volatility)",
                    line=dict(color="orange"),
                    yaxis="y2"
                ))
                fig_rolling.update_layout(
                    title="Rolling Trends & Volatility",
                    xaxis_title="Date",
                    yaxis_title="Rating",
                    yaxis2=dict(title="Volatility", overlaying="y", side="right"),
                    height=400
                )
                st.plotly_chart(fig_rolling, use_container_width=True)
            
            # Contest table
            st.subheader("Contest History")
            display_df = df.copy()
            display_df["date"] = display_df["date"].dt.strftime("%Y-%m-%d")
            display_df["delta"] = display_df["delta"].apply(lambda x: f"{x:+d}")
            st.dataframe(
                display_df[["date", "contest", "rating", "delta", "rank"]],
                use_container_width=True,
                hide_index=True
            )
            
            # Major drops/gains
            major_changes = df[abs(df["delta"]) >= 50].copy()
            if not major_changes.empty:
                st.subheader("Major Rating Changes (absolute change >= 50)")
                major_changes["delta"] = major_changes["delta"].apply(lambda x: f"{x:+d}")
                st.dataframe(
                    major_changes[["date", "contest", "rating", "delta", "rank"]],
                    use_container_width=True,
                    hide_index=True
                )
    
    # --- Tab 2: Weakness Analysis ----------------------------------------------
    with tab2:
        st.header("Weakness Analysis")
        
        if st.session_state.submissions:
            # Process submissions
            subs = st.session_state.submissions
            
            # Verdict distribution
            verdicts = [s.get("verdict", "UNKNOWN") for s in subs if s.get("verdict")]
            verdict_counts = pd.Series(verdicts).value_counts()
            
            col1, col2 = st.columns(2)
            
            with col1:
                st.subheader("Verdict Distribution")
                fig_verdict = px.pie(
                    values=verdict_counts.values,
                    names=verdict_counts.index,
                    title="Submission Verdicts"
                )
                st.plotly_chart(fig_verdict, use_container_width=True)
            
            with col2:
                st.subheader("Verdict Counts")
                for verdict, count in verdict_counts.items():
                    st.markdown(f"{format_verdict(verdict)}: **{count}**", unsafe_allow_html=True)
            
            # Tag analysis
            all_tags = []
            tag_verdicts = {}
            tag_ratings = {}
            
            for s in subs:
                problem = s.get("problem", {})
                tags = problem.get("tags", [])
                rating = problem.get("rating")
                verdict = s.get("verdict")
                
                for tag in tags:
                    all_tags.append(tag)
                    if verdict:
                        if tag not in tag_verdicts:
                            tag_verdicts[tag] = {}
                        tag_verdicts[tag][verdict] = tag_verdicts[tag].get(verdict, 0) + 1
                    if rating:
                        if tag not in tag_ratings:
                            tag_ratings[tag] = []
                        tag_ratings[tag].append(rating)
            
            tag_counts = pd.Series(all_tags).value_counts().head(20)
            
            col1, col2 = st.columns(2)
            
            with col1:
                st.subheader("Top 20 Tags")
                fig_tags = px.bar(
                    x=tag_counts.values,
                    y=tag_counts.index,
                    orientation="h",
                    title="Tag Frequency"
                )
                fig_tags.update_layout(yaxis=dict(autorange="reversed"))
                st.plotly_chart(fig_tags, use_container_width=True)
            
            with col2:
                st.subheader("Tag Performance (WA Rate)")
                # Calculate WA rate per tag
                tag_stats = []
                for tag, counts in tag_verdicts.items():
                    total = sum(counts.values())
                    wa = counts.get("WRONG_ANSWER", 0)
                    tle = counts.get("TIME_LIMIT_EXCEEDED", 0)
                    mle = counts.get("MEMORY_LIMIT_EXCEEDED", 0)
                    ok = counts.get("OK", 0)
                    wa_rate = wa / total if total > 0 else 0
                    tag_stats.append({
                        "tag": tag,
                        "total": total,
                        "wa_rate": wa_rate,
                        "tle_rate": tle / total if total > 0 else 0,
                        "mle_rate": mle / total if total > 0 else 0,
                        "ok_rate": ok / total if total > 0 else 0,
                        "avg_rating": np.mean(tag_ratings.get(tag, [0]))
                    })
                
                tag_df = pd.DataFrame(tag_stats).sort_values("wa_rate", ascending=False).head(15)
                
                fig_wa = px.bar(
                    tag_df,
                    x="wa_rate",
                    y="tag",
                    orientation="h",
                    color="avg_rating",
                    color_continuous_scale="RdYlGn_r",
                    title="Wrong Answer Rate by Tag",
                    hover_data=["total", "ok_rate", "tle_rate", "mle_rate"]
                )
                fig_wa.update_layout(yaxis=dict(autorange="reversed"))
                st.plotly_chart(fig_wa, use_container_width=True)
            
            # Failure patterns (from submissions with source code)
            st.subheader("Detected Failure Patterns")
            st.info("Run ingestion with source code to see detailed failure pattern analysis (off-by-one, TLE, MLE, etc.)")
            
            # Language distribution
            langs = [s.get("programmingLanguage", "Unknown") for s in subs]
            lang_counts = pd.Series(langs).value_counts()
            
            st.subheader("Languages Used")
            fig_lang = px.pie(values=lang_counts.values, names=lang_counts.index)
            st.plotly_chart(fig_lang, use_container_width=True)
    
    # --- Tab 3: RAG Improvement Plan -------------------------------------------
    with tab3:
        st.header("RAG Improvement Plan")
        
        col1, col2 = st.columns([3, 1])
        
        with col1:
            focus = st.text_input(
                "Focus Area (optional)",
                placeholder="e.g., data structures, dp, graphs, segment tree",
                help="Leave empty for comprehensive analysis"
            )
        
        with col2:
            top_k = st.number_input("Top-K Chunks", min_value=5, max_value=50, value=20)
        
        if st.button("Generate Improvement Plan", type="primary", use_container_width=True):
            if st.session_state.handle:
                with st.spinner("Retrieving relevant code chunks..."):
                    response = retrieve_chunks(
                        handle=st.session_state.handle,
                        query=focus or "comprehensive improvement plan",
                        top_k=top_k
                    )
                    st.session_state.retrieved_chunks = response.chunks
                
                with st.spinner("Generating improvement plan..."):
                    plan = generate_improvement_plan(
                        handle=st.session_state.handle,
                        focus=focus if focus else None,
                        top_k=top_k,
                        mode=st.session_state.mode,
                        rating_history=st.session_state.rating_data,
                        submissions=st.session_state.submissions,
                    )
                    st.session_state.improvement_plan = plan
                
                st.success("Plan generated!")
                st.rerun()
            else:
                st.error("No handle loaded")
        
        # Display plan
        if st.session_state.improvement_plan:
            plan = st.session_state.improvement_plan
            
            # Diagnosis summary
            st.subheader("Diagnosis")
            diag = plan.diagnosis
            
            col1, col2, col3, col4 = st.columns(4)
            with col1:
                st.metric("Trend", diag.rating_trend.value.title())
            with col2:
                st.metric("Volatility", diag.volatility.title())
            with col3:
                st.metric("Current Rating", diag.current_rating or "N/A")
            with col4:
                st.metric("Max Rating", diag.max_rating or "N/A")
            
            # Weak tags
            if diag.weak_tags:
                st.markdown("**Weak Tags:**")
                for wt in diag.weak_tags:
                    st.markdown(f"  - {wt.get('tag', 'Unknown')}: {wt.get('count', 0)} issues (avg rating: {wt.get('avgRating', 'N/A')})")
            
            # Failure patterns
            if diag.failure_patterns:
                st.markdown("**Failure Patterns:**")
                pattern_html = " ".join(
                    f'<span class="pattern-badge">{k}: {v}</span>' 
                    for k, v in diag.failure_patterns.items()
                )
                st.markdown(pattern_html, unsafe_allow_html=True)
            
            # Recommendations
            st.subheader("Recommendations")
            
            for i, rec in enumerate(plan.recommendations):
                with st.expander(f"{rec.priority.value.upper()} - {rec.tag}", expanded=i==0):
                    st.markdown(f"**Issue:** {rec.issue_summary}")
                    
                    if rec.citations:
                        st.markdown("**Sources:** " + render_citation_badges(rec.citations), unsafe_allow_html=True)
                    
                    if rec.practice_problems:
                        st.markdown("**Practice Problems:**")
                        for pp in rec.practice_problems:
                            st.markdown(
                                f"  - **{pp.contest_id}{pp.index}**: {pp.name} "
                                f"(Rating: {pp.rating or '?'}) - {pp.reason}"
                            )
                    
                    if rec.refactored_patterns:
                        st.markdown("**Refactored Patterns:**")
                        for rp in rec.refactored_patterns:
                            st.code(rp.original_pattern, language="cpp")
                            st.markdown("**Fixed version:**")
                            st.code(rp.fixed_pattern, language="cpp")
                            st.caption(rp.explanation)
        
        # Retrieved chunks
        if st.session_state.retrieved_chunks:
            with st.expander("Retrieved Chunks (Debug)", expanded=False):
                for i, chunk in enumerate(st.session_state.retrieved_chunks):
                    st.markdown(f"**Chunk {i+1}** (Score: {chunk.score:.4f})")
                    st.markdown(f"Contest: {chunk.contest_id} | Problem: {chunk.problem_index} ({chunk.problem_name}) | Rating: {chunk.problem_rating} | Verdict: {chunk.verdict}")
                    st.markdown(f"Type: {chunk.chunk_type} | Name: {chunk.name}")
                    if chunk.failure_patterns:
                        st.markdown(render_pattern_badges(chunk.failure_patterns), unsafe_allow_html=True)
                    st.code(chunk.content[:500] + ("..." if len(chunk.content) > 500 else ""), language=chunk.language.lower())
                    st.divider()
    
    # --- Tab 4: Evaluation & Stats ---------------------------------------------
    with tab4:
        st.header("Evaluation & System Stats")
        
        col1, col2 = st.columns(2)
        
        with col1:
            if st.button("Run Full Evaluation", use_container_width=True):
                with st.spinner("Running evaluation suite..."):
                    report = run_full_evaluation(st.session_state.handle)
                    st.session_state.eval_report = report
                st.success("Evaluation complete!")
                st.rerun()
        
        with col2:
            if st.button("Show System Stats", use_container_width=True):
                with st.spinner("Fetching stats..."):
                    # This would call the /stats endpoint
                    st.info("Stats endpoint not yet connected in demo mode")
        
        # Display evaluation report
        if st.session_state.eval_report:
            report = st.session_state.eval_report
            
            st.subheader("Retrieval Metrics")
            retr_summary = report.summary["retrieval"]
            col1, col2, col3, col4 = st.columns(4)
            with col1:
                st.metric("Recall@5", f"{retr_summary['avg_recall_at_5']:.1%}")
            with col2:
                st.metric("nDCG@10", f"{retr_summary['avg_ndcg_at_10']:.3f}")
            with col3:
                st.metric("Precision@5", f"{retr_summary['avg_precision_at_5']:.1%}")
            with col4:
                st.metric("MRR", f"{retr_summary['avg_mrr']:.3f}")
            
            st.subheader("Generation Metrics")
            gen_summary = report.summary["generation"]
            col1, col2, col3 = st.columns(3)
            with col1:
                st.metric("Citation Accuracy", f"{gen_summary['citation_accuracy']:.1%}")
            with col2:
                st.metric("Schema Validity", "Yes" if gen_summary['schema_validity'] else "No")
            with col3:
                st.metric("Avg Recommendations", f"{gen_summary['avg_recommendations']:.1f}")
            
            st.subheader("Analytics Metrics")
            ana_summary = report.summary["analytics"]
            col1, col2, col3, col4 = st.columns(4)
            with col1:
                st.metric("MAE", f"{ana_summary['mae']:.1f}")
            with col2:
                st.metric("RMSE", f"{ana_summary['rmse']:.1f}")
            with col3:
                st.metric("vs Baseline", f"{ana_summary['improvement_vs_baseline']:+.1f}%")
            with col4:
                st.metric("Within +/-50", f"{ana_summary['prediction_within_50']:.1%}")
            
            # Detailed breakdown
            with st.expander("Detailed Retrieval Results"):
                for r in report.retrieval:
                    st.markdown(f"**Query:** {r.query}")
                    st.json({
                        "recall_at_k": r.recall_at_k,
                        "ndcg_at_k": r.ndcg_at_k,
                        "precision_at_k": r.precision_at_k,
                        "mrr": r.mrr
                    })
            
            with st.expander("Detailed Generation Results"):
                for g in report.generation:
                    st.json(g.model_dump(by_alias=True))
            
            with st.expander("Detailed Analytics Results"):
                for a in report.analytics:
                    st.json(a.model_dump(by_alias=True))

# --- Footer --------------------------------------------------------------------

st.markdown("---")
st.caption("Codeforces RAG Dashboard | Built for AI Engineer Portfolio | "
           f"RAG API: {RAG_API_URL} | MCP Server: {MCP_SERVER_URL}")
