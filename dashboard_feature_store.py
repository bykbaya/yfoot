import streamlit as st
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
import streamlit.components.v1 as components

# --- Configuration ---
st.set_page_config(page_title="Feature Store Analytics", page_icon="🧬", layout="wide")

# --- Design System ---
st.markdown("""
    <style>
        @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;600;800&display=swap');
        
        .stApp {
            background-color: #0f172a;
            color: #f8fafc;
            font-family: 'Inter', sans-serif;
        }
        h1, h2, h3 {
            font-weight: 800;
            letter-spacing: -0.02em;
        }
        h1 {
            background: linear-gradient(135deg, #60a5fa 0%, #a78bfa 100%);
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
            font-size: 2.5rem !important;
            padding-bottom: 1rem;
        }
        .metric-card {
            background: rgba(30, 41, 59, 0.7);
            backdrop-filter: blur(10px);
            border: 1px solid rgba(255, 255, 255, 0.05);
            border-radius: 16px;
            padding: 1.5rem;
            margin-bottom: 1rem;
        }
        .verdict-box {
            background: linear-gradient(135deg, rgba(16, 185, 129, 0.1) 0%, rgba(6, 78, 59, 0.1) 100%);
            border: 1px solid #059669;
            border-radius: 16px;
            padding: 1.5rem;
            text-align: center;
            margin-bottom: 2rem;
        }
        .score-board {
            font-size: 3rem;
            font-weight: 800;
            color: #f8fafc;
            background: rgba(0,0,0,0.3);
            padding: 1rem 2rem;
            border-radius: 16px;
            border: 1px solid rgba(255,255,255,0.1);
            display: inline-block;
            margin: 1rem 0;
        }
        .insight-box {
            background: rgba(59, 130, 246, 0.1);
            border-left: 4px solid #3b82f6;
            padding: 1rem;
            border-radius: 0 8px 8px 0;
            margin: 1rem 0;
            font-size: 0.9rem;
            color: #e2e8f0;
        }
        
        /* Table Styling */
        .styled-table {
            width: 100%;
            border-collapse: collapse;
            margin: 25px 0;
            font-size: 0.9em;
            font-family: sans-serif;
            min-width: 400px;
            box-shadow: 0 0 20px rgba(0, 0, 0, 0.15);
        }
        .styled-table thead tr {
            background-color: #3b82f6;
            color: #ffffff;
            text-align: left;
        }
        .styled-table th, .styled-table td {
            padding: 12px 15px;
            border-bottom: 1px solid #334155;
            color: #e2e8f0;
        }
        .styled-table tbody tr:nth-of-type(even) {
            background-color: #1e293b;
        }
        .styled-table tbody tr:last-of-type {
            border-bottom: 2px solid #3b82f6;
        }
    </style>
""", unsafe_allow_html=True)

# --- Data Loading ---
@st.cache_data
def load_feature_store():
    base_path = "/Users/yabsaka/Desktop/yfoot/football-data-pipeline/data_output/feature_store"
    dim = pd.read_csv(f"{base_path}/dim_match_context.csv")
    fact = pd.read_csv(f"{base_path}/fact_analytics_vectors.csv")
    return dim, fact

try:
    dim_df, fact_df = load_feature_store()
except FileNotFoundError:
    st.error("Feature Store files not found. Run pipeline_feature_store.py first.")
    st.stop()

# --- Helper Functions ---
def render_mermaid(code):
    """Renders a Mermaid diagram using HTML/JS."""
    html_code = f"""
    <div class="mermaid">
    {code}
    </div>
    <script type="module">
        import mermaid from 'https://cdn.jsdelivr.net/npm/mermaid@10/dist/mermaid.esm.min.mjs';
        mermaid.initialize({{ startOnLoad: true, theme: 'dark', securityLevel: 'loose' }});
    </script>
    """
    components.html(html_code, height=600, scrolling=True)

def get_match_full_data(match_id, dim_df, fact_df):
    ctx = dim_df[dim_df['match_id'] == match_id].iloc[0]
    vectors = fact_df[fact_df['match_id'] == match_id]
    home_vec = vectors[vectors['venue'] == 'Home'].iloc[0]
    away_vec = vectors[vectors['venue'] == 'Away'].iloc[0]
    
    data = {
        'match_id': match_id,
        'date_id': ctx['date_id'],
        'home_name': ctx['home_team_name'],
        'away_name': ctx['away_team_name'],
        'home_score': ctx['home_score'],
        'away_score': ctx['away_score'],
        'temperature_c': ctx['temperature_c'],
        'home_momentum': home_vec['momentum_score'],
        'home_gdi': home_vec['gdi_index'],
        'home_fatigue': home_vec['fatigue_index'],
        'home_rpe': home_vec['rpe_index'],
        'home_xg': home_vec['xg_proxy'],
        'home_accuracy': home_vec['shot_accuracy'],
        'home_prob': home_vec['implied_probability'],
        'away_momentum': away_vec['momentum_score'],
        'away_gdi': away_vec['gdi_index'],
        'away_fatigue': away_vec['fatigue_index'],
        'away_rpe': away_vec['rpe_index'],
        'away_xg': away_vec['xg_proxy'],
        'away_accuracy': away_vec['shot_accuracy'],
        'away_prob': away_vec['implied_probability'],
    }
    return data

