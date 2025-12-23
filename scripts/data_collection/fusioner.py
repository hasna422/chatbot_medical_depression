import json
import os
from collections import defaultdict

# Configuration des chemins
base_dir = "datasets"
files_to_process = [
    ("mental_health/mental_health_conversations_json/train.json", "en"),
    ("mental_health/mental-health_json/train.json", "en"),
    ("mental_health/Mental-Health-Conversations_json/train.json", "en"),
    ("mental_health/MentalChat16K_json/train.json", "en"),
    ("mental_health_fr/mental_health_sample.json", "fr")
]

def extract_conversations(data, source, language):
    conversations = []
    
    if isinstance(data, list):
        for item in data:
            conversations.extend(extract_conversations(item, source, language))
    elif isinstance(data, dict):
        # Gestion différente selon la langue
        if language == "fr":
            # Structure française : "user" et "response"
            context = data.get("user") or data.get("User") or data.get("question") or data.get("input")
            response = data.get("response") or data.get("Response") or data.get("answer") or data.get("output")
        else:
            # Structure anglaise : "Context" et "Response"  
            context = data.get("Context") or data.get("context") or data.get("input") or data.get("question")
            response = data.get("Response") or data.get("response") or data.get("output") or data.get("answer")
        
        if context and response:
            conversations.append({
                "Context": context,
                "Response": response,
                "source": source,
                "language": language
            })
        
        # Parcourir récursivement les valeurs du dictionnaire
        for value in data.values():
            if isinstance(value, (list, dict)):
                conversations.extend(extract_conversations(value, source, language))
    
    return conversations

# Fusionner toutes les conversations
all_conversations = []

for file_path, lang in files_to_process:
    full_path = os.path.join(base_dir, file_path)
    
    if not os.path.exists(full_path):
        print(f"⚠️ Fichier non trouvé: {full_path}")
        continue
        
    try:
        with open(full_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
            
        conversations = extract_conversations(data, file_path, lang)
        all_conversations.extend(conversations)
        
        print(f"✅ {file_path}: {len(conversations)} conversations extraites")
        
    except Exception as e:
        print(f"❌ Erreur avec {file_path}: {str(e)}")

# Sauvegarder le résultat fusionné
output_file = "merged_mental_health_conversations.json"
with open(output_file, 'w', encoding='utf-8') as f:
    json.dump(all_conversations, f, ensure_ascii=False, indent=2)

print(f"\n🎉 Fusion terminée!")
print(f"📊 Total: {len(all_conversations)} conversations")
print(f"💾 Sauvegardé dans: {output_file}")

# Statistiques par langue
lang_stats = defaultdict(int)
for conv in all_conversations:
    lang_stats[conv["language"]] += 1

print("\n📈 Statistiques par langue:")
for lang, count in lang_stats.items():
    print(f"   {lang}: {count} conversations")

# Aperçu des premières conversations
print("\n👀 Aperçu des premières conversations:")
for i, conv in enumerate(all_conversations[:3]):
    print(f"\n--- Conversation {i+1} ({conv['language']}) ---")
    print(f"Context: {conv['Context'][:100]}...")
    print(f"Response: {conv['Response'][:100]}...")
    print(f"Source: {conv['source']}")