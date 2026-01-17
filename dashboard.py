import streamlit as st
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
import numpy as np

# --- Configuration de la Page ---
st.set_page_config(
    page_title="YFoot Expert Analytics",
    page_icon="⚽",
    layout="wide",
    initial_sidebar_state="expanded"
)

# --- Design System & CSS (Expert Level) ---
st.markdown("""
    <style>
        @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;600;800&display=swap');
        
        /* Global Theme */
        .stApp {
            background-color: #0f172a;
            color: #f8fafc;
            font-family: 'Inter', sans-serif;
        }
        
        /* Typography */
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
        h3 {
            color: #94a3b8;
            font-size: 1.1rem !important;
            text-transform: uppercase;
            letter-spacing: 0.05em;
            margin-top: 1.5rem;
        }
        
        /* Cards & Containers */
        .metric-card {
            background: rgba(30, 41, 59, 0.7);
            backdrop-filter: blur(10px);
            border: 1px solid rgba(255, 255, 255, 0.05);
            border-radius: 16px;
            padding: 1.5rem;
            margin-bottom: 1rem;
            transition: transform 0.2s ease;
        }
        .metric-card:hover {
            transform: translateY(-2px);
            border-color: #3b82f6;
        }
        
        /* Custom Metrics */
        .big-stat {
            font-size: 2rem;
            font-weight: 800;
            color: #f8fafc;
        }
        .stat-label {
            font-size: 0.8rem;
            color: #94a3b8;
            text-transform: uppercase;
            letter-spacing: 0.05em;
        }
        
        /* Pedagogic Tooltip Box */
        .insight-box {
            background: rgba(59, 130, 246, 0.1);
            border-left: 4px solid #3b82f6;
            padding: 1rem;
            border-radius: 0 8px 8px 0;
            margin: 1rem 0;
            font-size: 0.9rem;
            color: #e2e8f0;
        }
        .insight-title {
            color: #60a5fa;
            font-weight: 600;
            margin-bottom: 0.5rem;
            display: flex;
            align-items: center;
            gap: 0.5rem;
        }
        
        /* Verdict Section */
        .verdict-box {
            background: linear-gradient(135deg, rgba(16, 185, 129, 0.1) 0%, rgba(6, 78, 59, 0.1) 100%);
            border: 1px solid #059669;
            border-radius: 16px;
            padding: 1.5rem;
            text-align: center;
            margin-bottom: 2rem;
        }
        
        /* Score Board */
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
        
        /* Glossary Table */
        .glossary-table {
            width: 100%;
            border-collapse: collapse;
            margin-top: 1rem;
            color: #cbd5e1;
        }
        .glossary-table th {
            text-align: left;
            padding: 0.75rem;
            border-bottom: 1px solid #334155;
            color: #60a5fa;
            font-weight: 600;
        }
        .glossary-table td {
            padding: 0.75rem;
            border-bottom: 1px solid #1e293b;
            font-size: 0.9rem;
            vertical-align: top;
        }
        
        /* Sidebar Styling */
        section[data-testid="stSidebar"] {
            background-color: #1e293b;
            border-right: 1px solid rgba(255,255,255,0.05);
        }
    </style>
""", unsafe_allow_html=True)

# --- Data Loading ---
@st.cache_data
def load_data():
    # Load the experimental mart
    df = pd.read_csv("/Users/yabsaka/Desktop/yfoot/football-data-pipeline/data_output/gold_marts/mart_experimental_features.csv")
    return df

try:
    df = load_data()
except FileNotFoundError:
    st.error("Data file not found. Please run the pipeline first.")
    st.stop()

