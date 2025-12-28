"""
Fashion & Friends - AI Assistant API
=====================================
Ovaj API prima pitanja i vraća odgovore koristeći Claude AI.
"""

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import anthropic
import os

# ═══════════════════════════════════════════════════════════════
# KONFIGURACIJA
# ═══════════════════════════════════════════════════════════════

# API ključ se čita iz ENVIRONMENT VARIABLE (bezbednije)
# Na Renderu ćeš ga podesiti u Settings > Environment Variables
ANTHROPIC_KEY = os.getenv("ANTHROPIC_API_KEY", "")

# Učitaj knowledge base
# Fajl mora biti u istom folderu kao main.py
try:
    with open("knowledge_base_FINAL.txt", "r", encoding="utf-8") as f:
        KNOWLEDGE_BASE = f.read()
    print(f"✅ Knowledge base učitan: {len(KNOWLEDGE_BASE):,} karaktera")
except FileNotFoundError:
    KNOWLEDGE_BASE = ""
    print("❌ GREŠKA: knowledge_base_FINAL.txt nije pronađen!")

# ═══════════════════════════════════════════════════════════════
# FASTAPI APLIKACIJA
# ═══════════════════════════════════════════════════════════════

app = FastAPI(
    title="Fashion & Friends AI Assistant",
    description="API za postavljanje pitanja o F&F reporting sistemu",
    version="1.0.0"
)

# Dozvoli pristup sa bilo kog domena (potrebno za N8N)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ═══════════════════════════════════════════════════════════════
# MODELI (šta API prima i vraća)
# ═══════════════════════════════════════════════════════════════

class Question(BaseModel):
    """Struktura pitanja koje API prima"""
    question: str
    
class Answer(BaseModel):
    """Struktura odgovora koji API vraća"""
    answer: str
    success: bool
    error: str = None

# ═══════════════════════════════════════════════════════════════
# ENDPOINTS (URL-ovi na koje API odgovara)
# ═══════════════════════════════════════════════════════════════

@app.get("/")
def home():
    """
    Početna stranica - prikazuje da API radi
    URL: https://tvoj-api.onrender.com/
    """
    return {
        "status": "online",
        "message": "Fashion & Friends AI Assistant API",
        "version": "1.0.0",
        "knowledge_base_loaded": len(KNOWLEDGE_BASE) > 0,
        "knowledge_base_size": f"{len(KNOWLEDGE_BASE):,} karaktera"
    }

@app.get("/health")
def health_check():
    """
    Health check - Render koristi ovo da proveri da li API radi
    URL: https://tvoj-api.onrender.com/health
    """
    return {"status": "healthy"}

@app.post("/ask", response_model=Answer)
def ask_question(q: Question):
    """
    GLAVNI ENDPOINT - Prima pitanje, vraća odgovor
    
    URL: https://tvoj-api.onrender.com/ask
    Metod: POST
    Body: {"question": "Tvoje pitanje ovde"}
    
    Primer sa curl:
    curl -X POST https://tvoj-api.onrender.com/ask \
         -H "Content-Type: application/json" \
         -d '{"question": "Koliko radnji ima HUGO?"}'
    """
    
    # Proveri da li je API key podešen
    if not ANTHROPIC_KEY:
        return Answer(
            answer="",
            success=False,
            error="ANTHROPIC_API_KEY nije podešen u environment variables"
        )
    
    # Proveri da li je knowledge base učitan
    if not KNOWLEDGE_BASE:
        return Answer(
            answer="",
            success=False,
            error="Knowledge base nije učitan"
        )
    
    # Proveri da li je pitanje prazno
    if not q.question.strip():
        return Answer(
            answer="",
            success=False,
            error="Pitanje ne može biti prazno"
        )
    
    try:
        # Kreiraj Claude klijent
        claude = anthropic.Anthropic(api_key=ANTHROPIC_KEY)
        
        # Pošalji pitanje Claude-u
        message = claude.messages.create(
            model="claude-sonnet-4-20250514",
            max_tokens=2000,
            system="""Ti si AI asistent za Fashion & Friends reporting sistem u Srbiji.

PRAVILA:
- Odgovaraj na SRPSKOM jeziku
- Budi PRECIZAN i KONKRETAN
- Koristi SAMO informacije iz priloženog KNOWLEDGE BASE-a
- Ako pitanje traži listu, navedi SVE stavke
- Za filtere, navedi tačnu sintaksu (npr. Brand OUT != 'LAGER')
- Ako nešto nije u knowledge base-u, reci da nemaš tu informaciju
- Ne izmišljaj podatke koji nisu u bazi znanja
- Budi sažet ali kompletan""",
            messages=[
                {
                    "role": "user",
                    "content": f"""KNOWLEDGE BASE:
{KNOWLEDGE_BASE}

---

PITANJE KORISNIKA: {q.question}"""
                }
            ]
        )
        
        # Vrati odgovor
        return Answer(
            answer=message.content[0].text,
            success=True
        )
        
    except anthropic.APIError as e:
        return Answer(
            answer="",
            success=False,
            error=f"Claude API greška: {str(e)}"
        )
    except Exception as e:
        return Answer(
            answer="",
            success=False,
            error=f"Neočekivana greška: {str(e)}"
        )

# ═══════════════════════════════════════════════════════════════
# ZA LOKALNO TESTIRANJE
# ═══════════════════════════════════════════════════════════════

if __name__ == "__main__":
    import uvicorn
    print("🚀 Pokrećem Fashion & Friends AI Assistant API...")
    print("📍 URL: http://localhost:8000")
    print("📖 Dokumentacija: http://localhost:8000/docs")
    uvicorn.run(app, host="0.0.0.0", port=8000)
