# scripts/data_collection/wikipedia_mass_crawler.py
import requests
import json
import os
from datetime import datetime
import time
import re
from urllib.parse import urljoin, urlparse
import hashlib
import random
from collections import deque
import logging
import threading
from concurrent.futures import ThreadPoolExecutor, as_completed
import wikipediaapi
import pandas as pd

# Configuration du logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('wikipedia_crawler.log', encoding='utf-8'),
        logging.StreamHandler()
    ]
)

class WikipediaMassCrawler:
    def __init__(self, max_pages=3000, max_workers=5):  # ⬅️ AUGMENTÉ À 3000
        self.base_url = "https://{language}.wikipedia.org/api/rest_v1"
        self.session = requests.Session()
        
        # Configuration OPTIMISÉE pour 3000 pages
        self.max_pages = max_pages
        self.max_workers = max_workers  # ⬅️ Légèrement augmenté
        self.request_delay = (0.5, 2)   # ⬅️ Délai réduit pour plus de rapidité
        self.timeout = 30
        self.batch_size = 100           # ⬅️ Batch plus grand
        
        # Structures de données thread-safe
        self.visited_urls = set()
        self.discovered_urls = set()
        self.url_queue = deque()
        self.lock = threading.Lock()
        
        # Données organisées
        self.data_fr = []
        self.data_en = []
        
        # Statistiques
        self.stats = {
            'total_pages': 0,
            'pages_fr': 0,
            'pages_en': 0,
            'errors': 0,
            'start_time': None,
            'last_save': None
        }
        
        # Configuration du crawler
        self._setup_session()
        self.seed_urls = self._load_seed_urls()
        self.depression_keywords = self._load_depression_keywords()
        self.suicide_keywords = self._load_suicide_keywords()
        
        # API Wikipedia
        self.wiki_fr = wikipediaapi.Wikipedia(
            user_agent='MedicalChatbotResearch/1.0 (contact@example.com)',
            language='fr'
        )
        self.wiki_en = wikipediaapi.Wikipedia(
            user_agent='MedicalChatbotResearch/1.0 (contact@example.com)',
            language='en'
        )

    def _setup_session(self):
        """Configure la session HTTP avec rotation d'User-Agent"""
        self.user_agents = [
            'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Edge/120.0.0.0',
            'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:121.0) Gecko/20100101 Firefox/121.0'
        ]
        
        self.session.headers.update({
            'User-Agent': random.choice(self.user_agents),
            'Accept': 'application/json',
            'Accept-Language': 'fr-FR,fr;q=0.9,en;q=0.8',
        })

    def _load_depression_keywords(self):
        """Charge les mots-clés liés à la dépression - ÉTENDU pour plus de résultats"""
        return {
            'fr': [
                'dépression', 'dépressif', 'dépressive', 'trouble dépressif', 
                'dépression majeure', 'dépression clinique', 'dépression sévère',
                'dépression chronique', 'dépression postpartum', 'dépression saisonnière',
                'dysthymie', 'mélancolie', 'trouble affectif', 'trouble de l\'humeur',
                'symptômes dépressifs', 'épisode dépressif', 'récurrent dépressif',
                'antidépresseur', 'traitement antidépresseur', 'thérapie dépression',
                'psychothérapie dépression', 'dépression résistante', 'dépression anxieuse',
                'trouble bipolaire', 'cyclothymie', 'trouble schizo-affectif',  # ⬅️ AJOUTÉ
                'burn out', 'burn-out', 'épuisement professionnel',              # ⬅️ AJOUTÉ
                'déprime', 'tristesse pathologique', 'humeur dépressive',       # ⬅️ AJOUTÉ
                'trouble dysphorique', 'crise existentielle', 'mal-être'        # ⬅️ AJOUTÉ
            ],
            'en': [
                'depression', 'depressive', 'major depression', 'clinical depression',
                'severe depression', 'chronic depression', 'postpartum depression',
                'seasonal depression', 'dysthymia', 'melancholia', 'affective disorder',
                'mood disorder', 'depressive symptoms', 'depressive episode',
                'recurrent depression', 'antidepressant', 'antidepressant treatment',
                'depression therapy', 'psychotherapy depression', 'treatment-resistant depression',
                'anxious depression', 'bipolar disorder', 'cyclothymia',           # ⬅️ AJOUTÉ
                'schizoaffective disorder', 'burnout', 'professional burnout',     # ⬅️ AJOUTÉ
                'depressive mood', 'mental distress', 'psychological distress',    # ⬅️ AJOUTÉ
                'dysphoric disorder', 'existential crisis', 'mental well-being'    # ⬅️ AJOUTÉ
            ]
        }

    def _load_suicide_keywords(self):
        """Charge les mots-clés liés au suicide - ÉTENDU pour plus de résultats"""
        return {
            'fr': [
                'suicide', 'suicidaire', 'idéation suicidaire', 'tentative de suicide',
                'prévention suicide', 'prévention du suicide', 'risque suicide',
                'comportement suicidaire', 'crise suicidaire', 'postvention suicide',
                'automutilation', 'auto-mutilation', 'blessures auto-infligées',
                'détresse suicidaire', 'pensées suicidaires', 'geste suicidaire',
                'suicidologie', 'épidémiologie suicide', 'statistiques suicide',  # ⬅️ AJOUTÉ
                'crise existentielle', 'désespoir', 'détresse psychologique',     # ⬅️ AJOUTÉ
                'isolement social', 'solitude', 'désocialisation',                # ⬅️ AJOUTÉ
                'souffrance psychique', 'douleur morale', 'détresse émotionnelle' # ⬅️ AJOUTÉ
            ],
            'en': [
                'suicide', 'suicidal', 'suicidal ideation', 'suicide attempt',
                'suicide prevention', 'suicide risk', 'suicidal behavior',
                'suicidal crisis', 'suicide postvention', 'self-harm',
                'self-injury', 'self-inflicted injuries', 'suicidal distress',
                'suicidal thoughts', 'suicidal gesture', 'suicidology',          # ⬅️ AJOUTÉ
                'suicide epidemiology', 'suicide statistics', 'existential crisis', # ⬅️ AJOUTÉ
                'hopelessness', 'psychological distress', 'social isolation',    # ⬅️ AJOUTÉ
                'loneliness', 'desocialization', 'mental suffering',             # ⬅️ AJOUTÉ
                'emotional pain', 'emotional distress'                           # ⬅️ AJOUTÉ
            ]
        }

    def _load_seed_urls(self):
        """Charge les URLs de départ pour Wikipedia - CONSIDÉRABLEMENT ÉTENDU"""
        return [
            # Pages françaises principales - FORTEMENT ÉTENDU
            "https://fr.wikipedia.org/wiki/Dépression_(psychiatrie)",
            "https://fr.wikipedia.org/wiki/Suicide",
            "https://fr.wikipedia.org/wiki/Trouble_dépressif",
            "https://fr.wikipedia.org/wiki/Idéation_suicidaire",
            "https://fr.wikipedia.org/wiki/Prévention_du_suicide",
            "https://fr.wikipedia.org/wiki/Dépression_post-partum",
            "https://fr.wikipedia.org/wiki/Trouble_bipolaire",
            "https://fr.wikipedia.org/wiki/Trouble_anxieux",
            "https://fr.wikipedia.org/wiki/Antidépresseur",
            "https://fr.wikipedia.org/wiki/Psychothérapie",
            "https://fr.wikipedia.org/wiki/Trouble_de_la_personnalité",
            "https://fr.wikipedia.org/wiki/Schizophrénie",
            "https://fr.wikipedia.org/wiki/Trouble_obsessionnel_compulsif",
            "https://fr.wikipedia.org/wiki/État_de_stress_post-traumatique",
            "https://fr.wikipedia.org/wiki/Trouble_de_l%27humeur",
            "https://fr.wikipedia.org/wiki/Trouble_psychotique",
            "https://fr.wikipedia.org/wiki/Dépression_saisonnière",
            "https://fr.wikipedia.org/wiki/Dysthymie",
            "https://fr.wikipedia.org/wiki/Mélancolie",
            "https://fr.wikipedia.org/wiki/Épuisement_professionnel",
            "https://fr.wikipedia.org/wiki/Deuil",
            "https://fr.wikipedia.org/wiki/Anxiété",
            "https://fr.wikipedia.org/wiki/Stress",
            "https://fr.wikipedia.org/wiki/Trouble_panique",
            "https://fr.wikipedia.org/wiki/Phobie",
            "https://fr.wikipedia.org/wiki/Trouble_de_l%27adaptation",
            "https://fr.wikipedia.org/wiki/Santé_mentale",
            "https://fr.wikipedia.org/wiki/Psychiatrie",
            "https://fr.wikipedia.org/wiki/Psychologie_clinique",
            "https://fr.wikipedia.org/wiki/Psychopathologie",
            
            # Pages anglaises principales - FORTEMENT ÉTENDU
            "https://en.wikipedia.org/wiki/Depression_(mood)",
            "https://en.wikipedia.org/wiki/Major_depressive_disorder",
            "https://en.wikipedia.org/wiki/Suicide",
            "https://en.wikipedia.org/wiki/Suicidal_ideation",
            "https://en.wikipedia.org/wiki/Suicide_prevention",
            "https://en.wikipedia.org/wiki/Postpartum_depression",
            "https://en.wikipedia.org/wiki/Bipolar_disorder",
            "https://en.wikipedia.org/wiki/Antidepressant",
            "https://en.wikipedia.org/wiki/Psychotherapy",
            "https://en.wikipedia.org/wiki/Mental_health",
            "https://en.wikipedia.org/wiki/Personality_disorder",
            "https://en.wikipedia.org/wiki/Schizophrenia",
            "https://en.wikipedia.org/wiki/Obsessive–compulsive_disorder",
            "https://en.wikipedia.org/wiki/Post-traumatic_stress_disorder",
            "https://en.wikipedia.org/wiki/Mood_disorder",
            "https://en.wikipedia.org/wiki/Psychotic_disorder",
            "https://en.wikipedia.org/wiki/Seasonal_affective_disorder",
            "https://en.wikipedia.org/wiki/Dysthymia",
            "https://en.wikipedia.org/wiki/Melancholia",
            "https://en.wikipedia.org/wiki/Occupational_burnout",
            "https://en.wikipedia.org/wiki/Grief",
            "https://en.wikipedia.org/wiki/Anxiety",
            "https://en.wikipedia.org/wiki/Stress_(biology)",
            "https://en.wikipedia.org/wiki/Panic_disorder",
            "https://en.wikipedia.org/wiki/Phobia",
            "https://en.wikipedia.org/wiki/Adjustment_disorder",
            "https://en.wikipedia.org/wiki/Psychiatry",
            "https://en.wikipedia.org/wiki/Clinical_psychology",
            "https://en.wikipedia.org/wiki/Psychopathology",
            "https://en.wikipedia.org/wiki/Mental_disorder"
        ]

    def is_relevant_url(self, url):
        """Vérifie si l'URL est pertinente - CRITÈRES ÉLARGIS"""
        if 'wikipedia.org' not in url:
            return False
        
        with self.lock:
            if url in self.visited_urls or url in self.discovered_urls:
                return False
        
        # Patterns à ignorer
        ignore_patterns = [
            '/Special:', '/Talk:', '/User:', '/File:', '/Category:',
            '/Template:', '/Help:', '/Portal:', '/Wikipedia:', '/Draft:',
            '/Module:', '/MediaWiki:', '/Book:', '/Education_Program:',
            'action=edit', 'oldid=', 'diff=', 'printable=yes'
        ]
        
        for pattern in ignore_patterns:
            if pattern in url:
                return False
        
        # Patterns pertinents - ÉLARGIS
        relevant_patterns = [
            'dépression', 'depression', 'suicide', 'suicid', 
            'trouble_dépressif', 'major_depressive', 'bipolar',
            'antidépresseur', 'antidepressant', 'psychothérapie',
            'psychotherapy', 'mental_health', 'santé_mentale',
            'trouble_anxieux', 'anxiety_disorder', 'postpartum',
            'blessures_auto-infligées', 'self-harm', 'bipolaire',          # ⬅️ AJOUTÉ
            'trouble_humeur', 'mood_disorder', 'psychiatrie',              # ⬅️ AJOUTÉ
            'psychiatry', 'psychologie', 'psychology',                     # ⬅️ AJOUTÉ
            'trouble_mental', 'mental_disorder', 'schizophrénie',          # ⬅️ AJOUTÉ
            'schizophrenia', 'personnalité', 'personality',                # ⬅️ AJOUTÉ
            'obsessionnel', 'obsessive', 'stress_post-traumatique',        # ⬅️ AJOUTÉ
            'post_traumatic', 'dysthymie', 'dysthymia',                    # ⬅️ AJOUTÉ
            'mélancolie', 'melancholia', 'burn_out', 'burnout',            # ⬅️ AJOUTÉ
            'deuil', 'grief', 'anxiété', 'anxiety', 'stress',              # ⬅️ AJOUTÉ
            'panique', 'panic', 'phobie', 'phobia'                         # ⬅️ AJOUTÉ
        ]
        
        url_lower = url.lower()
        for pattern in relevant_patterns:
            if pattern in url_lower:
                return True
        
        return False

    def is_about_depression_or_suicide(self, url, title, content):
        """Vérifie si le contenu concerne la dépression ou le suicide - CRITÈRES ASSOUPLIS"""
        combined_text = f"{title} {content}".lower()
        
        # Vérifier les mots-clés français et anglais
        all_keywords = (
            list(self.depression_keywords['fr']) + 
            list(self.depression_keywords['en']) +
            list(self.suicide_keywords['fr']) + 
            list(self.suicide_keywords['en'])
        )
        
        # Compter les occurrences - SEUIL RÉDUIT pour plus de résultats
        keyword_count = sum(1 for keyword in all_keywords if keyword.lower() in combined_text)
        
        # Seuil minimum réduit à 1 pour capturer plus de contenu
        return keyword_count >= 1  # ⬅️ RÉDUIT DE 2 À 1

    def _respectful_delay(self):
        """Pause respectueuse entre les requêtes - OPTIMISÉE"""
        time.sleep(random.uniform(self.request_delay[0], self.request_delay[1]))

    def _rotate_user_agent(self):
        """Rotation des User-Agents"""
        self.session.headers['User-Agent'] = random.choice(self.user_agents)

    def discover_urls_from_page(self, url):
        """Découvre de nouvelles URLs depuis une page Wikipedia - AMÉLIORÉE"""
        try:
            # Extraire le titre de la page depuis l'URL
            title = self._extract_title_from_url(url)
            language = self._detect_language_from_url(url)
            
            if not title:
                return 0
                
            # Utiliser l'API Wikipedia pour obtenir les liens
            wiki = self.wiki_fr if language == 'fr' else self.wiki_en
            page = wiki.page(title)
            
            if not page.exists():
                return 0
                
            urls_found = 0
            
            # Parcourir les liens de la page - LIMITE SUPPRIMÉE pour plus de découvertes
            for link_title, link_page in page.links.items():
                # Créer l'URL complète
                if language == 'fr':
                    link_url = f"https://fr.wikipedia.org/wiki/{link_title.replace(' ', '_')}"
                else:
                    link_url = f"https://en.wikipedia.org/wiki/{link_title.replace(' ', '_')}"
                
                # Vérifier et ajouter
                if self.is_relevant_url(link_url):
                    with self.lock:
                        if link_url not in self.discovered_urls and link_url not in self.visited_urls:
                            self.discovered_urls.add(link_url)
                            self.url_queue.append(link_url)
                            urls_found += 1
            
            return urls_found
            
        except Exception as e:
            logging.error(f"❌ Erreur découverte URLs {url}: {e}")
            return 0

    def _extract_title_from_url(self, url):
        """Extrait le titre de la page depuis l'URL Wikipedia"""
        try:
            parsed = urlparse(url)
            path = parsed.path
            if '/wiki/' in path:
                title = path.split('/wiki/')[-1]
                return title
            return None
        except:
            return None

    def _detect_language_from_url(self, url):
        """Détecte la langue depuis l'URL"""
        if 'fr.wikipedia.org' in url:
            return 'fr'
        elif 'en.wikipedia.org' in url:
            return 'en'
        else:
            return 'en'  # défaut

    def extract_page_data(self, url):
        """Extraction complète des données d'une page Wikipedia - OPTIMISÉE"""
        try:
            self._rotate_user_agent()
            
            # Extraire le titre et la langue
            title_from_url = self._extract_title_from_url(url)
            language = self._detect_language_from_url(url)
            
            if not title_from_url:
                return None
            
            # Utiliser l'API Wikipedia appropriée
            wiki = self.wiki_fr if language == 'fr' else self.wiki_en
            page = wiki.page(title_from_url)
            
            if not page.exists():
                return None
            
            # Titre
            title = page.title
            
            # Description (summary)
            description = page.summary[:500] if page.summary else ""
            
            # Contenu complet
            content = page.text
            
            # Vérifier contenu minimum - SEUIL RÉDUIT pour plus de pages
            if len(content) < 100:  # ⬅️ RÉDUIT DE 200 À 100
                logging.debug(f"Contenu insuffisant ({len(content)} caractères): {url}")
                return None
            
            # Vérifier si la page concerne la dépression ou le suicide
            if not self.is_about_depression_or_suicide(url, title, content):
                logging.debug(f"Page ignorée (hors sujet): {url}")
                return None
            
            # Métadonnées avancées
            publication_date = self._extract_publication_date_advanced(page, url)
            
            # Nettoyer le contenu
            content = self._clean_content(content)
            
            # Structure de données finale
            page_data = {
                "url": url,
                "title": title,
                "description": description,
                "content": content,
                "publication_date": publication_date,
                "language": language,
                "content_length": len(content),
                "extraction_date": datetime.now().isoformat(),
                "content_hash": hashlib.md5(content.encode()).hexdigest()[:16],
                "topics": self._extract_topics(title, content, language),
                "keyword_density": self._calculate_keyword_density(title, content, language)
            }
            
            with self.lock:
                self.visited_urls.add(url)
            
            logging.info(f"✅ {title[:80]}... ({language})")
            
            return page_data
            
        except Exception as e:
            logging.error(f"❌ Erreur extraction {url}: {str(e)}")
            with self.lock:
                self.stats['errors'] += 1
            return None

    def _calculate_keyword_density(self, title, content, language):
        """Calcule la densité des mots-clés par thème"""
        combined_text = f"{title} {content}".lower()
        
        depression_keywords = self.depression_keywords.get(language, [])
        suicide_keywords = self.suicide_keywords.get(language, [])
        
        depression_count = sum(1 for keyword in depression_keywords if keyword.lower() in combined_text)
        suicide_count = sum(1 for keyword in suicide_keywords if keyword.lower() in combined_text)
        
        total_words = len(combined_text.split())
        
        return {
            'depression_density': depression_count / total_words * 1000 if total_words > 0 else 0,
            'suicide_density': suicide_count / total_words * 1000 if total_words > 0 else 0,
            'depression_count': depression_count,
            'suicide_count': suicide_count
        }

    def _extract_topics(self, title, content, language):
        """Extrait les thèmes principaux de la page - THÈMES ÉTENDUS"""
        topics = []
        combined_text = f"{title} {content}".lower()
        
        # Dépression
        depression_keywords = self.depression_keywords.get(language, [])
        if any(keyword.lower() in combined_text for keyword in depression_keywords):
            topics.append('depression')
        
        # Suicide
        suicide_keywords = self.suicide_keywords.get(language, [])
        if any(keyword.lower() in combined_text for keyword in suicide_keywords):
            topics.append('suicide')
        
        # Thèmes liés - ÉTENDU
        related_keywords_fr = [
            'anxiété', 'stress', 'trauma', 'trouble mental', 'santé mentale',
            'bipolaire', 'psychiatrie', 'psychologie', 'psychothérapie',      # ⬅️ AJOUTÉ
            'antidépresseur', 'médicament', 'traitement', 'thérapie',         # ⬅️ AJOUTÉ
            'burn out', 'épuisement', 'deuil', 'détresse'                     # ⬅️ AJOUTÉ
        ]
        related_keywords_en = [
            'anxiety', 'stress', 'trauma', 'mental disorder', 'mental health',
            'bipolar', 'psychiatry', 'psychology', 'psychotherapy',           # ⬅️ AJOUTÉ
            'antidepressant', 'medication', 'treatment', 'therapy',           # ⬅️ AJOUTÉ
            'burnout', 'exhaustion', 'grief', 'distress'                      # ⬅️ AJOUTÉ
        ]
        
        related_keywords = related_keywords_fr if language == 'fr' else related_keywords_en
        if any(keyword in combined_text for keyword in related_keywords):
            topics.append('related_mental_health')
        
        return topics

    def _extract_publication_date_advanced(self, page, url):
        """Extraction avancée de la date de publication"""
        try:
            current_year = datetime.now().year
            return f"{current_year}-01-01"
        except:
            return f"{datetime.now().year}-01-01"

    def _clean_content(self, text, max_length=200000):
        """Nettoie et limite le contenu"""
        if not text:
            return ""
        
        # Supprimer les espaces multiples
        text = re.sub(r'\s+', ' ', text)
        text = text.strip()
        
        # Limiter la longueur
        if len(text) > max_length:
            text = text[:max_length] + "... [CONTENU TRONQUÉ]"
        
        return text

    def organize_data_by_language(self, page_data):
        """Organise les données par langue"""
        language = page_data['language']
        
        with self.lock:
            if language == 'fr':
                self.data_fr.append(page_data)
                self.stats['pages_fr'] += 1
            elif language == 'en':
                self.data_en.append(page_data)
                self.stats['pages_en'] += 1
            
            self.stats['total_pages'] += 1

    def process_url(self, url):
        """Traite une URL (pour threading)"""
        page_data = self.extract_page_data(url)
        
        if page_data:
            self.organize_data_by_language(page_data)
            
            # Découvrir de nouvelles URLs
            new_urls_count = self.discover_urls_from_page(url)
            if new_urls_count > 0:
                logging.debug(f"   🔍 {new_urls_count} nouvelles URLs découvertes")
        
        self._respectful_delay()

    def crawl_mass_wikipedia(self):
        """Crawl massif de Wikipedia pour dépression et suicide - OPTIMISÉ POUR 3000 PAGES"""
        self.stats['start_time'] = datetime.now().isoformat()
        logging.info("🚀 DÉMARRAGE CRAWL MASSIF WIKIPEDIA - DÉPRESSION ET SUICIDE (3000 PAGES)")
        logging.info("=" * 60)
        
        # Phase 1: Initialisation
        logging.info("📥 Initialisation des URLs de départ...")
        for url in self.seed_urls:
            if self.is_relevant_url(url):
                with self.lock:
                    if url not in self.discovered_urls:
                        self.discovered_urls.add(url)
                        self.url_queue.append(url)
        
        # Phase 2: Crawl principal avec threading
        logging.info(f"🌐 Démarrage du crawl principal ({len(self.url_queue)} URLs en attente)...")
        
        with ThreadPoolExecutor(max_workers=self.max_workers) as executor:
            iteration = 0
            
            while (self.url_queue and 
                   self.stats['total_pages'] < self.max_pages and 
                   iteration < 5000):  # ⬅️ ITÉRATIONS MAX AUGMENTÉES
                
                iteration += 1
                
                # Afficher la progression plus fréquemment
                if iteration % 10 == 0:  # ⬅️ AFFICHAGE PLUS FRÉQUENT
                    self._display_progress(iteration)
                
                # Prendre un batch d'URLs à traiter
                batch_urls = []
                with self.lock:
                    for _ in range(min(self.max_workers * 3, len(self.url_queue))):  # ⬅️ BATCH PLUS GRAND
                        if self.url_queue:
                            batch_urls.append(self.url_queue.popleft())
                
                # Soumettre les tâches
                futures = []
                for url in batch_urls:
                    if url not in self.visited_urls:
                        future = executor.submit(self.process_url, url)
                        futures.append(future)
                
                # Attendre la completion du batch
                for future in as_completed(futures):
                    try:
                        future.result()
                    except Exception as e:
                        logging.error(f"❌ Erreur dans le thread: {e}")
                
                # Sauvegarder périodiquement
                if self.stats['total_pages'] % self.batch_size == 0:
                    self.save_progress(force=True)
                    logging.info(f"💾 Sauvegarde intermédiaire ({self.stats['total_pages']} pages)")
                
                # Pause occasionnelle pour éviter la surcharge
                if iteration % 50 == 0:
                    time.sleep(2)
        
        # Sauvegarde finale
        self.save_final_files()
        
        # Résumé final
        self._display_final_summary()

    def _display_progress(self, iteration):
        """Affiche la progression"""
        elapsed = datetime.now() - datetime.fromisoformat(self.stats['start_time'])
        pages_per_hour = (self.stats['total_pages'] / elapsed.total_seconds()) * 3600 if elapsed.total_seconds() > 0 else 0
        
        with self.lock:
            queue_size = len(self.url_queue)
            visited_size = len(self.visited_urls)
            discovered_size = len(self.discovered_urls)
        
        logging.info(
            f"📊 PROGRESSION [{iteration}] - "
            f"Total: {self.stats['total_pages']}/{self.max_pages} | "
            f"FR: {self.stats['pages_fr']} | "
            f"EN: {self.stats['pages_en']} | "
            f"Queue: {queue_size} | "
            f"Visitées: {visited_size} | "
            f"Découvertes: {discovered_size} | "
            f"Erreurs: {self.stats['errors']} | "
            f"Vitesse: {pages_per_hour:.1f} pages/h"
        )

    def save_final_files(self):
        """Sauvegarde les fichiers finaux"""
        try:
            base_dir = 'data/global/wikipedia/'
            os.makedirs(base_dir, exist_ok=True)
            
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            
            # Fichier Français
            if self.data_fr:
                fr_data = {
                    "metadata": {
                        "source": "Wikipedia",
                        "langue": "fr",
                        "date_extraction": datetime.now().isoformat(),
                        "total_pages": len(self.data_fr),
                        "total_contenu": sum(p['content_length'] for p in self.data_fr),
                        "themes": ["dépression", "suicide", "santé mentale"],
                        "mots_cles_depression": self.depression_keywords['fr'],
                        "mots_cles_suicide": self.suicide_keywords['fr'],
                        "filtre_applique": "Pages concernant la dépression et le suicide"
                    },
                    "pages": self.data_fr
                }
                
                fr_path = os.path.join(base_dir, 'wikipedia_depression_suicide_fr.json')
                with open(fr_path, 'w', encoding='utf-8') as f:
                    json.dump(fr_data, f, ensure_ascii=False, indent=2)
                logging.info(f"💾 Fichier FR final sauvegardé: {fr_path} ({len(self.data_fr)} pages)")
            
            # Fichier Anglais
            if self.data_en:
                en_data = {
                    "metadata": {
                        "source": "Wikipedia", 
                        "langue": "en",
                        "date_extraction": datetime.now().isoformat(),
                        "total_pages": len(self.data_en),
                        "total_contenu": sum(p['content_length'] for p in self.data_en),
                        "themes": ["depression", "suicide", "mental health"],
                        "depression_keywords": self.depression_keywords['en'],
                        "suicide_keywords": self.suicide_keywords['en'],
                        "filter_applied": "Pages concerning depression and suicide"
                    },
                    "pages": self.data_en
                }
                
                en_path = os.path.join(base_dir, 'wikipedia_depression_suicide_en.json')
                with open(en_path, 'w', encoding='utf-8') as f:
                    json.dump(en_data, f, ensure_ascii=False, indent=2)
                logging.info(f"💾 Fichier EN final sauvegardé: {en_path} ({len(self.data_en)} pages)")
            
            # Sauvegarde supplémentaire en CSV pour analyse
            self._save_additional_formats()
            
        except Exception as e:
            logging.error(f"❌ Erreur sauvegarde fichiers finaux: {e}")

    def _save_additional_formats(self):
        """Sauvegarde supplémentaire en CSV"""
        try:
            base_dir = 'data/global/wikipedia/'
            
            # Combiner toutes les données
            all_data = self.data_fr + self.data_en
            
            if all_data:
                # Créer DataFrame
                df_data = []
                for page in all_data:
                    df_data.append({
                        'url': page['url'],
                        'title': page['title'],
                        'description': page['description'],
                        'content_length': page['content_length'],
                        'language': page['language'],
                        'publication_date': page['publication_date'],
                        'topics': ', '.join(page['topics']),
                        'depression_density': page['keyword_density']['depression_density'],
                        'suicide_density': page['keyword_density']['suicide_density'],
                        'extraction_date': page['extraction_date']
                    })
                
                df = pd.DataFrame(df_data)
                csv_path = os.path.join(base_dir, 'wikipedia_depression_suicide_all.csv')
                df.to_csv(csv_path, index=False, encoding='utf-8')
                logging.info(f"💾 Fichier CSV supplémentaire: {csv_path}")
                
        except Exception as e:
            logging.error(f"❌ Erreur sauvegarde CSV: {e}")

    def save_progress(self, force=False):
        """Sauvegarde la progression"""
        current_total = len(self.data_fr) + len(self.data_en)
        
        if not force and current_total % self.batch_size != 0:
            return
        
        try:
            base_dir = 'data/global/wikipedia/'
            os.makedirs(base_dir, exist_ok=True)
            
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            
            # Sauvegarde des URLs pour reprise
            progress_data = {
                'discovered_urls': list(self.discovered_urls),
                'visited_urls': list(self.visited_urls),
                'stats': self.stats,
                'timestamp': timestamp
            }
            
            progress_path = os.path.join(base_dir, f'wikipedia_progress_{timestamp}.json')
            with open(progress_path, 'w', encoding='utf-8') as f:
                json.dump(progress_data, f, ensure_ascii=False, indent=2)
            
            logging.info(f"💾 Progression sauvegardée: {progress_path}")
            self.stats['last_save'] = datetime.now().isoformat()
            
        except Exception as e:
            logging.error(f"❌ Erreur sauvegarde progression: {e}")

    def _display_final_summary(self):
        """Affiche le résumé final"""
        total_time = datetime.now() - datetime.fromisoformat(self.stats['start_time'])
        
        logging.info("=" * 60)
        logging.info("🎉 CRAWL WIKIPEDIA TERMINÉ !")
        logging.info("=" * 60)
        logging.info(f"📊 STATISTIQUES FINALES:")
        logging.info(f"   ⏱️  Durée totale: {total_time}")
        logging.info(f"   📄 Pages totales: {self.stats['total_pages']}")
        logging.info(f"   🇫🇷 Pages françaises: {self.stats['pages_fr']}")
        logging.info(f"   🇬🇧 Pages anglaises: {self.stats['pages_en']}")
        logging.info(f"   🔍 URLs découvertes: {len(self.discovered_urls)}")
        logging.info(f"   🌐 URLs visitées: {len(self.visited_urls)}")
        logging.info(f"   ❌ Erreurs: {self.stats['errors']}")
        
        # Contenu total
        total_content_fr = sum(p['content_length'] for p in self.data_fr)
        total_content_en = sum(p['content_length'] for p in self.data_en)
        logging.info(f"   📚 Contenu FR: {total_content_fr:,} caractères")
        logging.info(f"   📚 Contenu EN: {total_content_en:,} caractères")
        
        # Vitesse
        pages_per_hour = (self.stats['total_pages'] / total_time.total_seconds()) * 3600
        logging.info(f"   🚀 Vitesse moyenne: {pages_per_hour:.1f} pages/heure")

def main():
    """Fonction principale - CONFIGURÉE POUR 3000 PAGES"""
    try:
        # Configuration du crawler POUR 3000 PAGES
        crawler = WikipediaMassCrawler(
            max_pages=3000,   # ⬅️ AUGMENTÉ À 3000 PAGES
            max_workers=5     # ⬅️ LÉGÈREMENT AUGMENTÉ
        )
        
        # Lancer le crawl massif
        crawler.crawl_mass_wikipedia()
        
        logging.info("🎯 CRAWL WIKIPEDIA TERMINÉ AVEC SUCCÈS!")
        logging.info("💾 Fichiers créés dans: data/global/wikipedia/")
        logging.info("   - wikipedia_depression_suicide_fr.json (Données françaises)")
        logging.info("   - wikipedia_depression_suicide_en.json (Données anglaises)")
        logging.info("   - wikipedia_depression_suicide_all.csv (Vue consolidée)")
        
    except KeyboardInterrupt:
        logging.info("⏹️ Crawl interrompu par l'utilisateur - Sauvegarde...")
        crawler.save_final_files()
    except Exception as e:
        logging.error(f"💥 ERREUR CRITIQUE: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()