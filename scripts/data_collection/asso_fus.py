import json
import os

# Fichiers à fusionner
files = [
    "data/countries/fr/associations_sante_mentale_fr.json",
    "data/countries/ma/associations_sante_mentale_ma.json", 
    "data/countries/us/associations_sante_mentale_us.json"
]

all_associations = []

for file in files:
    if os.path.exists(file):
        with open(file, 'r', encoding='utf-8') as f:
            data = json.load(f)
            if isinstance(data, list):
                all_associations.extend(data)
            else:
                all_associations.append(data)
    else:
        print(f"Attention: Fichier {file} non trouvé")

# Sauvegarde du fichier fusionné
with open('associations_sante_mentale_global.json', 'w', encoding='utf-8') as f:
    json.dump(all_associations, f, ensure_ascii=False, indent=2)

print("Fusion terminée dans associations_sante_mentale_global.json")