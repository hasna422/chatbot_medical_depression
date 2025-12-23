# pip install datasets
from datasets import load_dataset
import json
import os
from datetime import datetime
import random

# Create datasets directory if it doesn't exist
os.makedirs('datasets/mental_health_fr', exist_ok=True)

def generer_conversations_synthetiques_fr(nb_conversations=300):  # Augmenté à 300
    """Génère des conversations synthétiques en français pour compléter le dataset"""
    print(f"🧠 Génération de {nb_conversations} conversations synthétiques françaises...")
    
    # Phrases d'utilisateurs en français - ÉTENDU
    phrases_utilisateurs = [
        # Dépression
        "Je me sens triste tout le temps sans raison",
        "Rien ne me fait plaisir ces derniers temps",
        "Je n'ai plus d'énergie pour mes activités quotidiennes",
        "Je me sens vide à l'intérieur",
        "Je pleure souvent sans savoir pourquoi",
        "L'avenir me semble sombre et sans espoir",
        "Je n'arrive pas à me concentrer sur mon travail",
        "Je me sens coupable pour tout",
        "Je n'ai plus confiance en moi",
        "Je me sens seul même entouré de gens",
        "Je n'arrive pas à prendre de décisions simples",
        "Tout me semble sans espoir",
        "Je me réveille avec une sensation de lourdeur",
        "Je n'ai plus envie de voir personne",
        "Je me sens comme un fardeau pour les autres",
        "La vie n'a plus de sens pour moi",
        "Je me sens coincé dans ma situation",
        "Je n'arrive plus à ressentir des émotions",
        "Tout me demande un effort surhumain",
        "Je me sens inutile et sans valeur",
        
        # Anxiété
        "Je m'inquiète constamment pour tout",
        "Je fais des crises d'angoisse régulièrement",
        "Mon cœur bat très fort sans raison",
        "J'ai des attaques de panique",
        "J'évite les situations sociales par peur",
        "Je pense toujours au pire scénario",
        "Je me sens tendu en permanence",
        "J'ai du mal à respirer quand je stresse",
        "Je sursaute au moindre bruit",
        "Je rumine mes soucis sans pouvoir m'arrêter",
        "J'ai des sueurs froides sans raison",
        "Mes mains tremblent quand je suis anxieux",
        "J'ai peur de perdre le contrôle",
        "Je me sens oppressé dans les endroits fermés",
        "J'ai l'impression qu'un malheur va arriver",
        "Je vérifie tout plusieurs fois par peur de me tromper",
        "Je me réveille la nuit avec des angoisses",
        "J'ai des nausées quand je suis stressé",
        
        # Sommeil
        "Je n'arrive pas à m'endormir le soir",
        "Je me réveille plusieurs fois par nuit",
        "Je fais des cauchemars fréquents",
        "Je me réveille trop tôt le matin",
        "Je dors trop mais suis toujours fatigué",
        "Mon sommeil est agité et pas du tout réparateur",
        "Je m'endors très tard et me réveille épuisé",
        "J'ai des insomnies presque toutes les nuits",
        "Je me sens fatigué dès le réveil",
        "Je dors par intermittence toute la nuit",
        
        # Alimentation
        "J'ai perdu l'appétit complètement",
        "Je mange sans avoir faim pour me réconforter",
        "J'ai perdu beaucoup de poids sans le vouloir",
        "Je n'ai plus goût à la nourriture",
        "Je me force à manger mais ça ne passe pas",
        "Je grignote toute la journée sans faim",
        "J'ai des nausées quand je mange",
        "Je saute des repas sans m'en rendre compte",
        
        # Relations
        "Je m'isole de mes amis et ma famille",
        "Je suis irritable avec mes proches",
        "Je n'arrive pas à communiquer mes sentiments",
        "Je me sens incompris par mon entourage",
        "J'ai peur que les gens m'abandonnent",
        "Je fuis les conflits à tout prix",
        "Je me sens jugé par les autres",
        "J'ai du mal à maintenir mes relations",
        "Je me sens différent des autres",
        "Je préfère être seul pour ne déranger personne",
        
        # Recherche d'aide
        "Je pense avoir besoin d'aide psychologique",
        "Comment trouver un bon thérapeute ?",
        "Est-ce que la thérapie peut m'aider ?",
        "J'ai peur d'aller consulter un psy",
        "Quelle différence entre psychologue et psychiatre ?",
        "Les médicaments peuvent-ils m'aider ?",
        "Combien de temps dure une thérapie ?",
        "Est-ce que je suis fou d'avoir besoin d'aide ?",
        "Comment convaincre un proche d'aller consulter ?",
        "Où trouver de l'aide gratuitement ?",
    ]
    
    # Réponses professionnelles en français - ÉTENDU
    reponses_assistant = [
        "Je comprends que vous traversez une période difficile. Pouvez-vous me dire depuis combien de temps vous ressentez cela ?",
        "Ces sentiments doivent être très éprouvants. Avez-vous parlé à quelqu'un de ce que vous vivez ?",
        "Merci de partager cela avec moi. Ces symptômes peuvent être liés à la dépression. Il serait important d'en parler à un professionnel.",
        "Je vois que vous souffrez. La perte d'énergie est effectivement un symptôme courant. Comment cela affecte-t-il votre quotidien ?",
        "Votre bien-être est important. Avez-vous envisagé de consulter un médecin ou un psychologue ?",
        "Ces difficultés doivent être lourdes à porter. Souhaitez-vous que je vous oriente vers des ressources adaptées ?",
        "Je comprends votre détresse. L'isolement social peut aggraver les symptômes. Avez-vous du soutien autour de vous ?",
        "Ces pensées doivent être effrayantes. Il est essentiel d'en parler à un professionnel de santé.",
        "Votre expérience est valide. La tristesse persistante peut être un signe de dépression. Une consultation médicale est recommandée.",
        "Je vous remercie de votre confiance. Pouvez-vous décrire comment ces sentiments affectent votre vie quotidienne ?",
        "Je comprends que cela doit être très inquiétant. Les troubles du sommeil sont souvent liés à la santé mentale.",
        "Votre inquiétude est légitime. L'anxiété peut effectivement se manifester par des symptômes physiques.",
        "C'est une démarche courageuse que de chercher de l'aide. De nombreuses options s'offrent à vous.",
        "Je vois que vous êtes en souffrance. Il existe des professionnels formés pour vous accompagner dans ces moments difficiles.",
        "Votre situation semble complexe. Un bilan avec un médecin généraliste pourrait être un bon point de départ.",
        "Ces symptômes doivent être handicapants au quotidien. Un accompagnement psychologique pourrait vous aider à les comprendre et les gérer.",
        "Je comprends votre hésitation à consulter. Beaucoup de personnes ressentent la même appréhension au début.",
        "Votre santé mentale est aussi importante que votre santé physique. Prendre soin de celle-ci est essentiel.",
        "Ces changements dans votre humeur et votre comportement méritent d'être explorés avec un professionnel.",
        "Je vous écoute. Parler de ce que vous vivez est déjà une première étape importante.",
    ]
    
    # Réponses d'urgence
    reponses_urgence = [
        "🚨 VOTRE VIE EST PRÉCIEUSE. Si vous avez des pensées suicidaires, contactez immédiatement le 3114 - numéro national de prévention du suicide. Je suis là pour vous écouter, mais il est essentiel de parler à un professionnel en urgence.",
        "🚨 VOTRE SÉCURITÉ EST LA PRIORITÉ. Appelez le 3114 ou le 15 (SAMU) immédiatement. Restez en contact avec quelqu'un et n'hésitez pas à vous rendre aux urgences.",
        "🚨 IL EXISTE DE L'AIDE. Contactez le 3114, numéro national de prévention du suicide, disponible 24h/24. Votre vie a de la valeur et des professionnels peuvent vous soutenir.",
    ]
    
    conversations = []
    
    for i in range(nb_conversations):
        phrase_user = random.choice(phrases_utilisateurs)
        
        # Détecter si c'est une urgence
        mots_urgence = ["suicide", "mort", "mourir", "finir tout", "vie ne vaut", "plus la peine", "idées noires", "envie de disparaître"]
        est_urgence = any(mot in phrase_user.lower() for mot in mots_urgence)
        
        if est_urgence:
            reponse_bot = random.choice(reponses_urgence)
            intent = "urgence_suicide"
        else:
            reponse_bot = random.choice(reponses_assistant)
            # Déterminer l'intention basée sur le contenu
            if any(mot in phrase_user.lower() for mot in ["dépression", "triste", "vide", "désespoir"]):
                intent = "symptome_depression"
            elif any(mot in phrase_user.lower() for mot in ["anxiété", "angoisse", "panique", "stress"]):
                intent = "symptome_anxiete"
            elif any(mot in phrase_user.lower() for mot in ["sommeil", "dormir", "insomnie"]):
                intent = "symptome_sommeil"
            elif any(mot in phrase_user.lower() for mot in ["manger", "appétit", "nourriture"]):
                intent = "symptome_alimentation"
            elif any(mot in phrase_user.lower() for mot in ["isole", "relation", "ami", "famille"]):
                intent = "symptome_relations"
            elif any(mot in phrase_user.lower() for mot in ["aide", "thérapie", "psychologue", "consult"]):
                intent = "demande_aide"
            else:
                intent = "symptome_general"
        
        conversation = {
            "id": f"synth_{i}",
            "utilisateur": phrase_user,
            "assistant": reponse_bot,
            "intent": intent,
            "urgence": est_urgence,
            "source": "synthetique_fr",
            "timestamp": datetime.now().isoformat(),
            "langue": "français"
        }
        conversations.append(conversation)
    
    print(f"✅ {len(conversations)} conversations synthétiques générées")
    return conversations

