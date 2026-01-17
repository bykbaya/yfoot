import streamlit as st
import pandas as pd
import duckdb
import plotly.express as px
import plotly.graph_objects as go
import joblib
import numpy as np
import shap
from search_agent import GroundedAgent
import os

# Page Config
st.set_page_config(page_title="YFoot Advanced Dashboard", layout="wide")

# Custom CSS for Elite UI
st.markdown("""
<style>
    .reportview-container { background: #0e1117; }
    .main { background: #0e1117; }
    .stMetric { background: #1f2937; padding: 15px; border-radius: 10px; border-left: 5px solid #3b82f6; }
    .agent-box { background: #111827; border: 1px solid #374151; padding: 20px; border-radius: 15px; }
    .binary-win { color: #10b981; font-weight: bold; }
    .binary-loose { color: #ef4444; font-weight: bold; }
    .shap-pos { color: #10b981; }
    .shap-neg { color: #ef4444; }
</style>
""", unsafe_allow_html=True)

# LOAD DATA & MODELS
@st.cache_resource
def load_resources():
    con = duckdb.connect('football_advanced.db')
    agent = GroundedAgent()
    features = joblib.load('model_features.pkl')
    # Load model specifically for SHAP
    model = joblib.load('best_model_multi.pkl')
    return con, agent, features, model

con, agent, features, model = load_resources()

# SIDEBAR
st.sidebar.title("⚽ YFoot Advanced")
st.sidebar.info("Innovation Lab: ML Hybride & Agent Grounded")

# Selecting teams from existing data
teams = con.execute("SELECT DISTINCT team_name FROM dim_team ORDER BY team_name").df()['team_name'].tolist()

st.sidebar.subheader("Configuration du Match")
home_team = st.sidebar.selectbox("Équipe Domicile", teams, index=teams.index("Arsenal") if "Arsenal" in teams else 0)
away_team = st.sidebar.selectbox("Équipe Extérieur", teams, index=teams.index("Chelsea") if "Chelsea" in teams else 1)

# MAIN UI
st.title("🔭 Laboratoire de Prédiction Avancée")
st.markdown(f"Analyse en cours : **{home_team}** vs **{away_team}**")

# COLUMNS
col1, col2 = st.columns([2, 1])

with col1:
    st.subheader("📊 Prédictions ML Hybrides")
    
    # Run ML Agent
    ml_pred = agent.ml_agent.predict(home_team, away_team)
    
    if ml_pred:
        c1, c2 = st.columns(2)
        
        with c1:
            st.metric("Modèle 1X2 (Multiclasse)", ml_pred['multiclass']['result'], f"{ml_pred['multiclass']['confidence']:.1%}")
            
        with c2:
            res_bin = ml_pred['binary']['result']
            color = "binary-win" if res_bin == "Home Win" else "binary-loose"
            st.markdown(f"**Modèle Binaire (Bio-Score)**")
            st.markdown(f"<div class='stMetric'><span class='{color}'>{res_bin}</span><br><small>Confiance: {ml_pred['binary']['confidence']:.1%}</small></div>", unsafe_allow_html=True)

        # XAI: SHAP Local Explanation
        st.write("---")
        st.subheader("🔍 Explicabilité Locale (SHAP)")
        
        # Prepare data for SHAP
        obs = pd.DataFrame([ml_pred['stats']])[features].fillna(0)
        explainer = shap.TreeExplainer(model)
        shap_vals = explainer.shap_values(obs)
        
        # Determine which class to explain (the predicted one)
        predicted_class_idx = 0 if ml_pred['multiclass']['result'] == "Home Win" else (1 if ml_pred['multiclass']['result'] == "Away Win" else 2)
        local_shap = shap_vals[0][:, predicted_class_idx] if isinstance(shap_vals, list) else shap_vals[0, :, predicted_class_idx]
        
        shap_df = pd.DataFrame({
            'Feature': features,
            'Influence': local_shap
        }).sort_values(by='Influence', key=abs, ascending=False).head(8)
        
        fig_shap = px.bar(shap_df, x='Influence', y='Feature', orientation='h',
                          title=f"Facteurs décisifs pour : {ml_pred['multiclass']['result']}",
                          color='Influence', color_continuous_scale='RdYlGn')
        fig_shap.update_layout(template="plotly_dark", height=400)
        st.plotly_chart(fig_shap, use_container_width=True)
        
        st.info("💡 **Interprétation** : Les barres vertes poussent vers cette prédiction, les rouges s'y opposent.")

        # Radar chart for Team comparison (FIFA Stats)
        st.write("---")
        st.subheader("🛡️ Comparaison des Ratings FIFA")
        stats = ml_pred['stats']
        
        fig = go.Figure()
        fig.add_trace(go.Scatterpolar(
            r=[stats['home_rating'], stats['home_atk'], stats.get('home_def', 80), stats.get('home_mid', 80)],
            theta=['Overall', 'Attaque', 'Défense', 'Milieu'],
            fill='toself', name=home_team, line_color='#3b82f6'
        ))
        fig.add_trace(go.Scatterpolar(
            r=[stats['away_rating'], stats['away_atk'], stats.get('away_def', 78), stats.get('away_mid', 78)],
            theta=['Overall', 'Attaque', 'Défense', 'Milieu'],
            fill='toself', name=away_team, line_color='#ef4444'
        ))
        fig.update_layout(polar=dict(radialaxis=dict(visible=True, range=[60, 95])), showlegend=True, template="plotly_dark")
        st.plotly_chart(fig, use_container_width=True)

    else:
        st.warning("Aucune donnée historique trouvée pour cette confrontation.")

