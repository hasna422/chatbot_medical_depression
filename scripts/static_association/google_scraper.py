import os
from datetime import datetime
import requests
from bs4 import BeautifulSoup
import json
import re
import time
from urllib.parse import urlparse
from googleapiclient.discovery import build

# --- CONFIGURATION API ---
API_KEY = "AIzaSyCMnFjqNFMToKKwkDsbqaeGh2MmccYBKKw"
CX = "63da6cc6396c64f3d"

class MentalHealthDataCollectorAPI:
    def __init__(self):
        self.countries_config = {
            # "maroc": {
            #     "stats_queries": [
            #         "dépression Maroc chiffres 2024",c
            #         "santé mentale Maroc statistiques",
            #         "troubles mentaux Maroc prévalence",
            #         "suicide données Maroc"
            #     ],
            #     "assoc_queries": [
            #         "association santé mentale Maroc",
            #         "soutien psychologique Maroc",
            #         "centre écoute Maroc",
            #         "ONG santé mentale Maroc"
            #     ]
            # },
            # "france": {
            #     "stats_queries": [
            #         "dépression France chiffres 2024",
            #         "santé mentale France statistiques",
            #         "INSERM santé mentale données",
            #         "suicide France chiffres"
            #     ],
            #     "assoc_queries": [
            #         "association santé mentale France",
            #         "UNAFAM association",
            #         "soutien dépression France",
            #         "écoute suicide France"
            #     ]
            # },
            "usa": {
                "stats_queries": [
                    "depression statistics USA 2024",
                    "mental health data America",
                    "CDC mental health statistics",
                    "suicide rates United States"
                ],
                "assoc_queries": [
                    "mental health associations USA",
                    "NAMI mental health",
                    "depression support groups USA",
                    "suicide prevention organizations"
                ]
            }
        }
        self.service = build("customsearch", "v1", developerKey=API_KEY)
        os.makedirs("data", exist_ok=True)

    # --------------------
    # Google API Search avec pagination
    # --------------------
    def google_api_search(self, query, max_results=100):
        results = []
        start_index = 1
        while len(results) < max_results:
            try:
                num = min(10, max_results - len(results))  # max 10 par requête
                res = self.service.cse().list(q=query, cx=CX, num=num, start=start_index).execute()
                items = res.get("items", [])
                if not items:
                    break
                for item in items:
                    results.append({
                        "url": item.get("link"),
                        "title": item.get("title"),
                        "description": item.get("snippet")
                    })
                start_index += 10
                time.sleep(1)  # pause pour éviter les limites API
            except Exception as e:
                print(f"❌ Erreur API Google: {e}")
                break
        return results

    # --------------------
    # Extraction du contenu
    # --------------------
    def get_page_content(self, url):
        try:
            headers = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)'}
            response = requests.get(url, headers=headers, timeout=15)
            response.encoding = 'utf-8'
            if response.status_code != 200:
                return f"Erreur: Statut {response.status_code}"
            soup = BeautifulSoup(response.text, 'html.parser')
            for tag in soup(["script", "style", "nav", "footer", "header", "aside"]):
                tag.decompose()
            content_selectors = ["main", "article", ".content", ".post-content", ".entry-content", "#content", ".main-content", ".post", "section", ".article", "[role='main']"]
            content = ""
            for sel in content_selectors:
                elements = soup.select(sel)
                for el in elements:
                    text = el.get_text(strip=True)
                    if len(text) > 100:
                        content += text + "\n\n"
            if not content:
                body = soup.find('body')
                if body:
                    content = body.get_text(strip=True)
            content = re.sub(r'\s+', ' ', content).strip()
            return content[:1500] if content else "Contenu non disponible"
        except Exception as e:
            return f"Erreur extraction page: {e}"

    def extract_domain(self, url):
        try:
            return urlparse(url).netloc
        except:
            return ""

    def extract_contact_info(self, content):
        contacts = {"emails": [], "phones": []}
        if not content:
            return contacts
        emails = re.findall(r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b', content)
        if emails:
            contacts["emails"] = list(set(emails))
        phone_patterns = [
            r'\b\d{2}[\s.-]?\d{2}[\s.-]?\d{2}[\s.-]?\d{2}[\s.-]?\d{2}\b',
            r'\b\d{3}[-.]?\d{3}[-.]?\d{4}\b',
            r'\b0[1-9]\d{8}\b',
        ]
        for pattern in phone_patterns:
            phones = re.findall(pattern, content)
            if phones:
                contacts["phones"].extend(phones)
        contacts["phones"] = list(set(contacts["phones"]))
        return contacts

    def extract_publication_date(self, content):
        try:
            date_patterns = [
                r'\b(20\d{2}[-/]\d{1,2}[-/]\d{1,2})\b',
                r'\b(\d{1,2}[-/]\d{1,2}[-/]20\d{2})\b',
                r'\b(20\d{2})\b'
            ]
            for pattern in date_patterns:
                dates = re.findall(pattern, content)
                if dates:
                    return dates[0]
            return str(datetime.now().year)
        except:
            return str(datetime.now().year)

    # --------------------
    # Collecte pour un pays
    # --------------------
    def collect_country_data(self, country):
        print(f"🌍 Collecte des données pour {country.upper()}...")
        country_data = {"stats": [], "associations": []}
        config = self.countries_config[country]
        os.makedirs(f"data/countries/{country}", exist_ok=True)

        # Statistiques
        for query in config["stats_queries"]:
            results = self.google_api_search(query, max_results=100)
            for idx, item in enumerate(results):
                content = self.get_page_content(item["url"])
                country_data["stats"].append({
                    "url": item["url"],
                    "title": item["title"],
                    "description": item["description"],
                    "content": content,
                    "publication_date": self.extract_publication_date(content),
                    "domain": self.extract_domain(item["url"]),
                    "contact": {}
                })
                # Sauvegarde individuelle
                with open(f"data/countries/{country}/stats_{idx+1}.json", "w", encoding="utf-8") as f:
                    json.dump(country_data["stats"][-1], f, indent=2, ensure_ascii=False)
                time.sleep(0.5)

        # Associations
        for query in config["assoc_queries"]:
            results = self.google_api_search(query, max_results=100)
            for idx, item in enumerate(results):
                content = self.get_page_content(item["url"])
                contacts = self.extract_contact_info(content)
                country_data["associations"].append({
                    "url": item["url"],
                    "title": item["title"],
                    "description": item["description"],
                    "content": content,
                    "publication_date": self.extract_publication_date(content),
                    "domain": self.extract_domain(item["url"]),
                    "contact": contacts
                })
                # Sauvegarde individuelle
                with open(f"data/countries/{country}/assoc_{idx+1}.json", "w", encoding="utf-8") as f:
                    json.dump(country_data["associations"][-1], f, indent=2, ensure_ascii=False)
                time.sleep(0.5)

        print(f"✅ {len(country_data['stats'])} statistiques et {len(country_data['associations'])} associations trouvées")
        return country_data

    # --------------------
    # Run complet
    # --------------------
    def run(self):
        all_data = {}
        for country in self.countries_config.keys():
            data = self.collect_country_data(country)
            all_data[country] = data
        # Sauvegarde combinée
        os.makedirs("data", exist_ok=True)
        with open("data/countries/all_countries.json", "w", encoding="utf-8") as f:
            json.dump(all_data, f, indent=2, ensure_ascii=False)
        print("🎉 Collecte terminée !")

# --- Lancement ---
if __name__ == "__main__":
    collector = MentalHealthDataCollectorAPI()
    collector.run()