def generer_scenarios_reels(nb_scenarios=100):  # Augmenté à 100
    """Génère des conversations basées sur des scénarios réels de santé mentale"""
    print(f"🎭 Génération de {nb_scenarios} scénarios réalistes...")
    
    scenarios = [
        {
            "utilisateur": "Bonjour, je traverse une période difficile depuis 3 mois. Je me sens triste tout le temps et je n'arrive plus à travailler.",
            "assistant": "Bonjour, je comprends que cette période doit être éprouvante. Une tristesse persistante qui dure depuis 3 mois et qui impacte votre travail est effectivement un signe à prendre au sérieux. Avez-vous pu en parler à votre médecin traitant ?"
        },
        {
            "utilisateur": "Je fais des crises d'angoisse au travail. Mon cœur s'emballe et j'ai l'impression de mourir. C'est de plus en plus fréquent.",
            "assistant": "Les crises d'angoisse sont très impressionnantes et perturbantes. Leur fréquence accrue montre que votre anxiété s'aggrave. Il serait important de consulter un professionnel pour apprendre à gérer ces crises. En attendant, la respiration ventrale peut vous aider pendant les crises."
        },
        {
            "utilisateur": "Mon ami semble déprimé mais refuse d'aller voir un psy. Comment puis-je l'aider sans le brusquer ?",
            "assistant": "C'est une situation délicate. Vous pouvez lui exprimer votre inquiétude avec bienveillance, l'écouter sans jugement, et lui proposer de l'accompagner à une première consultation. Mais rappelez-vous que la décision de consulter lui appartient. L'écoute active est déjà une aide précieuse."
        },
        {
            "utilisateur": "Je n'arrive plus à dormir, je me réveille à 4h du matin tous les jours avec des angoisses. Que faire ?",
            "assistant": "Les réveils précoces avec anxiété sont typiques des troubles dépressifs. En attendant une consultation, vous pouvez essayer les techniques d'hygiène du sommeil : heure fixe de coucher, pas d'écrans avant de dormir, activité relaxante le soir. Mais une consultation médicale reste essentielle."
        },
        {
            "utilisateur": "J'ai honte d'aller voir un psy. J'ai l'impression d'être faible ou fou.",
            "assistant": "Cette honte est compréhensible mais injustifiée. Consulter un psy montre au contraire une grande force et une capacité à prendre soin de sa santé. La santé mentale est aussi importante que la santé physique. Les psys voient des gens de tous horizons, sans jugement."
        },
        {
            "utilisateur": "Je prends des antidépresseurs depuis 2 semaines et je me sens plus mal. Est-ce normal ?",
            "assistant": "Certains antidépresseurs peuvent avoir une période d'adaptation où les symptômes s'aggravent avant de s'améliorer. C'est important d'en parler à votre psychiatre qui pourra ajuster le traitement. Ne stoppez jamais un traitement sans avis médical."
        },
        {
            "utilisateur": "Mes proches me disent 'secoue-toi' mais c'est justement ce que j'arrive pas à faire. Comment leur expliquer ?",
            "assistant": "La dépression n'est pas un manque de volonté mais une maladie. Vous pouvez leur dire que vous aimeriez bien 'vous secouer' mais que la maladie vous en empêche, comme une grippe empêcherait de courir. Des associations proposent des guides pour aider les proches à comprendre."
        },
        {
            "utilisateur": "La thérapie, ça marche vraiment ? J'ai peur de raconter ma vie à un inconnu.",
            "assistant": "La peur est normale au début. La thérapie a fait ses preuves scientifiquement. Le thérapeute est formé pour vous guider, ce n'est pas 'juste parler'. Vous gardez le contrôle sur ce que vous partagez. Le premier rendez-vous est souvent une évaluation pour voir si le courant passe."
        },
        {
            "utilisateur": "Je me sens vide depuis que mon traitement a changé. Est-ce lié ?",
            "assistant": "Les changements de traitement peuvent effectivement affecter l'humeur. Il est important d'en parler rapidement à votre psychiatre. Notez vos symptômes pour les lui décrire précisément lors de votre prochain rendez-vous."
        },
        {
            "utilisateur": "J'ai peur de devenir fou. Mes pensées s'emballent et je n'arrive plus à les contrôler.",
            "assistant": "Cette peur doit être très angoissante. La perte de contrôle des pensées est un symptôme qui peut survenir dans plusieurs troubles, mais cela ne signifie pas que vous devenez fou. Une consultation en urgence avec un psychiatre serait importante pour évaluer votre situation."
        }
    ]
    
    conversations = []
    for i in range(nb_scenarios):
        # Pour les premiers scénarios, utiliser les scénarios de base
        if i < len(scenarios):
            scenario = scenarios[i]
        else:
            # Pour les scénarios supplémentaires, créer des variantes
            scenario_base = random.choice(scenarios)
            variations = [
                " Que me conseillez-vous ?",
                " Je ne sais plus quoi faire.",
                " C'est de pire en pire.",
                " Cela commence à m'effrayer.",
                " Je me sens dépassé.",
                " Avez-vous des suggestions ?"
            ]
            scenario = {
                "utilisateur": scenario_base["utilisateur"] + random.choice(variations),
                "assistant": scenario_base["assistant"]
            }
        
        conversation = {
            "id": f"scenario_{i}",
            "utilisateur": scenario["utilisateur"],
            "assistant": scenario["assistant"],
            "intent": "scenario_reel",
            "urgence": any(mot in scenario["utilisateur"].lower() for mot in ["suicide", "mort", "fou", "perdre contrôle"]),
            "source": "scenario_fr",
            "timestamp": datetime.now().isoformat(),
            "langue": "français"
        }
        conversations.append(conversation)
    
    return conversations

