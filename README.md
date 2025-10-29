
# Report Medical Assistant

Small utility that converts medical dictations into structured medical reports using a Groq-hosted LLM and saves the output as a PDF.

## Overview

This project provides an interactive command-line assistant (French language oriented) that transforms free-text dictations into polished, structured medical reports. It uses the Groq Python client to call a model (for example `llama-3.3-70b-versatile`) and `reportlab` to render the final PDF.

Key features:
- Streamlit web UI with two tabs (medical report + medicine lookup)
- Prompt template for a medical secretary system
- Groq-based LLM completion call
- PDF generation with styled sections

## Requirements

- Python 3.10+ (this project was tested with 3.10)
- A Groq API key
- Packages listed in `pip.txt` or `pyproject.toml` (main ones: `groq`, `python-dotenv`, `reportlab`, `streamlit`)

## Setup (Windows PowerShell)

1. Create and activate a virtual environment (PowerShell):

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

2. Install dependencies:

```powershell
pip install -r pip.txt
```

3. Create a `.env` file in the project root containing your Groq API key:

```
GROQ_API_KEY=your-real-groq-api-key-here
```

4. (Optional) If you prefer to run using the local venv python path, use the path printed by the environment configuration (for example `.venv\Scripts\python.exe`).

## Running the assistant (Streamlit web UI)

This repository ships a Streamlit application (`main.py`) which is the primary user interface. The app exposes two tabs:

- `📝 Compte Rendu Médical` — paste or upload an audio dictation, optionally transcribe and polish text, generate a structured medical report via the Groq model and download a PDF.
- `💊 Recherche Médicaments & Prescription` — search the drug database, extract medicine information and export a prescription PDF.

Run the app (PowerShell):

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r pip.txt
streamlit run main.py
```

By default Streamlit opens the UI at http://localhost:8501. If you need a different port use:

```powershell
streamlit run main.py --server.port 8502
```

Main UI details:
- Global fields: doctor name, specialty and hospital are provided at the top and reused across tabs.
- Report tab: supports raw text input or audio upload (m4a/wav/mp3). Audio is transcribed using `transcribe_audio_bytes()` then optionally polished with `polish_output()` before sending to `generate_medical_report()`.
- After generation the report is displayed and saved to a PDF via `save_report_to_pdf()`; a download button is presented.
- Medicine tab: performs a lookup via the `drugs_agent` workflow, extracts items and creates a prescription PDF.

If you still want the original CLI helper, `report_agent.py` can be run directly (`python report_agent.py`) — but the Streamlit UI is the recommended entrypoint in this repository.

## Groq model structure (how the code uses Groq)

The project uses the Groq Python client in `report_agent.py`. The basic structure used in the code is:

- Initialize the client with the API key loaded from environment variables:

```python
from groq import Groq
from dotenv import load_dotenv
import os

load_dotenv()
client = Groq(api_key=os.getenv("GROQ_API_KEY"))
```

- Build a message list using roles (system / user) and pass it to the chat completion create call. Example parameters used in the repository:

```python
MODEL = "llama-3.3-70b-versatile"
response = client.chat.completions.create(
	model=MODEL,
	messages=messages,        # list of {"role": ..., "content": ...}
	stream=False,
	max_tokens=4096,
	temperature=0.2
)
assistant_response = response.choices[0].message.content
```

Important notes:
- `messages` should contain at least a `system` instruction (the `medical_secretary_system` prompt template is used in this repo) and the `user` dictation.
- Tune `temperature`, `max_tokens` and `model` to match cost/latency/quality needs.

## Files of interest

- `report_agent.py` — main interactive CLI and the Groq usage + PDF generation
- `prompt.py` — contains `medical_secretary_system` prompt template used to instruct the model
- `pdf_generation_log.csv` — (if present) can track generated PDFs
- `pip.txt` / `pyproject.toml` — dependency references

## Logging / PDF generation log

The Streamlit app logs PDF generation events to a CSV file so you can keep a lightweight audit trail of created reports and prescriptions. The logging implementation is in `main.py` (see `log_pdf_generation()`), and the file path used by default is `pdf_generation_log.csv` in the project root.

Behavior and format
- The CSV file is opened in append mode and will include a header row if the file does not yet exist.
- Encoding: UTF-8
- Columns (header):

```
ID,Doctor Name,Hospital,File Name,Date,Type
```

- Example row:

```
8f2a6d2e-4a0f-4e1a-bcdd-6a1b2e9d8f7c,Dr Alice Dupont,CHU Lyon,rapport_medical_Dr_Alice_Dupont_20251029_153000.pdf,2025/10/29 à 15:30,Report
```

What is logged
- ID: a generated UUID for the entry
- Doctor Name: the `nom_complet` value provided in the UI
- Hospital: the `hopital` value provided in the UI
- File Name: the PDF file name written by the app (not an absolute path)
- Date: human-friendly timestamp in `YYYY/MM/DD à H:MM` format
- Type: either `Report` or `Prescription`

Customizing or disabling logging
- To change the CSV path, edit the `CSV_LOG_FILE` constant defined at the top of `main.py`.
- To disable logging entirely, you can comment out the call to `log_pdf_generation(...)` where PDFs are created, or set `CSV_LOG_FILE = None` and guard the logging calls (add a conditional check before calling `log_pdf_generation`).

Privacy and security notes
- The CSV may contain personal data (doctor name, hospital and file names). Ensure the file is stored in a secured location and handled according to applicable privacy rules (GDPR/HIPAA as relevant).
- If you need to avoid storing any identifying data, consider logging only non-identifying metadata (timestamp, type, file hash) or pseudonymizing the doctor/hospital fields before writing them.

Programmatic access
- The CSV can be opened with any standard CSV reader (Excel, pandas, etc.). Example to load in Python using `pandas`:

```python
import pandas as pd
df = pd.read_csv('pdf_generation_log.csv', encoding='utf-8')
```

Troubleshooting
- If entries are not appearing, check file permissions and ensure the Streamlit process has write access to the project folder.
- If the CSV becomes large, consider rotating logs (move older entries to archive files) or switch to a lightweight database (SQLite) for more robust querying.

## PDF generation

PDF creation uses `reportlab` and the helper `save_report_to_pdf()` in `report_agent.py`. The generated PDF filename includes a timestamp and provides basic formatting for headers, section titles, body text and footers.

## Troubleshooting

- If you see authentication errors from Groq, verify `.env` contains a valid `GROQ_API_KEY` and that the key has the required permissions.
- If the Groq package is missing, re-run `pip install -r pip.txt` or `pip install groq`.
- For encoding or PDF font issues, confirm `reportlab` is installed and try running a minimal PDF script to narrow the problem.

## Next steps / improvements

- Add unit tests for the prompt formatting and PDF generator
- Add a non-interactive mode that accepts a text file or directory of dictations
- Add logging and better error reporting for Groq responses

## License

This repository does not include a license file. Add a `LICENSE` if you want to publish or share under a specific license.


