import json
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import os
import shutil
import faiss
import pickle
import numpy as np
from sentence_transformers import SentenceTransformer
import google.generativeai as genai
import pandas as pd
import re
from dotenv import load_dotenv
load_dotenv(override=True)

app = FastAPI(title="Bangalore Real Estate Intelligence API")

# Enable CORS for frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Move image to frontend to avoid browser security blocking
try:
    src_img = "/Users/dxrshn/Downloads/banglore real estate image .jpeg"
    frontend_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "frontend")
    dest_img = os.path.join(frontend_dir, "bg.jpeg")
    if os.path.exists(src_img):
        shutil.copy(src_img, dest_img)
except Exception as e:
    print(f"Failed to copy image: {e}")

# Load FAISS index and model
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_PATH = os.path.join(BASE_DIR, "data", "bangalore_localities.json")
INDEX_DIR = os.path.join(BASE_DIR, "faiss_index")
INDEX_PATH = os.path.join(INDEX_DIR, "index.faiss")
DOCS_PATH = os.path.join(INDEX_DIR, "docs.pkl")

# Lazy loading resources
embedder = None
index = None
docs = None
localities_list = []

# Auto-ingest logic to fix broken index
try:
    import ingest
    needs_ingest = False
    if not os.path.exists(INDEX_PATH) or not os.path.exists(DOCS_PATH):
        print("FAISS index missing. Auto-ingesting...")
        needs_ingest = True
    else:
        with open(DOCS_PATH, "rb") as f:
            existing_docs = pickle.load(f)
        if "government master plans" not in str(existing_docs).lower():
            print("FAISS index is stale. Auto-ingesting to add Master Plans...")
            needs_ingest = True
            
    if needs_ingest:
        ingest.ingest_data()
except Exception as e:
    print(f"Auto-ingest check failed: {e}")

def load_resources():
    global embedder, index, docs, localities_list, inventory_df, location_coords, full_inventory_text
    if embedder is None:
        try:
            print("Loading embedder...")
            embedder = SentenceTransformer('all-MiniLM-L6-v2')
            print("Loading FAISS index...")
            if os.path.exists(INDEX_PATH):
                index = faiss.read_index(INDEX_PATH)
            if os.path.exists(DOCS_PATH):
                with open(DOCS_PATH, "rb") as f:
                    docs = pickle.load(f)
            
            # Load localities list for the sidebar
            if os.path.exists(DATA_PATH):
                with open(DATA_PATH, "r") as f:
                    data = json.load(f)
                    localities_list = sorted([item["locality"] for item in data])
            
            inventory_path = os.path.join(BASE_DIR, "data", "agentpools2.xlsx")
            coords_path = os.path.join(BASE_DIR, "data", "location_coords.json")
            full_inventory_text = ""
            if os.path.exists(inventory_path):
                import pandas as pd
                inventory_df = pd.read_excel(inventory_path)
                
                # Build complete inventory string to guarantee accurate matching
                inventory_lines = []
                for _, row in inventory_df.iterrows():
                    line = f"INVENTORY: Project '{row['Project Name']}' by {row['Developer']}. Location: {row['Location']}, {row['Region']}. Type: {row['Project Type']}. Price: {row['Price per sqft']}/sqft. Status: {row['Project Status']}. RERA: {row['RERA Status']}. Plans: {row['Payment Plans']}."
                    inventory_lines.append(line)
                full_inventory_text = "\n".join(inventory_lines)
                
            if os.path.exists(coords_path):
                with open(coords_path, "r") as f:
                    location_coords = json.load(f)
                    
            print("Resources loaded successfully.")
        except Exception as e:
            print(f"Error loading resources: {e}")

# Initial load
try:
    load_resources()
except:
    pass

class ChatMessage(BaseModel):
    role: str
    content: str

class ChatNewRequest(BaseModel):
    message: str
    history: list[ChatMessage] = []

@app.get("/")
@app.get("/health")
async def health():
    return {
        "status": "ok",
        "active_provider": "Gemini 2.5 Flash",
        "localities_indexed": len(localities_list) if localities_list else 0
    }

@app.get("/localities")
async def get_localities():
    load_resources()
    return {"localities": localities_list}