# --- Helper Functions ---
def get_team_latest_stats(team_name, df):
    """Get the most recent stats for a team."""
    team_matches = df[(df['home_name'] == team_name) | (df['away_name'] == team_name)].sort_values('date_id', ascending=False)
    if team_matches.empty:
        return None
    last_match = team_matches.iloc[0]
    
    # Determine if team was home or away to grab correct columns
    is_home = last_match['home_name'] == team_name
    
    # Handle potential missing Elo if not in CSV yet (though we fixed it)
    home_elo = last_match.get('home_elo', 1500)
    away_elo = last_match.get('away_elo', 1500)
    
    stats = {
        'team_name': team_name,
        'elo': home_elo if is_home else away_elo,
        'momentum': last_match['home_momentum'] if is_home else last_match['away_momentum'],
        'gdi': last_match['gdi_rolling'] if is_home else -last_match['gdi_rolling'], # GDI is Home-Away diff, so invert for Away
        'form_3': last_match['form_3_diff'] if is_home else -last_match['form_3_diff'], # Approx proxy
        'rpe': last_match.get('home_rpe', 0) if is_home else last_match.get('away_rpe', 0),
        'xg': last_match.get('home_xg', 0) if is_home else last_match.get('away_xg', 0),
        'accuracy': last_match.get('home_shot_accuracy', 0) if is_home else last_match.get('away_shot_accuracy', 0),
        'last_date': last_match['date_id']
    }
    return stats

def get_team_history(team_name, df):
    """Get historical momentum/elo for charts."""
    team_matches = df[(df['home_name'] == team_name) | (df['away_name'] == team_name)].sort_values('date_id')
    
    history = []
    for _, row in team_matches.iterrows():
        is_home = row['home_name'] == team_name
        history.append({
            'date_id': str(row['date_id']),
            'momentum': row['home_momentum'] if is_home else row['away_momentum'],
            'elo': row.get('home_elo', 1500) if is_home else row.get('away_elo', 1500),
            'gdi': row['gdi_rolling'] if is_home else -row['gdi_rolling']
        })
    return pd.DataFrame(history)

# --- Sidebar Navigation ---
st.sidebar.title("🧭 Navigation")
mode = st.sidebar.radio("Mode d'Analyse", ["Match Analysis (Historique)", "Face-to-Face (Simulation)", "Team Pulse (Isolé)"])

