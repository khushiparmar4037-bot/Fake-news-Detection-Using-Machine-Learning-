import pandas as pd
import pickle

from sklearn.model_selection import train_test_split, StratifiedKFold, cross_val_score
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score

# ---------------- LOAD DATA ----------------
fake = pd.read_csv("Fake.csv")
real = pd.read_csv("True.csv")

# ---------------- LABELS ----------------
fake["label"] = 0
real["label"] = 1

# ---------------- COMBINE ----------------
df = pd.concat([fake, real], ignore_index=True)

# ---------------- CLEAN ----------------
df = df[["title", "text", "label"]]
df = df.dropna()
df = df.drop_duplicates(subset="text")

# combine title + text
df["content"] = df["title"] + " " + df["text"]

# shuffle
df = df.sample(frac=1, random_state=42).reset_index(drop=True)

# ---------------- CHECK BALANCE ----------------
print("Label Count:\n", df["label"].value_counts())

# ---------------- FEATURES ----------------
X = df["content"]
y = df["label"]

# ---------------- TF-IDF ----------------
vectorizer = TfidfVectorizer(
    stop_words="english",
    max_features=8000,
    ngram_range=(1,2)
)

X_vec = vectorizer.fit_transform(X)

# ---------------- SPLIT (IMPORTANT FIX) ----------------
X_train, X_test, y_train, y_test = train_test_split(
    X_vec,
    y,
    test_size=0.2,
    random_state=42,
    stratify=y
)

# ---------------- MODEL ----------------
model = LogisticRegression(
    max_iter=1000,
    C=1.0
)

# ---------------- TRAIN ----------------
model.fit(X_train, y_train)

# ---------------- PREDICT ----------------
pred = model.predict(X_test)

acc = accuracy_score(y_test, pred)

print("🔥 Accuracy:", round(acc * 100, 2), "%")

# ---------------- CROSS VALIDATION ----------------
cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
scores = cross_val_score(model, X_vec, y, cv=cv, scoring="accuracy")

print("🔥 CV Accuracy:", round(scores.mean() * 100, 2), "%")

# ---------------- SAVE MODEL ----------------
pickle.dump(model, open("model.pkl", "wb"))
pickle.dump(vectorizer, open("vectorizer.pkl", "wb"))

print("✅ Model Saved Successfully (FIXED & STABLE)")