def get_team_history(team_name, dim_df, fact_df):
    team_vectors = fact_df[fact_df['team_name'] == team_name].merge(dim_df[['match_id', 'date_id']], on='match_id')
    team_vectors = team_vectors.sort_values('date_id')
    return team_vectors

def get_latest_team_stats(team_name, dim_df, fact_df):
    hist = get_team_history(team_name, dim_df, fact_df)
    if hist.empty:
        return None
    return hist.iloc[-1]

# --- Sidebar ---
st.sidebar.title("🧬 Feature Store")
mode = st.sidebar.radio("Mode", ["Match Analysis (Historique)", "Face-to-Face (Simulation)", "Team Pulse (Isolé)", "Warehouse Schema", "Dataset Overview (ML)"])

# --- MODE 1: MATCH ANALYSIS ---
if mode == "Match Analysis (Historique)":
    st.sidebar.markdown("---")
    st.sidebar.header("🔍 Sélection Match")
    matches = dim_df.sort_values('date_id', ascending=False)
    match_options = matches.apply(lambda x: f"{x['date_id']} - {x['home_team_name']} vs {x['away_team_name']}", axis=1)
    selected_match_label = st.sidebar.selectbox("Match", match_options)
    selected_match_id = matches.iloc[match_options.tolist().index(selected_match_label)]['match_id']
    
    data = get_match_full_data(selected_match_id, dim_df, fact_df)
    
    st.markdown(f"<div style='text-align: center;'><h1>{data['home_name']} <span style='color:#64748b; font-size:2rem;'>vs</span> {data['away_name']}</h1></div>", unsafe_allow_html=True)
    
    st.markdown(f"""
    <div style='text-align: center;'>
        <div class="score-board">{data['home_score']} - {data['away_score']}</div>
        <div style="color:#94a3b8; font-size:0.9rem; margin-top:0.5rem;">Score Final</div>
    </div>
    """, unsafe_allow_html=True)
    
    # Verdict
    home_prob = data['home_prob']
    away_prob = data['away_prob']
    confidence = max(home_prob, away_prob)
    favorite = data['home_name'] if home_prob > away_prob else data['away_name']
    
    st.markdown("### 🏆 Verdict & Prédiction")
    c1, c2 = st.columns([2,1])
    with c1:
        st.markdown(f"""
        <div class="verdict-box">
            <div style="font-size:1.2rem; font-weight:bold; color:#34d399;">Prédiction du Modèle</div>
            <div style="margin:1rem 0;">
                Favori : <strong>{favorite}</strong> (Confiance: {confidence*100:.1f}%)
            </div>
            <div style="font-size:0.9rem; color:#e2e8f0;">
                Momentum: <span style="color:#60a5fa">{data['home_momentum']:.2f}</span> vs <span style="color:#f472b6">{data['away_momentum']:.2f}</span>
            </div>
        </div>
        """, unsafe_allow_html=True)
    with c2:
        st.info("Données issues directement de `fact_analytics_vectors`. Ce sont les valeurs exactes vues par le modèle ML.")

    # Deep Stats with Pedagogy
    st.markdown("### 🔬 Deep Stats Comparison")
    
    def stat_row(label, val_home, val_away, desc):
        c1, c2, c3 = st.columns([1, 1, 2])
        with c1:
            st.metric(f"{label} ({data['home_name']})", f"{val_home:.2f}")
        with c2:
            st.metric(f"{label} ({data['away_name']})", f"{val_away:.2f}")
        with c3:
            st.markdown(f"<div style='margin-top:1rem; font-size:0.9rem; color:#94a3b8;'>ℹ️ {desc}</div>", unsafe_allow_html=True)
        st.markdown("---")

    stat_row("Momentum", data['home_momentum'], data['away_momentum'], 
             "**Dynamique de forme.** >2.0 indique une équipe en pleine confiance. <0 indique une méforme.")
    
    stat_row("GDI (Dominance)", data['home_gdi'], data['away_gdi'], 
             "**Game Dominance Index.** Positif = L'équipe crée plus de danger (Tirs/Corners) qu'elle n'en subit.")
    
    stat_row("xG Proxy", data['home_xg'], data['away_xg'], 
             "**Expected Goals Estimés.** Qualité des occasions créées sur les 5 derniers matchs.")
             
    stat_row("RPE (Efficiency)", data['home_rpe'], data['away_rpe'], 
             "**Recent Points Efficiency.** Capacité à transformer la domination en points. >1.2 = Réalisme élevé.")

