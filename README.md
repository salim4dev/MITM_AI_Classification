# README — Détection MITM à partir d'un `.pcapng`

Ce guide explique comment **classifier un flux réseau extrait d’un fichier `.pcapng` (Wireshark / tshark)** en **Normal** ou **Suspect MITM** (Man‑In‑The‑Middle). Le dépôt inclut :

* scripts d'extraction de features depuis des captures (`.pcapng`),
* notebook d'entraînement (`.ipynb`),
* modèle entraîné et scaler sauvegardés (joblib),
* exemples `tshark` / `pyshark` pour l'extraction.

> Langue : français. Ce README est orienté pratico‑pratique — commandes, pipeline et recommandations.

---

## 1. Objectif

Transformer une capture réseau en features agrégées par flux/session, entraîner un classifieur (ex. RandomForest) et prédire si un flux est **Normal** (0) ou **Suspect MITM** (1).

## 2. Prérequis

* **Système** : Linux/macOS/Windows (WSL recommandé pour `tshark`).
* **Outils** : `tshark` (Wireshark CLI), Python 3.8+
* **Paquets Python** : `pandas`, `numpy`, `scikit-learn`, `joblib`, `matplotlib`, `seaborn`, `pyshark`, `scapy`

Installation rapide :

```bash
# tshark via gestionnaire de paquets (ex Debian/Ubuntu)
sudo apt-get install -y tshark

# Python packages
pip install pandas numpy scikit-learn joblib matplotlib seaborn pyshark scapy
```

> Si vous utilisez Google Colab, montez Google Drive et installez les librairies via `pip` (cf. notebook fourni).

---

## 3. Pipeline recommandé (haut niveau)

1. **Lire le pcapng** (tshark / pyshark / scapy)
2. **Regrouper paquets en flux** (5‑tuple ou conversation ARP)
3. **Calculer features agrégées** par flux / fenêtre temporelle
4. **Construire `X` (features) et `y` (labels)**
5. **Prétraitement** : gestion des valeurs manquantes, normalisation (`StandardScaler`)
6. **Entraînement** : split train/test (`stratify=y`), modèle (RandomForest, XGBoost, etc.)
7. **Évaluation** : accuracy, recall, F1, matrice de confusion, ROC/AUC
8. **Déploiement** : extraire features sur nouvelle capture → scaler → predict / predict_proba

---

## 4. Features utiles (exemples)

> Aggrégées par flux (ou par fenêtre temporelle). Noms indicatifs :

**ARP / L2**

* `arp_requests_count`, `arp_replies_count`
* `arp_gratuitous_count` (ARP gratuit)
* `arp_ip_mac_changes` (même IP liée à MACs différents)
* `mac_switch_count` (changement de MAC pour une IP)

**IP / L3**

* `packets_total`, `bytes_total`, `avg_pkt_size`, `std_pkt_size`
* `ttl_mean`, `ttl_std`
* `unique_src_ips`, `unique_dst_ips`

**TCP / L4**

* `tcp_syn_count`, `tcp_rst_count`, `tcp_fin_count`
* `retransmissions_count`, `out_of_order_count`
* `avg_window_size`, `flags_ratio`

**DNS / App**

* `dns_answer_count`, `dns_spoof_count`
* `dns_answer_mismatch`
* `dns_qname_entropy`

**Timing / comportement**

* `interarrival_mean`, `interarrival_std`, `flow_duration`, `burstiness`

**Heuristiques**

* `arp_to_ip_ratio`, `arp_anomaly_score` (règles sur gratuitous ARP, fréquence de changements MAC)

---

## 5. Extractions rapides avec `tshark`

Exporter paquets basiques en CSV :

```bash
tshark -r capture.pcapng -T fields \
  -e frame.number -e frame.time_epoch -e eth.src -e eth.dst -e ip.src -e ip.dst -e tcp.srcport -e tcp.dstport \
  -E header=y -E separator=, > packets.csv
```

Exporter ARP isolé :

```bash
tshark -r capture.pcapng -Y arp -T fields -e frame.time_epoch -e arp.src.proto_ipv4 -e arp.src.hw_mac -e arp.dst.proto_ipv4 -e arp.dst.hw_mac -E header=y -E separator=, > arp.csv
```

Ces CSV sont ensuite agrégés par `pandas.groupby` pour calculer les features par flux.

---

## 6. Étiquetage (labelling)

* **Manuel** : inspecter et labeller chaque capture (fiable mais coûteux).
* **Heuristique** : règles (ex : IP associée à >1 MAC sur courte période → MITM suspect).
* **Synthétique** : générer captures MITM contrôlées (ARP spoofing, DNS spoofing) pour enrichir le dataset.

Conseil : garder métadonnées par capture (origine, date, topologie) pour traçabilité.

---

## 7. Modélisation & bonnes pratiques

* **Imbalance** : gérer classes déséquilibrées (`class_weight='balanced'`, oversampling, SMOTE)
* **Validation** : cross‑validation stratifiée, hold‑out test set
* **Métriques** : privilégier le rappel (recall) pour la classe MITM si l'objectif est de détecter toutes les attaques
* **Explicabilité** : feature importance (RandomForest) ou SHAP pour expliquer décisions

---

## 8. Déploiement (exemple d’utilisation)

```python
from joblib import load
clf = load('mitm_rf_model.pkl')
scaler = load('mitm_scaler.pkl')
X_new = extract_features_from_pcap('newcap.pcapng')  # même pipeline d'extraction
X_new_scaled = scaler.transform(X_new)
preds = clf.predict(X_new_scaled)
probs = clf.predict_proba(X_new_scaled)[:, 1]
```

Pour une architecture de surveillance continue : regrouper paquets par fenêtres temporelles (ex. 30s), puis appliquer extraction+prédiction par fenêtre.

---

## 9. Limitations & recommandations

* **Faux positifs** : proxys, NAT, load‑balancers peuvent ressembler à MITM.
* **Faux négatifs** : attaques très discrètes peut échapper aux features L2/L3.
* **Généralisation** : modèles entraînés sur un réseau A peuvent mal performer sur B — collecter données représentatives.
* **Vie privée** : anonymiser IPs et supprimer payloads sensibles avant partage.

---

## 10. Sécurité & éthique

* Obtenir autorisation avant capture.
* Anonymiser / pseudonymiser données avant de partager.
* Stocker captures de manière sécurisée.

---

## 11. Fichiers inclus dans le dépôt (exemple)

* `notebooks/mitm_detection_RF.ipynb` — notebook Colab : extraction → entraînement → test
* `scripts/extract_features.py` — script d'extraction pyshark/tshark → CSV
* `models/mitm_rf_model.pkl` — modèle sauvegardé (joblib)
* `models/mitm_scaler.pkl` — scaler sauvegardé
* `README.md` — ce fichier

---

## 12. Aller plus loin

* Ajouter une pipeline d'extraction PCAP automatique (pyshark + multiprocessing)
* Ajouter features de couche application (HTTP headers anomalies)
* Intégrer modèle dans une pipeline ELK / Grafana pour visualisation d'alertes
* Utiliser SHAP pour inspecter décisions pour chaque flux

---

## 13. Contact / Contributions

Contribue via PRs. Pour questions : ajoute un `issue` ou contacte l'auteur du dépôt.

---

*Généré automatiquement — tu peux me demander d'ajouter une section exemple `pyshark` complète, un script `extract_features.py` prêt à l'emploi, ou une version allégée pour Colab.*
