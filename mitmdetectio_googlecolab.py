
from google.colab import drive
drive.mount('/content/drive')

# ⚠️ Change le chemin en fonction de l'endroit où tu as mis les fichiers
DATASET_PATH = "/content/drive/MyDrive/mitmIAtraining/ARP_MitM_dataset.csv"
LABELS_PATH = "/content/drive/MyDrive/mitmIAtraining/ARP_MitM_labels.csv"
PCAP_PATH = "/content/drive/MyDrive/mitmIAtraining/ARP_MitM_pcap.pcapng"
!pip install scikit-learn matplotlib seaborn pandas pyshark scapy

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score, confusion_matrix, classification_report
#Chargement du dataset
# Charger les features et labels
X = pd.read_csv(DATASET_PATH)
y = pd.read_csv(LABELS_PATH)

print("Dimensions X:", X.shape)
print("Dimensions y:", y.shape)
print("Exemple features:\n", X.head())
print("Exemple labels:\n", y.head())
#pretraitement des donnees
# Vérification des valeurs manquantes
print("Valeurs manquantes:", X.isna().sum().sum())

# Normalisation (important pour certains modèles)
scaler = StandardScaler()
X_scaled = scaler.fit_transform(X)

# Conversion des labels en vecteur simple
y = y.values.ravel()
# Charger uniquement la colonne des labels "x"
y = pd.read_csv(LABELS_PATH, usecols=["x"])
y = y.values.ravel()  # conversion en vecteur

print("Shape y:", y.shape)
print("Valeurs uniques:", np.unique(y))
print("Répartition:\n", pd.Series(y).value_counts())
# Forcer y à avoir la même longueur que X
if len(y) > len(X):
    y = y[:len(X)]
elif len(y) < len(X):
    X = X.iloc[:len(y), :]

print("Nouvelle Shape X:", X.shape)
print("Nouvelle Shape y:", y.shape)
from sklearn.model_selection import train_test_split
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score, confusion_matrix, classification_report
import seaborn as sns
import matplotlib.pyplot as plt

X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.3, random_state=42, stratify=y
)

clf = RandomForestClassifier(n_estimators=100, random_state=42)
clf.fit(X_train, y_train)

y_pred = clf.predict(X_test)

print("Accuracy:", accuracy_score(y_test, y_pred))
print("\nClassification Report:\n", classification_report(y_test, y_pred))

cm = confusion_matrix(y_test, y_pred)
sns.heatmap(cm, annot=True, fmt="d", cmap="Blues",
            xticklabels=["Normal", "MITM"],
            yticklabels=["Normal", "MITM"])
plt.xlabel("Prédit")
plt.ylabel("Réel")
plt.show()

import joblib
joblib.dump(clf, "/content/drive/MyDrive/mitm_rf_model.pkl")
joblib.dump(scaler, "/content/drive/MyDrive/mitm_scaler.pkl")

# ---------------------------
# Test aléatoire sur N échantillons
# ---------------------------
sample_size = 300          # <- mets 200 ou 300
stratified = False         # <- True pour garder  la proportion classes (stratified sampling)
random_state = 42

import numpy as np
import pandas as pd
from sklearn.metrics import accuracy_score, confusion_matrix, classification_report
import matplotlib.pyplot as plt
import seaborn as sns

# 1) Préparer X_df (DataFrame) et y_series (Series) robustement
if isinstance(X, np.ndarray):
    X_df = pd.DataFrame(X.copy())
else:
    X_df = X.copy()

# y peut être numpy array ou Series
if isinstance(y, (np.ndarray, list)):
    y_series = pd.Series(y).reset_index(drop=True)
else:
    y_series = y.reset_index(drop=True)

# S'assurer même longueur (on tronque si besoin)
min_len = min(len(X_df), len(y_series))
if len(X_df) != len(y_series):
    X_df = X_df.iloc[:min_len, :].reset_index(drop=True)
    y_series = y_series.iloc[:min_len].reset_index(drop=True)

print(f"[info] dataset size used = {len(X_df)} (features), {len(y_series)} (labels)")

# 2) Sélection aléatoire des indices
if stratified:
    from sklearn.model_selection import StratifiedShuffleSplit
    sss = StratifiedShuffleSplit(n_splits=1, test_size=sample_size, random_state=random_state)
    for _, idx in sss.split(X_df, y_series):
        sample_idx = idx
else:
    sample_idx = X_df.sample(n=sample_size, random_state=random_state).index.values

# 3) Extraire le sous-ensemble
sample_X = X_df.loc[sample_idx].reset_index(drop=True)
sample_y = y_series.loc[sample_idx].reset_index(drop=True)

# 4) Appliquer le scaler (utiliser le scaler entraîné)
sample_X_scaled = scaler.transform(sample_X)

# 5) Prédictions et probabilités
preds = clf.predict(sample_X_scaled)
probs = clf.predict_proba(sample_X_scaled)[:,1] if hasattr(clf, "predict_proba") else None

# 6) Rassembler résultats
results = pd.DataFrame({
    "index_orig": sample_idx,
    "true_label": sample_y.values,
    "pred_label": preds
})
if probs is not None:
    results["prob_mitm"] = probs

# lisible
results["pred_txt"] = results["pred_label"].map({0:"Normal ✅", 1:"MITM ⚠️"})
results["true_txt"] = results["true_label"].map({0:"Normal", 1:"MITM"})

# 7) Résumé et métriques
acc = accuracy_score(results["true_label"], results["pred_label"])
print(f"\n=== Résumé sample (N={len(results)}) ===")
print(f"Accuracy sur l'échantillon : {acc:.4f}\n")
print("Distribution des prédictions :")
print(results["pred_txt"].value_counts())
print("\nDistribution des vraies étiquettes :")
print(results["true_txt"].value_counts())

print("\nClassification report (sur l'échantillon) :\n")
print(classification_report(results["true_label"], results["pred_label"], target_names=["Normal","MITM"]))

# Matrice de confusion
cm = confusion_matrix(results["true_label"], results["pred_label"])
plt.figure(figsize=(4,3))
sns.heatmap(cm, annot=True, fmt="d", cmap="Blues",
            xticklabels=["Normal","MITM"], yticklabels=["Normal","MITM"])
plt.xlabel("Prédit")
plt.ylabel("Réel")
plt.title("Matrice de confusion (échantillon)")
plt.show()

# 8) Affichage détaillé
pd.set_option("display.max_rows", 10)
print("\nTop 10 d'échantillons classés MITM par probabilité (si dispo) :")
if probs is not None:
    display(results.sort_values("prob_mitm", ascending=False).head(10))
else:
    print("Pas de probabilités disponibles (predict_proba non supporté).")

# 9) Exemples mal classés
mis = results[results["true_label"] != results["pred_label"]]
print(f"\nNombre d'exemples mal classés dans l'échantillon: {len(mis)}")
if len(mis) > 0:
    display(mis.head(10))
else:
    print("Aucun mal classé dans cet échantillon.")

# 10) Option : afficher quelques prédictions individuelles
print("\nExemples (index_orig, vrai, prédit, prob_mitm si dispo):")
for _, r in results.head(15).iterrows():
    if probs is not None:
        print(f"{int(r['index_orig'])}: vrai={r['true_txt']} -> prédit={r['pred_txt']} (p_mitm={r['prob_mitm']:.3f})")
    else:
        print(f"{int(r['index_orig'])}: vrai={r['true_txt']} -> prédit={r['pred_txt']}")