# --- MODE 2: FACE-TO-FACE ---
elif mode == "Face-to-Face (Simulation)":
    st.sidebar.markdown("---")
    st.sidebar.header("⚔️ Simulateur")
    teams = sorted(fact_df['team_name'].unique())
    team_a = st.sidebar.selectbox("Home Team", teams, index=0)
    team_b = st.sidebar.selectbox("Away Team", teams, index=1)
    
    stats_a = get_latest_team_stats(team_a, dim_df, fact_df)
    stats_b = get_latest_team_stats(team_b, dim_df, fact_df)
    
    st.markdown(f"<div style='text-align: center;'><h1>{team_a} <span style='color:#64748b; font-size:2rem;'>vs</span> {team_b}</h1></div>", unsafe_allow_html=True)
    
    c1, c2 = st.columns(2)
    with c1:
        mom_diff = stats_a['momentum_score'] - stats_b['momentum_score']
        st.markdown(f"""
        <div class="metric-card">
            <div class="stat-label">Momentum Gap</div>
            <div class="big-stat">{mom_diff:.2f}</div>
            <div style="font-size:0.8rem; color:#94a3b8;">{team_a if mom_diff > 0 else team_b} leads</div>
        </div>
        """, unsafe_allow_html=True)
    with c2:
        gdi_diff = stats_a['gdi_index'] - stats_b['gdi_index']
        st.markdown(f"""
        <div class="metric-card">
            <div class="stat-label">GDI Gap</div>
            <div class="big-stat">{gdi_diff:.2f}</div>
            <div style="font-size:0.8rem; color:#94a3b8;">Dominance diff</div>
        </div>
        """, unsafe_allow_html=True)

    st.markdown("### 📈 Duel de Dynamiques")
    hist_a = get_team_history(team_a, dim_df, fact_df).tail(10)
    hist_b = get_team_history(team_b, dim_df, fact_df).tail(10)
    
    fig_mom = go.Figure()
    fig_mom.add_trace(go.Scatter(x=hist_a['date_id'], y=hist_a['momentum_score'], name=team_a, line=dict(color='#60a5fa', width=4)))
    fig_mom.add_trace(go.Scatter(x=hist_b['date_id'], y=hist_b['momentum_score'], name=team_b, line=dict(color='#f472b6', width=4)))
    fig_mom.update_layout(title="Momentum (10 derniers matchs)", paper_bgcolor='rgba(0,0,0,0)', font=dict(color='white'))
    st.plotly_chart(fig_mom, use_container_width=True)

# --- MODE 3: TEAM PULSE ---
elif mode == "Team Pulse (Isolé)":
    st.sidebar.markdown("---")
    teams = sorted(fact_df['team_name'].unique())
    selected_team = st.sidebar.selectbox("Select Team", teams)
    
    hist = get_team_history(selected_team, dim_df, fact_df)
    latest = hist.iloc[-1]
    
    st.markdown(f"<h1>{selected_team}</h1>", unsafe_allow_html=True)
    
    k1, k2, k3 = st.columns(3)
    k1.metric("Momentum", f"{latest['momentum_score']:.2f}")
    k2.metric("GDI (Dominance)", f"{latest['gdi_index']:.2f}")
    k3.metric("RPE (Efficacité)", f"{latest['rpe_index']:.2f}")
    
    st.markdown("### 📊 Évolution de la Saison")
    
    # 1. Momentum Chart
    st.subheader("1. Dynamique de Forme (Momentum)")
    fig_mom = px.line(hist, x='date_id', y='momentum_score', markers=True)
    fig_mom.update_traces(line_color='#60a5fa', line_width=3)
    fig_mom.add_hline(y=0, line_dash="dash", line_color="gray")
    fig_mom.update_layout(paper_bgcolor='rgba(0,0,0,0)', font=dict(color='white'), yaxis_title="Momentum Score")
    st.plotly_chart(fig_mom, use_container_width=True)
    st.info("Une courbe au-dessus de 0 indique une dynamique positive. Les pics indiquent les meilleures périodes de la saison.")
    
    # 2. GDI Chart
    st.subheader("2. Dominance Territoriale (GDI)")
    colors = ['#10b981' if v > 0 else '#ef4444' for v in hist['gdi_index']]
    fig_gdi = go.Figure(go.Bar(x=hist['date_id'], y=hist['gdi_index'], marker_color=colors))
    fig_gdi.update_layout(paper_bgcolor='rgba(0,0,0,0)', font=dict(color='white'), yaxis_title="GDI Index")
    st.plotly_chart(fig_gdi, use_container_width=True)
    st.info("Barres Vertes = Match dominé (plus d'occasions que l'adversaire). Barres Rouges = Match subi.")