# --- MODE 1: MATCH ANALYSIS (HISTORICAL) ---
if mode == "Match Analysis (Historique)":
    st.sidebar.markdown("---")
    st.sidebar.header("🔍 Sélection Match")
    
    teams = sorted(list(set(df['home_name'].unique()) | set(df['away_name'].unique())))
    selected_team = st.sidebar.selectbox("Équipe", teams, index=teams.index("Manchester City") if "Manchester City" in teams else 0)
    
    team_matches = df[(df['home_name'] == selected_team) | (df['away_name'] == selected_team)].sort_values('date_id', ascending=False)
    match_options = team_matches.apply(lambda x: f"{x['date_id']} - {x['home_name']} vs {x['away_name']}", axis=1)
    selected_match_label = st.sidebar.selectbox("Match", match_options)
    selected_match_id = team_matches.iloc[match_options.tolist().index(selected_match_label)]['match_id']
    
    match_data = df[df['match_id'] == selected_match_id].iloc[0]
    
    # Header with Score
    st.markdown(f"<div style='text-align: center;'><h1>{match_data['home_name']} <span style='color:#64748b; font-size:2rem;'>vs</span> {match_data['away_name']}</h1></div>", unsafe_allow_html=True)
    
    # Score Display
    home_score = match_data.get('home_score', '-')
    away_score = match_data.get('away_score', '-')
    st.markdown(f"""
    <div style='text-align: center;'>
        <div class="score-board">
            {home_score} - {away_score}
        </div>
        <div style="color:#94a3b8; font-size:0.9rem; margin-top:0.5rem;">Score Final</div>
    </div>
    """, unsafe_allow_html=True)
    
    # Verdict Card
    home_prob = match_data['implied_prob_home']
    market_favorite = "Home" if home_prob > match_data['implied_prob_away'] else "Away"
    confidence = max(home_prob, match_data['implied_prob_away'])
    
    st.markdown("### 🏆 Verdict & Prédiction")
    
    col_v1, col_v2 = st.columns([2, 1])
    with col_v1:
        st.markdown(f"""
        <div class="verdict-box">
            <div style="font-size:1.2rem; font-weight:bold; color:#34d399;">Prédiction du Modèle</div>
            <div style="margin:1rem 0;">
                Favori : <strong>{match_data['home_name'] if market_favorite == 'Home' else match_data['away_name']}</strong> 
                (Confiance: {confidence*100:.1f}%)
            </div>
            <div style="font-size:0.9rem; color:#e2e8f0; margin-top:0.5rem;">
                <span style="color:#60a5fa;">Elo Diff: {match_data['elo_difference']:.0f}</span> 
                (Home: {match_data['home_elo']:.0f} vs Away: {match_data['away_elo']:.0f})
            </div>
            <div style="font-size:0.9rem; color:#e2e8f0;">
                <span style="color:#f472b6;">GDI: {match_data['gdi_rolling']:.2f}</span>
                (Positif = Avantage Home)
            </div>
        </div>
        """, unsafe_allow_html=True)
    with col_v2:
        st.info("""
        **Comprendre la Confiance :**
        Calculée à partir des probabilités implicites du marché (cotes).
        - **>60%** : Favori solide.
        - **45-60%** : Avantage léger.
        - **<45%** : Match très incertain (Toss-up).
        """)

    # Momentum Chart (Contextual)
    st.markdown("### 📉 Dynamique Comparée (Momentum)")
    
    hist_home = get_team_history(match_data['home_name'], df)
    hist_away = get_team_history(match_data['away_name'], df)
    
    # Filter to show only up to this match date
    current_date = str(match_data['date_id'])
    hist_home = hist_home[hist_home['date_id'] <= current_date].tail(10)
    hist_away = hist_away[hist_away['date_id'] <= current_date].tail(10)
    
    fig_mom = go.Figure()
    fig_mom.add_trace(go.Scatter(x=hist_home['date_id'], y=hist_home['momentum'], name=match_data['home_name'], line=dict(color='#60a5fa', width=3)))
    fig_mom.add_trace(go.Scatter(x=hist_away['date_id'], y=hist_away['momentum'], name=match_data['away_name'], line=dict(color='#f472b6', width=3)))
    
    fig_mom.update_layout(
        title="Momentum sur les 10 derniers matchs (avant ce match)",
        paper_bgcolor='rgba(0,0,0,0)',
        plot_bgcolor='rgba(0,0,0,0)',
        font=dict(color='white'),
        xaxis=dict(title="Chronologie des Matchs (Date ID)", showgrid=False),
        yaxis=dict(title="Score de Momentum (Forme)", showgrid=True, gridcolor='rgba(255,255,255,0.1)'),
        annotations=[
            dict(
                x=0.5,
                y=1.1,
                xref="paper",
                yref="paper",
                text="> 0 = Dynamique Positive | < 0 = Dynamique Négative",
                showarrow=False,
                font=dict(size=12, color="#94a3b8")
            )
        ]
    )
    st.plotly_chart(fig_mom, use_container_width=True)
    
    st.markdown("""
    <div class="insight-box">
        <div class="insight-title">💡 Comment lire ce graphique ?</div>
        <p>Le <strong>Momentum</strong> mesure la dynamique de forme. Une courbe ascendante indique une équipe qui s'améliore match après match.</p>
        <p><strong>Croisement :</strong> Si la courbe de l'outsider croise celle du favori vers le haut juste avant le match, c'est un signal fort de "Upset" (surprise) potentiel.</p>
    </div>
    """, unsafe_allow_html=True)
    
    # --- GLOSSARY SECTION ---
    st.markdown("### 📚 Glossaire des Stats Avancées")
    st.markdown("""
    <table class="glossary-table">
        <thead>
            <tr>
                <th style="width:20%;">Métrique</th>
                <th style="width:40%;">Description & Science</th>
                <th style="width:40%;">Interprétation Stratégique</th>
            </tr>
        </thead>
        <tbody>
            <tr>
                <td><strong>Elo Difference</strong></td>
                <td>Différence absolue de score Elo. L'Elo est un "skill score" mis à jour après chaque match. Une différence de +100 points équivaut historiquement à ~60% de chances de victoire.</td>
                <td>C'est la colonne vertébrale de la prédiction. Si l'écart est grand (>150), la surprise est rare. Si l'écart est faible (<50), le match est un "toss-up".</td>
            </tr>
            <tr>
                <td><strong>Momentum</strong></td>
                <td>Accélération de la forme (Points récents vs Points passés). Comme la vélocité en physique, cela détecte les points d'inflexion (ex: +9 = pic de forme).</td>
                <td>Détecte les équipes en "feu" ou en "crise" avant que le classement ne le reflète. Une équipe avec un Momentum > 2 est dangereuse même si mal classée.</td>
            </tr>
            <tr>
                <td><strong>GDI (Game Dominance Index)</strong></td>
                <td>Moyenne des différentiels de Tirs et Corners. Proxy de la possession territoriale et de la pression.</td>
                <td>Mesure qui "domine" le jeu, indépendamment de la chance ou du score final. Un GDI positif prédit souvent des buts futurs (xG proxy).</td>
            </tr>
            <tr>
                <td><strong>Fatigue Index</strong></td>
                <td>Calculé via Distance Voyage (km) + Jours de Repos. Basé sur la littérature sportive sur la récupération.</td>
                <td>Un index élevé (>1.5) chez l'équipe à l'extérieur augmente drastiquement le risque de contre-performance en fin de match (75e minute+).</td>
            </tr>
            <tr>
                <td><strong>Home Fortress</strong></td>
                <td>Points à domicile pondérés par la capacité du stade. Quantifie l'avantage du terrain "hostile".</td>
                <td>Anfield ou Old Trafford ont des scores élevés. Un score > 5 indique un stade où même les favoris perdent des points.</td>
            </tr>
            <tr>
                <td><strong>Form Efficiency (FED)</strong></td>
                <td>Différentiel d'efficacité Buts Marqués vs Encaissés sur court/moyen terme.</td>
                <td>"Leak vs Strike". Un FED négatif alors que le GDI est positif indique une équipe qui domine mais ne sait pas finir (ou a un mauvais gardien).</td>
            </tr>
             <tr>
                <td><strong>Implied Probability</strong></td>
                <td>Probabilité dérivée des cotes des bookmakers (1/Cote). Représente la "sagesse de la foule".</td>
                <td>Sert de point de référence. Si notre modèle (Elo/Momentum) contredit le marché, c'est là qu'est la "Value".</td>
            </tr>
        </tbody>
    </table>
    """, unsafe_allow_html=True)