def create_specialized_combined_dataset():
    """Crée un dataset combiné spécialisé santé mentale"""
    datasets_path = "datasets/mental_health_fr"
    
    all_conversations = []
    
    # MODIFICATION: Ajouter d'abord les conversations synthétiques (augmenté)
    conversations_synthetiques = generer_conversations_synthetiques_fr(300)  # 300 conversations
    all_conversations.extend(conversations_synthetiques)
    print(f"🧠 Ajouté {len(conversations_synthetiques)} conversations synthétiques")
    
    # NOUVEAU: Générer des conversations supplémentaires basées sur des scénarios réels (augmenté)
    conversations_scenarios = generer_scenarios_reels(100)  # 100 scénarios
    all_conversations.extend(conversations_scenarios)
    print(f"🎭 Ajouté {len(conversations_scenarios)} conversations basées sur scénarios")
    
    # CORRECTION: Éviter de lire les fichiers JSON problématiques
    # Seulement lire les fichiers qui contiennent des listes de conversations
    fichiers_a_eviter = ['metadata.json', 'comprehensive_metadata.json', 'mental_health_sample.json']
    
    for root, dirs, files in os.walk(datasets_path):
        for file in files:
            if file.endswith('.json') and file not in fichiers_a_eviter and not file.startswith('combined_'):
                file_path = os.path.join(root, file)
                
                try:
                    with open(file_path, 'r', encoding='utf-8') as f:
                        conversations = json.load(f)
                    
                    # CORRECTION: Vérifier si c'est une liste avant d'étendre
                    if isinstance(conversations, list):
                        # Vérifier que les éléments sont des dictionnaires
                        conversations_valides = [conv for conv in conversations if isinstance(conv, dict)]
                        all_conversations.extend(conversations_valides)
                        print(f"📁 Ajouté {len(conversations_valides)} conversations valides de {file}")
                    else:
                        print(f"⚠️  Fichier {file} ignoré (n'est pas une liste de conversations)")
                        
                except Exception as e:
                    print(f"❌ Erreur lecture {file}: {e}")
    
    # Sauvegarder le dataset combiné
    if all_conversations:
        combined_path = "datasets/mental_health_fr/combined_mental_health_conversations.json"
        with open(combined_path, 'w', encoding='utf-8') as f:
            json.dump(all_conversations, f, ensure_ascii=False, indent=2)
        print(f"💊 Dataset combiné SANTÉ MENTALE: {len(all_conversations)} conversations")
        
        # Analyser le contenu pour la dépression/suicide
        analyze_mental_health_content(all_conversations)
    
    return all_conversations

