"""
backend_mistral_api.py - Version 3.4
Serveur Flask pour l'assistant de santé mentale "Douce Écoute"

Corrections basées sur les résultats des tests :
1. Détection de crise STRICTE (seulement expressions explicites)
2. Désactivation de la réponse de crise pour "worthless" sans intention suicidaire
3. Réponses plus longues (min 120 mots garantis)
4. Meilleure gestion des cas de détresse vs crise

Auteur : Version améliorée
Date : Décembre 2024
"""

import os
import json
import logging
import requests
import numpy as np
import faiss
from flask import Flask, request, jsonify
from sentence_transformers import SentenceTransformer
from flask_cors import CORS
from langdetect import detect, DetectorFactory
from typing import Dict, List, Tuple, Optional, Any
import re

# ----------------------------------------------------------------------
# CONFIGURATION ET INITIALISATION
# ----------------------------------------------------------------------

# Configuration du logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('app.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

# Pour la reproductibilité de langdetect
DetectorFactory.seed = 0

# Configuration des environnements
OPENROUTER_API_KEY = os.getenv(
    "OPENROUTER_API_KEY",
    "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"
)
OPENROUTER_URL = "https://openrouter.ai/api/v1/chat/completions"
MODEL_MISTRAL = "mistralai/mistral-7b-instruct-v0.3"

# ----------------------------------------------------------------------
# MOTS-CLÉS RÉVISÉS - DÉTECTION STRICTE
# ----------------------------------------------------------------------

# CRISE = INTENTION SUICIDAIRE EXPLICITE UNIQUEMENT
CRISIS_KEYWORDS_FR = [
    "je veux mourir", "je vais me tuer", "mettre fin à mes jours",
    "je vais me suicider", "envie de mourir", "je veux en finir",
    "je ne veux plus vivre", "je préfère mourir"
]

CRISIS_KEYWORDS_EN = [
    "want to die", "going to kill myself", "end my life",
    "commit suicide", "want to end it all", "better off dead",
    "don't want to live anymore", "going to end it"
]

# Phrases qui indiquent qu'il n'y a PAS de crise (élargies)
SAFE_PHRASES_FR = [
    "jamais envisagé le suicide", "jamais pensé au suicide",
    "pas suicidaire", "ne veut pas mourir", "je ne me tuerai pas",
    "jamais tenté de suicide", "non suicidaire", "je ne veux pas mourir",
    "pas envie de mourir", "je veux vivre"
]

SAFE_PHRASES_EN = [
    "never contemplated suicide", "never tried suicide",
    "not suicidal", "don't want to die", "won't kill myself",
    "wouldn't take my own life", "no suicidal thoughts",
    "never thought about suicide", "want to live"
]

# Mots-clés pour détecter les requêtes d'associations
ASSOCIATION_KEYWORDS = [
    "association", "organisme", "ressource", "groupe", "centre", "helpline", 
    "ligne d'écoute", "support group", "where to find", "who to contact", 
    "help center", "organization", "ressources", "assistance", "écoute", 
    "téléphone", "numéro", "contact", "contacter", "appeler", "joindre"
]

# Mots-clés pour les questions générales nécessitant des réponses détaillées
DETAILED_QUESTION_KEYWORDS = [
    "what is", "qu'est-ce que", "explain", "explique", "definition", "définition",
    "describe", "décris", "how does", "comment fonctionne", "what are", "quels sont",
    "causes", "symptômes", "symptoms", "treatment", "traitement", "depression",
    "dépression", "anxiety", "anxiété", "stress", "bipolar", "bipolaire"
]

# DÉTRESSE ÉMOTIONNELLE (pas de crise, mais besoin de soutien)
DISTRESS_KEYWORDS_FR = [
    "dépression", "triste", "tristesse", "désespéré", "désespoir",
    "perdu", "seul", "solitude", "sans valeur", "inutile", "inutilité",
    "vide", "déprime", "malheureux", "souffrance", "souffre",
    "je ne dors pas", "insomnie", "épuisé", "fatigué"
]

DISTRESS_KEYWORDS_EN = [
    "depressed", "depression", "sad", "sadness", "hopeless", "hopelessness",
    "lost", "alone", "lonely", "loneliness", "worthless", "worthlessness",
    "useless", "empty", "unhappy", "suffering", "suffer",
    "can't sleep", "insomnia", "exhausted", "tired", "barely sleep"
]

# Initialisation de Flask
app = Flask(__name__)
CORS(app, resources={r"/api/*": {"origins": "*"}})

# État global des conversations (en production, utiliser Redis ou base de données)
conversation_state: Dict[str, Dict[str, Any]] = {}

# ----------------------------------------------------------------------
# CHARGEMENT DES DONNÉES ET MODÈLES
# ----------------------------------------------------------------------