with col2:
    st.subheader("🤖 Expert Agent Grounded")
    st.markdown("<div class='agent-box'>", unsafe_allow_html=True)
    
    st.write("L'Agent Gemini croise les statistiques avec l'actualité chaude.")
    
    # API Key management
    gemini_key = st.text_input("Clé API Gemini (Optionnel)", type="password", value=os.environ.get("GEMINI_API_KEY", ""))
    
    st.markdown("---")
    st.subheader("📡 Recherche d'Informations")
    
    # Real-time search simulation or manual input
    search_mode = st.radio("Mode de recherche", ["Manuel (Copier-Coller)", "Deep Search (Grounded)"])
    
    if search_mode == "Manuel (Copier-Coller)":
        news_input = st.text_area("Collez ici les dernières news (blessures, transferts...)", 
                                 "Arsenal : Martinelli est incertain. Chelsea : Palmer est en pleine forme.")
    else:
        st.info("Le mode 'Deep Search' utilise mon moteur de recherche pour injecter des données fraîches.")
        if st.button("🔍 Lancer la recherche Web"):
            st.warning("⚠️ Action requise : Copiez une news récente du web ici pour simuler l'injection.")
            news_input = "Simulation: Search found that Arsenal defense is struggling with pace."
        else:
            news_input = ""

    if st.button("🚀 Générer le Verdict Advanced"):
        if not gemini_key and search_mode == "Deep Search (Grounded)":
            st.error("L'approche LLM nécessite une clé API Gemini.")
        else:
            with st.spinner("Analyse multicritères en cours..."):
                # Configure agent with session key if provided
                if gemini_key:
                    agent.gemini_agent.api_key = gemini_key
                    import google.generativeai as genai
                    genai.configure(api_key=gemini_key)
                
                # Execute analysis
                res = agent.run_analysis(home_team, away_team, [news_input] if news_input else [])
                
                st.markdown("### 📝 Verdict de l'Agent")
                
                # Show Gemini results if key is present
                if gemini_key:
                    st.write(res['gemini_approach'])
                else:
                    st.warning("Clé API absente. Affichage du raisonnement heuristique simple.")
                    # Heuristic reasoning from GroundedAgent fallback logic
                    if ml_pred:
                        # Re-running local adjustment logic
                        if "injury" in news_input.lower() or "incertain" in news_input.lower():
                            st.error("📉 **Ajustement Négatif** : News détectant des absences. Confiance ML dégradée.")
                        if "forme" in news_input.lower() or "unbeaten" in news_input.lower():
                            st.success("📈 **Ajustement Positif** : News confirmant un fort momentum. Confiance ML boostée.")
                
                if ml_pred:
                    st.write("---")
                    st.write("**Synthèse Finale :**")
                    final_conf = ml_pred['multiclass']['confidence']
                    if "injury" in news_input.lower(): final_conf *= 0.95
                    st.metric("Confiance Ajustée", f"{final_conf:.1%}")

    st.markdown("---")
    st.subheader("📈 Auto-Évaluation de l'Agent")
    st.write("Évaluez la performance de l'agent sur un échantillon de matchs passés.")
    
    batch_size = st.slider("Nombre de matchs à évaluer", 2, 10, 5)
    if st.button("📊 Lancer l'Évaluation"):
        with st.spinner(f"Évaluation en cours sur {batch_size} matchs..."):
            eval_report = agent.evaluate_batch(batch_size)
            st.metric("Précision du Batch", f"{eval_report['accuracy']:.2%}")
            
            # Show details in a table
            eval_df = pd.DataFrame(eval_report['details'])
            st.table(eval_df)
            st.info("Cette évaluation compare les prédictions du modèle ML (basées sur les stats pré-match) avec les scores réels stockés.")

    st.markdown("</div>", unsafe_allow_html=True)

# FOOTER (XAI Explanations)
st.write("---")
st.subheader("🔍 Analyse des Causes (XAI Summary)")
if ml_pred:
    col_x1, col_x2 = st.columns(2)
    with col_x1:
        st.write("**Détails des Variables Entrantes :**")
        st.dataframe(pd.DataFrame([ml_pred['stats']]).T, height=300)
    with col_x2:
        st.info("""
        **Pourquoi ces résultats ?**
        - Le modèle **LightGBM** privilégie le différentiel xG et la solidité à domicile.
        - Le modèle **Random Forest** est plus sensible aux variations de ratings FIFA.
        - L'**Agent Grounded** apporte la nuance humaine (blessures) que les stats historiques ne peuvent capturer qu'avec retard.
        """)
