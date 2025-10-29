import os
import time
import json
from groq import Groq
from prompt import agent_system
from datetime import datetime
from memory_tools import recall_memories  
from dotenv import load_dotenv
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import letter, A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from reportlab.lib.units import inch
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT
from textwrap import wrap
import re



def extract_medicine_data(response_str):
    """
    Extract structured medicine data from LLM response.
    Returns list of medicine dictionaries with ID, name, and details.
    
    Args:
        response_str: Can be JSON string or already parsed dict
        
    Returns:
        list: List of medicine dictionaries [{"ID": "...", "name": "...", "details": "..."}, ...]
    """
    try:
        # Handle already parsed dictionary
        if isinstance(response_str, dict):
            data = response_str
        else:
            # Try direct JSON parsing first
            try:
                data = json.loads(response_str)
            except json.JSONDecodeError:
                # If direct parsing fails, extract JSON from messy text
                json_match = re.search(r'\{.*"results".*\}', response_str, re.DOTALL)
                if json_match:
                    json_str = json_match.group()
                    data = json.loads(json_str)
                else:
                    print("❌ No valid JSON found in response")
                    return []
        
        # Extract and return the results list
        results = data.get("results", [])
        print(f"✅ Extracted {len(results)} medicine(s) from response")
        return results
        
    except Exception as e:
        print(f"❌ Error extracting medicine data: {e}")
        print(f"❌ Response content: {response_str[:200]}...")
        return []


