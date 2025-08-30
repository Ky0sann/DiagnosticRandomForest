/* Fonction pour envoyer les symptômes au serveur Flask et afficher les résultats */
async function sendSymptoms() {
    const input = document.getElementById('symptomsInput').value;
    const symptoms = input.split(',').map(s => s.trim());
  
    const res = await fetch('http://localhost:5000/predict', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ symptoms })
    });
  
    const data = await res.json();
    const resDiv = document.getElementById('results');
    resDiv.innerHTML = `
    <h2>Résultats</h2>
    <p><strong>Symptômes reconnus :</strong> ${data.recognized_symptoms.join(', ')}</p>
    <p><strong>Symptômes non reconnus :</strong> ${data.unrecognized_symptoms.join(', ') || 'Aucun 🚀'}</p>
    `;

    if (data.suggestions && Object.keys(data.suggestions).length > 0) {
        resDiv.innerHTML += `
        <p><strong>Suggestions :</strong></p>
        <ul>
            ${Object.entries(data.suggestions).map(([wrong, suggestionList]) =>
            `<li>"${wrong}" → ${[suggestionList].flat().map(s => `<strong>${s}</strong>`).join(', ')}</li>`
            ).join('')}
        </ul>
        `;
    } 
  

    resDiv.innerHTML += `
    <p><strong>Prédiction du modèle :</strong> ${data.model_prediction} (${(data.model_confidence * 100).toFixed(1)}%)</p>
    <p><strong>Symptôme influent :</strong> ${data.influential_symptom || 'Non déterminé'}</p>

    <h3>📋 Précautions recommandées</h3>
    <ul>
      ${(data.precautions || []).map(p => `<li>${p}</li>`).join('') || '<li>Aucune précaution disponible.</li>'}
    </ul>
    
    <h3>📊 Correspondance symptomatique</h3>
    <ul>${data.top_symptom_matches.map(d => `<li>${d[0]} (${(d[1] * 100).toFixed(1)}%)</li>`).join('')}</ul>

    <h3>🌟 Prédiction combinée</h3>
    <ul>${data.top_combined_prediction.map(d => `<li>${d[0]} (${(d[1] * 100).toFixed(1)}%)</li>`).join('')}</ul>
    `;

    document.getElementById('doctorFeedback').style.display = 'block';

}
  
/* Fonction pour charger le graphique d'importance des symptômes */
  async function loadPlot(mode) {
    const res = await fetch('http://localhost:5000/plot', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        mode: mode,
        top_n: 20,
        min_importance: 0.01
      })
    });
  
    const data = await res.json();
    const img = document.getElementById('plotImage');
    const downloadBtn = document.getElementById('downloadBtn');
  
    const imageData = `data:image/png;base64,${data.image}`;
    img.src = imageData;
    img.style.display = 'block';
  
    const filename = `graphique_${mode}.png`;
    downloadBtn.href = imageData;
    downloadBtn.download = filename;
    downloadBtn.style.display = 'inline-block';
  }

  /* Fonction pour charger le graphique d'importance des maladies */
  async function loadDiseasePlot(mode) {
    const res = await fetch('http://localhost:5000/plot_disease_importance', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        mode: mode,
        top_n: 20,
        min_avg_score: 0.06
      })
    });
  
    const data = await res.json();
    const img = document.getElementById('diseasePlotImage');
    const downloadBtn = document.getElementById('diseaseDownloadBtn');
  
    const imageData = `data:image/png;base64,${data.image}`;
    img.src = imageData;
    img.style.display = 'block';
  
    const filename = `graphique_maladies_${mode}.png`;
    downloadBtn.href = imageData;
    downloadBtn.download = filename;
    downloadBtn.style.display = 'inline-block';
  }
  
  /* Fonction pour afficher le champ de saisie du diagnostic correct */
  function toggleCorrectionInput() {
    document.getElementById('correctionInput').style.display = 'block';
  }
  
  /* Fonction pour envoyer le retour du médecin au serveur Flask */
  async function sendDoctorFeedback(isCorrect) {
    const input = document.getElementById('symptomsInput').value;
    const symptoms = input.split(',').map(s => s.trim());
    const correctDiagnosis = isCorrect ? null : document.getElementById('correctDiagnosis').value.trim();
  
    if (!isCorrect && (!correctDiagnosis || correctDiagnosis.length === 0)) {
      alert("Veuillez entrer un diagnostic correct.");
      return;
    }
  
    await fetch('http://localhost:5000/feedback', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ symptoms, isCorrect, correctDiagnosis })
    });
  
    alert("✅ Merci pour votre retour !");
  }

  /* Fonction pour charger les informations sur les symptômes et les maladies supportés */
  async function loadSupportedInfo() {
    const symptomRes = await fetch("http://localhost:5000/symptoms");
    const diseaseRes = await fetch("http://localhost:5000/diseases");
  
    const symptoms = await symptomRes.json();
    const diseases = await diseaseRes.json();
  
    const symptomList = document.getElementById("symptomList");
    const diseaseList = document.getElementById("diseaseList");
  
    symptomList.innerHTML = symptoms.map(s => `<li>${s}</li>`).join('');
    diseaseList.innerHTML = diseases.map(d => `<li>${d}</li>`).join('');
  
    document.getElementById("supportedInfo").style.display = "block";
  }

  /* Fonction pour vérifier l'état du backend */
  async function checkBackendStatus() {
    try {
      const res = await fetch('http://localhost:5000/symptoms');
      if (!res.ok) throw new Error("Erreur de réponse");
    } catch (err) {
      const container = document.querySelector(".container");
      const warning = document.createElement("div");
      warning.style.background = "#ffdddd";
      warning.style.border = "1px solid #ff5c5c";
      warning.style.color = "#a94442";
      warning.style.padding = "15px";
      warning.style.borderRadius = "6px";
      warning.style.marginBottom = "20px";
      warning.innerHTML = `
        ⚠️ <strong>Le serveur de diagnostic n'est pas accessible</strong><br>
        Veuillez lancer app.py pour que l'application fonctionne.
      `;
      container.prepend(warning);
    }
  }
  
  