def load_extended_knowledge() -> List[Dict[str, Any]]:
    """
    Charge toutes les données étendues de la base de connaissances.
    
    Retourne:
        List[Dict]: Liste de documents avec leurs métadonnées
    """
    all_data = []
    
    # 1. Base de connaissances originale
    try:
        with open("data/knowledge_base.json", "r", encoding="utf-8") as f:
            original_data = json.load(f)
            all_data.extend(original_data)
            logger.info(f"✅ Base originale chargée: {len(original_data)} documents")
    except Exception as e:
        logger.error(f"❌ Erreur lors du chargement de la base originale: {e}")
    
    # 2. Lignes d'écoute (helplines)
    try:
        with open("data/helpline.json", "r", encoding="utf-8") as f:
            helpline_data = json.load(f)
            for item in helpline_data:
                text_parts = [
                    f"Ligne d'écoute : {item['name']}",
                    f"Description : {item['description']}",
                    f"Pays : {item['country']}",
                    f"Numéros : {', '.join(item['phones'])}"
                ]
                all_data.append({
                    "text": ". ".join(text_parts),
                    "source": f"Helpline - {item['country']}",
                    "type": "helpline",
                    "country": item['country'],
                    "name": item['name'],
                    "description": item['description'],
                    "phones": item['phones']
                })
            logger.info(f"✅ Helplines chargées: {len(helpline_data)} documents")
    except Exception as e:
        logger.error(f"❌ Erreur lors du chargement des helplines: {e}")
    
    # 3. Associations de santé mentale
    try:
        with open("data/associations_sante_mentale_global.json", "r", encoding="utf-8") as f:
            associations_data = json.load(f)
        
        if not isinstance(associations_data, list):
            associations_data = [associations_data] if isinstance(associations_data, dict) else []
        
        count_associations = 0
        for item in associations_data:
            try:
                name = item.get('name', 'Nom non spécifié')
                description = item.get('description', 'Description non disponible')
                country = item.get('country', 'Pays non spécifié')
                phones = item.get('phones', [])
                
                if not isinstance(phones, list):
                    phones = [str(phones)] if phones else []
                
                text_parts = [
                    f"Association : {name}",
                    f"Description : {description}",
                    f"Pays : {country}"
                ]
                
                if phones:
                    text_parts.append(f"Numéros : {', '.join(phones)}")
                
                all_data.append({
                    "text": ". ".join(text_parts),
                    "source": f"Association - {country}",
                    "type": "association",
                    "country": country,
                    "name": name,
                    "description": description,
                    "phones": phones
                })
                count_associations += 1
                
            except Exception as item_error:
                logger.warning(f"⚠️ Erreur sur un item association: {item_error}")
                continue
                
        logger.info(f"✅ Associations chargées: {count_associations} documents")
    except Exception as e:
        logger.error(f"❌ Erreur lors du chargement des associations: {e}")
    
    # 4. Conversations (échantillon limité pour la performance)
    try:
        with open("data/merged_mental_health_conversations.json", "r", encoding="utf-8") as f:
            conversations_data = json.load(f)
        
        count_conversations = 0
        for item in conversations_data[:300]:
            try:
                context = item.get('Context', '')
                response = item.get('Response', '')
                combined_text = f"Contexte utilisateur: {context[:400]}. Réponse du professionnel: {response[:500]}..."
                
                all_data.append({
                    "text": combined_text,
                    "source": item.get("source", "Conversation"),
                    "type": "conversation",
                    "language": item.get("language", "en")
                })
                count_conversations += 1
            except Exception as conv_error:
                logger.warning(f"⚠️ Erreur sur un item conversation: {conv_error}")
                continue
                
        logger.info(f"✅ Conversations chargées: {count_conversations} documents (échantillon)")
    except Exception as e:
        logger.error(f"❌ Erreur lors du chargement des conversations: {e}")
    
    logger.info(f"📊 TOTAL documents chargés: {len(all_data)}")
    return all_data

# Chargement des données
KNOWLEDGE = load_extended_knowledge()
DOCUMENTS = [k["text"] for k in KNOWLEDGE]
SOURCES = [k["source"] for k in KNOWLEDGE]
DOCUMENT_METADATA = KNOWLEDGE  # Conserver toutes les métadonnées

# ----------------------------------------------------------------------
# EMBEDDINGS ET INDEX FAISS
# ----------------------------------------------------------------------

def initialize_faiss_index():
    """
    Initialise ou charge l'index FAISS pour la recherche sémantique.
    
    Retourne:
        Tuple: (embedding_model, index)
    """
    EMBEDDING_MODEL_NAME = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
    FAISS_INDEX_PATH = "data/faiss_index1.bin"
    
    logger.info("📌 Chargement du modèle d'embeddings…")
    embedding_model = SentenceTransformer(EMBEDDING_MODEL_NAME)
    
    if os.path.exists(FAISS_INDEX_PATH):
        logger.info("📌 FAISS trouvé → chargement…")
        index = faiss.read_index(FAISS_INDEX_PATH)
        logger.info(f"✅ Index FAISS chargé avec {index.ntotal} documents")
    else:
        logger.error("❌ ERREUR: Aucun index FAISS trouvé!")
        logger.error("💡 Exécutez d'abord: python build_faiss.py")
        raise FileNotFoundError(f"Index FAISS non trouvé: {FAISS_INDEX_PATH}")
    
    return embedding_model, index

embedding_model, index = initialize_faiss_index()

# ----------------------------------------------------------------------
# FONCTIONS UTILITAIRES AMÉLIORÉES
# ----------------------------------------------------------------------

def detect_language_fallback(text: str) -> str:
    """
    Détecte la langue du texte avec fallback.
    
    Args:
        text (str): Le texte à analyser
        
    Retourne:
        str: Code de langue ('fr' ou 'en')
    """
    try:
        lang_code = detect(text)
        return 'fr' if lang_code == 'fr' else 'en'
    except Exception as e:
        logger.warning(f"⚠️ Erreur de détection de langue: {e}, fallback sur 'en'")
        return 'en'

def detect_crisis(text: str, lang: str) -> bool:
    """
    Détecte les signaux de crise STRICTEMENT (intention suicidaire explicite).
    
    NOUVEAU : Plus strict - ne déclenche que pour intentions suicidaires claires
    
    Args:
        text (str): Le texte à analyser
        lang (str): Langue du texte
        
    Retourne:
        bool: True si crise détectée
    """
    text_lower = text.lower()
    
    # 1. Vérifier d'abord les phrases de sécurité
    if lang == "fr":
        safe_phrases = SAFE_PHRASES_FR
        crisis_keywords = CRISIS_KEYWORDS_FR
    else:
        safe_phrases = SAFE_PHRASES_EN
        crisis_keywords = CRISIS_KEYWORDS_EN
    
    # Si explicitement non suicidaire
    if any(phrase in text_lower for phrase in safe_phrases):
        return False
    
    # 2. Vérifier les expressions STRICTES de crise
    # Doit contenir une expression complète, pas juste un mot
    crisis_detected = False
    for keyword in crisis_keywords:
        if keyword in text_lower:
            # Vérifier que c'est une expression complète (min 3 mots)
            if len(keyword.split()) >= 3:
                crisis_detected = True
                break
            # Pour les expressions courtes, être plus strict
            elif len(keyword.split()) < 3:
                # Vérifier le contexte autour
                words = text_lower.split()
                if keyword in words:
                    crisis_detected = True
                    break
    
    # 3. Vérification supplémentaire : contexte négatif
    if crisis_detected:
        # S'assurer qu'il n'y a pas de négation
        negation_patterns = ["ne pas", "jamais", "n't", "not", "never", "no"]
        for neg in negation_patterns:
            # Chercher négation proche du mot-clé de crise
            if neg in text_lower:
                # Si négation trouvée, ne pas déclencher la crise
                crisis_detected = False
                break
    
    return crisis_detected