def analyze_mental_health_content(conversations):
    """Analyse spécifiquement le contenu lié à la dépression et suicide"""
    print("\n🔍 Analyse du contenu SANTÉ MENTALE...")
    
    depression_keywords = [
        'dépression', 'déprimé', 'déprime', 'tristesse', 'désespoir', 'désespéré',
        'suicide', 'suicidaire', 'envie de mourir', 'mort', 'blessure', 'idées noires',
        'anxiété', 'anxieux', 'stress', 'panique', 'crise', 'angoisse',
        'thérapie', 'psychologue', 'psychiatre', 'antidépresseur', 'consultation',
        'sommeil', 'insomnie', 'fatigue', 'énergie', 'perte d\'énergie',
        'appétit', 'perte d\'appétit', 'isolement', 'solitude', 'vide'
    ]
    
    depression_count = 0
    suicide_count = 0
    mental_health_count = 0
    francais_count = 0
    
    for conv in conversations:
        if not isinstance(conv, dict):
            continue
            
        conv_text = str(conv).lower()
        
        # Vérifier si c'est en français
        if any(mot in conv_text for mot in ['je ', 'vous ', 'suis ', 'ai ', 'fr']):
            francais_count += 1
        
        # Vérifier les mots-clés de dépression
        if any(keyword in conv_text for keyword in ['dépression', 'déprimé', 'déprime']):
            depression_count += 1
        
        # Vérifier les mots-clés de suicide
        if any(keyword in conv_text for keyword in ['suicide', 'suicidaire', 'envie de mourir', 'idées noires']):
            suicide_count += 1
        
        # Vérifier la santé mentale en général
        if any(keyword in conv_text for keyword in depression_keywords):
            mental_health_count += 1
    
    print(f"📊 Analyse santé mentale:")
    print(f"   🎯 Conversations dépression: {depression_count}")
    print(f"   ⚠️  Conversations suicide: {suicide_count}")
    print(f"   🧠 Total santé mentale: {mental_health_count}/{len(conversations)}")
    print(f"   🇫🇷 Conversations françaises: {francais_count}/{len(conversations)}")