@app.post("/chat")
@app.post("/api/chat")
async def chat(request: ChatNewRequest):
    load_resources()
    if index is None or docs is None:
        raise HTTPException(status_code=500, detail="Search index not built.")
    
    # 1. Retrieve context
    query_embedding = embedder.encode([request.message])
    k = 25 
    D, I = index.search(np.array(query_embedding).astype('float32'), k)
    
    retrieved_chunks = []
    locality_matched = None
    
    for idx in I[0]:
        if idx < len(docs):
            chunk = docs[idx]
            retrieved_chunks.append(chunk)
            # Try to identify which locality was matched for the UI highlighting
            for loc in localities_list:
                if loc.lower() in chunk.lower() and not locality_matched:
                    locality_matched = loc

    context_str = "\n\n".join(retrieved_chunks)
    
    # 1b. Inject Macro-Infrastructure Data
    macro_data_path = os.path.join(BASE_DIR, "data", "infrastructure_master_data.txt")
    if os.path.exists(macro_data_path):
        with open(macro_data_path, "r") as f:
            macro_data = f.read()
        context_str += "\n\n### MACRO-INFRASTRUCTURE INTELLIGENCE (ALWAYS APPLY THIS) ###\n" + macro_data
    # 2. Call Gemini
    api_key = os.environ.get("GEMINI_API_KEY")
    if not api_key:
        raise HTTPException(status_code=500, detail="GEMINI_API_KEY not set.")
    
    system_instruction = """You are an elite Real Estate Intelligence Analyst assisting a top-tier Sales Executive LIVE on a phone call.
Your goal is to arm the executive with highly accurate, data-backed 'ammunition' (facts, stats, timelines, ROI figures) so they can effortlessly guide the conversation.
Format your responses beautifully with Markdown. 
CRITICAL RULE: NEVER write word-for-word sales pitches or scripts for the executive to read out loud. They are professionals and know how to talk. Your job is to give them the raw data, strategic insights, and hard facts in an easily skimmable format."""

    # Build prompt with history
    history_str = ""
    for h in request.history[-5:]: # Last 5 messages for context
        history_str += f"{h.role.upper()}: {h.content}\n"

    if request.message.startswith("[GENERATE_REPORT]"):
        instruction = """CRITICAL INSTRUCTION (REPORT GENERATION):
1. You are an expert Real Estate Data Analyst.
2. Analyze the ENTIRE conversation history AND the LIVE TRANSCRIPT provided below.
3. Extract all details about the client and generate a highly professional 'Client Profile & Strategy Report'.
4. Use this EXACT structure:
   # 🏢 CLIENT STRATEGY REPORT
   **Client Profile:** (Extract any mentioned names, professions, budgets, or demographics. If none, write 'Data not explicitly provided').
   
   **R.I.D.E Analysis:**
   * **R**equirements: (What are they looking for?)
   * **I**nterests: (What are their priorities? e.g., ROI, lifestyle)
   * **D**emographics: (Age, job, family status if known)
   * **E**conomics: (Budget, investment horizon, risk appetite)
   
   **Key Objections Handled:** (Summarize their main concerns and how they were resolved).
   
   **Recommended Localities & Strategy:** (Summarize the localities discussed and the strategic reasoning).
5. This will be printed as a PDF for management. Keep it extremely formal, structured, and insightful."""
    elif request.message.startswith("[GENERATE_SHAREABLE]"):
        instruction = """CRITICAL INSTRUCTION:
1. The user has requested to automatically generate a personalized message to share with a client directly via Email or WhatsApp.
2. Read the provided Live Transcript or Conversation History. Use the 'Client Name' and 'Format' provided in the prompt to construct the message.
3. If the format is 'WhatsApp', make it punchy, engaging, and use emojis and proper WhatsApp bolding (*text*). Do NOT use markdown asterisks (**text**) because WhatsApp won't parse them correctly.
4. If the format is 'Email', make it a highly professional, well-spaced executive summary.
5. ALWAYS sign off the message formally as "Swetha" (e.g. "Best regards, Swetha" or "Warmly, Swetha").
6. Provide ONLY the final message content to be sent. Do not include any meta-commentary, headers, or internal thought process."""

    elif len(request.history) == 0 and not request.message.startswith("[GENERATE_REPORT]"):
        instruction = """CRITICAL INSTRUCTION: 
1. Analyze the context and fulfill the user request. Your primary goal is to provide deep, actionable market intelligence.
2. Structure your response clearly using the following sections separated by `---`:
3. SECTION 1: "📊 MARKET INTELLIGENCE" (Provide the core data: historical growth, infrastructure timelines, or price logic. Use short, punchy facts).
4. SECTION 2: "💡 STRATEGIC INSIGHT" (Analyze what this data actually means for a buyer. Why does it matter today?).
5. SECTION 3: "🎯 KEY AMMUNITION" (Provide 3 short, hard-hitting bullet points the sales executive can use to completely validate their argument to the client)."""
    else:
        instruction = """CRITICAL INSTRUCTION (FOLLOW-UP):
1. You are answering a follow-up question. The agent is reading this LIVE on a call. It must be instantly skimmable.
2. Provide raw intelligence, NOT word-for-word scripts.
3. CHOOSE YOUR LAYOUT BASED ON THE USER'S QUESTION:

   IF THE QUESTION IS ABOUT FINDING INVENTORY / PROPERTIES:
   Use this layout:
   **🏢 INVENTORY MATCHES**
   (CRITICAL: Scan the 'FULL LIVE INVENTORY DATABASE'. Find 3-4 specific projects. For each, give the Project Name, Developer, Price, and the exact data point making it relevant).
   **🎯 STRATEGIC ANGLE**
   (Provide a 1-2 sentence strategic reason why the agent should push this specific inventory based on the client's profile. Do NOT write a script).

   IF THE QUESTION IS AN OBJECTION OR MARKET STRATEGY:
   Use this EXACT layout:
   **🔍 THE REALITY CHECK** 
   (One short sentence explaining the actual truth behind the client's concern).
   **📊 KEY AMMUNITION (Facts & Stats)** 
   (3-4 short, punchy bullet points packed with hard data, infrastructure completion dates, or ROI stats that completely dismantle the objection or prove the point).
   **💡 ADVISOR STRATEGY** 
   (One sentence advising the agent on the best angle to take. E.g., 'Focus their attention on the upcoming Metro phase 2B completion rather than current traffic').

4. Back up all answers using ONLY the data provided in the intelligence database context. Do not invent properties.
5. PREDICTIVE ROI GRAPHS: If the user asks for financial comparison, ROI analysis, or capital appreciation, you MUST append a chart data block at the very end of your response exactly like this (USE SEMICOLONS TO SEPARATE ITEMS):
`[CHART: Chart Title | Category 1; Category 2 | Value 1; Value 2]`
Example: `[CHART: Real Estate vs Mutual Fund (7 Years) | Land Investment; Mutual Funds | 17268660; 13511880]`
6. VERY IMPORTANT: At the absolute end of your response, on a new line, you MUST write exactly `[INTENT: XX]` where XX is your estimated percentage (0-100) of how likely the client is to buy, based on the conversation history. Example: `[INTENT: 85]`. Make sure this is the LAST text in your output."""

    prompt = f"""CONTEXT FROM GOVERNMENT MASTER PLANS:
{context_str}

FULL LIVE INVENTORY DATABASE:
{full_inventory_text}

CONVERSATION HISTORY:
{history_str}

USER REQUEST:
{request.message}

{instruction}"""

    try:
        genai.configure(api_key=api_key)
        
        # Auto-detect an available model
        valid_model_name = "gemini-pro"
        for m in genai.list_models():
            if 'generateContent' in m.supported_generation_methods:
                valid_model_name = m.name.replace('models/', '')
                if 'flash' in valid_model_name.lower() or 'pro' in valid_model_name.lower():
                    break
                    
        model = genai.GenerativeModel(model_name=valid_model_name)
        full_prompt = f"SYSTEM INSTRUCTION: {system_instruction}\n\n{prompt}"
        response = model.generate_content(full_prompt)

        # 3. Extract Properties for the Map
        matched_properties = []
        if 'inventory_df' in globals() and inventory_df is not None:
            for _, row in inventory_df.iterrows():
                project_name = str(row['Project Name'])
                if project_name.lower() in response.text.lower():
                    loc_string = str(row['Location'])
                    coords = location_coords.get(loc_string, [12.9716, 77.5946])
                    jitter_lat = coords[0] + np.random.uniform(-0.005, 0.005)
                    jitter_lng = coords[1] + np.random.uniform(-0.005, 0.005)
                    matched_properties.append({
                        "name": project_name,
                        "developer": str(row['Developer']),
                        "price": str(row['Price per sqft']),
                        "coords": [jitter_lat, jitter_lng]
                    })
        
        unique_props = {p['name']: p for p in matched_properties}.values()

        # 4. Extract Buying Intent
        intent_score = None
        raw_text = response.text
        intent_match = re.search(r'\[INTENT:\s*(\d+)\]', raw_text)
        if intent_match:
            intent_score = int(intent_match.group(1))
            raw_text = re.sub(r'\[INTENT:\s*\d+\]', '', raw_text).strip()

        return {
            "answer": raw_text,
            "sources": [loc for loc in localities_list if loc.lower() in context_str.lower()][:3],
            "provider": "Gemini High-Speed",
            "locality_matched": locality_matched,
            "properties": list(unique_props),
            "intent": intent_score
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
class IntentRequest(BaseModel):
    transcript: str

@app.post("/api/analyze_intent")
async def analyze_intent(request: IntentRequest):
    try:
        if not request.transcript.strip():
            return {"intent": 0}
            
        api_key = os.environ.get("GEMINI_API_KEY")
        if not api_key:
            return {"intent": 0}
            
        # Fast intent check
        valid_model_name = "gemini-pro"
        for m in genai.list_models():
            if 'generateContent' in m.supported_generation_methods:
                valid_model_name = m.name.replace('models/', '')
                if 'flash' in valid_model_name.lower():
                    break # prioritize fast flash model for live updates
                    
        model = genai.GenerativeModel(model_name=valid_model_name)
        prompt = f"Analyze this live real estate sales conversation. Based purely on the client's words (asking about price, complaining, showing interest), estimate the probability of them buying as an integer from 0 to 100. Return ONLY the integer, nothing else.\n\nTRANSCRIPT:\n{request.transcript}"
        
        response = model.generate_content(prompt)
        score = int(re.search(r'\d+', response.text).group())
        return {"intent": score}
    except Exception:
        return {"intent": 50}