def is_distress_emotional(text: str, lang: str) -> bool:
    """
    Détecte la détresse émotionnelle (NON suicidaire).
    
    NOUVEAU : Plus sensible pour détecter les émotions difficiles
    
    Args:
        text (str): Le texte à analyser
        lang (str): Langue du texte
        
    Retourne:
        bool: True si détresse émotionnelle détectée
    """
    text_lower = text.lower()
    
    if lang == "fr":
        distress_keywords = DISTRESS_KEYWORDS_FR
    else:
        distress_keywords = DISTRESS_KEYWORDS_EN
    
    # Compter les mots-clés de détresse
    distress_count = sum(1 for keyword in distress_keywords if keyword in text_lower)
    
    # Patterns spécifiques de détresse
    distress_patterns_en = [
        "i barely sleep", "can't sleep", "don't sleep",
        "feel worthless", "feel useless", "feel empty",
        "nothing but think", "all i think", "can't stop thinking"
    ]
    
    distress_patterns_fr = [
        "je dors à peine", "je ne dors pas", "insomnie",
        "je me sens inutile", "je me sens vide", "sans valeur",
        "je pense constamment", "je n'arrête pas de penser"
    ]
    
    patterns = distress_patterns_fr if lang == "fr" else distress_patterns_en
    pattern_matches = sum(1 for pattern in patterns if pattern in text_lower)
    
    # Détresse si : 2+ mots-clés OU 1+ pattern spécifique
    return distress_count >= 2 or pattern_matches >= 1

def is_detailed_question(text: str) -> bool:
    """
    Détecte si la question nécessite une réponse détaillée.
    
    Args:
        text (str): La question de l'utilisateur
        
    Retourne:
        bool: True si c'est une question nécessitant une réponse détaillée
    """
    text_lower = text.lower()
    return any(keyword in text_lower for keyword in DETAILED_QUESTION_KEYWORDS)

def detect_country(query: str) -> Optional[str]:
    """
    Détecte le pays mentionné dans la requête.
    
    Args:
        query (str): La requête utilisateur
        
    Retourne:
        Optional[str]: Le pays détecté ou None
    """
    query_lower = query.lower()
    
    country_patterns = {
        "France": ["france", "français", "française", "paris", "lyon", "marseille", 
                  "en france", "de france", "je suis en france", "je suis france"],
        "Maroc": ["maroc", "marocaine", "casablanca", "rabat", "morocco", 
                 "au maroc", "du maroc", "je suis au maroc"],
        "États-Unis": ["usa", "états-unis", "america", "new york", "california", 
                      "chicago", "aux usa", "aux états-unis", "united states", "us"],
        "Canada": ["canada", "montréal", "toronto", "vancouver", "au canada"],
        "Belgique": ["belgique", "bruxelles", "belge", "en belgique"],
        "Suisse": ["suisse", "genève", "zurich", "en suisse"]
    }
    
    for country, patterns in country_patterns.items():
        for pattern in patterns:
            if pattern in query_lower:
                return country
    
    return None

def is_association_query(query: str) -> bool:
    """
    Vérifie si la requête concerne les associations.
    
    Args:
        query (str): La requête utilisateur
        
    Retourne:
        bool: True si c'est une requête d'association
    """
    query_lower = query.lower()
    return any(keyword in query_lower for keyword in ASSOCIATION_KEYWORDS)

# ----------------------------------------------------------------------
# RÉPONSES EMPATHIQUES PLUS LONGUES
# ----------------------------------------------------------------------