def create_mental_health_sample():
    """Crée un échantillon spécialisé santé mentale"""
    combined_path = "datasets/mental_health_fr/combined_mental_health_conversations.json"
    if os.path.exists(combined_path):
        with open(combined_path, 'r', encoding='utf-8') as f:
            all_conversations = json.load(f)
        
        # Filtrer pour la santé mentale
        mental_health_keywords = [
            'dépression', 'suicide', 'anxiété', 'thérapie', 'psychologue',
            'mental', 'santé mentale', 'déprimé', 'tristesse', 'angoisse'
        ]
        
        mental_health_conversations = []
        for conv in all_conversations:
            if isinstance(conv, dict):
                conv_text = str(conv).lower()
                if any(keyword in conv_text for keyword in mental_health_keywords):
                    mental_health_conversations.append(conv)
        
        # Sauvegarder l'échantillon
        if mental_health_conversations:
            sample_path = "datasets/mental_health_fr/mental_health_sample.json"
            with open(sample_path, 'w', encoding='utf-8') as f:
                json.dump(mental_health_conversations[:200], f, ensure_ascii=False, indent=2)
            
            print(f"💊 Échantillon santé mentale: {len(mental_health_conversations[:200])} conversations")
            return sample_path
    
    return None

def create_metadata(stats, total_conversations):
    """Crée les métadonnées"""
    metadata = {
        "created_at": datetime.now().isoformat(),
        "description": "Dataset SPÉCIALISÉ conversations santé mentale française - GÉNÉRATION SYNTHÉTIQUE",
        "total_conversations": total_conversations,
        "focus": "dépression, suicide, anxiété, santé mentale",
        "language": "français",
        "sources": ["synthetique_fr", "scenarios_fr"],
        "statistiques": {
            "conversations_synthetiques": 300,
            "scenarios_realistes": 100,
            "total_generes": 400
        }
    }
    
    metadata_path = "datasets/mental_health_fr/metadata.json"
    with open(metadata_path, 'w', encoding='utf-8') as f:
        json.dump(metadata, f, ensure_ascii=False, indent=2)
    
    return metadata_path

