import os
import json
from groq import Groq
from datetime import datetime
from prompt import medical_secretary_system
from dotenv import load_dotenv

# ReportLab imports for PDF generation
from reportlab.lib.pagesizes import A4
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import cm
from reportlab.lib.colors import blue, darkblue
from reportlab.lib.enums import TA_CENTER, TA_LEFT


# Load environment variables
load_dotenv()

# Initialize Groq client
client = Groq(api_key=os.getenv("GROQ_API_KEY"))




# Initialize conversation


def generate_medical_report(dictation, doctor, specialty, hospital):
    MODEL = "llama-3.3-70b-versatile"

    messages = [
    {
        "role": "system",
        "content": medical_secretary_system.format(doctor=doctor, specialty=specialty, hospital=hospital, date=datetime.now().strftime("%d/%m/%Y"))
    },

    {
        "role": "user", "content":f"""
        Génère un compte rendu médical structuré en français à partir de la dictée suivante:
        {dictation}
        """
        }
    ]
    
    try:
        response = client.chat.completions.create(
            model=MODEL,
            messages=messages,
            stream=False,
            max_tokens=4096,
            temperature=0.2
        )
        
        assistant_response = response.choices[0].message.content
        messages.append({"role": "assistant", "content": assistant_response})
        
        return assistant_response
        
    except Exception as e:
        error_msg = f"Erreur lors de la génération du compte rendu: {str(e)}"
        print(error_msg)
        return error_msg


def save_report_to_pdf(report_content, nom_complet=None, specialite=None, hopital=None):
    try:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"rapport_medical_{nom_complet.replace(' ', '_')}_{timestamp}.pdf"

        doc = SimpleDocTemplate(
            filename,
            pagesize=A4,
            rightMargin=1.5*cm,
            leftMargin=1.5*cm,
            topMargin=1.5*cm,
            bottomMargin=1.5*cm
        )

        styles = getSampleStyleSheet()

        main_title_style = ParagraphStyle(
            'MainTitle',
            parent=styles['Heading1'],
            fontSize=14,
            spaceAfter=8,
            alignment=TA_CENTER,
            textColor=darkblue,
            fontName='Helvetica-Bold'
        )

        section_style = ParagraphStyle(
            'SectionHeader',
            parent=styles['Heading2'],
            fontSize=10,
            spaceAfter=3,
            spaceBefore=6,
            textColor=blue,
            fontName='Helvetica-Bold'
        )

        body_style = ParagraphStyle(
            'Body',
            parent=styles['Normal'],
            fontSize=9,
            spaceAfter=2,
            leftIndent=15,
            fontName='Helvetica'
        )

        info_style = ParagraphStyle(
            'InfoStyle',
            parent=styles['Normal'],
            fontSize=9,
            spaceAfter=1,
            leftIndent=20,
            fontName='Helvetica'
        )

        footer_style = ParagraphStyle(
            'Footer',
            parent=styles['Normal'],
            fontSize=8,
            alignment=TA_CENTER,
            fontName='Helvetica'
        )

        story = []
        # Add styled header for nom_complet, specialite, hopital
        nom_complet_display = nom_complet if nom_complet else "Nom non spécifié"
        specialite_display = specialite if specialite else "Spécialité non spécifiée"
        hopital_display = hopital if hopital else "Hôpital non spécifié"
        header_style = ParagraphStyle(
            'Header', parent=styles['Normal'], fontSize=12, spaceAfter=4,
            alignment=TA_LEFT, fontName='Helvetica-Bold', textColor=darkblue)
        subheader_style = ParagraphStyle(
            'SubHeader', parent=styles['Normal'], fontSize=11, spaceAfter=2,
            alignment=TA_LEFT, fontName='Helvetica-Oblique', textColor=blue)
        story.append(Paragraph(f"<b>Docteur:</b> {nom_complet_display}", header_style))
        story.append(Paragraph(f"<b>Spécialité:</b> <i>{specialite_display}</i>", subheader_style))
        story.append(Paragraph(f"<b>Établissement:</b> <i>{hopital_display}</i>", subheader_style))
        story.append(Spacer(1, 10))

        lines = report_content.split('\n')
        for line in lines:
            line = line.strip()
            if not line:
                story.append(Spacer(1, 2))
                continue
            if line.startswith('COMPTE RENDU'):
                story.append(Paragraph(line, main_title_style))
            elif (line.isupper() and len(line) < 50) or any(header in line.upper() for header in [
                'INFORMATIONS PATIENT', 'DÉTAILS DE L\'EXAMEN', 'MÉDECIN PRESCRIPTEUR',
                'INDICATION CLINIQUE', 'PROTOCOLE TECHNIQUE', 'OBSERVATIONS',
                'INTERPRÉTATION ET CONCLUSION'
            ]):
                story.append(Paragraph(line, section_style))
            elif 'Dr Adam El Amrani' in line or 'Wizard King' in line:
                story.append(Spacer(1, 4))
                story.append(Paragraph("─" * 60, footer_style))
                story.append(Paragraph(line, footer_style))
            elif 'Rapport établi le' in line or 'Date :' in line:
                story.append(Paragraph(line, footer_style))
            elif line.startswith(('    ', '\t')) or ':' in line:
                story.append(Paragraph(line.strip(), info_style))
            else:
                story.append(Paragraph(line, body_style))
        doc.build(story)
        print(f"📄 Rapport PDF sauvegardé: {filename}")
        return filename

    except Exception as e:
        print(f"Erreur lors de la sauvegarde PDF: {str(e)}")
        return None


def main():
    print("🏥 Secrétaire Médical IA")
    print("📝 Transformation de dictées en comptes rendus médicaux")
    print("🤖 Basé sur Llama-3.3-70B Versatile")
    print("=" * 60)
    
    last_report = ""
    
    while True:
        try:
            print("\n📢 Dictée médicale:")
            print("(Tapez votre dictée, puis appuyez sur Entrée deux fois)")
            
            dictation_lines = []
            while True:
                line = input()
                
                if line.lower() in ["/exit", "exit", "quit"]:
                    print("👋 Au revoir!")
                    return
                elif line.lower() in ["/clear", "clear"]:
                    global messages
                    messages = [{"role": "system", "content": medical_secretary_system}]
                    print("🧹 Historique effacé!")
                    break
                elif line.lower() in ["/save", "save"]:
                    if last_report:
                        report_name = input("Nom du fichier (optionnel): ").strip() or "CompteRendu"
                        save_report_to_pdf(last_report, report_name)
                    else:
                        print("❌ Aucun compte rendu à sauvegarder")
                    break
                
                if line.strip() == "":
                    if dictation_lines:
                        break
                    else:
                        continue
                
                dictation_lines.append(line)
            
            if not dictation_lines:
                continue
                
            dictation = "\n".join(dictation_lines)
            if not dictation.strip():
                continue
            
            print("\n⏳ Génération du compte rendu médical...")
            response = generate_medical_report(dictation)
            
            print("\n" + "="*70)
            print("COMPTE RENDU MÉDICAL GÉNÉRÉ")
            print("="*70)
            print(response)
            print("="*70)
            
            last_report = response
            
        except KeyboardInterrupt:
            print("\n👋 Au revoir!")
            break
        except Exception as e:
            print(f"❌ Une erreur s'est produite: {e}")


if __name__ == "__main__":
    main()
