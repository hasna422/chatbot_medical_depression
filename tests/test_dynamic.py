"""
test_chatbot_with_csv.py
Script pour tester le chatbot "Douce Écoute" avec le fichier train.csv

Ce script :
1. Charge le fichier CSV de conversations
2. Envoie chaque contexte au chatbot
3. Compare les réponses du chatbot avec les réponses originales
4. Génère un rapport détaillé des tests

Usage : python test_chatbot_with_csv.py
"""

import pandas as pd
import requests
import json
import time
from typing import Dict, List, Tuple
import numpy as np
from sklearn.metrics.pairwise import cosine_similarity
from sentence_transformers import SentenceTransformer
import matplotlib.pyplot as plt

# Configuration
CHATBOT_API_URL = "http://localhost:5001/api/chat"
CSV_FILE_PATH = "tests/train.csv"
OUTPUT_FILE_PATH = "tests/test_results.json"
SIMILARITY_THRESHOLD = 0.6  # Seuil de similarité pour considérer une réponse comme bonne

# Initialiser le modèle pour calculer la similarité sémantique
similarity_model = SentenceTransformer('paraphrase-MiniLM-L6-v2')

def load_test_data(file_path: str) -> pd.DataFrame:
    """
    Charge les données de test depuis le fichier CSV.
    
    Args:
        file_path (str): Chemin vers le fichier CSV
        
    Returns:
        pd.DataFrame: DataFrame contenant les données de test
    """
    try:
        df = pd.read_csv(file_path)
        print(f"✅ Données chargées : {len(df)} conversations")
        print(f"   Colonnes : {df.columns.tolist()}")
        
        # Afficher un échantillon des données
        print("\n📋 Échantillon des données :")
        for i in range(min(3, len(df))):
            print(f"\n--- Conversation {i+1} ---")
            print(f"Context: {df.iloc[i]['Context'][:150]}...")
            print(f"Response: {df.iloc[i]['Response'][:150]}...")
        
        return df
    except Exception as e:
        print(f"❌ Erreur lors du chargement du fichier CSV : {e}")
        return pd.DataFrame()

def send_to_chatbot(message: str) -> Dict:
    """
    Envoie un message au chatbot via l'API.
    
    Args:
        message (str): Message à envoyer
        
    Returns:
        Dict: Réponse du chatbot
    """
    try:
        headers = {'Content-Type': 'application/json'}
        payload = {'message': message}
        
        response = requests.post(
            CHATBOT_API_URL, 
            headers=headers, 
            data=json.dumps(payload),
            timeout=30
        )
        
        if response.status_code == 200:
            return response.json()
        else:
            print(f"❌ Erreur API (status {response.status_code}): {response.text}")
            return {"reply": "Erreur API", "language": "en"}
            
    except requests.exceptions.ConnectionError:
        print("❌ Impossible de se connecter au chatbot. Assurez-vous qu'il est en cours d'exécution sur http://localhost:5001")
        return {"reply": "Erreur de connexion", "language": "en"}
    except Exception as e:
        print(f"❌ Erreur lors de l'envoi au chatbot : {e}")
        return {"reply": "Erreur", "language": "en"}

def calculate_similarity(text1: str, text2: str) -> float:
    """
    Calcule la similarité sémantique entre deux textes.
    
    Args:
        text1 (str): Premier texte
        text2 (str): Deuxième texte
        
    Returns:
        float: Score de similarité (0-1)
    """
    try:
        # Encoder les textes
        embeddings = similarity_model.encode([text1, text2])
        
        # Calculer la similarité cosinus
        similarity = cosine_similarity(
            embeddings[0].reshape(1, -1), 
            embeddings[1].reshape(1, -1)
        )[0][0]
        
        return float(similarity)
    except Exception as e:
        print(f"⚠️ Erreur lors du calcul de similarité : {e}")
        return 0.0