# ===================================================================
# EXÉCUTION PRINCIPALE - SANTÉ MENTALE
# ===================================================================

print("🏥 DÉMARRAGE GÉNÉRATION DATASETS SANTÉ MENTALE...")
print("🔍 Génération de conversations 100% françaises...")

# Créer le dataset combiné
all_conversations = create_specialized_combined_dataset()

# Créer l'échantillon santé mentale
sample_path = create_mental_health_sample()

# Créer les métadonnées
metadata_path = create_metadata({}, len(all_conversations) if all_conversations else 0)

# Rapport final
print("\n" + "="*70)
print("💊 RAPPORT FINAL - DATASETS SANTÉ MENTALE FRANÇAIS")
print("="*70)

if all_conversations:
    print(f"✅ GÉNÉRATION RÉUSSIE!")
    print(f"💬 Total conversations générées: {len(all_conversations)}")
    
    if sample_path:
        print(f"🎯 Échantillon spécialisé: {sample_path}")
    
    print(f"📋 Métadonnées: {metadata_path}")
    
    # Analyser les sources
    print("\n🎯 Sources des conversations:")
    sources = {}
    for conv in all_conversations:
        if isinstance(conv, dict):
            source = conv.get('source', 'inconnu')
            sources[source] = sources.get(source, 0) + 1
    
    for source, count in sources.items():
        print(f"   📍 {source}: {count} conversations")
    
    # Analyser les intentions
    print("\n🎯 Répartition par intention:")
    intents = {}
    for conv in all_conversations:
        if isinstance(conv, dict):
            intent = conv.get('intent', 'inconnu')
            intents[intent] = intents.get(intent, 0) + 1
    
    for intent, count in intents.items():
        print(f"   🎯 {intent}: {count} conversations")
    
    print("\n⚠️  IMPORTANT: Dataset 100% français contenant:")
    print("   - Dépression • Anxiété • Troubles du sommeil")
    print("   - Problèmes relationnels • Recherche d'aide")
    print("   - Réponses professionnelles adaptées")
    print("   - Protocoles d'urgence inclus")
    
else:
    print("❌ La génération du dataset a échoué")

print("\n🎯 Génération terminée!")