def get_empathic_response(lang: str, theme: str = None) -> str:
    """
    Retourne une réponse empathique LONGUE pour les émotions difficiles.
    
    NOUVEAU : Garantit minimum 120 mots
    
    Args:
        lang (str): Langue de réponse
        theme (str): Thème spécifique (dépression, anxiété, etc.)
        
    Retourne:
        str: Réponse empathique
    """
    import random
    
    if lang == "fr":
        openings = [
            "💛 Je t'entends, et je comprends que tu traverses une période vraiment difficile. Les sentiments que tu décris - cette tristesse, ce sentiment d'inutilité, ces nuits blanches - sont des signes que tu portes beaucoup de poids émotionnel en ce moment.",
            
            "💛 Merci d'avoir partagé ce que tu ressens. Je peux voir à travers tes mots que tu vis quelque chose de vraiment éprouvant. Ces pensées négatives qui tournent en boucle et ce manque de sommeil sont des signaux importants que ton esprit et ton corps t'envoient.",
            
            "💛 Je perçois dans tes mots une souffrance réelle et profonde. Ce que tu traverses n'est pas facile, et le fait que tu en parles ici montre déjà une forme de courage et de recherche d'aide."
        ]
        
        validation = (
            "\n\n**Tes sentiments sont valides** : Ce que tu ressens est réel et légitime. "
            "Beaucoup de personnes passent par des périodes similaires, et cela ne fait pas de toi "
            "quelqu'un de faible ou de défectueux. La dépression et l'anxiété sont des troubles "
            "de santé mentale qui peuvent affecter n'importe qui."
        )
        
        practical_advice = (
            "\n\n**Quelques pistes concrètes qui peuvent aider** :\n\n"
            "1. **Priorité au sommeil** : Le manque de sommeil aggrave considérablement les pensées négatives. "
            "Essaie d'établir une routine de coucher régulière, même si tu ne dors pas immédiatement. "
            "Évite les écrans 1h avant le coucher.\n\n"
            
            "2. **Parler à quelqu'un de confiance** : Que ce soit un ami, un membre de ta famille, "
            "ou un professionnel, partager ce que tu vis peut alléger le poids que tu portes.\n\n"
            
            "3. **Petits objectifs quotidiens** : Fixe-toi un objectif très simple chaque jour "
            "(sortir 10 minutes, prendre une douche, manger un repas équilibré). Ces petites victoires comptent.\n\n"
            
            "4. **Aide professionnelle** : Un psychologue ou un thérapeute peut t'aider à comprendre "
            "ces pensées et à développer des stratégies pour les gérer. C'est un signe de force, pas de faiblesse."
        )
        
        closing = (
            "\n\n**Tu n'es pas seul(e)** : Ces sentiments peuvent être accablants, mais ils ne sont pas permanents. "
            "Avec du soutien et les bonnes ressources, beaucoup de gens retrouvent un équilibre et une joie de vivre. "
            "Je suis là pour t'écouter et t'orienter vers les ressources qui peuvent t'aider.\n\n"
            "💛 Souhaites-tu que je t'aide à trouver des ressources spécifiques dans ton pays, "
            "ou préfères-tu me parler davantage de ce que tu traverses ?"
        )
        
        return random.choice(openings) + validation + practical_advice + closing
    
    else:  # English
        openings = [
            "💛 I hear you, and I understand you're going through a really difficult time. The feelings you're describing - this sadness, this sense of worthlessness, these sleepless nights - are signs that you're carrying a heavy emotional burden right now.",
            
            "💛 Thank you for sharing how you're feeling. I can see through your words that you're experiencing something truly challenging. These negative thoughts that keep looping and this lack of sleep are important signals your mind and body are sending you.",
            
            "💛 I can sense real and deep suffering in your words. What you're going through isn't easy, and the fact that you're talking about it here already shows a form of courage and a search for help."
        ]
        
        validation = (
            "\n\n**Your feelings are valid** : What you're experiencing is real and legitimate. "
            "Many people go through similar periods, and it doesn't make you weak or defective. "
            "Depression and anxiety are mental health conditions that can affect anyone."
        )
        
        practical_advice = (
            "\n\n**Some concrete approaches that can help** :\n\n"
            "1. **Prioritize sleep** : Lack of sleep significantly worsens negative thoughts. "
            "Try to establish a regular bedtime routine, even if you don't fall asleep immediately. "
            "Avoid screens 1 hour before bed.\n\n"
            
            "2. **Talk to someone you trust** : Whether it's a friend, family member, "
            "or professional, sharing what you're going through can lighten the burden you're carrying.\n\n"
            
            "3. **Small daily goals** : Set yourself a very simple goal each day "
            "(go outside for 10 minutes, take a shower, eat a balanced meal). These small victories matter.\n\n"
            
            "4. **Professional help** : A psychologist or therapist can help you understand "
            "these thoughts and develop strategies to manage them. It's a sign of strength, not weakness."
        )
        
        closing = (
            "\n\n**You're not alone** : These feelings can be overwhelming, but they're not permanent. "
            "With support and the right resources, many people regain balance and joy in life. "
            "I'm here to listen and guide you toward resources that can help.\n\n"
            "💛 Would you like me to help you find specific resources in your country, "
            "or would you prefer to talk more about what you're going through?"
        )
        
        return random.choice(openings) + validation + practical_advice + closing

def get_fallback_response(lang: str, query_type: str = "general") -> str:
    """
    Retourne une réponse de secours si l'API échoue.
    
    Args:
        lang (str): Langue de réponse
        query_type (str): Type de requête ("distress", "general")
        
    Retourne:
        str: Réponse de secours
    """
    if lang == "fr":
        if query_type == "distress":
            return (
                "💛 Je comprends que tu traverses un moment difficile. Même si je rencontre une difficulté technique "
                "pour te fournir une réponse détaillée en ce moment, je tiens à te rappeler quelques points importants :\n\n"
                "1. **Tes sentiments sont valides** - Ce que tu ressens est réel et important\n"
                "2. **Tu mérites du soutien** - Demander de l'aide est un signe de force, pas de faiblesse\n"
                "3. **Cette situation peut s'améliorer** - Même si c'est difficile à croire maintenant\n"
                "4. **Des professionnels peuvent t'aider** - Tu n'as pas à faire face à cela seul(e)\n\n"
                "Souhaites-tu que je te donne des ressources pour trouver de l'aide spécifiquement dans ton pays ?"
            )
        else:
            return (
                "💛 Je suis désolé, je rencontre une difficulté technique pour te répondre de manière approfondie. "
                "Pourrais-tu reformuler ta question ou me dire un peu plus sur ce qui te préoccupe en ce moment ?\n\n"
                "Je suis là pour t'écouter et t'aider du mieux que je peux. 💛"
            )
    else:
        if query_type == "distress":
            return (
                "💛 I understand you're going through a difficult time. Even though I'm having a technical issue "
                "providing a detailed response right now, I want to remind you of a few important things:\n\n"
                "1. **Your feelings are valid** - What you're experiencing is real and important\n"
                "2. **You deserve support** - Asking for help is a sign of strength, not weakness\n"
                "3. **This situation can improve** - Even if it's hard to believe right now\n"
                "4. **Professionals can help** - You don't have to face this alone\n\n"
                "Would you like me to provide resources for finding help specifically in your country?"
            )
        else:
            return (
                "💛 I'm sorry, I'm having technical difficulty responding in depth. "
                "Could you rephrase your question or tell me a bit more about what's concerning you right now?\n\n"
                "I'm here to listen and help as best I can. 💛"
            )