def analyze_response(chatbot_reply: str, expected_response: str) -> Dict:
    """
    Analyse la réponse du chatbot par rapport à la réponse attendue.
    
    Args:
        chatbot_reply (str): Réponse du chatbot
        expected_response (str): Réponse attendue
        
    Returns:
        Dict: Résultats de l'analyse
    """
    # Calculer la similarité sémantique
    similarity_score = calculate_similarity(chatbot_reply, expected_response)
    
    # Statistiques basiques
    chatbot_words = len(chatbot_reply.split())
    expected_words = len(expected_response.split())
    
    # Détection de mots-clés importants (pour la santé mentale)
    keywords = ['worthless', 'self-esteem', 'feelings', 'support', 'help', 
                'suicide', 'anxiety', 'depression', 'therapy', 'professional']
    
    found_keywords = []
    for keyword in keywords:
        if keyword.lower() in chatbot_reply.lower():
            found_keywords.append(keyword)
    
    # Vérifier si la réponse est trop courte
    is_too_short = chatbot_words < 20
    
    # Vérifier si la réponse contient des éléments d'empathie
    empathy_indicators = ['I understand', 'I hear', 'feeling', 'understand', 
                         'support', 'here for you', '💛', 'empathy', 'care']
    has_empathy = any(indicator.lower() in chatbot_reply.lower() 
                     for indicator in empathy_indicators)
    
    # Évaluation globale
    is_good_response = (
        similarity_score > SIMILARITY_THRESHOLD or 
        (has_empathy and not is_too_short)
    )
    
    return {
        'similarity_score': similarity_score,
        'chatbot_word_count': chatbot_words,
        'expected_word_count': expected_words,
        'found_keywords': found_keywords,
        'is_too_short': is_too_short,
        'has_empathy': has_empathy,
        'is_good_response': is_good_response,
        'passed_threshold': similarity_score > SIMILARITY_THRESHOLD
    }

def run_tests(df: pd.DataFrame, max_tests: int = None) -> List[Dict]:
    """
    Exécute les tests sur les conversations.
    
    Args:
        df (pd.DataFrame): DataFrame contenant les conversations
        max_tests (int, optional): Nombre maximum de tests à exécuter
        
    Returns:
        List[Dict]: Résultats des tests
    """
    if max_tests:
        df = df.head(max_tests)
    
    results = []
    
    print(f"\n🚀 Démarrage des tests sur {len(df)} conversations...")
    print("=" * 80)
    
    for index, row in df.iterrows():
        context = str(row['Context']).strip()
        expected_response = str(row['Response']).strip()
        
        print(f"\n🧪 Test {index + 1}/{len(df)}")
        print(f"📝 Context: {context[:100]}...")
        
        # Envoyer au chatbot
        print("🤖 Envoi au chatbot...")
        start_time = time.time()
        chatbot_response = send_to_chatbot(context)
        response_time = time.time() - start_time
        
        if 'reply' in chatbot_response:
            chatbot_reply = chatbot_response['reply']
            language = chatbot_response.get('language', 'en')
            
            print(f"✅ Réponse reçue en {response_time:.2f}s (langue: {language})")
            
            # Analyser la réponse
            analysis = analyze_response(chatbot_reply, expected_response)
            
            # Ajouter les résultats
            test_result = {
                'test_id': index + 1,
                'context': context,
                'expected_response': expected_response,
                'chatbot_reply': chatbot_reply,
                'language': language,
                'response_time': response_time,
                'analysis': analysis
            }
            
            results.append(test_result)
            
            # Afficher un résumé
            print(f"📊 Similarité : {analysis['similarity_score']:.2%}")
            print(f"📏 Longueur : {analysis['chatbot_word_count']} mots (attendu: {analysis['expected_word_count']})")
            print(f"💛 Empathie : {'OUI' if analysis['has_empathy'] else 'non'}")
            print(f"🎯 Résultat : {'PASS' if analysis['is_good_response'] else 'FAIL'}")
            
        else:
            print(f"❌ Pas de réponse valide du chatbot")
            results.append({
                'test_id': index + 1,
                'context': context,
                'error': 'No valid response from chatbot',
                'response_time': response_time
            })
        
        # Petite pause pour ne pas surcharger le serveur
        if index < len(df) - 1:
            time.sleep(0.5)
    
    return results

