"""
dashboard/app.py
----------------
Streamlit dashboard for the Codeforces AI Coach.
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
from ai.rag.retrieve import retrieve_chunks
from ai.rag.generate import generate_improvement_plan, generate_rating_analysis


# --- Configuration -------------------------------------------------------------
RAG_API_URL = os.getenv("RAG_API_URL", "http://localhost:8001")
MCP_SERVER_URL = os.getenv("MCP_SERVER_URL", "http://localhost:8080")
FIXTURES_DIR = Path(__file__).parent.parent / "ai" / "fixtures"
DEFAULT_TOP_K = int(os.getenv("RETRIEVAL_TOP_K", "20"))

st.set_page_config(
    page_title="Codeforces AI Coach",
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
    if "rating_analysis" not in st.session_state:
        st.session_state.rating_analysis = None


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
    st.title("Codeforces AI Coach")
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
    
    # Fetch button
    if st.button("Fetch Telemetry", type="primary", use_container_width=True):
        if handle:
            st.session_state.handle = handle
            st.session_state.mode = mode_value
            with st.spinner(f"Fetching telemetry for {handle}..."):
                asyncio.run(load_data(handle, mode_value))
            st.session_state.improvement_plan = None
            st.session_state.retrieved_chunks = []
            st.session_state.rating_analysis = None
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
    st.info("Enter a Codeforces handle in the sidebar and click **Fetch Telemetry** to begin")
    
    # Show demo preview
    st.markdown("### What this dashboard shows")
    col1, col2, col3 = st.columns(3)
    
    with col1:
        st.markdown("""
        **Performance Analytics**
        - Interactive rating chart with deltas
        - Volatility and trend analysis
        - Major drops/gains highlighted
        - Contest-by-contest breakdown
        """)
    
    with col2:
        st.markdown("""
        **Problem Evidence**
        - Tag performance heatmap
        - Verdict distribution
        - Failure pattern detection
        - Off-by-one, TLE, MLE, etc.
        """)
    
    with col3:
        st.markdown("""
        **Personalized Training Plan**
        - Telemetry evidence collection
        - Transparent evidence scoring
        - Schema-validated JSON output
        - Evidence-backed recommendations
        """)
    
    st.markdown("---")
    st.markdown("### Try with fixture data")
    st.code("tourist  # Grandmaster, 3800+ rating")
    st.code("jiangly  # Legendary Grandmaster")
    st.code("Benq     # Top US competitor")

else:
    # Create tabs
    tab1, tab2, tab3, tab4 = st.tabs([
        "Performance Analytics",
        "Problem Evidence",
        "Training Plan",
        "AI Coach"
    ])
    
    # --- Tab 1: Performance Analytics ------------------------------------------
    with tab1:
        st.header("Performance Analytics")
        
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
    
    # --- Tab 2: Problem Evidence ------------------------------------------------
    with tab2:
        st.header("Problem Evidence")
        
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
    
    # --- Tab 3: Training Plan --------------------------------------------------
    with tab3:
        st.header("Training Plan")
        
        focus = st.text_input(
            "Focus Area (optional)",
            placeholder="e.g., data structures, dp, graphs, segment tree",
            help="Leave empty for comprehensive analysis"
        )
        
        if st.button("Build Study Plan", type="primary", use_container_width=True):
            if st.session_state.handle:
                with st.spinner("Fetching telemetry evidence..."):
                    response = retrieve_chunks(
                        handle=st.session_state.handle,
                        query=focus or "comprehensive improvement plan",
                        top_k=DEFAULT_TOP_K
                    )
                    st.session_state.retrieved_chunks = response.chunks
                
                with st.spinner("Building your study plan..."):
                    plan = generate_improvement_plan(
                        handle=st.session_state.handle,
                        focus=focus if focus else None,
                        top_k=DEFAULT_TOP_K,
                        mode=st.session_state.mode,
                        rating_history=st.session_state.rating_data,
                        submissions=st.session_state.submissions,
                    )
                    st.session_state.improvement_plan = plan
                
                st.success("Study plan ready!")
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
            st.subheader("Training Recommendations")
            
            for i, rec in enumerate(plan.recommendations):
                with st.expander(f"{rec.priority.value.upper()} - {rec.tag}", expanded=i==0):
                    st.markdown(f"**Issue:** {rec.issue_summary}")
                    
                    if rec.citations:
                        st.markdown("**Evidence References:** " + render_citation_badges(rec.citations), unsafe_allow_html=True)
                    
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
        
        # Telemetry evidence
        if st.session_state.retrieved_chunks:
            with st.expander("Telemetry Evidence (Debug)", expanded=False):
                for i, chunk in enumerate(st.session_state.retrieved_chunks):
                    st.markdown(f"**Evidence {i+1}** (Score: {chunk.score:.4f})")
                    st.markdown(f"Contest: {chunk.contest_id} | Problem: {chunk.problem_index} ({chunk.problem_name}) | Rating: {chunk.problem_rating} | Verdict: {chunk.verdict}")
                    st.markdown(f"Evidence Type: {chunk.chunk_type} | Name: {chunk.name}")
                    if chunk.failure_patterns:
                        st.markdown(render_pattern_badges(chunk.failure_patterns), unsafe_allow_html=True)
                    st.code(chunk.content[:500] + ("..." if len(chunk.content) > 500 else ""), language=chunk.language.lower())
                    st.divider()
    
    # --- Tab 4: AI Coach --------------------------------------------------------
    with tab4:
        st.header("AI Coach")

        if not st.session_state.rating_data:
            st.info("Fetch telemetry first so the coach can review your profile.")
        else:
            if st.button("Analyze Profile", type="primary", use_container_width=True):
                with st.spinner("Reviewing your rating history..."):
                    st.session_state.rating_analysis = generate_rating_analysis(
                        handle=st.session_state.handle,
                        rating_history=st.session_state.rating_data,
                        include_prediction=True,
                    )
                st.success("Profile review ready!")

            analysis = st.session_state.rating_analysis
            if analysis:
                if analysis.get("error"):
                    st.error(analysis["error"])
                else:
                    st.subheader("Profile Snapshot")
                    col1, col2, col3, col4 = st.columns(4)
                    with col1:
                        st.metric("Current Rating", analysis.get("currentRating") or "N/A")
                    with col2:
                        st.metric("Max Rating", analysis.get("maxRating") or "N/A")
                    with col3:
                        st.metric("Trend", str(analysis.get("trend", "unknown")).title())
                    with col4:
                        st.metric("Volatility", str(analysis.get("volatility", "unknown")).title())

                    prediction = analysis.get("predictions") or {}
                    predicted_rating = prediction.get("predicted_rating")
                    if predicted_rating is not None:
                        col1, col2 = st.columns(2)
                        with col1:
                            st.metric("Projected Next Rating", predicted_rating)
                        with col2:
                            st.metric("Prediction Confidence", str(prediction.get("confidence", "unknown")).title())

                    major_drops = analysis.get("majorDrops") or []
                    major_gains = analysis.get("majorGains") or []
                    if major_drops or major_gains:
                        with st.expander("Recent Rating Shifts", expanded=False):
                            if major_drops:
                                st.markdown("**Major drops**")
                                for item in major_drops[-3:]:
                                    st.markdown(
                                        f"- {item['contestName']}: {item['change']:+d} "
                                        f"(new rating {item['newRating']})"
                                    )
                            if major_gains:
                                st.markdown("**Major gains**")
                                for item in major_gains[-3:]:
                                    st.markdown(
                                        f"- {item['contestName']}: {item['change']:+d} "
                                        f"(new rating {item['newRating']})"
                                    )
            else:
                st.caption("Run the profile analysis to see your current form, projected next rating, and coach focus.")

        plan = st.session_state.improvement_plan
        if plan and plan.recommendations:
            top_recommendation = plan.recommendations[0]
            st.subheader("Coach Focus")
            st.markdown(f"**{top_recommendation.tag}**: {top_recommendation.issue_summary}")
            st.caption("Open Training Plan for the full study plan and practice problems.")
        elif st.session_state.rating_data:
            st.info("Build a study plan in the Training Plan tab to get a specific next focus.")

# --- Footer --------------------------------------------------------------------

st.markdown("---")
st.caption("Codeforces AI Coach | Built for AI Engineer Portfolio | "
           f"Backend API: {RAG_API_URL} | MCP Server: {MCP_SERVER_URL}")