def save_medicines_to_pdf(medicines_list, filename="prescription.pdf", doctor=None, specialty=None, hospital=None):
    """
    Save medicine list as a professional medical prescription PDF.
    
    Args:
        medicines_list (list): List of medicine dictionaries with ID, name, details
        filename (str): Name of the PDF file
    
    Returns:
        str: Path to the created PDF file or None if failed
    """
    if not medicines_list:
        print("❌ No medicines to save to PDF")
        return None
    try:
        doc = SimpleDocTemplate(filename, pagesize=A4,
                              rightMargin=40, leftMargin=40,
                              topMargin=40, bottomMargin=40)
        styles = getSampleStyleSheet()
        # Custom styles
        title_style = ParagraphStyle(
            'CustomTitle', parent=styles['Heading1'], fontSize=20, spaceAfter=20,
            alignment=TA_CENTER, textColor=colors.HexColor('#1a237e'), fontName='Helvetica-Bold')
        doctor_style = ParagraphStyle(
            'DoctorHeader', parent=styles['Normal'], fontSize=14, spaceAfter=2,
            alignment=TA_LEFT, fontName='Helvetica-Bold', textColor=colors.HexColor('#1565c0'))
        specialty_style = ParagraphStyle(
            'SpecialtyHeader', parent=styles['Normal'], fontSize=12, spaceAfter=2,
            alignment=TA_LEFT, fontName='Helvetica-Oblique', textColor=colors.HexColor('#263238'))
        hospital_style = ParagraphStyle(
            'HospitalHeader', parent=styles['Normal'], fontSize=12, spaceAfter=8,
            alignment=TA_LEFT, fontName='Helvetica-Oblique', textColor=colors.HexColor('#263238'))
        section_header_style = ParagraphStyle(
            'SectionHeader', parent=styles['Heading2'], fontSize=15, spaceAfter=10,
            alignment=TA_LEFT, textColor=colors.HexColor('#283593'), fontName='Helvetica-Bold')
        prescription_style = ParagraphStyle(
            'PrescriptionText', parent=styles['Normal'], fontSize=12, spaceAfter=8,
            leftIndent=20, fontName='Helvetica')
        instructions_style = ParagraphStyle(
            'Instructions', parent=styles['Normal'], fontSize=12, spaceAfter=5,
            leftIndent=20, fontName='Helvetica-Oblique', textColor=colors.HexColor('#37474f'))
        signature_style = ParagraphStyle(
            'Signature', parent=styles['Normal'], fontSize=11, alignment=TA_RIGHT,
            spaceAfter=10, fontName='Helvetica-Bold', textColor=colors.HexColor('#1a237e'))
        validity_style = ParagraphStyle(
            'Validity', parent=styles['Italic'], fontSize=10, alignment=TA_CENTER,
            textColor=colors.HexColor('#616161'))

        story = []
        # Title
        story.append(Paragraph("<b>ORDONNANCE MÉDICALE</b>", title_style))
        story.append(Spacer(1, 8))
        # Doctor, specialty, and hospital info block
        doctor_display = doctor if doctor else "Dr. Adam El Amrani"
        specialty_display = specialty if specialty else "Spécialité non spécifiée"
        hospital_display = hospital if hospital else "Hôpital non spécifié"
        story.append(Paragraph(f"<b>Docteur:</b> {doctor_display}", doctor_style))
        story.append(Paragraph(f"<b>Spécialité:</b> <i>{specialty_display}</i>", specialty_style))
        story.append(Paragraph(f"<b>Établissement:</b> <i>{hospital_display}</i>", hospital_style))
        story.append(Spacer(1, 8))
        current_date = datetime.now().strftime("%d/%m/%Y")
        story.append(Paragraph(f"<b>Date:</b> {current_date}", styles['Normal']))
        story.append(Spacer(1, 12))
        # Prescription section
        story.append(Paragraph("<u>PRESCRIPTION</u>", section_header_style))
        story.append(Spacer(1, 6))
        for i, medicine in enumerate(medicines_list, 1):
            medicine_name = medicine.get("name", "Medicine name not available")
            medicine_details = medicine.get("details", "")
            if medicine_details and medicine_details != "Not found":
                prescription_text = f"<b>{i}. {medicine_name}</b> - <i>{medicine_details}</i>"
            else:
                prescription_text = f"<b>{i}. {medicine_name}</b>"
            story.append(Paragraph(prescription_text, prescription_style))
        story.append(Spacer(1, 14))
        # Instructions section
        story.append(Paragraph("<u>Instructions</u>:", section_header_style))
        story.append(Paragraph("• Respecter la posologie indiquée", instructions_style))
        story.append(Paragraph("• Prendre les médicaments selon les indications", instructions_style))
        story.append(Paragraph("• Consulter en cas d'effets indésirables", instructions_style))
        story.append(Spacer(1, 30))
        # Signature
        story.append(Paragraph(f"{doctor_display}", signature_style))
        story.append(Paragraph("Signature et cachet", signature_style))
        story.append(Spacer(1, 18))
        # Validity
        story.append(Paragraph("Ordonnance valable 3 mois", validity_style))
        doc.build(story)
        print(f"✅ PDF saved successfully as: {filename}")
        return os.path.abspath(filename)
    except Exception as e:
        print(f"❌ Error creating PDF: {e}")
        return None


def display_medicines(medicines_list):
    """
    Display medicine information in a user-friendly format.
    
    Args:
        medicines_list (list): List of medicine dictionaries
    """
    if not medicines_list:
        print("❌ No medicines found")
        return
    
    print(f"\n✅ Found {len(medicines_list)} medicine(s):")
    print("-" * 60)
    
    for i, medicine in enumerate(medicines_list, 1):
        name = medicine.get("name", "Unknown")
        details = medicine.get("details", "")
        med_id = medicine.get("ID", "")
        
        print(f"{i}. {name}")
        if details and details != "Not found":
            print(f"   📋 Details: {details}")
        if med_id and med_id not in [None, "null", ""]:
            print(f"   🔖 ID: {med_id}")
        if details == "Not found" or not med_id:
            print(f"   ⚠️  Status: Not found in database")
        print()


def get_medicine_names_for_display(medicines_list):
    """
    Extract medicine names for simple display purposes.
    
    Args:
        medicines_list (list): List of medicine dictionaries
        
    Returns:
        str: Comma-separated medicine names
    """
    if not medicines_list:
        return ""
    
    names = [medicine.get("name", "Unknown") for medicine in medicines_list]
    return ", ".join(names)