def generate_report(results: List[Dict], output_file: str = None):
    """
    Génère un rapport détaillé des tests.
    
    Args:
        results (List[Dict]): Résultats des tests
        output_file (str, optional): Fichier de sortie
    """
    if not results:
        print("❌ Aucun résultat à analyser")
        return
    
    print("\n" + "=" * 80)
    print("📊 RAPPORT DES TESTS")
    print("=" * 80)
    
    # Statistiques globales
    total_tests = len(results)
    successful_tests = sum(1 for r in results if r.get('analysis', {}).get('is_good_response', False))
    failed_tests = total_tests - successful_tests
    
    # Calculer les moyennes
    similarity_scores = [r.get('analysis', {}).get('similarity_score', 0) for r in results if 'analysis' in r]
    response_times = [r.get('response_time', 0) for r in results]
    
    avg_similarity = np.mean(similarity_scores) if similarity_scores else 0
    avg_response_time = np.mean(response_times) if response_times else 0
    
    # Afficher les statistiques
    print(f"\n📈 STATISTIQUES GLOBALES :")
    print(f"   Total des tests : {total_tests}")
    print(f"   Tests réussis : {successful_tests} ({successful_tests/total_tests:.1%})")
    print(f"   Tests échoués : {failed_tests} ({failed_tests/total_tests:.1%})")
    print(f"   Similarité moyenne : {avg_similarity:.2%}")
    print(f"   Temps de réponse moyen : {avg_response_time:.2f}s")
    
    # Afficher les meilleures et pires réponses
    if similarity_scores:
        best_idx = np.argmax(similarity_scores)
        worst_idx = np.argmin(similarity_scores)
        
        print(f"\n🏆 MEILLEURE RÉPONSE (similarité : {similarity_scores[best_idx]:.2%}) :")
        print(f"   Contexte : {results[best_idx]['context'][:100]}...")
        print(f"   Réponse chatbot : {results[best_idx]['chatbot_reply'][:150]}...")
        
        print(f"\n📉 PIRE RÉPONSE (similarité : {similarity_scores[worst_idx]:.2%}) :")
        print(f"   Contexte : {results[worst_idx]['context'][:100]}...")
        print(f"   Réponse chatbot : {results[worst_idx]['chatbot_reply'][:150]}...")
    
    # Analyse par langue
    languages = {}
    for r in results:
        lang = r.get('language', 'unknown')
        languages[lang] = languages.get(lang, 0) + 1
    
    print(f"\n🌍 RÉPARTITION PAR LANGUE :")
    for lang, count in languages.items():
        print(f"   {lang.upper()} : {count} tests ({count/total_tests:.1%})")
    
    # Sauvegarder les résultats si un fichier de sortie est spécifié
    if output_file:
        try:
            report = {
                'summary': {
                    'total_tests': total_tests,
                    'successful_tests': successful_tests,
                    'failed_tests': failed_tests,
                    'success_rate': successful_tests/total_tests,
                    'average_similarity': float(avg_similarity),
                    'average_response_time': float(avg_response_time)
                },
                'languages': languages,
                'detailed_results': results
            }
            
            with open(output_file, 'w', encoding='utf-8') as f:
                json.dump(report, f, ensure_ascii=False, indent=2)
            
            print(f"\n💾 Rapport sauvegardé dans : {output_file}")
            
        except Exception as e:
            print(f"❌ Erreur lors de la sauvegarde du rapport : {e}")

def interactive_test():
    """
    Mode de test interactif pour tester manuellement le chatbot.
    """
    print("\n" + "=" * 80)
    print("🎮 MODE DE TEST INTERACTIF")
    print("=" * 80)
    print("Tapez 'quit' pour quitter, 'stats' pour voir les statistiques")
    print("-" * 80)
    
    test_history = []
    
    while True:
        user_input = input("\n💬 Vous : ").strip()
        
        if user_input.lower() == 'quit':
            break
        elif user_input.lower() == 'stats' and test_history:
            print(f"\n📊 Statistiques de la session :")
            print(f"   Tests effectués : {len(test_history)}")
            avg_time = np.mean([h['response_time'] for h in test_history])
            print(f"   Temps moyen de réponse : {avg_time:.2f}s")
            continue
        elif not user_input:
            continue
        
        print("🤖 Chatbot en train de répondre...")
        start_time = time.time()
        response = send_to_chatbot(user_input)
        response_time = time.time() - start_time
        
        if 'reply' in response:
            print(f"\n🤖 Chatbot ({response_time:.2f}s) :")
            print(response['reply'])
            
            test_history.append({
                'input': user_input,
                'response': response['reply'],
                'response_time': response_time,
                'language': response.get('language', 'en')
            })
        else:
            print("❌ Erreur : Pas de réponse valide du chatbot")