# --- MODE 2: FACE-TO-FACE (SIMULATION) ---
elif mode == "Face-to-Face (Simulation)":
    st.sidebar.markdown("---")
    st.sidebar.header("⚔️ Simulateur")
    
    teams = sorted(list(set(df['home_name'].unique()) | set(df['away_name'].unique())))
    team_a = st.sidebar.selectbox("Équipe A (Domicile)", teams, index=0)
    team_b = st.sidebar.selectbox("Équipe B (Extérieur)", teams, index=1)
    
    if team_a == team_b:
        st.error("Sélectionnez deux équipes différentes.")
        st.stop()
        
    stats_a = get_team_latest_stats(team_a, df)
    stats_b = get_team_latest_stats(team_b, df)
    
    st.markdown(f"<div style='text-align: center;'><h1>{team_a} <span style='color:#64748b; font-size:2rem;'>vs</span> {team_b}</h1></div>", unsafe_allow_html=True)
    st.markdown("<div style='text-align: center; color:#94a3b8; margin-bottom:2rem;'>Simulation basée sur les dernières stats connues</div>", unsafe_allow_html=True)
    
    # Comparison Metrics
    c1, c2, c3 = st.columns(3)
    
    elo_diff = abs(stats_a['elo'] - stats_b['elo'])
    favorite = team_a if stats_a['elo'] > stats_b['elo'] else team_b
    
    with c1:
        st.markdown(f"""
        <div class="metric-card">
            <div class="stat-label">Elo Advantage</div>
            <div class="big-stat" style="color:{'#10b981' if favorite==team_a else '#ef4444'}">
                {'+' if favorite==team_a else ''}{stats_a['elo'] - stats_b['elo']:.0f}
            </div>
            <div style="font-size:0.8rem; color:#94a3b8;">Avantage théorique pour {favorite}</div>
        </div>
        """, unsafe_allow_html=True)
        
    with c2:
        mom_diff = stats_a['momentum'] - stats_b['momentum']
        st.markdown(f"""
        <div class="metric-card">
            <div class="stat-label">Momentum Gap</div>
            <div class="big-stat">{mom_diff:.2f}</div>
            <div style="font-size:0.8rem; color:#94a3b8;">
                {team_a if mom_diff > 0 else team_b} a une meilleure dynamique.
            </div>
        </div>
        """, unsafe_allow_html=True)
        
    with c3:
        # Simple Radar
        categories = ['Elo', 'Momentum', 'GDI', 'Form']
        fig_radar = go.Figure()
        
        # Normalize roughly for viz (Elo/200, Mom*2, GDI*5)
        vals_a = [stats_a['elo']/200, stats_a['momentum']+5, stats_a['gdi']+5, stats_a['form_3']+5]
        vals_b = [stats_b['elo']/200, stats_b['momentum']+5, stats_b['gdi']+5, stats_b['form_3']+5]
        
        fig_radar.add_trace(go.Scatterpolar(r=vals_a, theta=categories, fill='toself', name=team_a, line_color='#60a5fa'))
        fig_radar.add_trace(go.Scatterpolar(r=vals_b, theta=categories, fill='toself', name=team_b, line_color='#f472b6'))
        
        fig_radar.update_layout(polar=dict(radialaxis=dict(visible=False)), paper_bgcolor='rgba(0,0,0,0)', margin=dict(t=20, b=20, l=20, r=20), showlegend=False)
        st.plotly_chart(fig_radar, use_container_width=True)

    # Deep Stats Comparison
    st.markdown("### 🔬 Deep Stats Comparison")
    
    col_d1, col_d2, col_d3 = st.columns(3)
    
    with col_d1:
        st.markdown("**Shot Accuracy**")
        st.progress(min(stats_a['accuracy'], 1.0))
        st.caption(f"{team_a}: {stats_a['accuracy']*100:.1f}%")
        st.progress(min(stats_b['accuracy'], 1.0))
        st.caption(f"{team_b}: {stats_b['accuracy']*100:.1f}%")
        st.markdown("*Précision des tirs (Cadrés / Total). Indique le réalisme offensif.*")
        
    with col_d2:
        st.markdown("**xG Proxy (5 matchs)**")
        st.metric(label=team_a, value=f"{stats_a['xg']:.2f}")
        st.metric(label=team_b, value=f"{stats_b['xg']:.2f}")
        st.markdown("*Qualité estimée des occasions créées récemment.*")
        
    with col_d3:
        st.markdown("**Recent Points Efficiency (RPE)**")
        st.metric(label=team_a, value=f"{stats_a['rpe']:.2f}")
        st.metric(label=team_b, value=f"{stats_b['rpe']:.2f}")
        st.markdown("*Efficacité à convertir la domination en points. >1.2 = Sur-performance.*")

    # Momentum Comparison Chart
    st.markdown("### 📈 Duel de Dynamiques")
    
    hist_a = get_team_history(team_a, df).tail(15)
    hist_b = get_team_history(team_b, df).tail(15)
    
    fig_mom_sim = go.Figure()
    fig_mom_sim.add_trace(go.Scatter(x=hist_a['date_id'], y=hist_a['momentum'], name=team_a, line=dict(color='#60a5fa', width=4)))
    fig_mom_sim.add_trace(go.Scatter(x=hist_b['date_id'], y=hist_b['momentum'], name=team_b, line=dict(color='#f472b6', width=4)))
    
    fig_mom_sim.update_layout(
        title="Trajectoires de Momentum (15 derniers matchs)",
        paper_bgcolor='rgba(0,0,0,0)',
        plot_bgcolor='rgba(0,0,0,0)',
        font=dict(color='white'),
        xaxis=dict(title="Chronologie des Matchs (Date ID)", showgrid=False),
        yaxis=dict(title="Score de Momentum (Forme)", showgrid=True, gridcolor='rgba(255,255,255,0.1)'),
        annotations=[
            dict(
                x=0.5,
                y=1.1,
                xref="paper",
                yref="paper",
                text="> 0 = Dynamique Positive | < 0 = Dynamique Négative",
                showarrow=False,
                font=dict(size=12, color="#94a3b8")
            )
        ]
    )
    st.plotly_chart(fig_mom_sim, use_container_width=True)
    
    st.markdown("""
    <div class="insight-box">
        <div class="insight-title">🧠 Interprétation Stratégique</div>
        <p>Ce graphique permet de voir qui arrive en position de force.</p>
        <ul>
            <li><strong>Courbes divergentes :</strong> L'écart de niveau se creuse. Le favori est probablement solide.</li>
            <li><strong>Courbes convergentes :</strong> L'outsider rattrape son retard. Match piège par excellence.</li>
            <li><strong>Pic soudain :</strong> Attention à la "sur-performance" temporaire (souvent suivie d'une correction).</li>
        </ul>
    </div>
    """, unsafe_allow_html=True)