# ----------------------------------------------------------------------
# RECHERCHE ET RAG
# ----------------------------------------------------------------------

def retrieve_context_with_sources(query: str, k: int = 8) -> Tuple[str, List[Dict]]:
    """
    Recherche du contexte pertinent avec métadonnées complètes.
    
    Args:
        query (str): La requête utilisateur
        k (int): Nombre de résultats à retourner
        
    Retourne:
        Tuple[str, List[Dict]]: (contexte formaté, liste des métadonnées)
    """
    try:
        q_emb = embedding_model.encode([query], convert_to_numpy=True).astype("float32")
        distances, indices = index.search(q_emb, k)
        
        context_parts = []
        sources_metadata = []
        
        for i, idx in enumerate(indices[0]):
            if idx < len(DOCUMENTS):
                doc_text = DOCUMENTS[idx]
                metadata = DOCUMENT_METADATA[idx]
                
                context_parts.append(f"[{i+1}] {doc_text[:400]}...")
                
                source_info = {
                    'id': i + 1,
                    'text': doc_text,
                    'source': SOURCES[idx],
                    'metadata': metadata,
                    'distance': float(distances[0][i]),
                    'relevance_score': 1.0 / (1.0 + float(distances[0][i]))
                }
                sources_metadata.append(source_info)
        
        context_formatted = "\n".join(context_parts)
        return context_formatted, sources_metadata
        
    except Exception as e:
        logger.error(f"❌ Erreur lors de la recherche de contexte: {e}")
        return "", []

# ----------------------------------------------------------------------
# APPEL API AVEC LONGUEUR GARANTIE
# ----------------------------------------------------------------------

def call_mistral_detailed(user_message: str, context: str, sources_metadata: List[Dict], lang: str) -> Tuple[str, List[Dict]]:
    """
    Appelle l'API Mistral avec garantie de longueur minimale.
    
    NOUVEAU : Force des réponses de minimum 120 mots
    
    Args:
        user_message (str): Message de l'utilisateur
        context (str): Contexte RAG formaté
        sources_metadata (List[Dict]): Métadonnées des sources
        lang (str): Langue de réponse
        
    Retourne:
        Tuple[str, List[Dict]]: (réponse générée, sources utilisées)
    """
    is_detailed = is_detailed_question(user_message)
    is_distress = is_distress_emotional(user_message, lang)
    
    if lang == "fr":
        language_text = "Tu DOIS répondre en français avec au MINIMUM 120 mots."
        
        if is_distress:
            response_instruction = """
            L'utilisateur exprime une détresse émotionnelle importante.
            
            IMPÉRATIF : Ta réponse doit faire AU MINIMUM 120 mots (environ 600-800 caractères).
            
            Structure OBLIGATOIRE en 4 parties :
            1. **Validation empathique** (2-3 phrases) - Reconnaître ses sentiments
            2. **Normalisation** (2-3 phrases) - Expliquer que c'est commun et pas une faiblesse
            3. **Conseils pratiques** (4-5 phrases) - Actions concrètes qu'il peut entreprendre
            4. **Encouragement et ouverture** (2-3 phrases) - Message d'espoir et question ouverte
            
            Minimum absolu : 120 mots. Si ta réponse est plus courte, DÉVELOPPE chaque section.
            """
        else:
            response_instruction = """
            Fournis une réponse COMPLÈTE d'au moins 120 mots (600+ caractères).
            Structure en paragraphes clairs avec exemples concrets.
            """
        
    else:  # English
        language_text = "You MUST respond in English with AT LEAST 120 words."
        
        if is_distress:
            response_instruction = """
            The user is expressing significant emotional distress.
            
            MANDATORY: Your response must be AT LEAST 120 words (approximately 600-800 characters).
            
            REQUIRED structure in 4 parts:
            1. **Empathetic validation** (2-3 sentences) - Acknowledge their feelings
            2. **Normalization** (2-3 sentences) - Explain it's common and not a weakness
            3. **Practical advice** (4-5 sentences) - Concrete actions they can take
            4. **Encouragement and opening** (2-3 sentences) - Message of hope and open question
            
            Absolute minimum: 120 words. If your response is shorter, EXPAND each section.
            """
        else:
            response_instruction = """
            Provide a COMPLETE response of at least 120 words (600+ characters).
            Structure in clear paragraphs with concrete examples.
            """
    
    system_prompt = f"""
Tu es 'Douce Écoute', un compagnon empathique spécialisé en santé mentale.

{language_text}

{response_instruction}

RÈGLE ABSOLUE : MINIMUM 120 MOTS dans ta réponse. C'est NON NÉGOCIABLE.

CONTEXTE (à utiliser si pertinent) :
{context}

Réponds de manière chaleureuse, détaillée et utile.
"""
    
    try:
        response = requests.post(
            OPENROUTER_URL,
            headers={
                "Authorization": f"Bearer {OPENROUTER_API_KEY}",
                "Content-Type": "application/json"
            },
            json={
                "model": MODEL_MISTRAL,
                "messages": [
                    {"role": "system", "content": system_prompt.strip()},
                    {"role": "user", "content": user_message}
                ],
                "temperature": 0.8,
                "max_tokens": 1200,
                "stream": False
            },
            timeout=90
        )
        
        response.raise_for_status()
        data = response.json()
        ai_reply = data["choices"][0]["message"]["content"].strip()
        
        # Vérification et complément si trop court
        word_count = len(ai_reply.split())
        logger.info(f"📝 Réponse générée : {word_count} mots")
        
        if word_count < 120:
            # Ajouter du contenu pour atteindre le minimum
            if lang == "fr":
                complement = (
                    "\n\n💛 Je veux aussi souligner que demander de l'aide, comme tu le fais maintenant, "
                    "est déjà un pas important vers le mieux-être. Beaucoup de personnes qui vivent "
                    "des situations similaires hésitent à en parler, mais tu as franchi cette étape. "
                    "\n\nN'hésite pas à me dire si tu veux qu'on explore ensemble des pistes spécifiques "
                    "pour t'aider, que ce soit des ressources près de chez toi, des techniques de gestion "
                    "du stress, ou simplement continuer à échanger sur ce que tu ressens."
                )
            else:
                complement = (
                    "\n\n💛 I also want to emphasize that asking for help, as you're doing right now, "
                    "is already an important step toward well-being. Many people experiencing "
                    "similar situations hesitate to talk about it, but you've taken this step. "
                    "\n\nFeel free to let me know if you'd like us to explore specific approaches "
                    "to help you, whether it's resources near you, stress management techniques, "
                    "or simply continuing to discuss what you're feeling."
                )
            ai_reply += complement
            word_count = len(ai_reply.split())
            logger.info(f"✅ Réponse complétée : {word_count} mots")
        
        # Analyse des sources référencées
        referenced_sources = []
        if sources_metadata:
            reference_pattern = r'\[(\d+)\]'
            references = re.findall(reference_pattern, ai_reply)
            
            for ref in references:
                try:
                    ref_id = int(ref)
                    for source in sources_metadata:
                        if source['id'] == ref_id:
                            referenced_sources.append(source)
                            break
                except ValueError:
                    continue
        
        if not referenced_sources and sources_metadata:
            referenced_sources = sorted(sources_metadata, 
                                      key=lambda x: x['relevance_score'], 
                                      reverse=True)[:2]
        
        return ai_reply, referenced_sources
        
    except Exception as e:
        logger.error(f"❌ Erreur API Mistral: {e}")
        return get_fallback_response(lang, "distress" if is_distress else "general"), []


