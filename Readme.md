# Douce Écoute 🤗 - Chatbot de Soutien en Santé Mentale

Un assistant conversationnel empathique et intelligent pour le soutien émotionnel et la santé mentale, utilisant l'IA et le RAG (Retrieval-Augmented Generation).

## 🌟 Fonctionnalités

### 💬 Soutien Emotionnel Intelligent
- **Écoute empathique** : Réponses chaleureuses et bienveillantes
- **Conseils pratiques** : Suggestions d'activités simples pour aller mieux
- **Reformulation** : Compréhension des émotions et sentiments

### 🏥 Ressources Spécialisées
- **Base de connaissances étendue** : Informations sur la santé mentale
- **Associations locales** : Répertoire d'organismes par pays
- **Lignes d'écoute** : Numéros d'urgence et de soutien
- **Détection de crise** : Réponse immédiate aux situations critiques

### 🌍 Support Multilingue
- **Français et Anglais** : Interface et réponses adaptées
- **Détection automatique** : Reconnaissance de la langue de l'utilisateur

## 🛠️ Architecture Technique

### Composants Principaux
- **Backend** : Flask API avec CORS
- **Modèle de Langage** : Mistral 7B via OpenRouter
- **Embeddings** : Sentence-BERT multilingue
- **Base Vectorielle** : FAISS pour la recherche sémantique
- **Base de Connaissances** : JSON enrichi avec multiples sources

### Sources de Données
```python
📁 data/
├── knowledge_base.json          # Base principale
├── helpline.json               # Lignes d'écoute
├── associations_sante_mentale_global.json  # Associations
└── merged_mental_health_conversations.json # Exemples de dialogues