from flask import Flask, request, jsonify
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split
import io
import base64
import difflib
import os

from update_data_with_feedback import merge_feedback
merge_feedback()

app = Flask(__name__)

from flask_cors import CORS

app = Flask(__name__)
CORS(app) 

# === Chargement des données et entraînement du modèle ===
df = pd.read_csv("data_encoded_fixed.csv")
X = df.drop(columns=["Disease"] + [col for col in df.columns if df[col].dtype != "int64"], errors="ignore")
y = df["Disease"]
X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)

model = RandomForestClassifier(n_estimators=100, class_weight='balanced', random_state=42)
model.fit(X_train, y_train)

# === Fonction de prédiction ===
def predict_disease(symptoms_list, top_n=3):
    input_data = {symptom: 0 for symptom in X.columns}
    unrecognized = []
    suggestions = {}

    for symptom in symptoms_list:
        if symptom in input_data:
            input_data[symptom] = 1
        else:
            unrecognized.append(symptom)
            close_matches = difflib.get_close_matches(symptom, X.columns, n=5, cutoff=0.6)
            if close_matches:
                suggestions[symptom] = close_matches

    recognized_symptoms = [s for s in symptoms_list if s in X.columns]
    n_symptoms = len(recognized_symptoms)

    symptom_scores = {}
    for disease in df["Disease"].unique():
        disease_df = df[df["Disease"] == disease]
        avg_symptoms = disease_df[X.columns].mean()
        raw_score = sum([avg_symptoms.get(symptom, 0) for symptom in recognized_symptoms])
        normalized_score = raw_score / n_symptoms if n_symptoms > 0 else 0
        symptom_scores[disease] = normalized_score

    top_symptom_matches = sorted(symptom_scores.items(), key=lambda x: x[1], reverse=True)[:top_n]

    input_df = pd.DataFrame([input_data])
    pred_probas = model.predict_proba(input_df)[0]
    class_names = model.classes_
    top_model_idx = pred_probas.argmax()
    model_prediction = class_names[top_model_idx]
    model_confidence = pred_probas[top_model_idx]

    feature_importances = model.feature_importances_
    symptom_importance = {
        symptom: feature_importances[X.columns.get_loc(symptom)]
        for symptom in recognized_symptoms
    }
    sorted_symptom_impact = sorted(symptom_importance.items(), key=lambda x: x[1], reverse=True)
    most_influential_symptom = sorted_symptom_impact[0][0] if sorted_symptom_impact else None

    combined_scores = {}
    for disease in df["Disease"].unique():
        model_score = pred_probas[class_names.tolist().index(disease)]
        symptom_score = symptom_scores[disease]
        combined_score = 0.6 * model_score + 0.4 * symptom_score
        combined_scores[disease] = combined_score

    top_combined = sorted(combined_scores.items(), key=lambda x: x[1], reverse=True)[:top_n]
    
    precaution_cols = [col for col in df.columns if col.startswith("Precaution")]
    precautions = []
    try:
        predicted_row = df[df["Disease"] == model_prediction].iloc[0]
        precautions = [predicted_row[col] for col in precaution_cols if pd.notna(predicted_row[col])]
    except Exception as e:
        print(f"⚠️ Erreur lors de la récupération des précautions : {e}")

    return {
        "input_symptoms": symptoms_list,
        "recognized_symptoms": recognized_symptoms,
        "unrecognized_symptoms": unrecognized,
        "suggestions": suggestions,
        "top_symptom_matches": top_symptom_matches,
        "model_prediction": model_prediction,
        "model_confidence": model_confidence,
        "influential_symptom": most_influential_symptom,
        "top_combined_prediction": top_combined,
        "precautions": precautions
    }

# === Route pour la prédiction ===
@app.route('/predict', methods=['POST'])
def predict():
    data = request.get_json()
    symptoms = data.get("symptoms", [])
    result = predict_disease(symptoms)
    return jsonify(result)