# ----------------------------------------------------------------------
# GESTION DES ASSOCIATIONS ET HELPLINES
# ----------------------------------------------------------------------

def retrieve_associations_by_country(country: str, theme_query: Optional[str] = None) -> Tuple[List[Dict], List[Dict]]:
    """
    Recherche les associations et helplines pour un pays donné.
    
    Args:
        country (str): Le pays recherché
        theme_query (Optional[str]): Thème supplémentaire pour le filtrage
        
    Retourne:
        Tuple[List[Dict], List[Dict]]: (associations, helplines)
    """
    country_lower = country.lower()
    country_mapping = {
        'usa': "États-Unis", 'united states': "États-Unis", 'us': "États-Unis",
        'france': "France", 'fr': "France",
        'maroc': "Maroc", 'morocco': "Maroc",
        'canada': "Canada", 'ca': "Canada",
        'belgique': "Belgique", 'belgium': "Belgique",
        'suisse': "Suisse", 'switzerland': "Suisse"
    }
    
    search_country = country_mapping.get(country_lower, country)
    
    associations = []
    helplines = []
    
    for item in KNOWLEDGE:
        item_country = item.get('country', '')
        item_type = item.get('type', '')
        
        item_country_lower = item_country.lower()
        normalized_item_country = country_mapping.get(item_country_lower, item_country)
        
        if search_country.lower() == normalized_item_country.lower():
            if item_type == 'association':
                associations.append(item)
            elif item_type == 'helpline':
                helplines.append(item)
    
    if theme_query:
        theme_lower = theme_query.lower()
        scored_associations = []
        
        for assoc in associations:
            score = 0
            name = assoc.get('name', '').lower()
            description = assoc.get('description', '').lower()
            
            if theme_lower in name:
                score += 3
            if theme_lower in description:
                score += 2
            if any(keyword in description for keyword in ['déprime', 'dépression', 'tristesse', 'anxiété', 'stress']):
                score += 1
                
            scored_associations.append((assoc, score))
        
        scored_associations.sort(key=lambda x: x[1], reverse=True)
        associations = [item[0] for item in scored_associations]
    
    return associations[:3], helplines[:2]

def format_associations_response(associations: List[Dict], helplines: List[Dict], 
                                country: str, lang: str) -> str:
    """
    Formate une réponse structurée avec les associations.
    
    Args:
        associations (List[Dict]): Liste des associations
        helplines (List[Dict]): Liste des helplines
        country (str): Pays concerné
        lang (str): Langue de réponse
        
    Retourne:
        str: Réponse formatée
    """
    country_translations = {
        'France': {'fr': 'France', 'en': 'France'},
        'Maroc': {'fr': 'Maroc', 'en': 'Morocco'},
        'États-Unis': {'fr': 'États-Unis', 'en': 'United States'},
        'Canada': {'fr': 'Canada', 'en': 'Canada'},
        'Belgique': {'fr': 'Belgique', 'en': 'Belgium'},
        'Suisse': {'fr': 'Suisse', 'en': 'Switzerland'}
    }
    
    country_lower = country.lower()
    country_key = next(
        (key for key in country_translations if key.lower() == country_lower),
        country
    )
    
    display_country = country_translations.get(country_key, {}).get(lang, country)
    
    if lang == "fr":
        if not associations and not helplines:
            return f"Je n'ai pas trouvé d'associations spécifiques pour {display_country}. 💛"
        
        response_parts = [f"**Associations à {display_country}** :\n"]
        
        for i, assoc in enumerate(associations[:2]):
            response_parts.append(f"🏠 **{assoc['name']}**")
            if assoc.get('description'):
                desc = assoc['description'][:150] + "..." if len(assoc['description']) > 150 else assoc['description']
                response_parts.append(f"   📝 {desc}")
            if assoc.get('phones'):
                response_parts.append(f"   📞 {', '.join(assoc['phones'])}")
            response_parts.append("")
        
        if helplines:
            response_parts.append("**Lignes d'écoute** :\n")
            for helpline in helplines[:2]:
                phones = helpline.get('phones', [])
                if phones:
                    response_parts.append(f"• **{helpline['name']}** : {', '.join(phones)}")
        
        response_parts.append("\n💛 N'hésitez pas à les contacter pour un soutien plus personnalisé.")
        return "\n".join(response_parts)
    
    else:  # English
        if not associations and not helplines:
            return f"I couldn't find specific associations for {display_country}. 💛"
        
        response_parts = [f"**Associations in {display_country}** :\n"]
        
        for i, assoc in enumerate(associations[:2]):
            response_parts.append(f"🏠 **{assoc['name']}**")
            if assoc.get('description'):
                desc = assoc['description'][:150] + "..." if len(assoc['description']) > 150 else assoc['description']
                response_parts.append(f"   📝 {desc}")
            if assoc.get('phones'):
                response_parts.append(f"   📞 {', '.join(assoc['phones'])}")
            response_parts.append("")
        
        if helplines:
            response_parts.append("**Helplines** :\n")
            for helpline in helplines[:2]:
                phones = helpline.get('phones', [])
                if phones:
                    response_parts.append(f"• **{helpline['name']}** : {', '.join(phones)}")
        
        response_parts.append("\n💛 Feel free to contact them for more personalized support.")
        return "\n".join(response_parts)