# --- MODE 4: WAREHOUSE SCHEMA ---
elif mode == "Warehouse Schema":
    st.title("🏗️ Architecture des Entrepôts")
    
    tab1, tab2 = st.tabs(["Entrepôt 1: Star Schema (BI)", "Entrepôt 2: Feature Store (ML)"])
    
    with tab1:
        st.subheader("Architecture Classique (Kimball)")
        # Mermaid for Star Schema
        render_mermaid("""
        erDiagram
            FACT_MATCH {
                int match_id PK
                int home_team_id FK
                int away_team_id FK
                int date_id FK
                int stadium_id FK
                int home_score
                int away_score
            }
            DIM_TEAM {
                int team_id PK
                string name
                string city
            }
            DIM_DATE {
                int date_id PK
                string season
                string month
            }
            DIM_STADIUM {
                string name PK
                int capacity
                float lat
                float lon
            }
            DIM_COMPETITION {
                int id PK
                string name
                string country
            }
            DIM_WEATHER {
                int date_id FK
                string stadium FK
                float temp
            }
            FACT_TEAM_STATS {
                int match_id FK
                int team_id FK
                int shots
                int corners
            }

            FACT_MATCH }|--|| DIM_TEAM : "home/away"
            FACT_MATCH }|--|| DIM_DATE : "played_on"
            FACT_MATCH }|--|| DIM_STADIUM : "played_at"
            FACT_MATCH }|--|| DIM_COMPETITION : "part_of"
            FACT_TEAM_STATS }|--|| FACT_MATCH : "details"
            DIM_WEATHER }|--|| DIM_DATE : "linked"
        """)
        st.info("Ce schéma est optimisé pour le reporting et les requêtes SQL d'agrégation.")

    with tab2:
        st.subheader("Architecture Feature Store (Wide Table)")
        # Mermaid for Feature Store (Exact User Request)
        render_mermaid("""
        erDiagram
            dim_match_context ||--|| fact_analytics_vectors : "décrit"
            dim_team ||--|{ fact_analytics_vectors : "concerne"
            
            dim_match_context }|--|| dim_date : "se_passe_le"
            dim_match_context }|--|| dim_stadium : "se_joue_a"
            dim_match_context }|--|| dim_weather : "a_pour_meteo"
            dim_match_context }|--|| dim_competition : "appartient_a"

            dim_match_context {
                int match_id PK
                string home_team_name
                string away_team_name
                date match_date
                string stadium_name
                string weather_summary
                int attendance
            }

            fact_analytics_vectors {
                int match_id FK
                int team_id FK
                string metric_type "Dynamique/Spatio/Jeu"
                float travel_distance_km
                int rest_days
                float fatigue_index
                float home_fortress_index
                float momentum_score
                float form_3_diff
                float form_5_diff
                float elo_rating
                float gdi_index
                float xg_proxy
                float rpe_index
                float shot_accuracy
                float implied_probability
                float market_uncertainty
            }
            
            dim_team {
                int team_id PK
                string name
            }
            dim_date {
                int date_id PK
                string season
            }
            dim_stadium {
                string name PK
                int capacity
            }
            dim_weather {
                int date_id FK
                string stadium FK
                float temp
            }
            dim_competition {
                int id PK
                string name
            }
        """)
        st.info("Ce schéma montre comment les dimensions contextuelles (Date, Stade, Météo) alimentent le `Dim Match Context`, qui est ensuite lié au `Fact Analytics Vectors` pour l'entraînement ML.")

