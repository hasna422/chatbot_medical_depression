#build_faiss.py
# import json
# import numpy as np
# import faiss
# import os
# from sentence_transformers import SentenceTransformer

# KNOWLEDGE_PATH = "data/knowledge_base.json"
# FAISS_INDEX_PATH = "data/faiss_index.bin"
# EMBEDDING_MODEL_NAME = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"

# # -------------------------------------------------------
# print("📌 Chargement de la base de connaissance…")
# # -------------------------------------------------------
# # with open(KNOWLEDGE_PATH, "r", encoding="utf-8") as f:
# #     KNOWLEDGE = json.load(f)

# # DOCUMENTS = [k["text"] for k in KNOWLEDGE]

# # # -------------------------------------------------------
# # print("📌 Chargement du modèle d'embeddings…")
# # # -------------------------------------------------------
# # embedding_model = SentenceTransformer(EMBEDDING_MODEL_NAME)

# # # -------------------------------------------------------
# # print("📌 Encodage des documents…")
# # # -------------------------------------------------------
# # embeddings = embedding_model.encode(
# #     DOCUMENTS,
# #     batch_size=32,
# #     convert_to_numpy=True,
# #     show_progress_bar=True
# # ).astype("float32")

# # dim = embeddings.shape[1]

# # # -------------------------------------------------------
# # print("📌 Construction de l'index FAISS…")
# # # -------------------------------------------------------
# # index = faiss.IndexFlatL2(dim)
# # index.add(embeddings)

# # # -------------------------------------------------------
# # print("📌 Sauvegarde de l'index…")
# # # -------------------------------------------------------
# # os.makedirs(os.path.dirname(FAISS_INDEX_PATH), exist_ok=True)
# # faiss.write_index(index, FAISS_INDEX_PATH)

# # print("✅ FAISS index créé avec succès :", FAISS_INDEX_PATH)
# # print("📄 Nombre de documents indexés :", index.ntotal)


# build_faiss.py - VERSION AVEC DEBUGGING
import json
import numpy as np
import faiss
import os
import traceback
from sentence_transformers import SentenceTransformer

KNOWLEDGE_PATH = "data/knowledge_base.json"
FAISS_INDEX_PATH = "data/faiss_index1.bin"
EMBEDDING_MODEL_NAME = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"

# -------------------------------------------------------
print("📌 Début du chargement de la base de connaissance…")
# -------------------------------------------------------