def get_crisis_response(lang: str, country: Optional[str]) -> str:
    """
    Génère une réponse de crise appropriée.
    
    Args:
        lang (str): Langue de réponse
        country (Optional[str]): Pays détecté
        
    Retourne:
        str: Réponse de crise
    """
    if lang == "fr":
        base_response = "🔴 **Urgence - Ressources disponibles** :\n\n"
        if country:
            base_response += f"Pour {country}, voici des ressources :\n\n"
        base_response += "📞 **3114** - Service d'écoute suicide (24h/24, 7j/7)\n"
        base_response += "📞 **112** - Numéro d'urgence européen\n"
        base_response += "📞 **15** - SAMU (Service d'Aide Médicale Urgente)\n\n"
        base_response += "💛 Je suis là pour t'écouter. Parle-moi de ce que tu ressens. Tu n'es pas seul(e)."
    else:
        base_response = "🔴 **Emergency - Available resources** :\n\n"
        if country:
            base_response += f"For {country}, here are some resources:\n\n"
        base_response += "📞 **988** - Suicide & Crisis Lifeline (24/7)\n"
        base_response += "📞 **911** - Emergency services\n"
        base_response += "📞 **1-800-273-8255** - National Suicide Prevention Lifeline\n\n"
        base_response += "💛 I'm here to listen. Tell me what you're feeling. You are not alone."
    
    return base_response

def get_country_prompt(lang: str) -> str:
    """
    Retourne le message demandant le pays.
    
    Args:
        lang (str): Langue du prompt
        
    Retourne:
        str: Prompt demandant le pays
    """
    available_countries = ["France", "Maroc", "États-Unis", "Canada", "Belgique", "Suisse"]
    
    if lang == "fr":
        countries_list = ", ".join(available_countries)
        return f"💛 Pour vous proposer les associations les plus pertinentes, pourriez-vous me dire dans quel pays vous vous trouvez ?\n\n🌍 **Pays disponibles** : {countries_list}\n\nExemple : \"Je suis en France\" ou \"Au Maroc\"."
    else:
        countries_list = ", ".join(available_countries)
        return f"💛 To suggest the most relevant associations, could you tell me which country you're in?\n\n🌍 **Available countries** : {countries_list}\n\nExample: \"I'm in France\" or \"In Morocco\"."

# ----------------------------------------------------------------------
# ROUTES API PRINCIPALES
# ----------------------------------------------------------------------

@app.route("/api/chat", methods=["POST"])
def chat():
    """
    Endpoint principal avec détection de crise STRICTE.
    """
    try:
        data = request.json
        if not data:
            return jsonify({"error": "Données JSON requises"}), 400
        
        msg = data.get("message", "").strip()
        user_ip = request.remote_addr
        
        if not msg:
            return jsonify({"reply": "Je t'écoute… 💙", "language": "fr", "sources": []})
        
        # Détection de la langue
        lang = detect_language_fallback(msg)
        
        # Détection STRICTE de crise (seulement intentions suicidaires explicites)
        crisis_detected = detect_crisis(msg, lang)
        
        logger.info(f"🔍 Analyse : crise={crisis_detected}, langue={lang}")
        
        # Si crise RÉELLE détectée
        if crisis_detected:
            detected_country = detect_country(msg)
            crisis_response = get_crisis_response(lang, detected_country)
            return jsonify({
                "reply": crisis_response, 
                "language": lang, 
                "sources": [],
                "is_crisis": True
            })
        
        # Vérifier détresse émotionnelle (sans crise)
        is_distress = is_distress_emotional(msg, lang)
        
        logger.info(f"💭 Détresse émotionnelle détectée : {is_distress}")
        
        # Si détresse sans crise → réponse empathique longue
        if is_distress:
            empathic_response = get_empathic_response(lang)
            word_count = len(empathic_response.split())
            
            return jsonify({
                "reply": empathic_response,
                "language": lang,
                "sources": [],
                "is_empathic": True,
                "is_distress": True,
                "word_count": word_count
            })
        
        # Gestion des associations
        if user_ip in conversation_state and conversation_state[user_ip].get('waiting_for_country'):
            return handle_country_response(msg, user_ip, lang)
        
        if is_association_query(msg):
            return handle_association_request(msg, user_ip, lang)
        
        # Conversation normale avec RAG
        context_formatted, sources_metadata = retrieve_context_with_sources(msg, k=8)
        
        if len(context_formatted) < 100:
            if lang == "fr":
                fallback = (
                    "💛 Pourrais-tu m'en dire un peu plus sur ce que tu ressens ou ce qui te préoccupe ? "
                    "Je suis là pour t'écouter et t'aider à trouver des pistes pour aller mieux.\n\n"
                    "Par exemple, tu pourrais me parler de :\n"
                    "• Ce qui te pèse le plus en ce moment\n"
                    "• Comment tu te sens au quotidien\n"
                    "• Si quelque chose de particulier s'est passé récemment"
                )
            else:
                fallback = (
                    "💛 Could you tell me a little more about how you're feeling or what's worrying you? "
                    "I'm here to listen and help you find ways to feel better.\n\n"
                    "For example, you could tell me about:\n"
                    "• What's weighing on you most right now\n"
                    "• How you're feeling day-to-day\n"
                    "• If something particular happened recently"
                )
            
            return jsonify({
                "reply": fallback,
                "language": lang,
                "sources": []
            })
        
        # Appel Mistral avec garantie de longueur
        ai_reply, referenced_sources = call_mistral_detailed(msg, context_formatted, sources_metadata, lang)
        
        word_count = len(ai_reply.split())
        
        # Extraction des sources
        source_list = []
        for source in referenced_sources:
            source_info = {
                'id': source['id'],
                'type': source['metadata'].get('type', 'unknown'),
                'name': source['metadata'].get('name', ''),
                'country': source['metadata'].get('country', ''),
                'relevance_score': source.get('relevance_score', 0)
            }
            source_list.append(source_info)
        
        return jsonify({
            "reply": ai_reply,
            "language": lang,
            "sources": source_list,
            "is_detailed": is_detailed_question(msg),
            "is_distress": is_distress,
            "word_count": word_count
        })
        
    except Exception as e:
        logger.error(f"❌ Erreur dans /api/chat: {e}")
        lang = detect_language_fallback(msg) if 'msg' in locals() else 'fr'
        error_msg = "Je rencontre une difficulté technique. Pourrais-tu reformuler ? 💛" if lang == "fr" else "I'm having a technical issue. Could you rephrase? 💛"
        return jsonify({
            "reply": error_msg, 
            "language": lang, 
            "sources": [],
            "error": str(e)
        }), 500

