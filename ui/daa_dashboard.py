"""
DAA Educational Dashboard & Algorithmic Analytics for Netwalk.
Provides:
- Time and Space Complexity Master Tables
- Graph Metrics & Spanning Tree Invariants
- BFS Wavefront Step Analysis
- Empirical Benchmark Suite
"""

import streamlit as st
import time
import pandas as pd
from typing import Dict
from core.graph import NetGraph
from core.generators import generate_spanning_tree, GenerationAlgorithm
from core.algorithms import compute_power_flow, get_network_statistics


def render_complexity_table():
    """Renders comprehensive DAA Complexity Table with LaTeX notation."""
    st.markdown("### 📊 Algorithmic Complexity Analysis (DAA Theory)")
    
    data = [
        {
            "Algorithm": "Randomized DFS (Spanning Tree)",
            "Paradigm": "Backtracking / Stack Traversal",
            "Time (Worst)": "O(V + E)",
            "Time (Avg)": "O(V + E)",
            "Space": "O(V)",
            "Purpose": "Generates valid acyclic spanning maze with long paths"
        },
        {
            "Algorithm": "Kruskal's Algorithm + DSU",
            "Paradigm": "Greedy + Disjoint Sets",
            "Time (Worst)": "O(E log E)",
            "Time (Avg)": "O(E log E)",
            "Space": "O(V + E)",
            "Purpose": "Builds uniform spanning tree using cycle prevention via DSU"
        },
        {
            "Algorithm": "Prim's Algorithm + Priority Queue",
            "Paradigm": "Greedy + Min-Heap",
            "Time (Worst)": "O(E log V)",
            "Time (Avg)": "O(E log V)",
            "Space": "O(V + E)",
            "Purpose": "Expands tree radially from central power core vertex"
        },
        {
            "Algorithm": "Breadth-First Search (BFS)",
            "Paradigm": "Queue Level-Order Traversal",
            "Time (Worst)": "O(V + E)",
            "Time (Avg)": "O(V + E)",
            "Space": "O(V)",
            "Purpose": "Propagates electric power wavefront & computes shortest hops"
        },
        {
            "Algorithm": "Greedy Degree Strategy",
            "Paradigm": "Greedy Local Selection",
            "Time (Worst)": "O(V log V)",
            "Time (Avg)": "O(V log V)",
            "Space": "O(V)",
            "Purpose": "Rotates high-degree vertices (hubs/junctions) first"
        },
        {
            "Algorithm": "Greedy BFS Lookahead Agent",
            "Paradigm": "1-Step Lookahead Evaluation",
            "Time (Worst)": "O(V · (V + E))",
            "Time (Avg)": "O(V · (V + E))",
            "Space": "O(V)",
            "Purpose": "Simulates all rotations and picks maximum power gain"
        },
        {
            "Algorithm": "Backtracking / CSP Optimal Solver",
            "Paradigm": "Constraint Satisfaction Problem",
            "Time (Worst)": "O(4^V)",
            "Time (Avg)": "O(V)",
            "Space": "O(V)",
            "Purpose": "Prunes search space using spanning tree solution invariants"
        }
    ]

    df = pd.DataFrame(data)
    try:
        st.dataframe(df, width="stretch", hide_index=True)
    except Exception:
        st.dataframe(df, use_container_width=True, hide_index=True)


def render_daa_analytics_tab(game):
    """Renders live DAA analytics and metrics for the current game state."""
    st.markdown("### 🔬 Graph Theory & Network Invariants")
    
    stats = get_network_statistics(game.graph)
    c1, c2, c3, c4 = st.columns(4)
    with c1:
        st.metric("Total Vertices |V|", f"{stats['vertices']} nodes")
    with c2:
        st.metric("Active Edges |E|", f"{stats['active_edges']} / {stats['spanning_tree_target_edges']}")
    with c3:
        st.metric("Max Wavefront Radius", f"{stats['network_radius_hops']} hops")
    with c4:
        st.metric("Avg Degree d_avg", f"{stats['avg_degree']}")

    st.markdown("---")
    render_complexity_table()

    st.markdown("---")
    st.markdown("### ⚡ BFS Wavefront Expansion Breakdown")
    flow = compute_power_flow(game.graph)
    waves = flow['wavefront']

    if waves:
        wave_cols = st.columns(min(len(waves), 6))
        for idx, (dist, nodes) in enumerate(waves[:6]):
            col = wave_cols[idx % len(wave_cols)]
            with col:
                st.info(f"**Hop {dist}**\n\n{len(nodes)} tiles lit")
    else:
        st.warning("Network unpowered.")

    st.markdown("---")
    st.markdown("### ⏱️ Empirical Generator Benchmark Suite")
    st.write("Compare execution times of Spanning Tree algorithms across various grid sizes:")

    if st.button("🚀 Run Empirical DAA Benchmark", key="run_benchmark_btn"):
        sizes = [3, 5, 7, 9, 11]
        results = []

        progress_bar = st.progress(0)
        total_runs = len(sizes) * 3
        curr = 0

        for s in sizes:
            for algo in [GenerationAlgorithm.DFS, GenerationAlgorithm.KRUSKAL, GenerationAlgorithm.PRIM]:
                # Warmup & average of 5 runs
                times = []
                for _ in range(5):
                    g = NetGraph(s)
                    t0 = time.perf_counter()
                    generate_spanning_tree(g, algo)
                    t1 = time.perf_counter()
                    times.append((t1 - t0) * 1000)  # ms

                avg_ms = sum(times) / len(times)
                results.append({
                    "Grid Size": f"{s}x{s} (|V|={s*s})",
                    "N": s,
                    "Algorithm": algo.value,
                    "Avg Time (ms)": round(avg_ms, 3)
                })
                curr += 1
                progress_bar.progress(curr / total_runs)

        progress_bar.empty()
        bench_df = pd.DataFrame(results)

        # Pivot table for clean chart
        pivot_df = bench_df.pivot(index="Grid Size", columns="Algorithm", values="Avg Time (ms)")
        st.line_chart(pivot_df)
        try:
            st.dataframe(bench_df, width="stretch", hide_index=True)
        except Exception:
            st.dataframe(bench_df, use_container_width=True, hide_index=True)