def load_all_knowledge():
    all_data = []
    
    print("Étape 1: Base originale...")
    # 1. Base originale
    try:
        with open("data/knowledge_base.json", "r", encoding="utf-8") as f:
            original_data = json.load(f)
            all_data.extend(original_data)
            print(f"✅ Base originale: {len(original_data)} documents")
    except Exception as e:
        print(f"❌ Erreur base originale: {e}")
        print(f"Details: {traceback.format_exc()}")
    
    print("Étape 2: Helplines...")
    # 2. Helplines (CRITIQUE pour les urgences)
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
                    "type": "helpline"
                })
            print(f"✅ Helplines: {len(helpline_data)} documents")
    except Exception as e:
        print(f"❌ Erreur helplines: {e}")
        print(f"Details: {traceback.format_exc()}")
    
    print("Étape 3: Associations...")
    # 3. Associations - VERSION CORRIGÉE ET SÉCURISÉE
    try:
        with open("data/associations_sante_mentale_global.json", "r", encoding="utf-8") as f:
            associations_data = json.load(f)
            
        # Vérifier que c'est bien une liste
        if not isinstance(associations_data, list):
            print(f"⚠️  Le fichier associations n'est pas une liste, type: {type(associations_data)}")
            # Essayer de convertir en liste si c'est un dictionnaire
            if isinstance(associations_data, dict):
                associations_data = [associations_data]
            else:
                associations_data = []
        
        count_associations = 0
        for item in associations_data:
            try:
                # Vérification sécurisée de tous les champs
                name = item.get('name', 'Nom non spécifié')
                description = item.get('description', 'Description non disponible')
                country = item.get('country', 'Pays non spécifié')
                phones = item.get('phones', [])
                
                # S'assurer que phones est une liste
                if not isinstance(phones, list):
                    phones = [str(phones)] if phones else []
                
                text_parts = [
                    f"Association : {name}",
                    f"Description : {description}",
                    f"Pays : {country}"
                ]
                
                # Ajouter les numéros seulement s'ils existent
                if phones:
                    text_parts.append(f"Numéros : {', '.join(phones)}")
                
                all_data.append({
                    "text": ". ".join(text_parts),
                    "source": f"Association - {country}",
                    "type": "association"
                })
                count_associations += 1
                
            except Exception as item_error:
                print(f"⚠️  Erreur sur un item association: {item_error}")
                continue
                
        print(f"✅ Associations: {count_associations} documents")
    except Exception as e:
        print(f"❌ Erreur associations: {e}")
        print(f"Details: {traceback.format_exc()}")
    
    print("Étape 4: Conversations...")
    # 4. Conversations (échantillon limité)
    try:
        with open("data/merged_mental_health_conversations.json", "r", encoding="utf-8") as f:
            conversations_data = json.load(f)
        
        count_conversations = 0
        for item in conversations_data[:300]:  # Limiter à 300
            try:
                context = item.get('Context', '')
                response = item.get('Response', '')
                
                # Limiter la longueur
                combined_text = f"Contexte utilisateur: {context[:400]}. Réponse du professionnel: {response[:500]}..."
                
                all_data.append({
                    "text": combined_text,
                    "source": item.get("source", "Conversation"),
                    "type": "conversation",
                    "language": item.get("language", "en")
                })
                count_conversations += 1
            except Exception as conv_error:
                print(f"⚠️  Erreur sur un item conversation: {conv_error}")
                continue
                
        print(f"✅ Conversations: {count_conversations} documents (échantillon)")
    except Exception as e:
        print(f"❌ Erreur conversations: {e}")
        print(f"Details: {traceback.format_exc()}")
    
    print(f"📊 TOTAL documents: {len(all_data)}")
    return all_data

try:
    # Chargement des données
    KNOWLEDGE = load_all_knowledge()
    
    if not KNOWLEDGE:
        print("❌ ERREUR CRITIQUE: Aucune donnée chargée!")
        exit(1)
        
    DOCUMENTS = [k["text"] for k in KNOWLEDGE]
    print(f"📝 Documents préparés: {len(DOCUMENTS)}")

    # -------------------------------------------------------
    print("📌 Chargement du modèle d'embeddings…")
    # -------------------------------------------------------
    embedding_model = SentenceTransformer(EMBEDDING_MODEL_NAME)

    # -------------------------------------------------------
    print("📌 Encodage des documents…")
    # -------------------------------------------------------
    embeddings = embedding_model.encode(
        DOCUMENTS,
        batch_size=32,
        convert_to_numpy=True,
        show_progress_bar=True
    ).astype("float32")

    dim = embeddings.shape[1]
    print(f"📐 Dimension des embeddings: {dim}")

    # -------------------------------------------------------
    print("📌 Construction de l'index FAISS…")
    # -------------------------------------------------------
    index = faiss.IndexFlatL2(dim)
    index.add(embeddings)

    # -------------------------------------------------------
    print("📌 Sauvegarde de l'index…")
    # -------------------------------------------------------
    os.makedirs(os.path.dirname(FAISS_INDEX_PATH), exist_ok=True)
    faiss.write_index(index, FAISS_INDEX_PATH)

    print("✅ FAISS index créé avec succès :", FAISS_INDEX_PATH)
    print("📄 Nombre de documents indexés :", index.ntotal)

except Exception as e:
    print(f"❌ ERREUR GLOBALE: {e}")
    print(f"Details: {traceback.format_exc()}")