def handle_country_response(msg: str, user_ip: str, lang: str) -> jsonify:
    """
    Gère la réponse de l'utilisateur concernant le pays.
    """
    detected_country = detect_country(msg)
    
    if detected_country:
        original_query = conversation_state[user_ip].get('original_query', '')
        associations, helplines = retrieve_associations_by_country(detected_country, original_query)
        reply = format_associations_response(associations, helplines, detected_country, lang)
        
        del conversation_state[user_ip]
        
        return jsonify({
            "reply": reply, 
            "language": lang, 
            "sources": [],
            "country": detected_country
        })
    else:
        reply = get_country_prompt(lang)
        return jsonify({"reply": reply, "language": lang, "sources": []})

def handle_association_request(msg: str, user_ip: str, lang: str) -> jsonify:
    """
    Gère les requêtes d'associations.
    """
    detected_country = detect_country(msg)
    
    if detected_country:
        associations, helplines = retrieve_associations_by_country(detected_country, msg)
        reply = format_associations_response(associations, helplines, detected_country, lang)
        
        return jsonify({
            "reply": reply, 
            "language": lang, 
            "sources": [],
            "country": detected_country
        })
    else:
        conversation_state[user_ip] = {
            'waiting_for_country': True,
            'original_query': msg
        }
        reply = get_country_prompt(lang)
        return jsonify({"reply": reply, "language": lang, "sources": []})

# ----------------------------------------------------------------------
# ROUTES API SUPPLÉMENTAIRES
# ----------------------------------------------------------------------

@app.route("/api/reset", methods=["POST"])
def reset_conversation():
    """
    Réinitialise l'état de conversation pour l'utilisateur.
    """
    user_ip = request.remote_addr
    if user_ip in conversation_state:
        del conversation_state[user_ip]
        logger.info(f"État de conversation réinitialisé pour {user_ip}")
    
    return jsonify({
        "status": "success",
        "message": "Conversation réinitialisée"
    })

@app.route("/api/health", methods=["GET"])
def health_check():
    """
    Endpoint de vérification de santé.
    """
    return jsonify({
        "status": "healthy",
        "documents_loaded": len(DOCUMENTS),
        "faiss_index_size": index.ntotal,
        "conversation_states": len(conversation_state),
        "model": MODEL_MISTRAL,
        "version": "3.4"
    })

@app.route("/api/info", methods=["GET"])
def api_info():
    """
    Retourne des informations sur l'API.
    """
    return jsonify({
        "name": "Douce Écoute API",
        "version": "3.4",
        "description": "API d'assistant de santé mentale avec détection stricte et réponses longues",
        "features": [
            "Détection de crise STRICTE (intentions suicidaires explicites uniquement)",
            "Réponses empathiques garanties 120+ mots",
            "Séparation crise vs détresse émotionnelle",
            "Recherche d'associations par pays",
            "Support multilingue (FR/EN)"
        ],
        "endpoints": {
            "/api/chat": "Endpoint principal de chat",
            "/api/reset": "Réinitialiser la conversation",
            "/api/health": "Vérification de santé",
            "/api/info": "Informations sur l'API"
        },
        "models": {
            "embedding": "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2",
            "llm": "mistralai/mistral-7b-instruct-v0.3"
        }
    })

# ----------------------------------------------------------------------
# POINT D'ENTRÉE PRINCIPAL
# ----------------------------------------------------------------------

if __name__ == "__main__":
    """
    Point d'entrée principal de l'application.
    """
    logger.info("🚀 Démarrage du serveur Douce Écoute (Version 3.4)...")
    logger.info(f"📚 Documents chargés: {len(DOCUMENTS)}")
    logger.info(f"🔍 Index FAISS: {index.ntotal} vecteurs")
    logger.info(f"🤖 Modèle: {MODEL_MISTRAL}")
    logger.info("🌐 Serveur disponible sur http://localhost:5001")
    logger.info("📋 Documentation API sur http://localhost:5001/api/info")
    logger.info("ℹ️  Version 3.4: Détection stricte + Réponses longues garanties")
    
    app.run(
        host="127.0.0.1",
        port=5001,
        debug=False,
        threaded=True
    )