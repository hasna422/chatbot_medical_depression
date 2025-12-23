#build_knowledge.p
import json
import re
import os
import csv

# ───────────────────────────────────────
# CONFIGURATION
# ───────────────────────────────────────
GLOBAL_DIR = "data/global"  # Dossier contenant tes sous-dossiers
OUTPUT_PATH = "data/knowledge_base.json"  # Fichier généré

# Mots-clés pour filtrer les extraits pertinents
RELEVANT_KEYWORDS = [
    "dépression", "depression", "suicide", "santé mentale", "mental health",
    "anxiété", "anxiety", "burn-out", "burn out", "épuisement professionnel",
    "trouble dépressif", "major depression", "clinical depression", "TCC",
    "psychothérapie", "antidépresseur", "3114", "988", "crise suicidaire",
    "idéation suicidaire", "tentative de suicide", "prévention du suicide",
    "détresse psychologique", "souffrance psychique", "bien-être", "respiration",
    "stress", "traumatisme", "deuil", "rupture", "isolement", "solitude"
]

# ───────────────────────────────────────
# FONCTIONS UTILITAIRES
# ───────────────────────────────────────
def clean_text(text):
    """Nettoie le texte brut."""
    if not isinstance(text, str):
        return ""
    text = re.sub(r"\s+", " ", text)
    text = re.sub(r"Vous avez une question.*?Mail", "", text, flags=re.DOTALL)
    text = re.sub(r"- Facebook - Twitter -.*", "", text, flags=re.DOTALL)
    text = re.sub(r"©.*", "", text)
    return text.strip() if len(text) > 60 else ""

def should_keep_chunk(text):
    """Filtre les extraits pertinents."""
    text_lower = text.lower()
    return any(kw in text_lower for kw in RELEVANT_KEYWORDS)

def extract_chunks_from_json(filepath):
    """Extrait les chunks d’un fichier JSON."""
    with open(filepath, "r", encoding="utf-8") as f:
        data = json.load(f)
    
    chunks = []
    pages = data.get("pages", [data]) if isinstance(data, dict) else data

    for page in pages:
        content = clean_text(page.get("content", ""))
        if not content:
            continue
        
        # Découper en phrases ou paragraphes
        sentences = re.split(r"(?<=[.!?])\s+", content)
        for sent in sentences:
            sent = sent.strip()
            if len(sent) > 80 and should_keep_chunk(sent):
                chunks.append({
                    "text": sent,
                    "source": page.get("url", page.get("title", "Source inconnue")),
                    "language": page.get("language", "fr")
                })
    return chunks

def extract_chunks_from_csv(filepath):
    """Extrait les chunks d’un fichier CSV (ex. : Wikipedia)."""
    chunks = []
    with open(filepath, "r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            # Si le CSV a une colonne "content" ou "texte"
            content = clean_text(row.get("content", "") or row.get("texte", "") or "")
            if not content:
                continue
            
            # Découper en phrases
            sentences = re.split(r"(?<=[.!?])\s+", content)
            for sent in sentences:
                sent = sent.strip()
                if len(sent) > 80 and should_keep_chunk(sent):
                    source = row.get("url", row.get("title", "Source inconnue"))
                    language = row.get("language", "fr")
                    chunks.append({
                        "text": sent,
                        "source": source,
                        "language": language
                    })
    return chunks

# ───────────────────────────────────────
# MAIN
# ───────────────────────────────────────
def main():
    if not os.path.exists(GLOBAL_DIR):
        raise FileNotFoundError(f"Dossier non trouvé : {GLOBAL_DIR}")
    
    print(f"🔍 Traitement des fichiers dans {GLOBAL_DIR}...")
    all_chunks = []

    # Parcourir chaque sous-dossier
    for subdir in os.listdir(GLOBAL_DIR):
        subdir_path = os.path.join(GLOBAL_DIR, subdir)
        if not os.path.isdir(subdir_path):
            continue
        
        print(f"  → Sous-dossier : {subdir}")
        
        # Lister tous les fichiers .json et .csv
        files = [f for f in os.listdir(subdir_path) if f.endswith(".json") or f.endswith(".csv")]
        for filename in files:
            filepath = os.path.join(subdir_path, filename)
            print(f"    → {filename}")
            
            if filename.endswith(".json"):
                all_chunks.extend(extract_chunks_from_json(filepath))
            elif filename.endswith(".csv"):
                all_chunks.extend(extract_chunks_from_csv(filepath))

    # Sauvegarder
    with open(OUTPUT_PATH, "w", encoding="utf-8") as out:
        json.dump(all_chunks, out, ensure_ascii=False, indent=2)
    
    print(f"\n✅ {len(all_chunks)} extraits utiles sauvegardés dans {OUTPUT_PATH}")

if __name__ == "__main__":
    main()