# --- MODE 3: TEAM PULSE (ISOLATED) ---
elif mode == "Team Pulse (Isolé)":
    st.sidebar.markdown("---")
    st.sidebar.header("❤️ Pouls de l'Équipe")
    
    teams = sorted(list(set(df['home_name'].unique()) | set(df['away_name'].unique())))
    selected_team = st.sidebar.selectbox("Sélectionner une Équipe", teams)
    
    stats = get_team_latest_stats(selected_team, df)
    hist = get_team_history(selected_team, df)
    
    st.markdown(f"<h1>{selected_team}</h1>", unsafe_allow_html=True)
    
    # KPI Row
    k1, k2, k3, k4 = st.columns(4)
    k1.metric("Elo Rating", f"{stats['elo']:.0f}")
    k2.metric("Momentum Actuel", f"{stats['momentum']:.2f}")
    k3.metric("GDI (Dominance)", f"{stats['gdi']:.2f}")
    k4.metric("Dernier Match", str(stats['last_date']))
    
    st.markdown("""
    <div class="insight-box">
        <div class="insight-title">ℹ️ Guide d'Interprétation des KPIs</div>
        <ul>
            <li><strong>Elo Rating :</strong> >1800 = Top Tier (Ligue des Champions). <1600 = Lutte pour le maintien.</li>
            <li><strong>Momentum :</strong> >2.0 = En feu (Série de victoires). < -2.0 = En crise. Autour de 0 = Forme stable.</li>
            <li><strong>GDI :</strong> Positif = L'équipe domine ses matchs (plus de tirs/corners que l'adversaire). Négatif = L'équipe subit.</li>
        </ul>
    </div>
    """, unsafe_allow_html=True)
    
    # Charts
    st.markdown("### 📊 Évolution de la Saison")
    
    tab1, tab2 = st.tabs(["Elo & Performance", "Dominance (GDI)"])
    
    with tab1:
        fig_elo = px.line(hist, x='date_id', y='elo', title='Évolution du Score Elo', markers=True)
        fig_elo.update_traces(line_color='#a78bfa')
        fig_elo.update_layout(paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)', font=dict(color='white'))
        st.plotly_chart(fig_elo, use_container_width=True)
        st.markdown("*Le score Elo augmente après chaque victoire et baisse après chaque défaite. La pente indique la régularité.*")
        
    with tab2:
        # Bar chart for GDI
        colors = ['#10b981' if v > 0 else '#ef4444' for v in hist['gdi']]
        fig_gdi = go.Figure(go.Bar(x=hist['date_id'], y=hist['gdi'], marker_color=colors))
        fig_gdi.update_layout(title="Dominance par Match (GDI)", paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)', font=dict(color='white'))
        st.plotly_chart(fig_gdi, use_container_width=True)
        st.markdown("*Barres Vertes = Match dominé territorialement. Barres Rouges = Match subi. Une équipe peut gagner en subissant (contre-attaque), mais c'est moins durable.*")

# --- Footer ---
st.markdown("---")
st.markdown("""
<div style="text-align: center; color: #64748b; font-size: 0.8rem;">
    YFoot Advanced Analytics • Powered by DuckDB & Streamlit
</div>
""", unsafe_allow_html=True)
