# First, install the required package if you haven't already
# pip install datasets

from datasets import load_dataset
import json
import os
from datetime import datetime

# Create datasets directory if it doesn't exist
os.makedirs('datasets/mental_health', exist_ok=True)

# List of datasets to try
dataset_paths = [
    "ShenLab/MentalChat16K",
    "Amod/mental_health_counseling_conversations", 
    "marmikpandya/mental-health",
    "ShivomH/Mental-Health-Conversations",
]

def load_and_save_english_conversations(dataset_list):
    """
    Charge les datasets anglais et les sauvegarde directement en JSON
    """
    saved_files = []
    stats = {
        "total_datasets": 0,
        "total_conversations": 0,
        "successful_datasets": 0,
        "datasets_detail": {}
    }
    
    for dataset_path in dataset_list:
        try:
            print(f"📥 Chargement du dataset: {dataset_path}")
            dataset = load_dataset(dataset_path)
            
            dataset_name = dataset_path.split('/')[-1]
            stats["total_datasets"] += 1
            stats["datasets_detail"][dataset_name] = {
                "total_conversations": 0,
                "splits": {}
            }
            
            # Créer le dossier pour ce dataset
            dataset_save_path = f"datasets/mental_health/{dataset_name}_json"
            os.makedirs(dataset_save_path, exist_ok=True)
            
            for split_name in dataset.keys():
                split_data = dataset[split_name]
                
                # Convertir en liste
                conversation_list = split_data.to_list()
                total_in_split = len(conversation_list)
                
                # Mettre à jour les statistiques
                stats["total_conversations"] += total_in_split
                stats["datasets_detail"][dataset_name]["total_conversations"] += total_in_split
                stats["datasets_detail"][dataset_name]["splits"][split_name] = total_in_split
                
                # Sauvegarder directement les conversations (supposées en anglais)
                if conversation_list:
                    file_path = f"{dataset_save_path}/{split_name}.json"
                    with open(file_path, 'w', encoding='utf-8') as f:
                        json.dump(conversation_list, f, ensure_ascii=False, indent=2)
                    saved_files.append(file_path)
                    print(f"   ✅ Sauvegardé {len(conversation_list)} conversations")
                else:
                    print(f"   ⚠️  Aucune conversation trouvée dans {split_name}")
            
            stats["successful_datasets"] += 1
            print(f"✅ Dataset {dataset_path} traité avec succès")
            print(f"   Structure: {list(dataset.keys())}")
            
        except Exception as e:
            print(f"❌ Erreur avec {dataset_path}: {str(e)}")
        print("-" * 50)
    
    return saved_files, stats

def create_combined_dataset():
    """Crée un dataset combiné avec toutes les conversations"""
    datasets_path = "datasets/mental_health"
    
    all_conversations = []
    
    # Parcourir tous les fichiers JSON
    for root, dirs, files in os.walk(datasets_path):
        for file in files:
            if file.endswith('.json') and not file.startswith('combined_') and not file.startswith('metadata'):
                file_path = os.path.join(root, file)
                
                try:
                    with open(file_path, 'r', encoding='utf-8') as f:
                        conversations = json.load(f)
                    
                    all_conversations.extend(conversations)
                    print(f"📥 Ajouté {len(conversations)} conversations de {file}")
                        
                except Exception as e:
                    print(f"❌ Erreur lecture {file}: {e}")
    
    # Sauvegarder le dataset combiné
    combined_files = []
    
    if all_conversations:
        combined_path = "datasets/mental_health/combined_mental_health_conversations.json"
        with open(combined_path, 'w', encoding='utf-8') as f:
            json.dump(all_conversations, f, ensure_ascii=False, indent=2)
        combined_files.append(combined_path)
        print(f"💾 Dataset combiné: {len(all_conversations)} conversations")
    
    return all_conversations, combined_files

# ===================================================================
# CHARGEMENT ET SAUVEGARDE DES CONVERSATIONS
# ===================================================================

print("🚀 Démarrage de l'extraction des conversations...")
saved_files, stats = load_and_save_english_conversations(dataset_paths)

# ===================================================================
# CRÉATION DU DATASET COMBINÉ
# ===================================================================

print("\n" + "="*60)
print("CRÉATION DU DATASET COMBINÉ")
print("="*60)

combined_dataset, combined_files = create_combined_dataset()

# ===================================================================
# MÉTADONNÉES ET STATISTIQUES
# ===================================================================

metadata = {
    "download_date": datetime.now().isoformat(),
    "datasets_attempted": dataset_paths,
    "successful_datasets": stats["successful_datasets"],
    "saved_files": saved_files,
    "combined_files": combined_files,
    "statistics": stats,
    "combined_dataset_size": len(combined_dataset)
}

# Sauvegarder les métadonnées
metadata_path = "datasets/mental_health/conversations_metadata.json"
with open(metadata_path, 'w', encoding='utf-8') as f:
    json.dump(metadata, f, ensure_ascii=False, indent=2)

print(f"📁 Métadonnées sauvegardées: {metadata_path}")

# ===================================================================
# RAPPORT FINAL
# ===================================================================

print("\n" + "="*60)
print("📊 RAPPORT FINAL")
print("="*60)

print(f"📁 Datasets tentés: {stats['total_datasets']}")
print(f"✅ Datasets réussis: {stats['successful_datasets']}")
print(f"🗣️ Total conversations: {stats['total_conversations']:,}")
print(f"💾 Fichiers individuels sauvegardés: {len(saved_files)}")
print(f"🔗 Dataset combiné créé: {len(combined_files)}")
print(f"📊 Taille du dataset combiné: {len(combined_dataset):,} conversations")

# Détail par dataset
print("\n📋 DÉTAIL PAR DATASET:")
for dataset_name, detail in stats["datasets_detail"].items():
    print(f"   {dataset_name}:")
    print(f"      Total conversations: {detail['total_conversations']:,}")
    if "splits" in detail:
        for split_name, count in detail["splits"].items():
            print(f"      {split_name}: {count:,}")

# ===================================================================
# EXPLORATION DES CONVERSATIONS
# ===================================================================

def show_conversation_samples(conversations, count=3):
    """Affiche des exemples de conversations"""
    if conversations:
        print(f"\n🔍 APERÇU DES CONVERSATIONS ({min(count, len(conversations))} exemples):")
        
        for i in range(min(count, len(conversations))):
            conv = conversations[i]
            print(f"\n--- Conversation {i+1} ---")
            
            if isinstance(conv, dict):
                # Afficher les 3 premières clés pour avoir un aperçu
                keys_shown = 0
                for key, value in conv.items():
                    if keys_shown >= 3:  # Limiter à 3 champs par conversation pour la lisibilité
                        print(f"  ... et {len(conv) - 3} autres champs")
                        break
                        
                    if isinstance(value, str):
                        cleaned_value = ' '.join(value.split())
                        preview = cleaned_value[:150] + "..." if len(cleaned_value) > 150 else cleaned_value
                        print(f"  {key}: {preview}")
                    elif isinstance(value, (int, float, bool)):
                        print(f"  {key}: {value}")
                    else:
                        print(f"  {key}: {type(value).__name__}")
                    
                    keys_shown += 1
            else:
                print(f"  Type de données: {type(conv).__name__}")
            print("-" * 50)

# Afficher des exemples
show_conversation_samples(combined_dataset)

print("\n✅ Extraction terminée avec succès!")