def plot_results(results: List[Dict]):
    """
    Crée des graphiques pour visualiser les résultats.
    
    Args:
        results (List[Dict]): Résultats des tests
    """
    if not results or len(results) < 2:
        print("⚠️ Pas assez de données pour créer des graphiques")
        return
    
    # Extraire les données
    test_ids = [r['test_id'] for r in results if 'analysis' in r]
    similarity_scores = [r['analysis']['similarity_score'] for r in results if 'analysis' in r]
    response_times = [r['response_time'] for r in results if 'response_time' in r]
    
    # Créer une figure avec plusieurs sous-graphiques
    fig, axes = plt.subplots(2, 2, figsize=(12, 10))
    fig.suptitle('Résultats des tests du Chatbot "Douce Écoute"', fontsize=16, fontweight='bold')
    
    # 1. Similarité par test
    ax1 = axes[0, 0]
    ax1.bar(range(len(similarity_scores)), similarity_scores, color='skyblue', alpha=0.7)
    ax1.axhline(y=SIMILARITY_THRESHOLD, color='r', linestyle='--', label=f'Seuil ({SIMILARITY_THRESHOLD})')
    ax1.set_xlabel('Numéro du test')
    ax1.set_ylabel('Score de similarité')
    ax1.set_title('Similarité des réponses par test')
    ax1.legend()
    ax1.grid(True, alpha=0.3)
    
    # 2. Distribution des similarités
    ax2 = axes[0, 1]
    ax2.hist(similarity_scores, bins=10, color='lightgreen', edgecolor='black', alpha=0.7)
    ax2.axvline(x=SIMILARITY_THRESHOLD, color='r', linestyle='--', label=f'Seuil ({SIMILARITY_THRESHOLD})')
    ax2.set_xlabel('Score de similarité')
    ax2.set_ylabel('Fréquence')
    ax2.set_title('Distribution des scores de similarité')
    ax2.legend()
    ax2.grid(True, alpha=0.3)
    
    # 3. Temps de réponse par test
    ax3 = axes[1, 0]
    ax3.plot(response_times, marker='o', linestyle='-', color='orange', alpha=0.7)
    ax3.set_xlabel('Numéro du test')
    ax3.set_ylabel('Temps de réponse (s)')
    ax3.set_title('Temps de réponse par test')
    ax3.grid(True, alpha=0.3)
    
    # 4. Boîte à moustaches des scores
    ax4 = axes[1, 1]
    data_to_plot = [similarity_scores]
    ax4.boxplot(data_to_plot, patch_artist=True, 
                boxprops=dict(facecolor='lightcoral', color='darkred'),
                medianprops=dict(color='darkred'))
    ax4.set_xticklabels(['Similarité'])
    ax4.set_ylabel('Score')
    ax4.set_title('Distribution des scores de similarité')
    ax4.grid(True, alpha=0.3)
    
    # Ajuster l'espacement
    plt.tight_layout()
    
    # Sauvegarder la figure
    plt.savefig('tests/test_results_charts.png', dpi=150, bbox_inches='tight')
    plt.show()
    
    print(f"📈 Graphiques sauvegardés dans : tests/test_results_charts.png")

def main():
    """
    Fonction principale pour exécuter les tests.
    """
    print("=" * 80)
    print("🧪 TESTEUR DE CHATBOT - Douce Écoute")
    print("=" * 80)
    
    # Vérifier que le chatbot est en cours d'exécution
    print("🔍 Vérification de la connexion au chatbot...")
    try:
        health_response = requests.get("http://localhost:5001/api/health", timeout=5)
        if health_response.status_code == 200:
            health_data = health_response.json()
            print(f"✅ Chatbot connecté - Statut : {health_data.get('status', 'N/A')}")
            print(f"   Version : {health_data.get('version', 'N/A')}")
            print(f"   Documents chargés : {health_data.get('documents_loaded', 'N/A')}")
        else:
            print("⚠️ Impossible de vérifier l'état du chatbot, continuation quand même...")
    except:
        print("⚠️ Le chatbot ne répond pas au endpoint /api/health, mais on continue...")
    
    # Charger les données de test
    print("\n📁 Chargement des données de test...")
    df = load_test_data(CSV_FILE_PATH)
    
    if df.empty:
        print("❌ Impossible de charger les données de test")
        return
    
    # Menu principal
    print("\n" + "=" * 80)
    print("📋 MENU PRINCIPAL")
    print("=" * 80)
    print("1. Exécuter tous les tests automatiques")
    print("2. Exécuter seulement 5 tests (pour un test rapide)")
    print("3. Mode de test interactif (manuel)")
    print("4. Quitter")
    
    choice = input("\n👉 Votre choix (1-4) : ").strip()
    
    if choice == '1':
        # Exécuter tous les tests
        results = run_tests(df)
        generate_report(results, OUTPUT_FILE_PATH)
        
        # Demander si on veut voir les graphiques
        if results and input("\n📊 Voulez-vous voir les graphiques ? (oui/non) : ").lower() == 'oui':
            plot_results(results)
            
    elif choice == '2':
        # Exécuter seulement 5 tests
        results = run_tests(df, max_tests=5)
        generate_report(results, OUTPUT_FILE_PATH + ".mini")
        
    elif choice == '3':
        # Mode interactif
        interactive_test()
        
    elif choice == '4':
        print("👋 Au revoir !")
        return
        
    else:
        print("❌ Choix invalide")
        return
    
    print("\n" + "=" * 80)
    print("✅ Tests terminés !")
    print("=" * 80)

if __name__ == "__main__":
    main()