# Load environment variables
load_dotenv()

# Initialize Groq client
client = Groq(api_key=os.getenv("GROQ_API_KEY"))

# Initialize messages list with system prompt
messages = [
    {
        "role": "system",
        "content": agent_system
    }
]

def run_conversation(user_prompt):
    MODEL = "llama-3.3-70b-versatile"
    
    # Create a fresh copy of messages for this conversation to avoid global state issues
    conversation_messages = messages.copy()
    conversation_messages.append({"role": "user", "content": user_prompt})
    
    # Define available tools
    tools = [
        {
            "type": "function",
            "function": {
                "name": "recall_memories",
                "description": "Search and retrieve drug information from the pharmaceutical database. Use this function whenever a user mentions any medication name (even partial names or brand names). This function returns detailed drug information including commercial names, active ingredients (DCI), dosage, pharmaceutical form, and presentation details.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "query": {
                            "type": "string",
                            "description": "The medication name or partial name to search for. Can be a brand name, generic name (DCI), or any part of a drug name mentioned by the user."
                        },
                        "num_results": {
                            "type": "integer",
                            "description": "The maximum number of drug results to return. Defaults to 5 to provide comprehensive options for medical consultation.",
                            "default": 5
                        }
                    },
                    "required": ["query"]
                }
            }
        }
    ]

    try:
        # Make initial API call
        response = client.chat.completions.create(
            model=MODEL,
            messages=conversation_messages,
            stream=False,
            tools=tools,
            tool_choice="auto",
            max_tokens=4096
        )
        
        response_message = response.choices[0].message
        tool_calls = response_message.tool_calls
        
        # If no tool calls, return the direct response
        if not tool_calls:
            final_response = response_message.content
            messages.append({"role": "user", "content": user_prompt})
            messages.append({"role": "assistant", "content": final_response})
            return final_response
        
        # Handle tool calls
        available_functions = {
            "recall_memories": recall_memories,
        }
        
        # Add the assistant's response with tool calls to messages
        conversation_messages.append(response_message)
        
        # Process each tool call
        tool_results = []  # Store results for debugging
        for tool_call in tool_calls:
            function_name = tool_call.function.name
            function_to_call = available_functions.get(function_name)
            
            if not function_to_call:
                print(f"Warning: Unknown function {function_name}")
                continue
                
            try:
                function_args = json.loads(tool_call.function.arguments)
                print(f"🔍 Searching for: {function_args.get('query')}")
                
                if function_name == "recall_memories":
                    function_response = function_to_call(
                        query=function_args.get("query"),
                        num_results=function_args.get("num_results", 5)
                    )
                else:
                    function_response = function_to_call(**function_args)
                
                tool_results.append({
                    "query": function_args.get("query"),
                    "results": function_response
                })
                
                print(f"📋 Found {len(function_response) if isinstance(function_response, list) else 'some'} results")
                
                # Add the tool response to the conversation
                conversation_messages.append({
                    "tool_call_id": tool_call.id,
                    "role": "tool",
                    "name": function_name,
                    "content": json.dumps(function_response) if isinstance(function_response, (list, dict)) else str(function_response),
                })
                
            except json.JSONDecodeError as e:
                print(f"Error parsing function arguments: {e}")
                conversation_messages.append({
                    "tool_call_id": tool_call.id,
                    "role": "tool",
                    "name": function_name,
                    "content": "Error: Invalid function arguments",
                })
            except Exception as e:
                print(f"Error executing function {function_name}: {e}")
                conversation_messages.append({
                    "tool_call_id": tool_call.id,
                    "role": "tool",
                    "name": function_name,
                    "content": f"Error: {str(e)}",
                })
        
        # Make a second API call with the updated conversation
        print("🔄 Getting final response from LLM...")
        second_response = client.chat.completions.create(
            model=MODEL,
            messages=conversation_messages,
            max_tokens=4096,
            temperature=0.1  # Lower temperature for more consistent JSON output
        )
        
        # Get and return the final response
        final_response = second_response.choices[0].message.content
        
        # Add to global messages for conversation history
        messages.append({"role": "user", "content": user_prompt})
        messages.append({"role": "assistant", "content": final_response})
        
        # Debug: Show what we got
        print(f"🔧 Debug - Final response type: {type(final_response)}")
        print(f"🔧 Debug - Final response preview: {final_response[:200]}...")
        
        return final_response
        
    except Exception as e:
        error_msg = f"Error in conversation: {str(e)}"
        print(error_msg)
        return error_msg


