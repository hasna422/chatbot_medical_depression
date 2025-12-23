# scripts/data_collection/oms_mass_crawler_20000.py
import requests
from bs4 import BeautifulSoup
import json
import os
from datetime import datetime
import time
import re
from urllib.parse import urljoin, urlparse, parse_qs
import hashlib
import random
from collections import deque
import logging
import threading
from concurrent.futures import ThreadPoolExecutor, as_completed
import urllib3
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

# Désactiver les warnings SSL
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

# Configuration du logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('oms_crawler_20000.log', encoding='utf-8'),
        logging.StreamHandler()
    ]
)

class OMSMassCrawler20000:
    def __init__(self, max_pages=20000, max_workers=8):
        self.base_url = "https://www.who.int"
        self.session = requests.Session()
        
        # Configuration optimisée pour 20,000 pages
        self.max_pages = max_pages
        self.max_workers = max_workers
        self.request_delay = (0.3, 1.5)  # Délai réduit pour plus de vitesse
        self.timeout = 25
        self.batch_size = 200
        
        # Structures de données thread-safe
        self.visited_urls = set()
        self.discovered_urls = set()
        self.url_queue = deque()
        self.lock = threading.Lock()
        
        # Données organisées
        self.data_fr = []
        self.data_en = []
        self.data_other = []
        
        # Statistiques
        self.stats = {
            'total_pages': 0,
            'pages_fr': 0,
            'pages_en': 0,
            'pages_other': 0,
            'errors': 0,
            'start_time': None,
            'last_save': None,
            'urls_discovered': 0,
            'urls_processed': 0
        }
        
        # Configuration avancée
        self._setup_advanced_session()
        self.seed_urls = self._load_comprehensive_seed_urls()
        self.keywords = self._load_extended_keywords()

    def _setup_advanced_session(self):
        """Configuration avancée de la session avec retry strategy CORRIGÉE"""
        # Rotation d'User-Agent étendue
        self.user_agents = [
            'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Edge/120.0.0.0',
            'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:109.0) Gecko/20100101 Firefox/121.0',
            'Mozilla/5.0 (Macintosh; Intel Mac OS X 10.15; rv:109.0) Gecko/20100101 Firefox/121.0',
            'Mozilla/5.0 (X11; Linux x86_64; rv:109.0) Gecko/20100101 Firefox/121.0'
        ]
        
        # Headers optimisés
        self.session.headers.update({
            'User-Agent': random.choice(self.user_agents),
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
            'Accept-Language': 'fr-FR,fr;q=0.9,en;q=0.8',
            'Accept-Encoding': 'gzip, deflate, br',
            'DNT': '1',
            'Connection': 'keep-alive',
            'Upgrade-Insecure-Requests': '1',
            'Sec-Fetch-Dest': 'document',
            'Sec-Fetch-Mode': 'navigate',
            'Sec-Fetch-Site': 'none',
            'Cache-Control': 'max-age=0'
        })
        
        # Stratégie de retry CORRIGÉE (compatible avec les nouvelles versions d'urllib3)
        retry_strategy = Retry(
            total=3,
            status_forcelist=[429, 500, 502, 503, 504],
            allowed_methods=["HEAD", "GET", "OPTIONS"],  # CORRECTION: method_whitelist -> allowed_methods
            backoff_factor=1
        )
        
        adapter = HTTPAdapter(max_retries=retry_strategy, pool_connections=100, pool_maxsize=100)
        self.session.mount("http://", adapter)
        self.session.mount("https://", adapter)

    def _load_extended_keywords(self):
        """Mots-clés étendus pour dépression et suicide"""
        return {
            'depression_fr': [
                'dépression', 'dépressif', 'dépressive', 'trouble dépressif', 'dépression majeure',
                'dépression clinique', 'dépression sévère', 'dépression chronique', 'dépression postpartum',
                'dépression saisonnière', 'dysthymie', 'mélancolie', 'trouble affectif', 'trouble de l\'humeur',
                'symptômes dépressifs', 'épisode dépressif', 'récurrent dépressif', 'antidépresseur',
                'traitement antidépresseur', 'thérapie dépression', 'psychothérapie dépression',
                'dépression résistante', 'dépression anxieuse', 'trouble dépressif persistant',
                'dépression du postpartum', 'dépression périnatale', 'dépression adolescent',
                'dépression personne âgée', 'dépression masculine', 'burn out', 'burnout',
                'épuisement professionnel', 'fatigue chronique', 'trouble anxieux dépressif'
            ],
            'depression_en': [
                'depression', 'depressive', 'major depression', 'clinical depression', 'severe depression',
                'chronic depression', 'postpartum depression', 'postnatal depression', 'seasonal depression',
                'dysthymia', 'melancholia', 'affective disorder', 'mood disorder', 'depressive symptoms',
                'depressive episode', 'recurrent depression', 'antidepressant', 'antidepressant treatment',
                'depression therapy', 'psychotherapy depression', 'treatment-resistant depression',
                'anxious depression', 'persistent depressive disorder', 'perinatal depression',
                'adolescent depression', 'geriatric depression', 'male depression', 'burnout',
                'professional burnout', 'chronic fatigue', 'anxious depressive disorder'
            ],
            'suicide_fr': [
                'suicide', 'suicidaire', 'idéation suicidaire', 'tentative de suicide', 'prévention suicide',
                'prévention du suicide', 'risque suicide', 'comportement suicidaire', 'crise suicidaire',
                'postvention suicide', 'automutilation', 'auto-mutilation', 'blessures auto-infligées',
                'détresse suicidaire', 'pensées suicidaires', 'geste suicidaire', 'crise suicide',
                'intervention suicide', 'plan suicide', 'intention suicide', 'idées suicidaires',
                'passage à l\'acte', 'mort volontaire', 'suicidologie', 'prévention du suicide'
            ],
            'suicide_en': [
                'suicide', 'suicidal', 'suicidal ideation', 'suicide attempt', 'suicide prevention',
                'suicide risk', 'suicidal behavior', 'suicidal crisis', 'suicide postvention', 'self-harm',
                'self-injury', 'self-inflicted injuries', 'suicidal distress', 'suicidal thoughts',
                'suicidal gesture', 'suicide crisis', 'suicide intervention', 'suicide plan',
                'suicidal intent', 'suicidal ideas', 'deliberate self-harm', 'voluntary death',
                'suicidology', 'suicide prevention'
            ],
            'mental_health_fr': [
                'santé mentale', 'trouble mental', 'maladie mentale', 'psychiatrie', 'psychologie',
                'bien-être mental', 'détresse psychologique', 'souffrance psychique', 'crise psychologique',
                'soutien psychologique', 'psy', 'psychothérapie', 'thérapie', 'consultation psy',
                'urgence psy', 'hospitalisation psy', 'soins psy', 'parcours de soins'
            ],
            'mental_health_en': [
                'mental health', 'mental disorder', 'mental illness', 'psychiatry', 'psychology',
                'mental wellbeing', 'psychological distress', 'mental suffering', 'psychological crisis',
                'psychological support', 'therapy', 'psychotherapy', 'counseling', 'mental health care',
                'psychiatric emergency', 'psychiatric hospitalization', 'mental health services'
            ]
        }

    def _load_comprehensive_seed_urls(self):
        """URLs de départ très complètes pour maximiser la couverture"""
        base_urls = [
            # === RECHERCHES DIRECTES ===
            "https://www.who.int/search?indexCatalogue=genericsearchindex1&query=depression&wordsMode=AnyWord",
            "https://www.who.int/search?indexCatalogue=genericsearchindex1&query=suicide&wordsMode=AnyWord",
            "https://www.who.int/search?indexCatalogue=genericsearchindex1&query=mental+health&wordsMode=AnyWord",
            "https://www.who.int/fr/search?indexCatalogue=genericsearchindex1&query=d%C3%A9pression&wordsMode=AnyWord",
            "https://www.who.int/fr/search?indexCatalogue=genericsearchindex1&query=suicide&wordsMode=AnyWord",
            "https://www.who.int/fr/search?indexCatalogue=genericsearchindex1&query=sant%C3%A9+mentale&wordsMode=AnyWord",
            
            # === HEALTH TOPICS (Anglais) ===
            "https://www.who.int/health-topics/depression",
            "https://www.who.int/health-topics/suicide",
            "https://www.who.int/health-topics/mental-health",
            "https://www.who.int/health-topics/anxiety",
            "https://www.who.int/health-topics/stress",
            "https://www.who.int/health-topics/trauma",
            "https://www.who.int/health-topics/bipolar-disorder",
            "https://www.who.int/health-topics/schizophrenia",
            "https://www.who.int/health-topics/eating-disorders",
            "https://www.who.int/health-topics/substance-abuse",
            "https://www.who.int/health-topics/alcohol",
            "https://www.who.int/health-topics/drug-abuse",
            
            # === HEALTH TOPICS (Français) ===
            "https://www.who.int/fr/health-topics/depression",
            "https://www.who.int/fr/health-topics/suicide",
            "https://www.who.int/fr/health-topics/mental-health",
            "https://www.who.int/fr/health-topics/anxiety",
            "https://www.who.int/fr/health-topics/stress",
            "https://www.who.int/fr/health-topics/trauma",
            "https://www.who.int/fr/health-topics/bipolar-disorder",
            "https://www.who.int/fr/health-topics/schizophrenia",
            
            # === NEWS ROOM & ACTUALITÉS ===
            "https://www.who.int/news-room",
            "https://www.who.int/fr/news-room",
            "https://www.who.int/news-room/fact-sheets",
            "https://www.who.int/fr/news-room/fact-sheets",
            "https://www.who.int/news-room/feature-stories",
            "https://www.who.int/fr/news-room/feature-stories",
            "https://www.who.int/news-room/commentaries",
            "https://www.who.int/fr/news-room/commentaries",
            "https://www.who.int/news-room/questions-and-answers",
            "https://www.who.int/fr/news-room/questions-and-answers",
            "https://www.who.int/news-room/events",
            "https://www.who.int/fr/news-room/events",
            
            # === PUBLICATIONS ===
            "https://www.who.int/publications",
            "https://www.who.int/fr/publications",
            "https://www.who.int/publications/i/item",
            "https://www.who.int/publications/i/item/search",
            "https://www.who.int/publications/book-orders",
            "https://www.who.int/fr/publications/book-orders",
            
            # === PROGRAMMES & INITIATIVES ===
            "https://www.who.int/teams/mental-health-and-substance-use",
            "https://www.who.int/teams/mental-health-and-substance-use/suicide-prevention",
            "https://www.who.int/initiatives/live-life-suicide-prevention",
            "https://www.who.int/initiatives/who-special-initiative-for-mental-health",
            "https://www.who.int/initiatives/mental-health-gap-action-programme",
            "https://www.who.int/initiatives/quality-rights",
            "https://www.who.int/initiatives/global-action-plan",
            "https://www.who.int/initiatives/universal-health-coverage",
            
            # === CAMPAIGNS & JOURNÉES ===
            "https://www.who.int/campaigns/world-mental-health-day",
            "https://www.who.int/campaigns/world-suicide-prevention-day",
            "https://www.who.int/campaigns/world-mental-health-day/2023",
            "https://www.who.int/campaigns/world-suicide-prevention-day/2023",
            "https://www.who.int/campaigns/world-health-day",
            "https://www.who.int/campaigns",
            "https://www.who.int/fr/campaigns",
            
            # === RÉGIONS & PAYS ===
            "https://www.who.int/regions",
            "https://www.who.int/fr/regions",
            "https://www.who.int/countries",
            "https://www.who.int/fr/countries",
            
            # === SITEMAPS PRINCIPAUX ===
            "https://www.who.int/sitemap.xml",
            "https://www.who.int/fr/sitemap.xml",
            "https://www.who.int/news-room/sitemap.xml",
            "https://www.who.int/health-topics/sitemap.xml",
            "https://www.who.int/publications/sitemap.xml",
            "https://www.who.int/campaigns/sitemap.xml",
            "https://www.who.int/teams/sitemap.xml",
            "https://www.who.int/initiatives/sitemap.xml"
        ]
        
        # Générer des URLs de recherche paginées
        search_terms = ['depression', 'suicide', 'mental+health', 'mental+disorders', 
                       'dépression', 'santé+mentale', 'troubles+mentaux']
        
        for term in search_terms:
            for page in range(1, 6):  # 5 premières pages de résultats
                base_urls.extend([
                    f"https://www.who.int/search?indexCatalogue=genericsearchindex1&query={term}&wordsMode=AnyWord&page={page}",
                    f"https://www.who.int/fr/search?indexCatalogue=genericsearchindex1&query={term}&wordsMode=AnyWord&page={page}"
                ])
        
        return list(set(base_urls))  # Supprimer les doublons

    def is_relevant_url(self, url):
        """Vérification très permissive des URLs"""
        if 'who.int' not in url:
            return False
        
        with self.lock:
            if url in self.visited_urls or url in self.discovered_urls:
                return False
        
        # Patterns à ABSOLUMENT ignorer (minimum vital)
        critical_ignore = [
            '/cdn-cgi/', '/ajax/', '/api/', '/graphql', '/admin/', '/login',
            '/donate', '/shop', '/careers/', '/employment/', '/vacancies/',
            '/procurement/', '/tenders/', '/investors/', '/shareholders/',
            '/subscriptions/', '/newsletter/', '/comment-policy',
            '/video-center', '/podcast', '/webinar', '/e-learning'
        ]
        
        for pattern in critical_ignore:
            if pattern in url.lower():
                return False
        
        # Accepter presque tout le contenu WHO
        accept_patterns = [
            # Thèmes principaux
            'depression', 'dépression', 'suicide', 'mental', 'santé-mentale',
            'health-topics', 'news-room', 'publications', 'fact-sheets',
            'feature-stories', 'campaigns', 'teams/mental-health',
            'initiatives', 'search?', 'sitemap', 'item',
            
            # Contenu général
            'health', 'santé', 'disease', 'maladie', 'treatment', 'traitement',
            'prevention', 'prévention', 'care', 'soins', 'policy', 'politique',
            'guidelines', 'recommandations', 'research', 'recherche',
            'data', 'données', 'statistics', 'statistiques', 'report', 'rapport',
            'study', 'étude', 'programme', 'project', 'projet', 'action',
            'response', 'réponse', 'emergency', 'urgence', 'crisis', 'crise',
            
            # Types de contenu
            'article', 'news', 'actualités', 'story', 'histoire', 'feature',
            'q-and-a', 'questions-and-answers', 'commentary', 'commentaire',
            'event', 'événement', 'media', 'médias', 'photo', 'image',
            'document', 'resource', 'ressource'
        ]
        
        url_lower = url.lower()
        
        # Si c'est une URL WHO, on l'accepte largement
        if any(pattern in url_lower for pattern in accept_patterns):
            return True
        
        # Accepter aussi les pages de contenu général WHO
        if any(segment in url_lower for segment in ['/news-room/', '/health-topics/', '/publications/', '/campaigns/', '/teams/']):
            return True
            
        return False

    def is_about_depression_or_suicide(self, url, title, content):
        """Vérification très permissive du contenu"""
        combined_text = f"{title} {content}".lower()
        
        # Tous les mots-clés combinés
        all_keywords = (
            self.keywords['depression_fr'] + self.keywords['depression_en'] +
            self.keywords['suicide_fr'] + self.keywords['suicide_en'] +
            self.keywords['mental_health_fr'] + self.keywords['mental_health_en']
        )
        
        # Vérifier la présence d'au moins UN mot-clé
        for keyword in all_keywords:
            if keyword.lower() in combined_text:
                return True
        
        # Vérifier aussi dans l'URL
        url_lower = url.lower()
        for keyword in all_keywords:
            if keyword.lower() in url_lower:
                return True
        
        # Accepter aussi les pages des thèmes de santé mentale
        mental_health_indicators = [
            'mental health', 'santé mentale', 'psychiatry', 'psychiatrie',
            'psychology', 'psychologie', 'wellbeing', 'bien-être'
        ]
        
        for indicator in mental_health_indicators:
            if indicator in combined_text or indicator in url_lower:
                return True
                
        return False

    def _respectful_delay(self):
        """Pause respectueuse optimisée"""
        time.sleep(random.uniform(self.request_delay[0], self.request_delay[1]))

    def _rotate_user_agent(self):
        """Rotation des User-Agents"""
        self.session.headers['User-Agent'] = random.choice(self.user_agents)

    def discover_urls_from_sitemap(self, sitemap_url):
        """Exploration agressive des sitemaps"""
        try:
            logging.info(f"🔍 Exploration sitemap: {sitemap_url}")
            response = self.session.get(sitemap_url, timeout=self.timeout, verify=False)
            response.raise_for_status()
            
            soup = BeautifulSoup(response.content, 'xml')
            urls_found = 0
            
            # Chercher les URLs dans le sitemap
            locs = soup.find_all('loc')
            for loc in locs:
                url = loc.get_text().strip()
                if self.is_relevant_url(url):
                    with self.lock:
                        if url not in self.discovered_urls and url not in self.visited_urls:
                            self.discovered_urls.add(url)
                            self.url_queue.append(url)
                            urls_found += 1
                            self.stats['urls_discovered'] += 1
            
            # Chercher les sous-sitemaps (sitemap index)
            sitemap_tags = soup.find_all('sitemap')
            for sitemap in sitemap_tags:
                loc = sitemap.find('loc')
                if loc:
                    sub_sitemap_url = loc.get_text().strip()
                    if 'who.int' in sub_sitemap_url and sub_sitemap_url not in self.visited_urls:
                        self.discover_urls_from_sitemap(sub_sitemap_url)
            
            logging.info(f"   ✅ {urls_found} URLs trouvées dans {sitemap_url}")
            self._respectful_delay()
            
        except Exception as e:
            logging.error(f"❌ Erreur sitemap {sitemap_url}: {e}")

    def discover_urls_from_search_pages(self):
        """Extraction depuis les pages de recherche de l'OMS"""
        search_base_urls = [
            "https://www.who.int/search?indexCatalogue=genericsearchindex1&query=depression&wordsMode=AnyWord",
            "https://www.who.int/search?indexCatalogue=genericsearchindex1&query=suicide&wordsMode=AnyWord", 
            "https://www.who.int/search?indexCatalogue=genericsearchindex1&query=mental+health&wordsMode=AnyWord",
            "https://www.who.int/fr/search?indexCatalogue=genericsearchindex1&query=d%C3%A9pression&wordsMode=AnyWord",
            "https://www.who.int/fr/search?indexCatalogue=genericsearchindex1&query=suicide&wordsMode=AnyWord",
            "https://www.who.int/fr/search?indexCatalogue=genericsearchindex1&query=sant%C3%A9+mentale&wordsMode=AnyWord"
        ]
        
        for search_url in search_base_urls:
            try:
                logging.info(f"🔍 Extraction depuis recherche: {search_url}")
                response = self.session.get(search_url, timeout=self.timeout, verify=False)
                soup = BeautifulSoup(response.content, 'html.parser')
                
                # Extraire les liens des résultats de recherche
                results = soup.find_all('a', href=True)
                for link in results:
                    href = link['href']
                    full_url = self._make_absolute_url(href)
                    
                    if full_url and self.is_relevant_url(full_url):
                        with self.lock:
                            if full_url not in self.discovered_urls and full_url not in self.visited_urls:
                                self.discovered_urls.add(full_url)
                                self.url_queue.append(full_url)
                                self.stats['urls_discovered'] += 1
                
                self._respectful_delay()
                
            except Exception as e:
                logging.error(f"❌ Erreur recherche {search_url}: {e}")

    def _make_absolute_url(self, href):
        """Convertit une URL relative en absolue"""
        if href.startswith('http'):
            return href
        elif href.startswith('/'):
            return urljoin(self.base_url, href)
        elif href.startswith('./'):
            return urljoin(self.base_url, href[2:])
        else:
            return None

    def discover_urls_from_page(self, url):
        """Découverte agressive de nouveaux liens depuis une page"""
        try:
            response = self.session.get(url, timeout=self.timeout, verify=False)
            response.raise_for_status()
            
            # Vérifier le type de contenu
            content_type = response.headers.get('content-type', '').lower()
            if 'text/html' not in content_type:
                return 0
            
            soup = BeautifulSoup(response.content, 'html.parser')
            urls_found = 0
            
            # Extraire tous les liens
            for link in soup.find_all('a', href=True):
                href = link['href']
                full_url = self._make_absolute_url(href)
                
                if full_url and self.is_relevant_url(full_url):
                    with self.lock:
                        if full_url not in self.discovered_urls and full_url not in self.visited_urls:
                            self.discovered_urls.add(full_url)
                            self.url_queue.append(full_url)
                            urls_found += 1
                            self.stats['urls_discovered'] += 1
            
            return urls_found
            
        except Exception as e:
            logging.debug(f"⚠️ Erreur découverte URLs {url}: {e}")
            return 0

    def extract_page_data(self, url):
        """Extraction complète des données d'une page"""
        try:
            self._rotate_user_agent()
            
            response = self.session.get(url, timeout=self.timeout, verify=False)
            response.raise_for_status()
            
            # Vérifier que c'est du HTML
            content_type = response.headers.get('content-type', '').lower()
            if 'text/html' not in content_type:
                return None
            
            soup = BeautifulSoup(response.content, 'html.parser')
            
            # Titre
            title = self._extract_title(soup, url)
            
            # Vérifier titre minimum
            if not title or title == "Sans titre" or len(title) < 5:
                return None
            
            # Description
            description = self._extract_description(soup)
            
            # Contenu principal
            content = self._extract_content(soup)
            
            # Vérifier contenu minimum
            if len(content) < 100:  # Seuil réduit
                return None
            
            # Détection langue
            language = self._detect_language(url, soup, content)
            
            # Vérifier pertinence
            if not self.is_about_depression_or_suicide(url, title, content):
                return None
            
            # Métadonnées
            publication_date = self._extract_publication_date(soup, url)
            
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
                "keyword_density": self._calculate_keyword_density(title, content, language)
            }
            
            with self.lock:
                self.visited_urls.add(url)
                self.stats['urls_processed'] += 1
            
            logging.info(f"✅ [{language.upper()}] {title[:80]}...")
            
            return page_data
            
        except Exception as e:
            logging.debug(f"⚠️ Erreur extraction {url}: {str(e)}")
            with self.lock:
                self.stats['errors'] += 1
            return None

    def _calculate_keyword_density(self, title, content, language):
        """Calcule la densité des mots-clés"""
        combined_text = f"{title} {content}".lower()
        
        if language == 'fr':
            depression_keywords = self.keywords['depression_fr']
            suicide_keywords = self.keywords['suicide_fr']
            mental_keywords = self.keywords['mental_health_fr']
        else:
            depression_keywords = self.keywords['depression_en']
            suicide_keywords = self.keywords['suicide_en']
            mental_keywords = self.keywords['mental_health_en']
        
        depression_count = sum(1 for keyword in depression_keywords if keyword.lower() in combined_text)
        suicide_count = sum(1 for keyword in suicide_keywords if keyword.lower() in combined_text)
        mental_count = sum(1 for keyword in mental_keywords if keyword.lower() in combined_text)
        
        total_words = len(combined_text.split())
        
        return {
            'depression_density': depression_count / total_words * 1000 if total_words > 0 else 0,
            'suicide_density': suicide_count / total_words * 1000 if total_words > 0 else 0,
            'mental_health_density': mental_count / total_words * 1000 if total_words > 0 else 0,
            'depression_count': depression_count,
            'suicide_count': suicide_count,
            'mental_health_count': mental_count
        }

    def _detect_language(self, url, soup, content):
        """Détection de la langue"""
        # Par URL (méthode la plus fiable)
        if '/fr/' in url:
            return 'fr'
        elif '/en/' in url or '/es/' in url or '/zh/' in url or '/ru/' in url or '/ar/' in url:
            return 'en'
        
        # Par balise HTML lang
        html_tag = soup.find('html')
        if html_tag and html_tag.get('lang'):
            lang_attr = html_tag.get('lang').lower()
            if 'fr' in lang_attr:
                return 'fr'
            elif 'en' in lang_attr:
                return 'en'
        
        # Par défaut
        if 'who.int/fr' in url:
            return 'fr'
        else:
            return 'en'

    def _extract_publication_date(self, soup, url):
        """Extraction de la date de publication"""
        meta_selectors = [
            {'property': 'article:published_time'},
            {'name': 'published'},
            {'property': 'og:published_time'},
            {'name': 'publishdate'},
            {'property': 'publishdate'},
            {'name': 'dc.date'},
            {'property': 'dc.date'},
        ]
        
        for selector in meta_selectors:
            meta_tag = soup.find('meta', attrs=selector)
            if meta_tag and meta_tag.get('content'):
                date_str = meta_tag.get('content')
                parsed_date = self._parse_date_string(date_str)
                if parsed_date:
                    return parsed_date
        
        # Balises time HTML5
        time_tag = soup.find('time')
        if time_tag and time_tag.get('datetime'):
            parsed_date = self._parse_date_string(time_tag.get('datetime'))
            if parsed_date:
                return parsed_date
        
        # Date par défaut
        return f"{datetime.now().year}-01-01"

    def _parse_date_string(self, date_str):
        """Parse une chaîne de date"""
        try:
            date_str = date_str.strip().split('T')[0]
            
            formats = [
                '%Y-%m-%d',
                '%d/%m/%Y', 
                '%d.%m.%Y',
                '%d %B %Y',
                '%d %b %Y',
                '%B %d, %Y',
                '%b %d, %Y',
            ]
            
            for fmt in formats:
                try:
                    date_obj = datetime.strptime(date_str, fmt)
                    return date_obj.strftime('%Y-%m-%d')
                except ValueError:
                    continue
                    
        except Exception:
            pass
        
        return None

    def _extract_title(self, soup, url):
        """Extraction robuste du titre"""
        title_selectors = [
            'h1',
            '.headline',
            '.page-title',
            '.article-title',
            '[class*="title"]',
            '[class*="headline"]',
            'title'
        ]
        
        for selector in title_selectors:
            element = soup.select_one(selector)
            if element and element.get_text().strip():
                title = element.get_text().strip()
                if len(title) > 3:  # Titre valide
                    return title
        
        return "Sans titre"

    def _extract_description(self, soup):
        """Extraction de la description"""
        meta_desc = soup.find('meta', attrs={'name': 'description'})
        if meta_desc and meta_desc.get('content', '').strip():
            return meta_desc.get('content', '').strip()[:500]
        
        og_desc = soup.find('meta', attrs={'property': 'og:description'})
        if og_desc and og_desc.get('content', '').strip():
            return og_desc.get('content', '').strip()[:500]
        
        return ""

    def _extract_content(self, soup):
        """Extraction robuste du contenu"""
        content_selectors = [
            'article.sf-detail-body-wrapper',
            '.sf-detail-body-wrapper',
            'div.sf-content-block',
            '.detail-page__body',
            '.page-content',
            '.entry-content',
            'main article',
            'article .content',
            '#content article',
            '.sf-content-block',
            '.article-content',
            '.content-area',
            '.body-content',
            '.main-content',
            'section.main',
            '.post-content'
        ]
        
        for selector in content_selectors:
            elements = soup.select(selector)
            for element in elements:
                # Nettoyer l'élément
                for unwanted in element(['script', 'style', 'nav', 'aside', 'header', 'footer']):
                    unwanted.decompose()
                
                text = element.get_text(strip=True, separator=' ')
                if len(text) > 200:
                    return text
        
        # Fallback: body complet nettoyé
        body = soup.find('body')
        if body:
            for unwanted in body(['script', 'style', 'nav', 'header', 'footer', 'aside', 'form']):
                unwanted.decompose()
            return body.get_text(strip=True, separator=' ')
        
        return ""

    def _clean_content(self, text, max_length=150000):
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
            else:
                self.data_other.append(page_data)
                self.stats['pages_other'] += 1
            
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

    def crawl_mass_oms(self):
        """Crawl massif de l'OMS pour 20,000 pages"""
        self.stats['start_time'] = datetime.now().isoformat()
        logging.info("🚀 DÉMARRAGE CRAWL MASSIF OMS - 20,000 PAGES CIBLÉES")
        logging.info("=" * 70)
        
        # Phase 1: Initialisation des URLs de départ
        logging.info("📥 Initialisation des URLs de départ...")
        initial_urls = 0
        for url in self.seed_urls:
            if self.is_relevant_url(url):
                with self.lock:
                    if url not in self.discovered_urls:
                        self.discovered_urls.add(url)
                        self.url_queue.append(url)
                        initial_urls += 1
        
        logging.info(f"   ✅ {initial_urls} URLs de départ chargées")
        
        # Phase 2: Exploration des sitemaps
        logging.info("🗺️ Exploration des sitemaps...")
        sitemap_urls = [
            "https://www.who.int/sitemap.xml",
            "https://www.who.int/fr/sitemap.xml",
            "https://www.who.int/news-room/sitemap.xml",
            "https://www.who.int/health-topics/sitemap.xml",
            "https://www.who.int/publications/sitemap.xml",
            "https://www.who.int/campaigns/sitemap.xml",
            "https://www.who.int/teams/sitemap.xml",
            "https://www.who.int/initiatives/sitemap.xml"
        ]
        
        for sitemap_url in sitemap_urls:
            self.discover_urls_from_sitemap(sitemap_url)
        
        # Phase 3: Extraction des pages de recherche
        logging.info("🔍 Extraction depuis les pages de recherche...")
        self.discover_urls_from_search_pages()
        
        # Phase 4: Crawl principal avec threading
        logging.info(f"🌐 Démarrage du crawl principal ({len(self.url_queue)} URLs en attente)...")
        
        with ThreadPoolExecutor(max_workers=self.max_workers) as executor:
            iteration = 0
            
            while (self.url_queue and 
                   self.stats['total_pages'] < self.max_pages and 
                   iteration < 50000):  # Sécurité
                
                iteration += 1
                
                # Afficher la progression
                if iteration % 20 == 0:
                    self._display_progress(iteration)
                
                # Prendre un batch d'URLs à traiter
                batch_urls = []
                with self.lock:
                    batch_size = min(self.max_workers * 3, len(self.url_queue))
                    for _ in range(batch_size):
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
                if self.stats['total_pages'] % self.batch_size == 0 and self.stats['total_pages'] > 0:
                    self.save_progress(force=True)
                    logging.info(f"💾 Sauvegarde intermédiaire ({self.stats['total_pages']} pages)")
                
                # Petit délai entre les batches
                time.sleep(0.1)
        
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
        
        progress_pct = (self.stats['total_pages'] / self.max_pages) * 100
        
        logging.info(
            f"📊 PROGRESSION [{iteration:04d}] - "
            f"Pages: {self.stats['total_pages']:05d}/{self.max_pages} ({progress_pct:.1f}%) | "
            f"FR: {self.stats['pages_fr']:04d} | "
            f"EN: {self.stats['pages_en']:04d} | "
            f"Queue: {queue_size:05d} | "
            f"Visitées: {visited_size:05d} | "
            f"Découvertes: {discovered_size:05d} | "
            f"Erreurs: {self.stats['errors']:03d} | "
            f"Vitesse: {pages_per_hour:.1f} pages/h"
        )

    def save_final_files(self):
        """Sauvegarde les fichiers finaux"""
        try:
            base_dir = 'data/global/oms/'
            os.makedirs(base_dir, exist_ok=True)
            
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            
            # Métadonnées complètes
            metadata = {
                "source": "Organisation Mondiale de la Santé (OMS)",
                "date_extraction": datetime.now().isoformat(),
                "crawl_duration": str(datetime.now() - datetime.fromisoformat(self.stats['start_time'])),
                "configuration": {
                    "max_pages": self.max_pages,
                    "max_workers": self.max_workers,
                    "request_delay": self.request_delay
                },
                "statistiques": {
                    "total_pages": self.stats['total_pages'],
                    "pages_francais": self.stats['pages_fr'],
                    "pages_anglais": self.stats['pages_en'],
                    "pages_autres": self.stats['pages_other'],
                    "erreurs": self.stats['errors'],
                    "urls_decouvertes": self.stats['urls_discovered'],
                    "urls_traitees": self.stats['urls_processed']
                },
                "themes": ["dépression", "suicide", "santé mentale"],
                "mots_cles_francais": {
                    "depression": self.keywords['depression_fr'][:20],  # Limité pour la lisibilité
                    "suicide": self.keywords['suicide_fr'][:20],
                    "sante_mentale": self.keywords['mental_health_fr'][:10]
                },
                "keywords_english": {
                    "depression": self.keywords['depression_en'][:20],
                    "suicide": self.keywords['suicide_en'][:20],
                    "mental_health": self.keywords['mental_health_en'][:10]
                }
            }
            
            # Fichier Français
            if self.data_fr:
                fr_data = metadata.copy()
                fr_data["pages"] = self.data_fr
                
                fr_path = os.path.join(base_dir, f'oms_depression_suicide_fr_{timestamp}.json')
                with open(fr_path, 'w', encoding='utf-8') as f:
                    json.dump(fr_data, f, ensure_ascii=False, indent=2)
                logging.info(f"💾 Fichier FR sauvegardé: {fr_path} ({len(self.data_fr)} pages)")
            
            # Fichier Anglais
            if self.data_en:
                en_data = metadata.copy()
                en_data["pages"] = self.data_en
                
                en_path = os.path.join(base_dir, f'oms_depression_suicide_en_{timestamp}.json')
                with open(en_path, 'w', encoding='utf-8') as f:
                    json.dump(en_data, f, ensure_ascii=False, indent=2)
                logging.info(f"💾 Fichier EN sauvegardé: {en_path} ({len(self.data_en)} pages)")
            
            # Fichier combiné
            combined_data = {
                "metadata": metadata,
                "pages_francais": self.data_fr,
                "pages_anglais": self.data_en,
                "pages_autres": self.data_other
            }
            
            combined_path = os.path.join(base_dir, f'oms_complete_{timestamp}.json')
            with open(combined_path, 'w', encoding='utf-8') as f:
                json.dump(combined_data, f, ensure_ascii=False, indent=2)
            logging.info(f"💾 Fichier combiné sauvegardé: {combined_path}")
            
        except Exception as e:
            logging.error(f"❌ Erreur sauvegarde fichiers finaux: {e}")

    def save_progress(self, force=False):
        """Sauvegarde la progression"""
        current_total = self.stats['total_pages']
        
        if not force and current_total % self.batch_size != 0:
            return
        
        try:
            base_dir = 'data/global/oms/progress/'
            os.makedirs(base_dir, exist_ok=True)
            
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            
            # Sauvegarde des données pour reprise
            progress_data = {
                'discovered_urls': list(self.discovered_urls),
                'visited_urls': list(self.visited_urls),
                'url_queue': list(self.url_queue),
                'stats': self.stats,
                'data_fr': self.data_fr,
                'data_en': self.data_en,
                'data_other': self.data_other,
                'timestamp': timestamp
            }
            
            progress_path = os.path.join(base_dir, f'oms_progress_{timestamp}_{current_total}pages.json')
            with open(progress_path, 'w', encoding='utf-8') as f:
                json.dump(progress_data, f, ensure_ascii=False, indent=2)
            
            logging.info(f"💾 Progression sauvegardée: {progress_path}")
            self.stats['last_save'] = datetime.now().isoformat()
            
        except Exception as e:
            logging.error(f"❌ Erreur sauvegarde progression: {e}")

    def _display_final_summary(self):
        """Affiche le résumé final"""
        total_time = datetime.now() - datetime.fromisoformat(self.stats['start_time'])
        hours, remainder = divmod(total_time.total_seconds(), 3600)
        minutes, seconds = divmod(remainder, 60)
        
        total_content_fr = sum(p['content_length'] for p in self.data_fr)
        total_content_en = sum(p['content_length'] for p in self.data_en)
        total_content = total_content_fr + total_content_en
        
        logging.info("=" * 70)
        logging.info("🎉 CRAWL MASSIF TERMINÉ !")
        logging.info("=" * 70)
        logging.info(f"📊 STATISTIQUES FINALES:")
        logging.info(f"   ⏱️  Durée totale: {int(hours)}h {int(minutes)}m {int(seconds)}s")
        logging.info(f"   📄 Pages totales: {self.stats['total_pages']:,}")
        logging.info(f"   🇫🇷 Pages françaises: {self.stats['pages_fr']:,}")
        logging.info(f"   🇬🇧 Pages anglaises: {self.stats['pages_en']:,}")
        logging.info(f"   🌐 Pages autres: {self.stats['pages_other']:,}")
        logging.info(f"   🔍 URLs découvertes: {self.stats['urls_discovered']:,}")
        logging.info(f"   🌐 URLs traitées: {self.stats['urls_processed']:,}")
        logging.info(f"   ❌ Erreurs: {self.stats['errors']:,}")
        
        logging.info(f"   📚 Contenu total: {total_content:,} caractères")
        logging.info(f"   📚 Contenu FR: {total_content_fr:,} caractères")
        logging.info(f"   📚 Contenu EN: {total_content_en:,} caractères")
        
        # Vitesse
        pages_per_hour = (self.stats['total_pages'] / total_time.total_seconds()) * 3600
        logging.info(f"   🚀 Vitesse moyenne: {pages_per_hour:.1f} pages/heure")
        
        # Objectif
        if self.stats['total_pages'] >= self.max_pages:
            logging.info(f"   ✅ OBJECTIF ATTEINT: {self.stats['total_pages']:,}/{self.max_pages:,} pages")
        else:
            logging.info(f"   ⚠️  OBJECTIF PARTIEL: {self.stats['total_pages']:,}/{self.max_pages:,} pages")

def main():
    """Fonction principale"""
    try:
        # Configuration pour 20,000 pages
        crawler = OMSMassCrawler20000(
            max_pages=20000,    # 🎯 Objectif 20,000 pages
            max_workers=8       # 🚀 8 threads parallèles
        )
        
        logging.info("🚀 LANCEMENT DU CRAWL OMS - 20,000 PAGES CIBLÉES")
        logging.info("📍 Fichiers de sortie: data/global/oms/")
        logging.info("📋 Logs détaillés: oms_crawler_20000.log")
        
        # Lancer le crawl massif
        crawler.crawl_mass_oms()
        
        logging.info("🎯 CRAWL TERMINÉ AVEC SUCCÈS!")
        
    except KeyboardInterrupt:
        logging.info("⏹️ Crawl interrompu par l'utilisateur - Sauvegarde en cours...")
        crawler.save_final_files()
    except Exception as e:
        logging.error(f"💥 ERREUR CRITIQUE: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()