# --- MODE 5: DATASET OVERVIEW ---
elif mode == "Dataset Overview (ML)":
    st.title("🤖 ML Dataset Overview")
    st.markdown("Analyse des features disponibles pour l'entraînement des modèles.")
    
    # Detailed Feature Table
    st.subheader("📖 Dictionnaire Détaillé des Métriques Avancées")
    
    st.markdown("""
    <table class="styled-table">
        <thead>
            <tr>
                <th style="width:15%">Métrique</th>
                <th style="width:25%">Formule Mathématique</th>
                <th style="width:40%">Utilité Scientifique pour le ML</th>
                <th style="width:20%">Rôle dans le Modèle</th>
            </tr>
        </thead>
        <tbody>
            <tr>
                <td><strong>Momentum Score</strong></td>
                <td><code>ΔP_short - ΔP_long</code><br><em>Dérivée seconde de la forme (Points 3 derniers vs 5 derniers).</em></td>
                <td><strong>Détection de Rupture de Tendance (Regime Shift).</strong> Capture la dynamique non-linéaire temporelle. Agit comme un indicateur avancé ("Leading Indicator") capable de détecter une amélioration de performance avant qu'elle ne soit visible dans le classement général.</td>
                <td>Feature temporelle pour prédire les séries (Hot Hand Fallacy).</td>
            </tr>
            <tr>
                <td><strong>GDI (Game Dominance Index)</strong></td>
                <td><code>Σ(ΔShots + ΔCorners) / 2N</code><br><em>Moyenne glissante des différentiels de pression.</em></td>
                <td><strong>Réduction du Bruit Stochastique.</strong> Le score final est bruité (variance élevée). Le GDI offre un signal dense et continu de la "Force Latente" d'une équipe. Il augmente le rapport Signal/Bruit (SNR) du dataset.</td>
                <td>Proxy robuste de la possession dangereuse.</td>
            </tr>
            <tr>
                <td><strong>RPE (Recent Points Efficiency)</strong></td>
                <td><code>(3 * ΔGD_adj) / ΣPoints</code><br><em>Ratio Différentiel de Buts / Points Réels.</em></td>
                <td><strong>Indicateur de Régression vers la Moyenne.</strong> Quantifie la divergence entre la performance attendue (basée sur la domination) et la performance réalisée. Une valeur extrême signale une anomalie statistique (chance/malchance) qui tend à se corriger.</td>
                <td>Feature de correction (Residual Error Feature).</td>
            </tr>
            <tr>
                <td><strong>xG Proxy (Heuristic)</strong></td>
                <td><code>α * S_OT + β * S_Total</code><br><em>Combinaison linéaire pondérée (α=0.3, β=0.07).</em></td>
                <td><strong>Réduction de Dimensionnalité.</strong> Agrège plusieurs métriques offensives corrélées (colinéarité) en un estimateur scalaire robuste de la menace offensive, réduisant le risque d'overfitting sur des variables brutes bruitées.</td>
                <td>Estimateur de la puissance offensive (Attack Strength).</td>
            </tr>
            <tr>
                <td><strong>Fatigue Index</strong></td>
                <td><code>D_travel + λ(7 - T_rest)</code><br><em>Fonction de coût physiologique.</em></td>
                <td><strong>Modélisation de Contraintes Exogènes.</strong> Introduit une non-linéarité liée à la physiologie. Permet au modèle d'apprendre des interactions complexes (ex: une équipe forte performe mal après un long voyage), améliorant la généralisation.</td>
                <td>Facteur de pénalité conditionnelle.</td>
            </tr>
            <tr>
                <td><strong>Shot Accuracy</strong></td>
                <td><code>S_OT / S_Total</code><br><em>Ratio d'efficacité technique.</em></td>
                <td><strong>Normalisation de Volume.</strong> Distingue les stratégies à haute entropie ("Spray and Pray") des stratégies à haute précision. Ajoute de la granularité à la variable latente de "Qualité Offensive" au-delà du simple volume.</td>
                <td>Indicateur de réalisme (Clinicality).</td>
            </tr>
            <tr>
                <td><strong>Implied Probability</strong></td>
                <td><code>1 / Odds_Bookmaker</code><br><em>Inverse des cotes du marché.</em></td>
                <td><strong>Baseline Bayésienne.</strong> Représente l'apriori du marché ("Wisdom of the Crowds"). Le modèle ML l'utilise comme point de référence pour apprendre les résidus (là où le marché se trompe), maximisant l'Alpha.</td>
                <td>Feature de référence (Benchmark).</td>
            </tr>
        </tbody>
    </table>
    """, unsafe_allow_html=True)
    
    # Correlations
    st.subheader("🔥 Corrélations (Heatmap)")
    cols = ['momentum_score', 'gdi_index', 'fatigue_index', 'rpe_index', 'xg_proxy', 'result_points']
    corr = fact_df[cols].corr()
    fig = px.imshow(corr, text_auto=True, color_continuous_scale='RdBu_r')
    fig.update_layout(paper_bgcolor='rgba(0,0,0,0)', font=dict(color='white'))
    st.plotly_chart(fig, use_container_width=True)
