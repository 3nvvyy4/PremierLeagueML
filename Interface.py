import ast
import json
from itertools import permutations
import numpy as np
import pandas as pd
import streamlit as st
from pathlib import Path

st.set_page_config(
    page_title="2026 Premier League Simulator",
    page_icon="⚽",
    layout="wide",
)

TEAMS_2026 = [
    "Arsenal", "Man City", "Liverpool", "Brighton", "Leeds",
    "Brentford", "Chelsea", "Bournemouth", "Hull", "Spurs",
    "Aston Villa", "Newcastle", "Everton", "Coventry", "Nottm Forest",
    "Fulham", "Ipswich Town", "Sunderland", "Man Utd", "Palace",
]

TEAM_ALIASES = {
    "Tottenham": "Spurs",
    "Man United": "Man Utd",
    "Crystal Palace": "Palace",
    "Ipswich": "Ipswich Town",
    "Nott'm Forest": "Nottm Forest",
}


@st.cache_resource
def load_notebook_functions(nb_path: str = "Training.ipynb") -> dict:
    """Extracts only function definitions (def ...) from Training.ipynb."""
    with open(nb_path, "r", encoding="utf-8") as f:
        nb = json.load(f)

    namespace = {"np": np, "pd": pd}
    for cell in nb.get("cells", []):
        if cell.get("cell_type") != "code":
            continue
        source = "".join(cell.get("source", []))
        try:
            tree = ast.parse(source)
        except SyntaxError:
            continue
        for node in tree.body:
            if isinstance(node, ast.FunctionDef):
                fn_code = ast.get_source_segment(source, node)
                if fn_code:
                    exec(fn_code, namespace)
    return namespace


nb_funcs = load_notebook_functions("Training.ipynb")
simulate_season = nb_funcs["simulate_season"]
compute_expected_goals = nb_funcs["compute_expected_goals"]


def build_2026_inputs(
    stats_df: pd.DataFrame | None,
    n_seasons: int = 3,
    promoted_attack: float = 0.85,
    promoted_defense: float = 1.15,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    fixtures_df = pd.DataFrame(
        [(2026, h, a) for h, a in permutations(TEAMS_2026, 2)],
        columns=["Season", "HomeTeam", "AwayTeam"],
    )

    if stats_df is None or stats_df.empty:
        stats_2026 = pd.DataFrame({
            "Season": 2026,
            "Team": TEAMS_2026,
            "avg_goals_for": 1.45,
            "attack_rating": 1.0,
            "defense_rating": 1.0,
        })
        return stats_2026, fixtures_df

    recent_seasons = sorted(stats_df["Season"].dropna().unique())[-n_seasons:]
    weights = {s: float(i + 1) for i, s in enumerate(recent_seasons)}
    sub = stats_df[stats_df["Season"].isin(recent_seasons)].copy()
    sub["Team"] = sub["Team"].replace(TEAM_ALIASES)
    sub["w"] = sub["Season"].map(weights)

    league_goal_rate = float(np.average(sub["avg_goals_for"], weights=sub["w"]))
    rows = []
    for team, grp in sub.groupby("Team"):
        w = grp["w"].to_numpy(dtype=float)
        rows.append({
            "Team": team,
            "attack_rating": float(np.average(grp["attack_rating"], weights=w)),
            "defense_rating": float(np.average(grp["defense_rating"], weights=w)),
        })
    blended = pd.DataFrame(rows).set_index("Team")

    stats_2026 = pd.DataFrame({
        "Season": 2026,
        "Team": TEAMS_2026,
        "avg_goals_for": league_goal_rate,
        "attack_rating": [
            float(blended.loc[t, "attack_rating"]) if t in blended.index else promoted_attack
            for t in TEAMS_2026
        ],
        "defense_rating": [
            float(blended.loc[t, "defense_rating"]) if t in blended.index else promoted_defense
            for t in TEAMS_2026
        ],
    })
    return stats_2026, fixtures_df

@st.cache_data
def load_stats_from_folder(folder: str = "Seasons_csv") -> pd.DataFrame | None:
    csv_files = sorted(Path(folder).glob("*.csv"))
    if not csv_files:
        return None

    frames = []
    for path in csv_files:
        df = pd.read_csv(path)
        # Only keep files that already have pre-computed rating columns
        required = {"Season", "Team", "avg_goals_for", "attack_rating", "defense_rating"}
        if required.issubset(df.columns):
            frames.append(df)

    if not frames:
        return None
    return pd.concat(frames, ignore_index=True)


# --- Streamlit UI ---
st.title("⚽ 2026 Premier League Monte Carlo Simulator")

with st.sidebar:
    st.header("Settings")
    n_sims = st.slider("Simulations", 500, 20000, 5000, 500)
    seed = st.number_input("Random seed", 0, 999999, 42, 1)
    n_seasons = st.slider("Seasons blended", 1, 5, 3, 1)
    promoted_attack = st.slider("Promoted attack", 0.50, 1.20, 0.85, 0.05)
    promoted_defense = st.slider("Promoted defense", 0.80, 1.50, 1.15, 0.05)
    uploaded_stats = st.file_uploader("Upload historical `stats` CSV", type=["csv"])

stats_df = pd.read_csv(uploaded_stats) if uploaded_stats is not None else load_stats_from_folder("Seasons_csv")
base_stats, fixtures_2026 = build_2026_inputs(stats_df, n_seasons, promoted_attack, promoted_defense)

with st.expander("Edit 2026 Team Ratings", expanded=(stats_df is None)):
    edited_stats = st.data_editor(
        base_stats[["Team", "attack_rating", "defense_rating", "avg_goals_for"]],
        use_container_width=True,
        hide_index=True,
        disabled=["Team"],
    )
    edited_stats["Season"] = 2026

results = simulate_season(
    season=2026,
    stats_df=edited_stats,
    matches_df=fixtures_2026,
    n_sims=n_sims,
    seed=int(seed),
).reset_index(drop=True)

top = results.iloc[0]
c1, c2, c3 = st.columns(3)
c1.metric("Title Favorite", top["Team"])
c2.metric("Avg Points", f"{top['avg_sim_points']:.1f}")
c3.metric("Title Probability", f"{top['title_prob_%']:.2f}%")

tab1, tab2, tab3 = st.tabs(["Projected Standings", "Title Chart", "Head-to-Head"])

with tab1:
    st.dataframe(
        results.style.format({"avg_sim_points": "{:.2f}", "title_prob_%": "{:.2f}%"}),
        use_container_width=True,
        hide_index=True,
    )

with tab2:
    st.bar_chart(results.set_index("Team")[["title_prob_%"]])

with tab3:
    h_col, a_col = st.columns(2)
    home = h_col.selectbox("Home Team", TEAMS_2026, index=0)
    away = a_col.selectbox("Away Team", TEAMS_2026, index=1)
    if home != away:
        idx_stats = edited_stats.set_index("Team")
        rate = float(idx_stats["avg_goals_for"].mean())
        lh, la = compute_expected_goals(home, away, idx_stats, rate)
        rng = np.random.default_rng(int(seed))
        hg = rng.poisson(lh, 10000)
        ag = rng.poisson(la, 10000)

        m1, m2, m3 = st.columns(3)
        m1.metric(f"{home} Win", f"{np.mean(hg > ag) * 100:.1f}%", f"λ = {lh:.2f}")
        m2.metric("Draw", f"{np.mean(hg == ag) * 100:.1f}%")
        m3.metric(f"{away} Win", f"{np.mean(ag > hg) * 100:.1f}%", f"λ = {la:.2f}")