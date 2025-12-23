# scripts/data_collection/nimh_mass_crawler.py
import requests
from bs4 import BeautifulSoup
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

# Configuration du logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('nimh_crawler.log', encoding='utf-8'),
        logging.StreamHandler()
    ]
)

class NIMHMassCrawler:
    def __init__(self, max_pages=5000, max_workers=3):
        self.base_url = "https://www.nimh.nih.gov"
        self.session = requests.Session()
        
        # Configuration
        self.max_pages = max_pages
        self.max_workers = max_workers
        self.request_delay = (1, 3)
        self.timeout = 30
        self.batch_size = 100
        
        # Structures de données thread-safe
        self.visited_urls = set()
        self.discovered_urls = set()
        self.url_queue = deque()
        self.lock = threading.Lock()
        
        # Données organisées
        self.data_en = []  # NIMH principalement en anglais
        
        # Statistiques
        self.stats = {
            'total_pages': 0,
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

    def _setup_session(self):
        """Configure la session HTTP avec rotation d'User-Agent"""
        self.user_agents = [
            'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Edge/120.0.0.0',
            'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
        ]
        
        self.session.headers.update({
            'User-Agent': random.choice(self.user_agents),
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
            'Accept-Language': 'en-US,en;q=0.9',
            'Accept-Encoding': 'gzip, deflate, br',
            'DNT': '1',
            'Connection': 'keep-alive',
            'Upgrade-Insecure-Requests': '1',
        })

    def _load_depression_keywords(self):
        """Charge les mots-clés liés à la dépression"""
        return {
            'en': [
                'depression', 'depressive', 'major depression', 'clinical depression',
                'severe depression', 'chronic depression', 'postpartum depression',
                'seasonal depression', 'dysthymia', 'melancholia', 'affective disorder',
                'mood disorder', 'depressive symptoms', 'depressive episode',
                'recurrent depression', 'antidepressant', 'antidepressant treatment',
                'depression therapy', 'psychotherapy depression', 'treatment-resistant depression',
                'anxious depression', 'bipolar depression', 'persistent depressive disorder',
                'major depressive disorder', 'MDD', 'clinical depression'
            ]
        }

    def _load_suicide_keywords(self):
        """Charge les mots-clés liés au suicide"""
        return {
            'en': [
                'suicide', 'suicidal', 'suicidal ideation', 'suicide attempt',
                'suicide prevention', 'suicide risk', 'suicidal behavior',
                'suicidal crisis', 'suicide postvention', 'self-harm',
                'self-injury', 'self-inflicted injuries', 'suicidal distress',
                'suicidal thoughts', 'suicidal gesture', 'suicide rates',
                'suicide statistics', 'suicide risk factors', 'suicide warning signs'
            ]
        }

    def _load_seed_urls(self):
        """Charge les URLs de départ étendues pour dépression et suicide"""
        return [
            # Pages principales dépression
            "https://www.nimh.nih.gov/health/topics/depression",
            "https://www.nimh.nih.gov/health/publications/depression",
            "https://www.nimh.nih.gov/health/statistics/depression",
            "https://www.nimh.nih.gov/health/topics/depression/men-and-depression",
            "https://www.nimh.nih.gov/health/topics/depression/women-and-depression",
            
            # Pages principales suicide
            "https://www.nimh.nih.gov/health/topics/suicide-prevention",
            "https://www.nimh.nih.gov/health/publications/suicide-faq",
            "https://www.nimh.nih.gov/health/statistics/suicide",
            "https://www.nimh.nih.gov/health/topics/suicide-prevention/youth-suicide",
            
            # Troubles liés
            "https://www.nimh.nih.gov/health/topics/bipolar-disorder",
            "https://www.nimh.nih.gov/health/topics/anxiety-disorders",
            "https://www.nimh.nih.gov/health/topics/post-traumatic-stress-disorder-ptsd",
            "https://www.nimh.nih.gov/health/topics/eating-disorders",
            "https://www.nimh.nih.gov/health/topics/schizophrenia",
            
            # Recherches et études
            "https://www.nimh.nih.gov/news/science-news",
            "https://www.nimh.nih.gov/news/science-news/depression",
            "https://www.nimh.nih.gov/news/science-news/suicide-prevention",
            "https://www.nimh.nih.gov/research",
            "https://www.nimh.nih.gov/research/research-funded-by-nimh",
            
            # Traitements et thérapies
            "https://www.nimh.nih.gov/health/topics/mental-health-medications",
            "https://www.nimh.nih.gov/health/topics/psychotherapies",
            "https://www.nimh.nih.gov/health/topics/brain-stimulation-therapies",
            
            # Publications et ressources
            "https://www.nimh.nih.gov/health/publications",
            "https://www.nimh.nih.gov/health/find-help",
            "https://www.nimh.nih.gov/health/clinical-trials",
            
            # Pages d'index et sitemaps
            "https://www.nimh.nih.gov/sitemap",
            "https://www.nimh.nih.gov/health/topics",
            "https://www.nimh.nih.gov/health/publications/index",
            "https://www.nimh.nih.gov/news/science-news/index"
        ]

    def is_relevant_url(self, url):
        """Vérifie si l'URL est pertinente pour la dépression ou le suicide"""
        if 'nimh.nih.gov' not in url:
            return False
        
        with self.lock:
            if url in self.visited_urls or url in self.discovered_urls:
                return False
        
        # Patterns à ignorer
        ignore_patterns = [
            '/about/', '/staff/', '/director/', '/organization/',
            '/careers/', '/jobs/', '/employment/', '/contact-us',
            '/subscribe/', '/newsletter', '/rss', '/podcast',
            '/video/', '/multimedia/', '/images/', '/photos/',
            '.pdf', '.doc', '.zip', '.ppt', '.xls', '.csv',
            '/events/', '/meetings/', '/conferences/',
            '/intramural/', '/training/', '/fellowships/',
            '/donate', '/funding', '/grants', '/contracts'
        ]
        
        for pattern in ignore_patterns:
            if pattern in url.lower():
                return False
        
        # Patterns pertinents pour dépression et suicide
        relevant_patterns = [
            # Dépression
            'depression', 'depressive', 'mood-disorder', 'bipolar',
            
            # Suicide
            'suicide', 'suicidal', 'self-harm', 'self-injury',
            
            # Troubles liés
            'anxiety', 'ptsd', 'trauma', 'stress', 'mental-health',
            'schizophrenia', 'eating-disorders', 'obsessive-compulsive',
            
            # Traitements
            'treatment', 'therapy', 'medication', 'psychotherapy',
            'brain-stimulation', 'clinical-trials',
            
            # Recherche
            'research', 'science-news', 'studies', 'statistics',
            
            # Publications
            'publications', 'health-topics', 'find-help'
        ]
        
        url_lower = url.lower()
        for pattern in relevant_patterns:
            if pattern in url_lower:
                return True
        
        return False

    def is_about_depression_or_suicide(self, url, title, content):
        """Vérifie si le contenu concerne la dépression ou le suicide"""
        combined_text = f"{title} {content}".lower()
        
        # Vérifier les mots-clés anglais
        all_keywords = (
            list(self.depression_keywords['en']) +
            list(self.suicide_keywords['en'])
        )
        
        # Compter les occurrences
        keyword_count = sum(1 for keyword in all_keywords if keyword.lower() in combined_text)
        
        # Seuil minimum de mots-clés pour considérer la page pertinente
        return keyword_count >= 2

    def _respectful_delay(self):
        """Pause respectueuse entre les requêtes"""
        time.sleep(random.uniform(self.request_delay[0], self.request_delay[1]))

    def _rotate_user_agent(self):
        """Rotation des User-Agents"""
        self.session.headers['User-Agent'] = random.choice(self.user_agents)

    def discover_urls_from_sitemap(self, sitemap_url):
        """Découvre les URLs depuis les sitemaps"""
        try:
            logging.info(f"🔍 Exploration sitemap: {sitemap_url}")
            response = self.session.get(sitemap_url, timeout=self.timeout)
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
            
            logging.info(f"   ✅ {urls_found} URLs trouvées dans le sitemap")
            self._respectful_delay()
            
        except Exception as e:
            logging.error(f"❌ Erreur sitemap {sitemap_url}: {e}")

    def discover_urls_from_page(self, url):
        """Découvre de nouvelles URLs depuis une page"""
        try:
            response = self.session.get(url, timeout=self.timeout)
            response.raise_for_status()
            
            soup = BeautifulSoup(response.content, 'html.parser')
            urls_found = 0
            
            # Extraire tous les liens
            for link in soup.find_all('a', href=True):
                href = link['href']
                
                # Convertir en URL absolue
                if href.startswith('/'):
                    full_url = urljoin(self.base_url, href)
                elif href.startswith('http') and 'nimh.nih.gov' in href:
                    full_url = href
                else:
                    continue
                
                # Nettoyer l'URL (enlever ancres et paramètres inutiles)
                full_url = self._clean_url(full_url)
                
                # Vérifier et ajouter
                if self.is_relevant_url(full_url):
                    with self.lock:
                        if full_url not in self.discovered_urls and full_url not in self.visited_urls:
                            self.discovered_urls.add(full_url)
                            self.url_queue.append(full_url)
                            urls_found += 1
            
            return urls_found
            
        except Exception as e:
            logging.error(f"❌ Erreur découverte URLs {url}: {e}")
            return 0

    def _clean_url(self, url):
        """Nettoie l'URL en enlevant les paramètres inutiles"""
        parsed = urlparse(url)
        cleaned = f"{parsed.scheme}://{parsed.netloc}{parsed.path}"
        return cleaned

    def extract_page_data(self, url):
        """Extraction complète des données d'une page"""
        try:
            self._rotate_user_agent()
            
            response = self.session.get(url, timeout=self.timeout)
            response.raise_for_status()
            
            # Vérifier que c'est du HTML
            content_type = response.headers.get('content-type', '').lower()
            if 'text/html' not in content_type:
                return None
            
            soup = BeautifulSoup(response.content, 'html.parser')
            
            # Titre
            title = self._extract_title(soup, url)
            
            # Description
            description = self._extract_description(soup)
            
            # Contenu principal
            content = self._extract_content(soup)
            
            # Vérifier contenu minimum
            if len(content) < 200:
                logging.debug(f"Contenu insuffisant ({len(content)} caractères): {url}")
                return None
            
            # Vérifier si la page concerne la dépression ou le suicide
            if not self.is_about_depression_or_suicide(url, title, content):
                logging.debug(f"Page ignorée (hors sujet): {url}")
                return None
            
            # Métadonnées avancées
            language = 'en'  # NIMH est principalement en anglais
            publication_date = self._extract_publication_date_advanced(soup, url)
            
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
        """Extrait les thèmes principaux de la page"""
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
        
        # Thèmes liés
        related_keywords = [
            'anxiety', 'bipolar', 'ptsd', 'stress', 'trauma', 'mental disorder', 
            'mental health', 'schizophrenia', 'eating disorder', 'ocd'
        ]
        
        if any(keyword in combined_text for keyword in related_keywords):
            topics.append('related_mental_health')
        
        return topics

    def _extract_publication_date_advanced(self, soup, url):
        """Extraction avancée de la date de publication"""
        # Meta données prioritaires pour NIMH
        meta_selectors = [
            {'property': 'article:published_time'},
            {'name': 'published'},
            {'property': 'og:published_time'},
            {'name': 'publishdate'},
            {'property': 'publishdate'},
            {'name': 'dc.date'},
            {'property': 'dc.date'},
            {'name': 'date'},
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
        
        # Pattern NIMH spécifique dans l'URL ou le contenu
        date_patterns = [
            r'(\d{4}/\d{2}/\d{2})',
            r'(\d{4}-\d{2}-\d{2})',
        ]
        
        for pattern in date_patterns:
            match = re.search(pattern, url)
            if match:
                return match.group(1).replace('/', '-')
        
        # Date par défaut
        return f"{datetime.now().year}-01-01"

    def _parse_date_string(self, date_str):
        """Parse une chaîne de date en format YYYY-MM-DD"""
        try:
            date_str = date_str.strip().split('T')[0]
            
            formats = [
                '%Y-%m-%d',
                '%Y/%m/%d',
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
        """Extraction robuste du titre pour NIMH"""
        title_selectors = [
            'h1',
            '.page-title',
            '.article-title',
            '.content-title',
            'title',
            '.node-title',
            '#page-title'
        ]
        
        for selector in title_selectors:
            element = soup.select_one(selector)
            if element and element.get_text().strip():
                return element.get_text().strip()
        
        return "Untitled"

    def _extract_description(self, soup):
        """Extraction robuste de la description pour NIMH"""
        # Meta description
        meta_desc = soup.find('meta', attrs={'name': 'description'})
        if meta_desc and meta_desc.get('content', '').strip():
            return meta_desc.get('content', '').strip()[:500]
        
        # OG description
        og_desc = soup.find('meta', attrs={'property': 'og:description'})
        if og_desc and og_desc.get('content', '').strip():
            return og_desc.get('content', '').strip()[:500]
        
        return ""

    def _extract_content(self, soup):
        """Extraction robuste du contenu pour NIMH"""
        content_selectors = [
            'article',
            '.node-content',
            '.content',
            '.main-content',
            '.field-body',
            '.article-body',
            '.content-area',
            '#content',
            '.region-content'
        ]
        
        for selector in content_selectors:
            elements = soup.select(selector)
            for element in elements:
                # Nettoyer l'élément
                for unwanted in element(['script', 'style', 'nav', 'aside', 'header', 'footer']):
                    unwanted.decompose()
                
                text = element.get_text(strip=True, separator=' ')
                if len(text) > 500:
                    return text
        
        # Fallback: body complet nettoyé
        body = soup.find('body')
        if body:
            for unwanted in body(['script', 'style', 'nav', 'header', 'footer', 'aside', 'form']):
                unwanted.decompose()
            return body.get_text(strip=True, separator=' ')
        
        return ""

    def _clean_content(self, text, max_length=200000):
        """Nettoie et limite le contenu"""
        if not text:
            return ""
        
        # Supprimer les espaces multiples
        text = re.sub(r'\s+', ' ', text)
        text = text.strip()
        
        # Limiter la longueur
        if len(text) > max_length:
            text = text[:max_length] + "... [CONTENT TRUNCATED]"
        
        return text

    def organize_data_by_language(self, page_data):
        """Organise les données par langue"""
        language = page_data['language']
        
        with self.lock:
            if language == 'en':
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

    def crawl_mass_nimh(self):
        """Crawl massif du NIMH pour dépression et suicide"""
        self.stats['start_time'] = datetime.now().isoformat()
        logging.info("🚀 DÉMARRAGE CRAWL MASSIF NIMH - DÉPRESSION ET SUICIDE")
        logging.info("=" * 60)
        
        # Phase 1: Initialisation
        logging.info("📥 Initialisation des URLs de départ...")
        for url in self.seed_urls:
            if self.is_relevant_url(url):
                with self.lock:
                    if url not in self.discovered_urls:
                        self.discovered_urls.add(url)
                        self.url_queue.append(url)
        
        # Phase 2: Exploration des sitemaps
        logging.info("🗺️ Exploration des sitemaps...")
        sitemap_urls = [
            "https://www.nimh.nih.gov/sitemap",
            "https://www.nimh.nih.gov/sitemap.xml"
        ]
        
        for sitemap_url in sitemap_urls:
            self.discover_urls_from_sitemap(sitemap_url)
        
        # Phase 3: Crawl principal avec threading
        logging.info(f"🌐 Démarrage du crawl principal ({len(self.url_queue)} URLs en attente)...")
        
        with ThreadPoolExecutor(max_workers=self.max_workers) as executor:
            iteration = 0
            
            while (self.url_queue and 
                   self.stats['total_pages'] < self.max_pages and 
                   iteration < 10000):
                
                iteration += 1
                
                # Afficher la progression
                if iteration % 50 == 0:
                    self._display_progress(iteration)
                
                # Prendre un batch d'URLs à traiter
                batch_urls = []
                with self.lock:
                    for _ in range(min(self.max_workers * 2, len(self.url_queue))):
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
            base_dir = 'data/global/nimh/'
            os.makedirs(base_dir, exist_ok=True)
            
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            
            # Fichier Anglais
            if self.data_en:
                en_data = {
                    "metadata": {
                        "source": "NIMH",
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
                
                en_path = os.path.join(base_dir, 'nimh_depression_suicide_en.json')
                with open(en_path, 'w', encoding='utf-8') as f:
                    json.dump(en_data, f, ensure_ascii=False, indent=2)
                logging.info(f"💾 Fichier EN final sauvegardé: {en_path} ({len(self.data_en)} pages)")
            
        except Exception as e:
            logging.error(f"❌ Erreur sauvegarde fichiers finaux: {e}")

    def save_progress(self, force=False):
        """Sauvegarde la progression"""
        current_total = len(self.data_en)
        
        if not force and current_total % self.batch_size != 0:
            return
        
        try:
            base_dir = 'data/global/nimh/'
            os.makedirs(base_dir, exist_ok=True)
            
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            
            # Sauvegarde des URLs pour reprise
            progress_data = {
                'discovered_urls': list(self.discovered_urls),
                'visited_urls': list(self.visited_urls),
                'stats': self.stats,
                'timestamp': timestamp
            }
            
            progress_path = os.path.join(base_dir, f'nimh_progress_{timestamp}.json')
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
        logging.info("🎉 CRAWL MASSIF NIMH TERMINÉ !")
        logging.info("=" * 60)
        logging.info(f"📊 STATISTIQUES FINALES:")
        logging.info(f"   ⏱️  Durée totale: {total_time}")
        logging.info(f"   📄 Pages totales: {self.stats['total_pages']}")
        logging.info(f"   🇬🇧 Pages anglaises: {self.stats['pages_en']}")
        logging.info(f"   🔍 URLs découvertes: {len(self.discovered_urls)}")
        logging.info(f"   🌐 URLs visitées: {len(self.visited_urls)}")
        logging.info(f"   ❌ Erreurs: {self.stats['errors']}")
        
        # Contenu total
        total_content_en = sum(p['content_length'] for p in self.data_en)
        logging.info(f"   📚 Contenu EN: {total_content_en:,} caractères")
        
        # Vitesse
        pages_per_hour = (self.stats['total_pages'] / total_time.total_seconds()) * 3600
        logging.info(f"   🚀 Vitesse moyenne: {pages_per_hour:.1f} pages/heure")

def main():
    """Fonction principale"""
    try:
        # Configuration du crawler
        crawler = NIMHMassCrawler(
            max_pages=5000,   # Optimisé pour NIMH
            max_workers=3     # Nombre de threads parallèles
        )
        
        # Lancer le crawl massif
        crawler.crawl_mass_nimh()
        
        logging.info("🎯 CRAWL NIMH TERMINÉ AVEC SUCCÈS!")
        logging.info("💾 Fichiers créés dans: data/global/nimh/")
        logging.info("   - nimh_depression_suicide_en.json (Données anglaises)")
        
    except KeyboardInterrupt:
        logging.info("⏹️ Crawl NIMH interrompu par l'utilisateur - Sauvegarde...")
        crawler.save_final_files()
    except Exception as e:
        logging.error(f"💥 ERREUR CRITIQUE NIMH: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()