def main():
    print("💊 Medical Assistant - Enhanced Drug Lookup")
    print("Type a medicine name to get comprehensive information")
    print("Commands: '/exit' to quit, '/clear' to reset")
    print("-" * 40)
    
    while True:
        try:
            user_input = input("\n🔍 Medicine: ").strip()
            
            if user_input.lower() in ["/exit", "exit", "quit"]:
                print("👋 Goodbye!")
                break
            elif user_input.lower() in ["/clear", "clear"]:
                global messages
                messages = [{"role": "system", "content": agent_system}]
                print("🧹 Conversation cleared!")
                continue
            elif not user_input:
                continue
                
            # Get response from LLM
            print(f"\n🔄 Processing your request...")
            response = run_conversation(f"Find medicine: {user_input}")

            # Extract structured medicine data
            medicines_list = extract_medicine_data(response)
            
            if medicines_list:
                # Display medicines in formatted way
                display_medicines(medicines_list)
                
                # Generate PDF with full structured data
                pdf_path = save_medicines_to_pdf(medicines_list, filename="medicines_prescription.pdf")
                if pdf_path:
                    print(f"📄 Prescription PDF created: {pdf_path}")
                
                # Show simple summary
                names_summary = get_medicine_names_for_display(medicines_list)
                print(f"📝 Summary: {names_summary}")
                
            else:
                print("❌ No medicines found or response format error")
                print(f"Raw response: {response[:300]}...")
            
        except KeyboardInterrupt:
            print("\n👋 Goodbye!")
            break
        except Exception as e:
            print(f"❌ Error: {e}")




import tempfile

def transcribe_audio_bytes(audio_bytes, original_filename, prompt="Transcribe audio", language="fr", model="whisper-large-v3", response_format="json", temperature=0.0):
    """
    Saves audio bytes to a temporary file and transcribes it using Groq Whisper API.
    Returns the transcription text.
    """
    suffix = os.path.splitext(original_filename)[-1] or ".m4a"
    # Create temp file, write bytes, close it, then reopen for reading
    temp_audio = tempfile.NamedTemporaryFile(delete=False, suffix=suffix)
    try:
        temp_audio.write(audio_bytes)
        temp_audio.close()  # Ensure file is closed before reading
        with open(temp_audio.name, "rb") as file:
            transcription = client.audio.transcriptions.create(
                file=file, # Required audio file
                model="whisper-large-v3-turbo", # Required model to use for transcription
                # prompt=prompt,  # Optional
                response_format="verbose_json",  # Optional
                timestamp_granularities = ["word", "segment"], # Optional (must set response_format to "json" to use and can specify "word", "segment" (default), or both)
                language= language,  # Optional
                temperature=0.0  # Optional
            )
            return transcription.text
    finally:
        try:
            os.remove(temp_audio.name)
        except Exception:
            pass


def polish_output(input_text):
    completion = client.chat.completions.create(
        model="llama-3.1-8b-instant",
        messages=[
            {
                "role": "system",
                "content": "Tu es un assistant médical, tu corriges et améliores les texte médicaux, en français, sans ajouter d'explications."
            },
            {
                "role": "user",
                "content": f"Corriges le texte suivant :\n{input_text}"
            }
        ]
    )
    return completion.choices[0].message.content

if __name__ == "__main__":
    main()