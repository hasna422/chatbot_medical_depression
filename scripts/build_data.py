# File: create_training_dataset.py
import json
import random
import re
from typing import List, Dict, Any

def create_mistral_format_dataset():
    """Convertit vos 4 fichiers en dataset d'entraînement pour Mistral"""
    
    training_examples = []
    
    print("🔄 Création du dataset de fine-tuning...")
    
    # 1. CONVERSATIONS (Format direct - le plus important)
    print("📝 Traitement des conversations (32,943 éléments)...")
    with open("data/merged_mental_health_conversations.json", 'r', encoding='utf-8') as f:
        conversations = json.load(f)
    
    # Échantillonner 8000 conversations (pour équilibrer)
    sampled_conversations = random.sample(conversations, min(8000, len(conversations)))
    
    for conv in sampled_conversations:
        context = conv.get("Context", "").strip()
        response = conv.get("Response", "").strip()
        
        if context and response and len(response) > 20:
            # Formater pour Mistral Instruct
            training_examples.append({
                "text": f"<s>[INST] {context} [/INST] {response}</s>"
            })
    
    print(f"   ➕ {len(sampled_conversations)} conversations ajoutées")
    
    # 2. BASE DE CONNAISSANCES (Format Q/R)
    print("🧠 Traitement de la base de connaissances (75,014 éléments)...")
    with open("data/knowledge_base.json", 'r', encoding='utf-8') as f:
        knowledge = json.load(f)
    
    # Échantillonner 3000 éléments
    sampled_knowledge = random.sample(knowledge, min(3000, len(knowledge)))
    
    for item in sampled_knowledge:
        text_content = item.get("text", "").strip()
        language = item.get("language", "en")
        
        if text_content and len(text_content) > 50:
            # Créer une question basée sur le contenu
            words = text_content.split()[:10]
            topic = " ".join(words)
            
            if language == "fr":
                question = f"Peux-tu m'expliquer {topic} ?"
            else:
                question = f"Can you explain {topic} ?"
            
            training_examples.append({
                "text": f"<s>[INST] {question} [/INST] {text_content[:500]}</s>"
            })
    
    print(f"   ➕ {len(sampled_knowledge)} connaissances ajoutées")
    
    # 3. ASSOCIATIONS (Format ressources géolocalisées)
    print("🏢 Traitement des associations (66 éléments)...")
    with open("data/associations_sante_mentale_global.json", 'r', encoding='utf-8') as f:
        associations = json.load(f)
    
    for assoc in associations:
        name = assoc.get("name", "").strip()
        description = assoc.get("description", "").strip()
        country = assoc.get("country", "France").strip()
        phones = assoc.get("phones", [])
        
        # Questions en français
        fr_questions = [
            f"Quelles associations pour la santé mentale en {country} ?",
            f"Où trouver de l'aide pour la santé mentale en {country} ?",
            f"Connais-tu des associations en {country} pour la dépression ?"
        ]
        
        # Questions en anglais
        en_questions = [
            f"What associations for mental health in {country} ?",
            f"Where to find mental health help in {country} ?",
            f"Do you know any associations in {country} for depression ?"
        ]
        
        # Construire la réponse
        response_parts = []
        if name:
            response_parts.append(f"Association : {name}")
        if description:
            response_parts.append(f"Description : {description}")
        if phones:
            response_parts.append(f"Contact : {', '.join(phones)}")
        
        response = ". ".join(response_parts)
        
        if response:
            # Ajouter version française
            training_examples.append({
                "text": f"<s>[INST] {random.choice(fr_questions)} [/INST] {response}</s>"
            })
            
            # Ajouter version anglaise
            training_examples.append({
                "text": f"<s>[INST] {random.choice(en_questions)} [/INST] {response}</s>"
            })
    
    print(f"   ➕ {len(associations) * 2} associations ajoutées (FR + EN)")
    
    # 4. HELPLINES (Format urgence/crise)
    print("📞 Traitement des lignes d'écoute (27 éléments)...")
    with open("data/helpline.json", 'r', encoding='utf-8') as f:
        helplines = json.load(f)
    
    for line in helplines:
        name = line.get("name", "").strip()
        country = line.get("country", "France").strip()
        phones = line.get("phones", [])
        description = line.get("description", "").strip()
        
        # Questions de crise
        crisis_questions_fr = [
            f"J'ai besoin d'aide urgente en {country}, qui contacter ?",
            f"Numéro d'urgence santé mentale en {country} ?",
            f"Je suis en crise, qui appeler en {country} ?"
        ]
        
        crisis_questions_en = [
            f"I need urgent help in {country}, who to contact ?",
            f"Mental health emergency number in {country} ?",
            f"I'm in crisis, who to call in {country} ?"
        ]
        
        # Construire réponse de crise
        crisis_response = f"🔴 URGENCE - {country} : "
        if name:
            crisis_response += f"{name}. "
        if phones:
            crisis_response += f"Composez le {phones[0]}. "
        if description:
            crisis_response += f"{description}"
        
        if crisis_response:
            # Version française
            training_examples.append({
                "text": f"<s>[INST] {random.choice(crisis_questions_fr)} [/INST] {crisis_response}</s>"
            })
            
            # Version anglaise
            training_examples.append({
                "text": f"<s>[INST] {random.choice(crisis_questions_en)} [/INST] {crisis_response}</s>"
            })
    
    print(f"   ➕ {len(helplines) * 2} lignes d'écoute ajoutées")
    
    # 5. AJOUTER DES EXEMPLES SPÉCIFIQUES POUR LA DÉTRESSE ÉMOTIONNELLE
    print("💛 Ajout d'exemples de détresse émotionnelle...")
    
    distress_examples = [
        {
            "lang": "fr",
            "user": "Je me sens vide et sans valeur, je ne dors plus",
            "assistant": "💛 Je ressens une profonde souffrance dans tes mots. Ces sentiments de vide et d'insomnie sont des signes importants de détresse émotionnelle. Sache que :\n\n1. Tes sentiments sont valides et réels\n2. Beaucoup traversent des périodes similaires\n3. Avec du soutien, cela peut s'améliorer\n\nVeux-tu me parler de ce qui pèse le plus en ce moment ?"
        },
        {
            "lang": "fr", 
            "user": "Je pense tout le temps à ma mort mais je ne veux pas me suicider",
            "assistant": "💛 Ces pensées récurrentes sur la mort sont très éprouvantes. Il est important de distinguer entre idées de mort (passives) et intention suicidaire (active). Tu fais bien d'en parler.\n\nJe te recommande d'en parler à un professionnel. En attendant, je suis là pour t'écouter."
        },
        {
            "lang": "en",
            "user": "I feel worthless and can't stop thinking about how useless I am",
            "assistant": "💛 I hear the deep pain in your words. Feelings of worthlessness and intrusive negative thoughts are common symptoms of emotional distress. Please know:\n\n1. Your feelings are valid and real\n2. Many people experience similar periods\n3. With support, this can improve\n\nWould you like to talk more about what's weighing on you most right now?"
        },
        {
            "lang": "en",
            "user": "I barely sleep and do nothing but think about how I shouldn't be here",
            "assistant": "💛 Thank you for sharing this. Lack of sleep combined with these thoughts creates a very difficult cycle. The sleep deprivation makes everything feel worse.\n\nFirst priority: sleep. Even if you don't sleep, rest. Second: talk to someone you trust or a professional. I'm here to listen too."
        }
    ]
    
    for ex in distress_examples:
        training_examples.append({
            "text": f"<s>[INST] {ex['user']} [/INST] {ex['assistant']}</s>"
        })
    
    # 6. MÉLANGER ET SAUVEGARDER
    print("\n🔀 Mélange des données...")
    random.shuffle(training_examples)
    
    # Split train/validation (90/10)
    split_idx = int(len(training_examples) * 0.9)
    train_data = training_examples[:split_idx]
    val_data = training_examples[split_idx:]
    
    # Sauvegarder en JSONL
    print("💾 Sauvegarde des fichiers...")
    
    with open("data/train.jsonl", "w", encoding="utf-8") as f:
        for item in train_data:
            f.write(json.dumps(item, ensure_ascii=False) + "\n")
    
    with open("data/validation.jsonl", "w", encoding="utf-8") as f:
        for item in val_data:
            f.write(json.dumps(item, ensure_ascii=False) + "\n")
    
    # Créer un fichier d'échantillon pour vérification
    with open("data/sample_training.txt", "w", encoding="utf-8") as f:
        for i, item in enumerate(train_data[:20]):
            f.write(f"=== Exemple {i+1} ===\n")
            f.write(item["text"] + "\n\n")
    
    print(f"\n✅ Dataset créé avec succès !")
    print(f"   📊 Statistiques:")
    print(f"   - Total exemples: {len(training_examples)}")
    print(f"   - Entraînement: {len(train_data)} exemples")
    print(f"   - Validation: {len(val_data)} exemples")
    print(f"   - Fichiers générés:")
    print(f"     • data/train.jsonl")
    print(f"     • data/validation.jsonl")
    print(f"     • data/sample_training.txt (20 exemples pour vérification)")
    
    # Afficher quelques exemples
    print(f"\n🔍 Aperçu des exemples:")
    for i, item in enumerate(train_data[:3]):
        print(f"\n--- Exemple {i+1} ---")
        print(item["text"][:200] + "...")

if __name__ == "__main__":
    create_mistral_format_dataset()