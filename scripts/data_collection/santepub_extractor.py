# scripts/data_collection/santepublique_crawler.py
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
import pandas as pd
from bs4 import BeautifulSoup
import urllib3
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

# Désactiver les warnings SSL pour le développement
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

# Configuration du logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('santepublique_crawler.log', encoding='utf-8'),
        logging.StreamHandler()
    ]
)

class SantePubliqueCrawler:
    def __init__(self, max_pages=10000, max_workers=3):
        self.base_url = "https://www.santepubliquefrance.fr"
        self.session = requests.Session()
        
        # Configuration pour Santé Publique France
        self.max_pages = max_pages
        self.max_workers = max_workers
        self.request_delay = (1, 3)  # Délai plus long par respect
        self.timeout = 30
        self.batch_size = 50
        
        # Structures de données thread-safe
        self.visited_urls = set()
        self.discovered_urls = set()
        self.url_queue = deque()
        self.lock = threading.Lock()
        
        # Données collectées
        self.data = []
        
        # Statistiques
        self.stats = {
            'total_pages': 0,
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
        """Configure la session HTTP avec retry strategy"""
        self.user_agents = [
            'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Edge/120.0.0.0',
            'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:121.0) Gecko/20100101 Firefox/121.0'
        ]
        
        # Configuration des retries
        retry_strategy = Retry(
            total=3,
            status_forcelist=[429, 500, 502, 503, 504],
            allowed_methods=["GET", "POST"],
            backoff_factor=1
        )
        
        adapter = HTTPAdapter(max_retries=retry_strategy)
        self.session.mount("http://", adapter)
        self.session.mount("https://", adapter)
        
        self.session.headers.update({
            'User-Agent': random.choice(self.user_agents),
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8',
            'Accept-Language': 'fr-FR,fr;q=0.9,en;q=0.8',
            'Accept-Encoding': 'gzip, deflate, br',
            'Connection': 'keep-alive',
            'Upgrade-Insecure-Requests': '1',
        })

    def _load_depression_keywords(self):
        """Charge les mots-clés liés à la dépression"""
        return [
            'dépression', 'dépressif', 'dépressive', 'trouble dépressif', 
            'dépression majeure', 'dépression clinique', 'dépression sévère',
            'dépression chronique', 'dépression postpartum', 'dépression saisonnière',
            'dysthymie', 'mélancolie', 'trouble affectif', 'trouble de l\'humeur',
            'symptômes dépressifs', 'épisode dépressif', 'récurrent dépressif',
            'antidépresseur', 'traitement antidépresseur', 'thérapie dépression',
            'psychothérapie dépression', 'dépression résistante', 'dépression anxieuse',
            'trouble bipolaire', 'cyclothymie', 'burn out', 'burn-out',
            'épuisement professionnel', 'déprime', 'tristesse pathologique',
            'humeur dépressive', 'trouble dysphorique', 'crise existentielle', 'mal-être'
        ]

    def _load_suicide_keywords(self):
        """Charge les mots-clés liés au suicide"""
        return [
            'suicide', 'suicidaire', 'idéation suicidaire', 'tentative de suicide',
            'prévention suicide', 'prévention du suicide', 'risque suicide',
            'comportement suicidaire', 'crise suicidaire', 'postvention suicide',
            'automutilation', 'auto-mutilation', 'blessures auto-infligées',
            'détresse suicidaire', 'pensées suicidaires', 'geste suicidaire',
            'suicidologie', 'épidémiologie suicide', 'statistiques suicide',
            'crise existentielle', 'désespoir', 'détresse psychologique',
            'isolement social', 'solitude', 'désocialisation',
            'souffrance psychique', 'douleur morale', 'détresse émotionnelle'
        ]

    def _load_seed_urls(self):
        """Charge les URLs de départ pour Santé Publique France"""
        return [
            "https://www.santepubliquefrance.fr/maladies-et-traumatismes/sante-mentale/depression",
            "https://www.santepubliquefrance.fr/maladies-et-traumatismes/sante-mentale/suicide",
            "https://www.santepubliquefrance.fr/maladies-et-traumatismes/sante-mentale",
            "https://www.santepubliquefrance.fr/dossiers/sante-mentale",
            "https://www.santepubliquefrance.fr/recherche/#search=depression",
            "https://www.santepubliquefrance.fr/recherche/#search=suicide",
            "https://www.santepubliquefrance.fr/maladies-et-traumatismes/sante-mentale/troubles-psychiatriques",
            "https://www.santepubliquefrance.fr/maladies-et-traumatismes/sante-mentale/detresse-psychologique"
        ]

    def is_relevant_url(self, url):
        """Vérifie si l'URL est pertinente pour Santé Publique France"""
        if not url.startswith(self.base_url):
            return False
        
        with self.lock:
            if url in self.visited_urls or url in self.discovered_urls:
                return False
        
        # Patterns à ignorer
        ignore_patterns = [
            '/contact', '/mentions-legales', '/politique-de-confidentialite',
            '/plan-du-site', '/accessibilite', '/newsletter',
            '.pdf', '.doc', '.docx', '.xls', '.xlsx',  # Fichiers
            '/ajax/', '/api/', '/rest/', '/services/',
            'mode=print', 'print=1', 'format=pdf'
        ]
        
        for pattern in ignore_patterns:
            if pattern in url.lower():
                return False
        
        # Patterns pertinents
        relevant_patterns = [
            'depression', 'suicide', 'sante-mentale', 'mental',
            'trouble-psychiatrique', 'psychiatrie', 'psychologique',
            'detresse', 'bien-etre-mental', 'prevention',
            'maladie-mentale', 'souffrance-psychique', 'burnout',
            'anxiete', 'stress', 'traumatisme', 'psychotherapie'
        ]
        
        url_lower = url.lower()
        for pattern in relevant_patterns:
            if pattern in url_lower:
                return True
        
        return False

    def is_about_depression_or_suicide(self, url, title, content):
        """Vérifie si le contenu concerne la dépression ou le suicide"""
        combined_text = f"{title} {content}".lower()
        
        # Vérifier les mots-clés
        all_keywords = self.depression_keywords + self.suicide_keywords
        keyword_count = sum(1 for keyword in all_keywords if keyword.lower() in combined_text)
        
        return keyword_count >= 1

    def _respectful_delay(self):
        """Pause respectueuse entre les requêtes"""
        time.sleep(random.uniform(self.request_delay[0], self.request_delay[1]))

    def _rotate_user_agent(self):
        """Rotation des User-Agents"""
        self.session.headers['User-Agent'] = random.choice(self.user_agents)

    def discover_urls_from_page(self, url):
        """Découvre de nouvelles URLs depuis une page"""
        try:
            response = self.session.get(url, timeout=self.timeout, verify=False)
            response.raise_for_status()
            
            soup = BeautifulSoup(response.content, 'html.parser')
            urls_found = 0
            
            # Trouver tous les liens
            for link in soup.find_all('a', href=True):
                href = link['href']
                full_url = urljoin(self.base_url, href)
                
                # Nettoyer l'URL
                full_url = self._clean_url(full_url)
                
                if self.is_relevant_url(full_url):
                    with self.lock:
                        if (full_url not in self.discovered_urls and 
                            full_url not in self.visited_urls):
                            self.discovered_urls.add(full_url)
                            self.url_queue.append(full_url)
                            urls_found += 1
            
            return urls_found
            
        except Exception as e:
            logging.error(f"❌ Erreur découverte URLs {url}: {e}")
            return 0

    def _clean_url(self, url):
        """Nettoie et normalise l'URL"""
        # Supprimer les fragments
        url = url.split('#')[0]
        
        # Supprimer les paramètres de tracking
        if '?' in url:
            base_url = url.split('?')[0]
            # Garder seulement certains paramètres utiles
            params = url.split('?')[1]
            keep_params = []
            for param in params.split('&'):
                if any(p in param for p in ['page=', 'id=', 'article=']):
                    keep_params.append(param)
            if keep_params:
                url = base_url + '?' + '&'.join(keep_params)
            else:
                url = base_url
        
        return url

    def extract_page_data(self, url):
        """Extraction complète des données d'une page"""
        try:
            self._rotate_user_agent()
            response = self.session.get(url, timeout=self.timeout, verify=False)
            response.raise_for_status()
            
            soup = BeautifulSoup(response.content, 'html.parser')
            
            # Titre
            title = self._extract_title(soup)
            
            # Description
            description = self._extract_description(soup)
            
            # Contenu
            content = self._extract_content(soup)
            
            # Vérifier contenu minimum
            if len(content) < 100:
                logging.debug(f"Contenu insuffisant ({len(content)} caractères): {url}")
                return None
            
            # Vérifier si la page concerne la dépression ou le suicide
            if not self.is_about_depression_or_suicide(url, title, content):
                logging.debug(f"Page ignorée (hors sujet): {url}")
                return None
            
            # Métadonnées
            publication_date = self._extract_publication_date(soup, url)
            categories = self._extract_categories(soup, url)
            
            # Nettoyer le contenu
            content = self._clean_content(content)
            
            # Structure de données finale
            page_data = {
                "url": url,
                "title": title,
                "description": description,
                "content": content,
                "publication_date": publication_date,
                "categories": categories,
                "content_length": len(content),
                "extraction_date": datetime.now().isoformat(),
                "content_hash": hashlib.md5(content.encode()).hexdigest()[:16],
                "topics": self._extract_topics(title, content),
                "keyword_density": self._calculate_keyword_density(title, content)
            }
            
            with self.lock:
                self.visited_urls.add(url)
            
            logging.info(f"✅ {title[:80]}...")
            
            return page_data
            
        except Exception as e:
            logging.error(f"❌ Erreur extraction {url}: {str(e)}")
            with self.lock:
                self.stats['errors'] += 1
            return None

    def _extract_title(self, soup):
        """Extrait le titre de la page"""
        # Plusieurs sélecteurs possibles pour le titre
        selectors = [
            'h1',
            '.page-title',
            '.article-title',
            '.content-title',
            'title'
        ]
        
        for selector in selectors:
            element = soup.select_one(selector)
            if element:
                title = element.get_text().strip()
                if title and len(title) > 5:
                    return title
        
        # Fallback sur la balise title
        if soup.title:
            return soup.title.get_text().strip()
        
        return "Titre non trouvé"

    def _extract_description(self, soup):
        """Extrait la description de la page"""
        # Meta description
        meta_desc = soup.find('meta', attrs={'name': 'description'})
        if meta_desc and meta_desc.get('content'):
            return meta_desc['content'].strip()[:500]
        
        # Premier paragraphe
        first_para = soup.find('p')
        if first_para:
            return first_para.get_text().strip()[:500]
        
        return ""

    def _extract_content(self, soup):
        """Extrait le contenu principal de la page"""
        # Supprimer les éléments non désirés
        for element in soup(['script', 'style', 'nav', 'header', 'footer', 'aside']):
            element.decompose()
        
        # Sélecteurs pour le contenu principal
        content_selectors = [
            'main',
            '.main-content',
            '.article-content',
            '.content-body',
            '.page-content',
            '.content',
            'article'
        ]
        
        content_element = None
        for selector in content_selectors:
            content_element = soup.select_one(selector)
            if content_element:
                break
        
        # Fallback sur le body
        if not content_element:
            content_element = soup.find('body')
        
        if content_element:
            # Extraire le texte avec une structure
            content_parts = []
            
            # Titres
            for heading in content_element.find_all(['h1', 'h2', 'h3', 'h4', 'h5', 'h6']):
                text = heading.get_text().strip()
                if text:
                    content_parts.append(f"## {text}")
            
            # Paragraphes
            for paragraph in content_element.find_all('p'):
                text = paragraph.get_text().strip()
                if text and len(text) > 20:  # Ignorer les textes trop courts
                    content_parts.append(text)
            
            # Listes
            for list_elem in content_element.find_all(['ul', 'ol']):
                for item in list_elem.find_all('li'):
                    text = item.get_text().strip()
                    if text:
                        content_parts.append(f"- {text}")
            
            return "\n\n".join(content_parts)
        
        return ""

    def _extract_publication_date(self, soup, url):
        """Extrait la date de publication"""
        # Sélecteurs pour la date
        date_selectors = [
            'time',
            '.publication-date',
            '.date-published',
            '.article-date',
            '.post-date',
            'meta[property="article:published_time"]',
            'meta[name="publish_date"]'
        ]
        
        for selector in date_selectors:
            if selector.startswith('meta'):
                element = soup.select_one(selector)
                if element and element.get('content'):
                    return element['content'].split('T')[0]  # Garder seulement la date
            else:
                element = soup.select_one(selector)
                if element:
                    text = element.get_text().strip()
                    if text:
                        # Essayer d'extraire une date du texte
                        date_match = re.search(r'\d{2}/\d{2}/\d{4}', text)
                        if date_match:
                            return date_match.group()
        
        # Date par défaut
        return f"{datetime.now().year}-01-01"

    def _extract_categories(self, soup, url):
        """Extrait les catégories de la page"""
        categories = []
        
        # Analyser l'URL pour les catégories
        url_parts = urlparse(url).path.split('/')
        for part in url_parts:
            if part and part not in ['fr', 'en', 'www.santepubliquefrance.fr']:
                categories.append(part)
        
        return categories

    def _calculate_keyword_density(self, title, content):
        """Calcule la densité des mots-clés"""
        combined_text = f"{title} {content}".lower()
        
        depression_count = sum(1 for keyword in self.depression_keywords if keyword.lower() in combined_text)
        suicide_count = sum(1 for keyword in self.suicide_keywords if keyword.lower() in combined_text)
        
        total_words = len(combined_text.split())
        
        return {
            'depression_density': depression_count / total_words * 1000 if total_words > 0 else 0,
            'suicide_density': suicide_count / total_words * 1000 if total_words > 0 else 0,
            'depression_count': depression_count,
            'suicide_count': suicide_count
        }

    def _extract_topics(self, title, content):
        """Extrait les thèmes principaux de la page"""
        topics = []
        combined_text = f"{title} {content}".lower()
        
        # Dépression
        if any(keyword.lower() in combined_text for keyword in self.depression_keywords):
            topics.append('depression')
        
        # Suicide
        if any(keyword.lower() in combined_text for keyword in self.suicide_keywords):
            topics.append('suicide')
        
        # Thèmes liés
        related_keywords = [
            'santé mentale', 'psychologie', 'psychiatrie', 'bien-être mental',
            'détresse', 'anxiété', 'stress', 'burnout', 'épuisement'
        ]
        
        if any(keyword in combined_text for keyword in related_keywords):
            topics.append('sante_mentale')
        
        return topics

    def _clean_content(self, text, max_length=100000):
        """Nettoie et limite le contenu"""
        if not text:
            return ""
        
        # Supprimer les espaces multiples et les sauts de ligne excessifs
        text = re.sub(r'\s+', ' ', text)
        text = text.strip()
        
        # Limiter la longueur
        if len(text) > max_length:
            text = text[:max_length] + "... [CONTENU TRONQUÉ]"
        
        return text

    def process_url(self, url):
        """Traite une URL (pour threading)"""
        page_data = self.extract_page_data(url)
        
        if page_data:
            with self.lock:
                self.data.append(page_data)
                self.stats['total_pages'] += 1
            
            # Découvrir de nouvelles URLs
            new_urls_count = self.discover_urls_from_page(url)
            if new_urls_count > 0:
                logging.debug(f"   🔍 {new_urls_count} nouvelles URLs découvertes")
        
        self._respectful_delay()

    def crawl_santepublique(self):
        """Crawl principal de Santé Publique France"""
        self.stats['start_time'] = datetime.now().isoformat()
        logging.info("🚀 DÉMARRAGE CRAWL SANTÉ PUBLIQUE FRANCE - DÉPRESSION ET SUICIDE")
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
                   iteration < 1000):
                
                iteration += 1
                
                # Afficher la progression
                if iteration % 10 == 0:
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
                
                # Pause occasionnelle
                if iteration % 30 == 0:
                    time.sleep(5)
        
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
            f"Queue: {queue_size} | "
            f"Visitées: {visited_size} | "
            f"Découvertes: {discovered_size} | "
            f"Erreurs: {self.stats['errors']} | "
            f"Vitesse: {pages_per_hour:.1f} pages/h"
        )

    def save_final_files(self):
        """Sauvegarde les fichiers finaux"""
        try:
            base_dir = 'data/global/santepublique/'
            os.makedirs(base_dir, exist_ok=True)
            
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            
            # Fichier principal JSON
            if self.data:
                main_data = {
                    "metadata": {
                        "source": "Santé Publique France",
                        "site": "www.santepubliquefrance.fr",
                        "date_extraction": datetime.now().isoformat(),
                        "total_pages": len(self.data),
                        "total_contenu": sum(p['content_length'] for p in self.data),
                        "themes": ["dépression", "suicide", "santé mentale"],
                        "mots_cles_depression": self.depression_keywords,
                        "mots_cles_suicide": self.suicide_keywords,
                        "filtre_applique": "Pages concernant la dépression et le suicide"
                    },
                    "pages": self.data
                }
                
                main_path = os.path.join(base_dir, 'santepublique_depression_suicide.json')
                with open(main_path, 'w', encoding='utf-8') as f:
                    json.dump(main_data, f, ensure_ascii=False, indent=2)
                logging.info(f"💾 Fichier principal sauvegardé: {main_path} ({len(self.data)} pages)")
            
            # Sauvegarde en CSV pour analyse
            self._save_additional_formats()
            
        except Exception as e:
            logging.error(f"❌ Erreur sauvegarde fichiers finaux: {e}")

    def _save_additional_formats(self):
        """Sauvegarde supplémentaire en CSV"""
        try:
            base_dir = 'data/global/santepublique/'
            
            if self.data:
                # Créer DataFrame
                df_data = []
                for page in self.data:
                    df_data.append({
                        'url': page['url'],
                        'title': page['title'],
                        'description': page['description'],
                        'content_length': page['content_length'],
                        'publication_date': page['publication_date'],
                        'categories': ', '.join(page['categories']),
                        'topics': ', '.join(page['topics']),
                        'depression_density': page['keyword_density']['depression_density'],
                        'suicide_density': page['keyword_density']['suicide_density'],
                        'depression_count': page['keyword_density']['depression_count'],
                        'suicide_count': page['keyword_density']['suicide_count'],
                        'extraction_date': page['extraction_date']
                    })
                
                df = pd.DataFrame(df_data)
                csv_path = os.path.join(base_dir, 'santepublique_depression_suicide.csv')
                df.to_csv(csv_path, index=False, encoding='utf-8')
                logging.info(f"💾 Fichier CSV supplémentaire: {csv_path}")
                
        except Exception as e:
            logging.error(f"❌ Erreur sauvegarde CSV: {e}")

    def save_progress(self, force=False):
        """Sauvegarde la progression"""
        if not force and len(self.data) % self.batch_size != 0:
            return
        
        try:
            base_dir = 'data/global/santepublique/'
            os.makedirs(base_dir, exist_ok=True)
            
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            
            # Sauvegarde des URLs pour reprise
            progress_data = {
                'discovered_urls': list(self.discovered_urls),
                'visited_urls': list(self.visited_urls),
                'data': self.data,
                'stats': self.stats,
                'timestamp': timestamp
            }
            
            progress_path = os.path.join(base_dir, f'santepublique_progress_{timestamp}.json')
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
        logging.info("🎉 CRAWL SANTÉ PUBLIQUE FRANCE TERMINÉ !")
        logging.info("=" * 60)
        logging.info(f"📊 STATISTIQUES FINALES:")
        logging.info(f"   ⏱️  Durée totale: {total_time}")
        logging.info(f"   📄 Pages totales: {self.stats['total_pages']}")
        logging.info(f"   🔍 URLs découvertes: {len(self.discovered_urls)}")
        logging.info(f"   🌐 URLs visitées: {len(self.visited_urls)}")
        logging.info(f"   ❌ Erreurs: {self.stats['errors']}")
        
        # Contenu total
        total_content = sum(p['content_length'] for p in self.data)
        logging.info(f"   📚 Contenu total: {total_content:,} caractères")
        
        # Vitesse
        pages_per_hour = (self.stats['total_pages'] / total_time.total_seconds()) * 3600
        logging.info(f"   🚀 Vitesse moyenne: {pages_per_hour:.1f} pages/heure")
        
        # Statistiques par thème
        depression_pages = sum(1 for p in self.data if 'depression' in p['topics'])
        suicide_pages = sum(1 for p in self.data if 'suicide' in p['topics'])
        logging.info(f"   😔 Pages dépression: {depression_pages}")
        logging.info(f"   💔 Pages suicide: {suicide_pages}")

def main():
    """Fonction principale"""
    try:
        crawler = SantePubliqueCrawler(
            max_pages=10000,
            max_workers=3
        )
        
        # Lancer le crawl
        crawler.crawl_santepublique()
        
        logging.info("🎯 CRAWL SANTÉ PUBLIQUE FRANCE TERMINÉ AVEC SUCCÈS!")
        logging.info("💾 Fichiers créés dans: data/global/santepublique/")
        logging.info("   - santepublique_depression_suicide.json (Données complètes)")
        logging.info("   - santepublique_depression_suicide.csv (Vue analytique)")
        
    except KeyboardInterrupt:
        logging.info("⏹️ Crawl interrompu par l'utilisateur - Sauvegarde...")
        crawler.save_final_files()
    except Exception as e:
        logging.error(f"💥 ERREUR CRITIQUE: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()