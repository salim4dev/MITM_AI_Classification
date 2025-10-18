# README — Détection MITM à partir d'un `.pcapng`

Projet IA, sur Google Colab, pour **classifier un flux réseau** en **Normal** ou **Suspect Attaque MITM** (Man‑In‑The‑Middle), en partant de jeux de données **déjà contenant les features** extraites.

> **Important** : les fichiers `ARP_MitM_dataset.csv` et `ARP_MitM_labels.csv` fournis dans le dépôt **contiennent déjà les features** nécessaires à l'entraînement. Tu dois **télécharger ces datasets séparément** (ils ne sont pas inclus automatiquement) et les **monter** dans Google Drive ou les uploader dans Colab pour exécuter le notebook d'entraînement. Le fichier `.pcapng` est fourni uniquement comme référence; l'extraction directe depuis `.pcapng` **n'est pas nécessaire** pour la version actuelle. Une version future ajoutera un programme d'extraction automatique depuis `.pcapng`.

---

## 1. Objectif

Entraîner et évaluer un classifieur (ex. RandomForest) capable de décider si un flux est **Normal** (0) ou **Suspect MITM** (1) à partir d'un fichier `X` (features) et `y` (labels) prêts à l'emploi. (Fichiers .csv à Télécharger)

## 2. Prérequis

* **Système** : Linux/macOS/Windows (WSL recommandé pour `tshark` si tu veux manipuler pcap localement).
* **Outils** : `tshark` (Wireshark CLI) — optionnel pour la version actuelle.
* **Python** 3.8+
* **Paquets Python** : `pandas`, `numpy`, `scikit-learn`, `joblib`, `matplotlib`, `seaborn`, `pyshark`, `scapy` (ces derniers sont nécessaires uniquement si tu prévois d'extraire des features depuis un `.pcapng` dans le futur).

Installation rapide :

```bash
# tshark via gestionnaire de paquets (ex Debian/Ubuntu)
sudo apt-get install -y tshark

# Python packages
pip install pandas numpy scikit-learn joblib matplotlib seaborn pyshark scapy
```

> Si tu utilises Google Colab, montez Google Drive et installez les librairies via `pip` (cf. notebook fourni). Télécharge **séparément** les fichiers `ARP_MitM_dataset.csv` et `ARP_MitM_labels.csv` dans ton Drive.

### Google Colab — télécharger / uploader / importer sur Google Drive

1. **Monter Google Drive** :

```python
from google.colab import drive
drive.mount('/content/drive')

# Exemple de chemins attendus dans le notebook
DATASET_PATH = "/content/drive/MyDrive/mitmIAtraining/ARP_MitM_dataset.csv"
LABELS_PATH  = "/content/drive/MyDrive/mitmIAtraining/ARP_MitM_labels.csv"
PCAP_PATH    = "/content/drive/MyDrive/mitmIAtraining/ARP_MitM_pcap.pcapng"  # optionnel
```

2. **Uploader des fichiers depuis ton ordinateur** :

```python
from google.colab import files
uploaded = files.upload()
# Les fichiers uploadés apparaissent dans /content/
```


3. **Vérifier que les fichiers sont accessibles** :

```python
import os
for p in [DATASET_PATH, LABELS_PATH, PCAP_PATH]:
    if p and os.path.exists(p):
        print(p, '-> OK')
    else:
        print(p, '-> MANQUANT (si c\'est le pcap, il est optionnel)')
```

> **Rappel** : télécharge les datasets **séparément** et place‑les dans le chemin indiqué (`/content/drive/MyDrive/mitmIAtraining/`) pour que le notebook fonctionne sans extractions supplémentaires.

---

## 3. Pipeline recommandé (version fournie)

> **Flux de travail actuel** : tu pars d'un dataset déjà pré‑traité (features calculées). Le notebook exécutera uniquement le prétraitement léger, l'entraînement, l'évaluation et la sauvegarde du modèle.

1. **Monter / charger `ARP_MitM_dataset.csv` et `ARP_MitM_labels.csv`** (features déjà présentes).
2. **Contrôles & nettoyage** : vérifier longueurs, valeurs manquantes, alignement X/y.
3. **Scaling** : `StandardScaler` sur features continues.
4. **Train/Test split** : `train_test_split(..., stratify=y)`.
5. **Entraînement du modèle** (RandomForest recommended).
6. **Évaluation** : accuracy, recall, f1, matrice de confusion, importance des features.
7. **Sauvegarde** : `joblib.dump(model, ...)` et `joblib.dump(scaler, ...)`.

---

## 4. Features & format attendu

Le CSV `ARP_MitM_dataset.csv` contient **les colonnes features** (une ligne = un flux / instance) ; `ARP_MitM_labels.csv` contient une colonne `x` avec les labels (0 = Normal, 1 = MITM). Le notebook suppose que les noms et l'ordre des colonnes de `X` correspondent à ceux utilisés pour l'entraînement.

Si tu veux partir d'un `.pcapng` brut pour produire `X` à partir de zéro, je fournirai **bientôt** un script d'extraction automatique (pyshark/tshark + agrégation par flux) dans la prochaine version.

---

## 5. Entraînement & déploiement (exemple)

```python
from joblib import load
clf = load('/content/drive/MyDrive/mitmIAtraining/mitm_rf_model.pkl')
scaler = load('/content/drive/MyDrive/mitmIAtraining/mitm_scaler.pkl')
# X_new.csv doit contenir les mêmes features que ARP_MitM_dataset.csv
X_new = pd.read_csv('/content/drive/MyDrive/mitmIAtraining/X_new_features.csv')
X_new_scaled = scaler.transform(X_new)
preds = clf.predict(X_new_scaled)
probs = clf.predict_proba(X_new_scaled)[:, 1]
```

---

## 6. Limitations & recommandations

* **Faux positifs** : proxys, NAT, load‑balancers peuvent ressembler à MITM.
* **Faux négatifs** : attaques très discrètes peuvent échapper aux features L2/L3.
* **Généralisation** : modèles entraînés sur un réseau A peuvent mal performer sur B — collecter données représentatives.
* **Vie privée** : anonymiser IPs et supprimer payloads sensibles avant partage.

---


## 7. Évolution prévue

Prochaine version : ajout d'un script `extract_features_from_pcap.py` pour extraire automatiquement les features depuis un `.pcapng` (pyshark/tshark), avec options d'agrégation par flux et par fenêtre temporelle.

---

## Exemple
- Entrainement
- ![Train](train.PNG)
- Test
- ![Test](test.PNG)