# === Route pour afficher l'importance des symptômes ===
@app.route("/plot", methods=["POST"])
def plot_importances():
    data = request.get_json()
    mode = data.get("mode", "top")
    top_n = int(data.get("top_n", 20))
    min_importance = float(data.get("min_importance", 0.01))

    importances = model.feature_importances_
    features = X.columns
    sorted_indices = importances.argsort()[::-1]

    if mode == "top":
        indices_to_plot = sorted_indices[:top_n]
        title = f"Top {top_n} symptômes les plus importants"
        figsize = (12, 6)
        rotation = 45
        fontsize = 10

    elif mode == "full":
        indices_to_plot = sorted_indices
        title = "Importance de tous les symptômes"
        figsize = (max(15, len(features) * 0.3), 10)
        rotation = 90
        fontsize = 8

    elif mode == "filtered":
        indices_to_plot = [i for i in sorted_indices if importances[i] >= min_importance]
        title = f"Symptômes avec importance ≥ {min_importance}"
        figsize = (max(12, len(indices_to_plot) * 0.4), 6)
        rotation = 45
        fontsize = 9

    else:
        return jsonify({"error": "Mode invalide"}), 400

    plt.figure(figsize=figsize)
    plt.title(title, fontsize=14)
    plt.bar(range(len(indices_to_plot)), [importances[i] for i in indices_to_plot], color="#1f77b4")
    plt.xticks(
        range(len(indices_to_plot)),
        [features[i] for i in indices_to_plot],
        rotation=rotation,
        ha="right" if rotation < 90 else "center",
        fontsize=fontsize
    )
    plt.tight_layout()
    plt.ylabel("Importance", fontsize=12)
    plt.grid(axis="y", linestyle="--", alpha=0.5)

    buf = io.BytesIO()
    plt.savefig(buf, format="png")
    buf.seek(0)
    plt.close()

    img_base64 = base64.b64encode(buf.getvalue()).decode("utf-8")
    return jsonify({"image": img_base64})

# === Route pour afficher l'importance des maladies ===
@app.route("/plot_disease_importance", methods=["POST"])
def plot_disease_importance():
    data = request.get_json()
    mode = data.get("mode", "top")
    top_n = int(data.get("top_n", 10))
    min_avg_score = float(data.get("min_avg_score", 0.06))

    disease_scores = {}

    for disease in df["Disease"].unique():
        disease_df = df[df["Disease"] == disease]
        avg_score = disease_df[X.columns].mean().mean()
        disease_scores[disease] = avg_score

    sorted_scores = sorted(disease_scores.items(), key=lambda x: x[1], reverse=True)

    if mode == "top":
        scores_to_plot = sorted_scores[:top_n]
        title = f"Top {top_n} maladies par activation moyenne des symptômes"
    elif mode == "full":
        scores_to_plot = sorted_scores
        title = "Activation moyenne des symptômes pour toutes les maladies"
    elif mode == "filtered":
        scores_to_plot = [(d, s) for d, s in sorted_scores if s >= min_avg_score]
        title = f"Maladies avec activation moyenne ≥ {min_avg_score}"
    else:
        return jsonify({"error": "Mode invalide"}), 400

    plt.figure(figsize=(max(12, len(scores_to_plot) * 0.4), 6))
    plt.title(title)
    plt.bar([x[0] for x in scores_to_plot], [x[1] for x in scores_to_plot], color="#ff7f0e")
    plt.xticks(rotation=45, ha="right")
    plt.ylabel("Score moyen des symptômes")
    plt.tight_layout()

    buf = io.BytesIO()
    plt.savefig(buf, format="png")
    buf.seek(0)
    plt.close()

    img_base64 = base64.b64encode(buf.getvalue()).decode("utf-8")
    return jsonify({"image": img_base64})

# === Route pour afficher les précautions ===
@app.route('/feedback', methods=['POST'])
def feedback():
    data = request.get_json()
    symptoms = data.get("symptoms", [])
    is_correct = data.get("isCorrect", True)
    correct_diagnosis = data.get("correctDiagnosis", None)

    # Créer les données de feedback avec uniquement les symptômes
    input_data = {symptom: 1 if symptom in symptoms else 0 for symptom in X.columns}

    feedback_row = input_data.copy()
    feedback_row["is_correct"] = is_correct
    feedback_row["correct_diagnosis"] = correct_diagnosis if not is_correct else None

    # Créer un DataFrame sans précautions
    feedback_df = pd.DataFrame([feedback_row])

    file_exists = os.path.isfile("medical_feedback.csv")
    feedback_df.to_csv("medical_feedback.csv", mode="a", index=False, header=not file_exists)

    return jsonify({"message": "Feedback enregistré avec succès ✅"})


# === Routes pour les symptômes et maladies ===
@app.route("/symptoms", methods=["GET"])
def get_symptoms():
    return jsonify(sorted(X.columns.tolist()))

@app.route("/diseases", methods=["GET"])
def get_diseases():
    return jsonify(sorted(df["Disease"].unique().tolist()))

if __name__ == '__main__':
    app.run(debug=True)