
import streamlit as st
import csv
import uuid
from datetime import datetime
import tempfile
from report_agent import generate_medical_report, save_report_to_pdf
from drugs_agent import run_conversation, extract_medicine_data, save_medicines_to_pdf, transcribe_audio_bytes, polish_output

CSV_LOG_FILE = "pdf_generation_log.csv"

def format_log_date(dt):
    """
    Format datetime to 'YYYY/MM/DD à H:MM' (24h)
    """
    return dt.strftime("%Y/%m/%d à %H:%M")

def log_pdf_generation(doctor_name, hospital, file_path, dt, pdf_type):
    """
    Log PDF generation event to CSV file.
    Args:
        doctor_name (str): Name of the doctor
        hospital (str): Hospital name
        file_path (str): PDF file path
        dt (datetime): datetime object
        pdf_type (str): 'Report' or 'Prescription'
    """
    entry_id = str(uuid.uuid4())
    file_name = file_path.split("\\")[-1] if "\\" in file_path else file_path.split("/")[-1]
    date_str = format_log_date(dt)
    row = [entry_id, doctor_name, hospital, file_name, date_str, pdf_type]
    header = ["ID", "Doctor Name", "Hospital", "File Name", "Date", "Type"]
    try:
        # Check if file exists and has header
        try:
            with open(CSV_LOG_FILE, "r", newline='', encoding='utf-8') as f:
                has_header = f.readline().startswith("ID,")
        except FileNotFoundError:
            has_header = False
        with open(CSV_LOG_FILE, "a", newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            if not has_header:
                writer.writerow(header)
            writer.writerow(row)
    except Exception as e:
        print(f"Error logging PDF generation: {e}")



st.set_page_config(page_title="IA Secrétaire Médical", page_icon="🏥", layout="centered")
st.title("🏥 IA Secrétaire Médical & 💊 Prescription Assistant")

# Global input fields for all tabs
with st.container():
    nom_complet = st.text_input("👤 Nom complet du docteur :", key="nom_complet_global")
    specialite = st.text_input("🏥 Spécialité médicale :", key="specialite_global")
    hopital = st.text_input("🏨 Hôpital désigné :", key="hopital_global")

tab1, tab2 = st.tabs(["📝 Compte Rendu Médical", "💊 Recherche Médicaments & Prescription"])


# -----------------------------------
# TAB 1 - MEDICAL REPORT
# -----------------------------------
with tab1:
    st.header("📄 Générer un compte rendu médical")
    st.write("Vous pouvez soit entrer la dictée médicale en texte, soit téléverser un fichier audio à transcrire.")


    # Use session state for transcript and polished text
    if "transcript" not in st.session_state:
        st.session_state.transcript = ""
    if "polished_text" not in st.session_state:
        st.session_state.polished_text = ""

    dictation = st.text_area("📢 Entrez la dictée médicale en français :", height=200, value="" if st.session_state.transcript == "" else st.session_state.transcript)

    audio_file = st.file_uploader("Ou téléversez un fichier audio (m4a, wav, mp3)", type=["m4a", "wav", "mp3"], key="audio_for_report")

    if audio_file is not None:
        st.audio(audio_file, format="audio/mpeg")
        if st.button("Transcrire l'audio pour le compte rendu", key="transcribe_audio_report"):
            with st.spinner("⏳ Transcription en cours..."):
                audio_bytes = audio_file.read()
                transcript = transcribe_audio_bytes(audio_bytes, audio_file.name)
            st.session_state.transcript = transcript
            st.success("✅ Transcription terminée")
            st.text_area("📝 Transcription utilisée pour le rapport :", value=st.session_state.transcript, height=200)

    # Only show 'corriger le texte' if transcript exists
    if st.session_state.transcript:
        if st.button("corriger le texte", key="polish_text_report"):
            if st.session_state.transcript.strip():
                with st.spinner("⏳ Correction du texte en cours..."):
                    polished_text = polish_output(st.session_state.transcript)
                st.session_state.polished_text = polished_text
                st.success("✅ Texte corrigé")
        # Show polished text area if available
        if st.session_state.polished_text:
            st.text_area("📝 Texte corrigé :", value=st.session_state.polished_text, height=200)

    # Generate report uses either dictation or transcript
    if st.button("Générer le compte rendu", key="report"):
        input_text = st.session_state.polished_text if st.session_state.polished_text else (st.session_state.transcript if st.session_state.transcript else dictation)
        if input_text.strip():
            with st.spinner("⏳ Génération du compte rendu médical..."):
                report_content = generate_medical_report(input_text,doctor=nom_complet, specialty=specialite, hospital=hopital)

            st.success("✅ Compte rendu généré")
            st.text_area("📝 Aperçu du rapport :", value=report_content, height=300)

            # Save as PDF automatically and offer download
            now_dt = datetime.now()
            pdf_filename = save_report_to_pdf(report_content, nom_complet=nom_complet, specialite=specialite, hopital=hopital)
            # Log PDF generation
            log_pdf_generation(
                doctor_name=nom_complet,
                hospital=hopital,
                file_path=pdf_filename,
                dt=now_dt,
                pdf_type="Report"
            )
            if pdf_filename:
                with open(pdf_filename, "rb") as f:
                    st.download_button(
                        label="📄 Télécharger le PDF",
                        data=f,
                        file_name=pdf_filename,
                        mime="application/pdf"
                    )
        else:
            st.warning("⚠️ Veuillez entrer une dictée médicale ou transcrire un audio.")


# -----------------------------------
# TAB 2 - MEDICINE LOOKUP & PRESCRIPTION
# -----------------------------------
with tab2:
    st.header("🔍 Recherche de médicaments et génération d'ordonnance")
    medicine_query = st.text_input("Entrez le nom ou une partie du nom du médicament :")

    if st.button("Rechercher le médicament", key="medicine"):
        if medicine_query.strip():
            with st.spinner("⏳ Recherche dans la base pharmaceutique..."):
                response = run_conversation(f"Find medicine: {medicine_query}")

            medicines_list = extract_medicine_data(response)

            if medicines_list:
                st.success(f"✅ {len(medicines_list)} médicament(s) trouvé(s)")
                for med in medicines_list:
                    st.write(f"**{med.get('name', 'Nom inconnu')}**")
                    if med.get("details") and med["details"] != "Not found":
                        st.caption(med["details"])
                    else:
                        st.caption("⚠️ Non trouvé dans la base")
                    if med.get("ID"):
                        st.text(f"ID: {med['ID']}")

                # Generate PDF
                now_dt = datetime.now()
                pdf_path = save_medicines_to_pdf(medicines_list, filename=f"Prescription_{now_dt.strftime('%Y%m%d_%H%M%S')}.pdf")
                # Log PDF generation
                log_pdf_generation(
                    doctor_name=nom_complet,
                    hospital=hopital,
                    file_path=pdf_path,
                    dt=now_dt,
                    pdf_type="Prescription"
                )
                if pdf_path:
                    with open(pdf_path, "rb") as f:
                        st.download_button(
                            label="📄 Télécharger l'ordonnance PDF",
                            data=f,
                            file_name=pdf_path,
                            mime="application/pdf"
                        )
            else:
                st.warning("❌ Aucun médicament trouvé ou format de réponse incorrect.")
        else:
            st.warning("⚠️ Veuillez entrer un nom de médicament.")


