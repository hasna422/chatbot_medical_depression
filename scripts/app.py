#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import os
import json
import pandas as pd
import streamlit as st
import plotly.express as px
import plotly.graph_objects as go
from collections import Counter
from datetime import datetime

# ==========================
# --- CONFIGURATION ---
# ==========================
st.set_page_config(
    page_title="Tableau de bord Santé Mentale - Vue Globale",
    page_icon="🧠",
    layout="wide"
)

st.title("🧠 Tableau de bord - Analyse Complète Santé Mentale")
st.markdown("### Vue d'ensemble des données fusionnées : associations, base de connaissances et conversations")

# ==========================
# --- FONCTIONS UTILES ---
# ==========================

def load_json_file(filepath):
    """Charge un fichier JSON et retourne son contenu"""
    try:
        with open(filepath, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception as e:
        st.warning(f"⚠️ Erreur lecture {filepath}: {e}")
        return None

def analyze_global_associations():
    """Analyse le fichier fusionné des associations - STRUCTURE CONNUE"""
    file_path = "data/associations_sante_mentale_global.json"
    associations_data = {
        "total_associations": 0,
        "countries": {},
        "associations_by_country": {},
        "file_loaded": False,
        "associations_list": []
    }
    
    if os.path.exists(file_path):
        data = load_json_file(file_path)
        if data and isinstance(data, list):
            associations_data["file_loaded"] = True
            associations_data["total_associations"] = len(data)
            associations_data["associations_list"] = data
            
            # Analyser par pays
            for association in data:
                if isinstance(association, dict):
                    country = association.get("country", "Inconnu")
                    
                    if country not in associations_data["countries"]:
                        associations_data["countries"][country] = 0
                        associations_data["associations_by_country"][country] = []
                    
                    associations_data["countries"][country] += 1
                    associations_data["associations_by_country"][country].append(association)
    
    return associations_data

def analyze_knowledge_base():
    """Analyse la base de connaissances - STRUCTURE CONNUE"""
    file_path = "data/knowledge_base.json"
    kb_data = {
        "total_entries": 0,
        "sources": {},
        "languages": {},
        "file_loaded": False,
        "entries_list": [],
        "content_analysis": {
            "total_text_length": 0,
            "avg_text_length": 0,
            "top_sources": []
        }
    }
    
    if os.path.exists(file_path):
        data = load_json_file(file_path)
        if data:
            kb_data["file_loaded"] = True
            
            if isinstance(data, list):
                kb_data["total_entries"] = len(data)
                kb_data["entries_list"] = data
                
                total_length = 0
                for entry in data:
                    if isinstance(entry, dict):
                        # Analyser les sources
                        source = entry.get("source", "Source inconnue")
                        if source not in kb_data["sources"]:
                            kb_data["sources"][source] = 0
                        kb_data["sources"][source] += 1
                        
                        # Analyser les langues
                        language = entry.get("language", "inconnu")
                        if language not in kb_data["languages"]:
                            kb_data["languages"][language] = 0
                        kb_data["languages"][language] += 1
                        
                        # Analyser la longueur du texte
                        text = entry.get("text", "")
                        if text:
                            total_length += len(text)
                
                # Statistiques de longueur
                kb_data["content_analysis"]["total_text_length"] = total_length
                kb_data["content_analysis"]["avg_text_length"] = total_length / kb_data["total_entries"] if kb_data["total_entries"] > 0 else 0
                
                # Top sources
                kb_data["content_analysis"]["top_sources"] = Counter(kb_data["sources"]).most_common(5)
    
    return kb_data

def analyze_conversations():
    """Analyse le fichier fusionné des conversations - STRUCTURE CONNUE"""
    file_path = "data/merged_mental_health_conversations.json"
    conversations_data = {
        "total_conversations": 0,
        "total_messages": 0,  # Chaque conversation = 2 messages (Context + Response)
        "french_messages": 0,
        "english_messages": 0,
        "french_conversations": 0,
        "english_conversations": 0,
        "file_loaded": False,
        "conversations_list": [],
        "sources": {},
        "message_lengths": {
            "context_lengths": [],
            "response_lengths": [],
            "total_lengths": []
        }
    }
    
    if os.path.exists(file_path):
        data = load_json_file(file_path)
        if data:
            conversations_data["file_loaded"] = True
            
            if isinstance(data, list):
                conversations_data["total_conversations"] = len(data)
                conversations_data["conversations_list"] = data
                conversations_data["total_messages"] = len(data) * 2  # Chaque conversation a 2 messages
                
                for conv in data:
                    if isinstance(conv, dict):
                        # Analyser la langue
                        language = conv.get("language", "en")
                        if language == "fr":
                            conversations_data["french_conversations"] += 1
                            conversations_data["french_messages"] += 2  # Context + Response
                        else:
                            conversations_data["english_conversations"] += 1
                            conversations_data["english_messages"] += 2  # Context + Response
                        
                        # Analyser les sources
                        source = conv.get("source", "Source inconnue")
                        if source not in conversations_data["sources"]:
                            conversations_data["sources"][source] = 0
                        conversations_data["sources"][source] += 1
                        
                        # Analyser les longueurs des messages
                        context = conv.get("Context", "")
                        response = conv.get("Response", "")
                        
                        if context:
                            conversations_data["message_lengths"]["context_lengths"].append(len(context))
                        if response:
                            conversations_data["message_lengths"]["response_lengths"].append(len(response))
                        if context and response:
                            conversations_data["message_lengths"]["total_lengths"].append(len(context) + len(response))
    
    return conversations_data

# ==========================
# --- CHARGEMENT DES DONNÉES ---
# ==========================
st.sidebar.header("🔧 Chargement des Données")
if st.sidebar.button("🔄 Actualiser toutes les données"):
    st.rerun()

with st.spinner("🔄 Chargement et analyse des données..."):
    associations_data = analyze_global_associations()
    knowledge_base_data = analyze_knowledge_base()
    conversations_data = analyze_conversations()

# ==========================
# --- VUE D'ENSEMBLE COMPLÈTE ---
# ==========================
st.header("📊 Vue d'Ensemble Complète")

# Calcul des métriques globales
total_associations = associations_data["total_associations"] if associations_data["file_loaded"] else 0
total_countries = len(associations_data["countries"]) if associations_data["file_loaded"] else 0

total_kb_entries = knowledge_base_data["total_entries"] if knowledge_base_data["file_loaded"] else 0
total_kb_sources = len(knowledge_base_data["sources"]) if knowledge_base_data["file_loaded"] else 0

total_conversations = conversations_data["total_conversations"] if conversations_data["file_loaded"] else 0
total_messages = conversations_data["total_messages"] if conversations_data["file_loaded"] else 0
french_messages = conversations_data["french_messages"] if conversations_data["file_loaded"] else 0
english_messages = conversations_data["english_messages"] if conversations_data["file_loaded"] else 0

# Métriques principales
col1, col2, col3 = st.columns(3)
col1.metric("🌍 Associations", total_associations, f"{total_countries} pays")
col2.metric("📚 Base de Connaissances", total_kb_entries, f"{total_kb_sources} sources")
col3.metric("💬 Conversations", total_conversations, f"{total_messages} messages")

# Deuxième ligne de métriques
col1, col2, col3 = st.columns(3)
col1.metric("🇫🇷 Messages Français", f"{french_messages:,}")
col2.metric("🇬🇧 Messages Anglais", f"{english_messages:,}")
french_ratio = (french_messages / total_messages * 100) if total_messages > 0 else 0
col3.metric("🌐 Taux Français", f"{french_ratio:.1f}%")

# ==========================
# --- ASSOCIATIONS PAR PAYS ---
# ==========================
if associations_data["file_loaded"] and associations_data["associations_list"]:
    st.header("🌍 Associations de Santé Mentale par Pays")
    
    # Graphique des associations par pays
    countries_df = pd.DataFrame({
        "Pays": list(associations_data["countries"].keys()),
        "Associations": list(associations_data["countries"].values())
    })
    
    col1, col2 = st.columns(2)
    
    with col1:
        fig_associations = px.bar(
            countries_df,
            x="Pays",
            y="Associations",
            color="Pays",
            title="Associations par Pays",
            text_auto=True
        )
        st.plotly_chart(fig_associations, use_container_width=True)
    
    with col2:
        fig_pie = px.pie(
            countries_df,
            values="Associations",
            names="Pays",
            title="Répartition des Associations par Pays"
        )
        st.plotly_chart(fig_pie, use_container_width=True)
    
    # Détails par pays
    st.subheader("🔍 Détails des Associations par Pays")
    for country, associations in associations_data["associations_by_country"].items():
        with st.expander(f"🇺🇳 {country} - {len(associations)} associations"):
            for i, assoc in enumerate(associations[:5]):  # Afficher les 5 premières
                st.write(f"**{i+1}. {assoc.get('name', 'Nom non disponible')}**")
                st.write(f"   📍 {assoc.get('address', 'Adresse non disponible')}")
                st.write(f"   📞 {', '.join(assoc.get('phones', ['Téléphone non disponible']))}")
                st.write(f"   ✉️ {', '.join(assoc.get('emails', ['Email non disponible']))}")
                if assoc.get('url'):
                    st.write(f"   🌐 [{assoc['url']}]({assoc['url']})")
                if assoc.get('description'):
                    st.write(f"   📝 {assoc['description'][:200]}...")
                st.write("---")

# ==========================
# --- BASE DE CONNAISSANCES ---
# ==========================
if knowledge_base_data["file_loaded"] and knowledge_base_data["entries_list"]:
    st.header("📚 Base de Connaissances")
    
    # Métriques de la base de connaissances
    col1, col2, col3 = st.columns(3)
    col1.metric("📊 Entrées Total", knowledge_base_data["total_entries"])
    col2.metric("🌐 Sources Différentes", len(knowledge_base_data["sources"]))
    col3.metric("📝 Longueur Moyenne", f"{knowledge_base_data['content_analysis']['avg_text_length']:.0f} caractères")
    
    # Graphiques
    col1, col2 = st.columns(2)
    
    with col1:
        # Sources principales
        if knowledge_base_data["sources"]:
            sources_df = pd.DataFrame({
                "Source": list(knowledge_base_data["sources"].keys()),
                "Nombre": list(knowledge_base_data["sources"].values())
            }).sort_values("Nombre", ascending=False).head(10)
            
            fig_sources = px.bar(
                sources_df,
                x="Nombre",
                y="Source",
                orientation='h',
                title="Top 10 des Sources",
                color="Nombre"
            )
            st.plotly_chart(fig_sources, use_container_width=True)
    
    with col2:
        # Répartition par langue
        if knowledge_base_data["languages"]:
            lang_df = pd.DataFrame({
                "Langue": list(knowledge_base_data["languages"].keys()),
                "Nombre": list(knowledge_base_data["languages"].values())
            })
            
            fig_lang = px.pie(
                lang_df,
                values="Nombre",
                names="Langue",
                title="Répartition par Langue"
            )
            st.plotly_chart(fig_lang, use_container_width=True)
    
    # Aperçu du contenu
    st.subheader("🔍 Aperçu du Contenu")
    if knowledge_base_data["entries_list"]:
        sample_entries = knowledge_base_data["entries_list"][:3]  # 3 premiers exemples
        for i, entry in enumerate(sample_entries):
            with st.expander(f"Entrée {i+1} - {entry.get('source', 'Source inconnue')}"):
                st.write(f"**🌐 Source:** {entry.get('source', 'N/A')}")
                st.write(f"**🗣️ Langue:** {entry.get('language', 'N/A')}")
                st.write(f"**📝 Texte:** {entry.get('text', 'N/A')[:500]}...")

# ==========================
# --- ANALYSE DES CONVERSATIONS ---
# ==========================
if conversations_data["file_loaded"] and conversations_data["conversations_list"]:
    st.header("💬 Analyse des Conversations")
    
    # Métriques des conversations
    col1, col2, col3, col4 = st.columns(4)
    col1.metric("🗂️ Conversations", conversations_data["total_conversations"])
    col2.metric("📨 Messages Total", conversations_data["total_messages"])
    col3.metric("🇫🇷 Conversations FR", conversations_data["french_conversations"])
    col4.metric("🇬🇧 Conversations EN", conversations_data["english_conversations"])
    
    # Graphiques
    col1, col2 = st.columns(2)
    
    with col1:
        # Répartition par langue
        lang_data = {
            "Langue": ["Français", "Anglais"],
            "Conversations": [
                conversations_data["french_conversations"], 
                conversations_data["english_conversations"]
            ]
        }
        df_lang = pd.DataFrame(lang_data)
        
        fig_lang = px.pie(
            df_lang,
            values="Conversations",
            names="Langue",
            title="Répartition des Conversations par Langue",
            color="Langue",
            color_discrete_map={"Français": "blue", "Anglais": "red"}
        )
        st.plotly_chart(fig_lang, use_container_width=True)
    
    with col2:
        # Sources des conversations
        if conversations_data["sources"]:
            sources_df = pd.DataFrame({
                "Source": list(conversations_data["sources"].keys()),
                "Nombre": list(conversations_data["sources"].values())
            }).sort_values("Nombre", ascending=False).head(10)
            
            fig_sources = px.bar(
                sources_df,
                x="Nombre",
                y="Source",
                orientation='h',
                title="Top 10 des Sources de Conversations",
                color="Nombre"
            )
            st.plotly_chart(fig_sources, use_container_width=True)
    
    # Statistiques de longueur des messages
    st.subheader("📏 Analyse des Longueurs des Messages")
    
    if (conversations_data["message_lengths"]["context_lengths"] and 
        conversations_data["message_lengths"]["response_lengths"]):
        
        col1, col2, col3 = st.columns(3)
        
        avg_context = sum(conversations_data["message_lengths"]["context_lengths"]) / len(conversations_data["message_lengths"]["context_lengths"])
        avg_response = sum(conversations_data["message_lengths"]["response_lengths"]) / len(conversations_data["message_lengths"]["response_lengths"])
        avg_total = sum(conversations_data["message_lengths"]["total_lengths"]) / len(conversations_data["message_lengths"]["total_lengths"])
        
        col1.metric("📥 Longueur moyenne Context", f"{avg_context:.0f} caractères")
        col2.metric("📤 Longueur moyenne Response", f"{avg_response:.0f} caractères")
        col3.metric("📊 Longueur moyenne Totale", f"{avg_total:.0f} caractères")
        
        # Graphique des distributions de longueur
        length_data = {
            "Type": ["Context"] * len(conversations_data["message_lengths"]["context_lengths"]) + 
                    ["Response"] * len(conversations_data["message_lengths"]["response_lengths"]),
            "Longueur": conversations_data["message_lengths"]["context_lengths"] + 
                       conversations_data["message_lengths"]["response_lengths"]
        }
        df_lengths = pd.DataFrame(length_data)
        
        fig_lengths = px.box(
            df_lengths,
            x="Type",
            y="Longueur",
            title="Distribution des Longueurs des Messages",
            color="Type"
        )
        st.plotly_chart(fig_lengths, use_container_width=True)
    
    # Aperçu des conversations
    st.subheader("🔍 Aperçu des Conversations")
    if conversations_data["conversations_list"]:
        sample_conversations = conversations_data["conversations_list"][:2]  # 2 premiers exemples
        for i, conv in enumerate(sample_conversations):
            with st.expander(f"Conversation {i+1} - {conv.get('language', 'en').upper()} - {conv.get('source', 'Source inconnue')}"):
                st.write("**💬 Context:**")
                st.write(conv.get('Context', 'N/A')[:500] + "..." if len(conv.get('Context', '')) > 500 else conv.get('Context', 'N/A'))
                st.write("**🤖 Response:**")
                st.write(conv.get('Response', 'N/A')[:500] + "..." if len(conv.get('Response', '')) > 500 else conv.get('Response', 'N/A'))

# ==========================
# --- DIAGNOSTIC DES FICHIERS ---
# ==========================
st.header("🔍 Diagnostic des Fichiers")

file_status = pd.DataFrame({
    "Fichier": [
        "associations_sante_mentale_global.json", 
        "knowledge_base.json", 
        "merged_mental_health_conversations.json"
    ],
    "Statut": [
        "✅ Chargé" if associations_data["file_loaded"] else "❌ Non trouvé",
        "✅ Chargé" if knowledge_base_data["file_loaded"] else "❌ Non trouvé", 
        "✅ Chargé" if conversations_data["file_loaded"] else "❌ Non trouvé"
    ],
    "Données": [
        f"{associations_data['total_associations']} associations" if associations_data["file_loaded"] else "N/A",
        f"{knowledge_base_data['total_entries']} entrées" if knowledge_base_data["file_loaded"] else "N/A",
        f"{conversations_data['total_conversations']} conversations" if conversations_data["file_loaded"] else "N/A"
    ],
    "Détails": [
        f"{len(associations_data['countries'])} pays" if associations_data["file_loaded"] else "N/A",
        f"{len(knowledge_base_data['sources'])} sources" if knowledge_base_data["file_loaded"] else "N/A",
        f"{conversations_data['french_conversations']} FR, {conversations_data['english_conversations']} EN" if conversations_data["file_loaded"] else "N/A"
    ]
})

st.dataframe(file_status, use_container_width=True)

# ==========================
# --- RÉSUMÉ POUR L'ENCADRANT ---
# ==========================
st.header("🎯 Synthèse pour l'Encadrant")

col1, col2 = st.columns(2)

with col1:
    st.subheader("✅ Points Forts des Données")
    st.markdown(f"""
    - **🌍 Couverture internationale** : {total_countries} pays avec {total_associations} associations
    - **📚 Base de connaissances structurée** : {total_kb_entries} entrées de {total_kb_sources} sources
    - **💬 Données conversationnelles riches** : {total_conversations} conversations bilingues
    - **🇫🇷 Forte présence française** : {conversations_data.get('french_conversations', 0)} conversations en français
    - **🔍 Données bien structurées** : Formats JSON cohérents et exploitables
    - **📊 Volume adapté** : Données suffisantes pour l'analyse et l'entraînement
    """)

with col2:
    st.subheader("📈 Recommandations d'Exploitation")
    st.markdown("""
    - **🤖 Entraînement chatbot** : Conversations idéales pour l'apprentissage
    - **🌐 Réseau d'associations** : Ressources réelles pour les recommandations
    - **📖 Base documentaire** : Connaissances vérifiées pour les réponses
    - **🎯 Personnalisation multilingue** : Adaptation FR/EN possible
    - **🔧 Intégration facile** : Structures JSON standardisées
    - **📈 Évolutivité** : Ajout facile de nouvelles données
    - **🔬 Analyse comparative** : Étude des différences culturelles
    """)

# Footer
st.markdown("---")
st.markdown("*Dernière mise à jour : {}*".format(datetime.now().strftime("%Y-%m-%d %H:%M:%S")))

# Message de statut final
files_loaded = sum([
    associations_data["file_loaded"],
    knowledge_base_data["file_loaded"], 
    conversations_data["file_loaded"]
])

if files_loaded == 3:
    st.success("🎉 Tous les fichiers ont été chargés avec succès ! Analyse complète terminée.")
elif files_loaded > 0:
    st.warning(f"⚠️ {files_loaded}/3 fichiers chargés. Vérifiez les fichiers manquants.")
else:
    st.error("❌ Aucun fichier n'a pu être chargé. Vérifiez les chemins des fichiers.")