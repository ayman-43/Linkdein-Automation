"""
LinkedIn Automation API
FastAPI backend serving all 4 features:
1. Connection text recommendations
2. Curated text management
3. Context window viewer
4. Connection request recommendations
"""
from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional
import os
import sys

# Add current directory to path to import agent
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from agent import LinkedInAgent

app = FastAPI(title="Faheem's LinkedIn AI")

# Setup CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize Agent
agent = LinkedInAgent()

# ─────────────────────────────────────────────
# Request Models
# ─────────────────────────────────────────────

class ChatRequest(BaseModel):
    message: str

class CuratedTextCreate(BaseModel):
    title: str
    message_template: str
    target_industry: Optional[str] = ""
    target_role: Optional[str] = ""
    tags: Optional[str] = ""

class CuratedTextUpdate(BaseModel):
    title: Optional[str] = None
    message_template: Optional[str] = None
    target_industry: Optional[str] = None
    target_role: Optional[str] = None
    tags: Optional[str] = None
    is_active: Optional[bool] = None

# ─────────────────────────────────────────────
# Feature #1: Connection Text Recommendations
# ─────────────────────────────────────────────

@app.get("/api/connection-texts")
async def get_connection_texts():
    """Generate 25 personalized texts for existing connections"""
    try:
        suggestions = agent.generate_connection_texts(num_suggestions=25)
        return {
            "status": "success",
            "feature": "connection_texts",
            "total": len(suggestions),
            "suggestions": suggestions
        }
    except Exception as e:
        return JSONResponse(status_code=500, content={"status": "error", "message": str(e)})

# ─────────────────────────────────────────────
# Feature #2: Curated Text Management
# ─────────────────────────────────────────────

@app.get("/api/curated-texts")
async def get_curated_texts():
    """Get all curated text templates"""
    try:
        texts = agent.db.get_curated_texts(active_only=True)
        return {
            "status": "success",
            "feature": "curated_texts",
            "total": len(texts),
            "texts": texts
        }
    except Exception as e:
        return JSONResponse(status_code=500, content={"status": "error", "message": str(e)})

@app.get("/api/curated-texts/matched")
async def get_curated_matched():
    """Get curated texts matched to people"""
    try:
        result = agent.get_curated_suggestions(num_suggestions=25)
        return {"status": "success", **result}
    except Exception as e:
        return JSONResponse(status_code=500, content={"status": "error", "message": str(e)})

@app.post("/api/curated-texts")
async def create_curated_text(text: CuratedTextCreate):
    """Add a new curated text template"""
    try:
        result = agent.db.add_curated_text(
            title=text.title,
            message_template=text.message_template,
            target_industry=text.target_industry,
            target_role=text.target_role,
            tags=text.tags
        )
        if result:
            return {"status": "success", "text": result}
        return JSONResponse(status_code=400, content={"status": "error", "message": "Failed to create"})
    except Exception as e:
        return JSONResponse(status_code=500, content={"status": "error", "message": str(e)})

@app.put("/api/curated-texts/{text_id}")
async def update_curated_text(text_id: int, text: CuratedTextUpdate):
    """Update an existing curated text template"""
    try:
        updates = {k: v for k, v in text.dict().items() if v is not None}
        result = agent.db.update_curated_text(text_id, updates)
        if result:
            return {"status": "success", "text": result}
        return JSONResponse(status_code=404, content={"status": "error", "message": "Not found"})
    except Exception as e:
        return JSONResponse(status_code=500, content={"status": "error", "message": str(e)})

@app.delete("/api/curated-texts/{text_id}")
async def delete_curated_text(text_id: int):
    """Soft-delete a curated text template"""
    try:
        success = agent.db.delete_curated_text(text_id)
        if success:
            return {"status": "success", "message": f"Curated text #{text_id} deactivated"}
        return JSONResponse(status_code=404, content={"status": "error", "message": "Not found"})
    except Exception as e:
        return JSONResponse(status_code=500, content={"status": "error", "message": str(e)})

# ─────────────────────────────────────────────
# Feature #3: Context Window
# ─────────────────────────────────────────────

@app.get("/api/context-window/{person_id}")
async def get_context_window(person_id: int):
    """Get the full AI reasoning context for a person"""
    try:
        context = agent.db.get_context_window(person_id)
        person = agent.db.get_person_by_id(person_id)
        if context:
            return {
                "status": "success",
                "person": person,
                "context_window": context
            }
        return JSONResponse(status_code=404, content={
            "status": "not_found",
            "message": "No context window found. Generate suggestions first.",
            "person": person
        })
    except Exception as e:
        return JSONResponse(status_code=500, content={"status": "error", "message": str(e)})

@app.get("/api/context-window/suggestion/{suggestion_id}")
async def get_context_by_suggestion(suggestion_id: int):
    """Get context window for a specific suggestion"""
    try:
        context = agent.db.get_context_window_by_suggestion(suggestion_id)
        if context:
            return {"status": "success", "context_window": context}
        return JSONResponse(status_code=404, content={"status": "not_found", "message": "No context window for this suggestion"})
    except Exception as e:
        return JSONResponse(status_code=500, content={"status": "error", "message": str(e)})

@app.get("/api/context-windows/today")
async def get_todays_context_windows():
    """Get all context windows generated today"""
    try:
        windows = agent.db.get_todays_context_windows()
        return {
            "status": "success",
            "total": len(windows),
            "context_windows": windows
        }
    except Exception as e:
        return JSONResponse(status_code=500, content={"status": "error", "message": str(e)})

# ─────────────────────────────────────────────
# Feature #4: Connection Request Recommendations
# ─────────────────────────────────────────────

@app.get("/api/connection-requests")
async def get_connection_requests():
    """Generate 25 personalized connection request notes for prospects"""
    try:
        suggestions = agent.generate_connection_requests(num_suggestions=25)
        return {
            "status": "success",
            "feature": "connection_requests",
            "total": len(suggestions),
            "suggestions": suggestions
        }
    except Exception as e:
        return JSONResponse(status_code=500, content={"status": "error", "message": str(e)})

# ─────────────────────────────────────────────
# Legacy Chat Interface
# ─────────────────────────────────────────────

@app.get("/api/suggestions")
async def get_suggestions():
    try:
        suggestions = agent.generate_daily_suggestions(num_suggestions=5)
        return {"status": "success", "suggestions": suggestions}
    except Exception as e:
        return JSONResponse(status_code=500, content={"status": "error", "message": str(e)})

@app.post("/api/chat")
async def chat(request: ChatRequest):
    message = request.message.lower()
    
    # Route: 25 Connections to Text
    if "25 connections" in message or "25 recommendations to texts" in message:
        suggestions = agent.generate_connection_texts(num_suggestions=25)
        
        if not suggestions:
            return {"response": "I couldn't find any connections in your database. Make sure your database has people with connection_status='connection'!"}
            
        response_text = "Here are 25 highly personalized texts for your current connections:\n\n"
        for s in suggestions:
            response_text += f"**{s['name']}** ({s['title']} at {s['company']})\n"
            response_text += f"<details><summary>Context Window (Reasoning & Web Data)</summary>\n\n> {s['reasoning']}\n\n> **Live Web Context:**\n> {s['web_context']}\n</details>\n\n"
            response_text += f"> {s['suggested_message'].replace(chr(10), chr(10) + '> ')}\n\n---\n\n"
            
        return {"response": response_text}

    # Route: 25 Connection Requests
    elif "25 connection requests" in message or "send connection request to" in message:
        suggestions = agent.generate_connection_requests(num_suggestions=25)
        
        if not suggestions:
            return {"response": "I couldn't find any prospects in your database. Make sure your database has people with connection_status='prospect'!"}
            
        response_text = "Here are 25 highly personalized connection requests for new prospects:\n\n"
        for s in suggestions:
            response_text += f"**{s['name']}** ({s['title']} at {s['company']})\n"
            response_text += f"<details><summary>Context Window (Reasoning & Web Data)</summary>\n\n> {s['reasoning']}\n\n> **Live Web Context:**\n> {s['web_context']}\n</details>\n\n"
            response_text += f"> {s['suggested_message'].replace(chr(10), chr(10) + '> ')}\n\n---\n\n"
            
        return {"response": response_text}
        
    elif "suggestion" in message or "who" in message or "contact" in message:
        suggestions = agent.generate_daily_suggestions(num_suggestions=3)
        
        if not suggestions:
            return {"response": "I couldn't find any people or reference DMs to generate suggestions from. Make sure your database has data!"}
            
        response_text = "Here are a few suggestions for today:\n\n"
        for s in suggestions:
            response_text += f"**{s['name']}** ({s['title']} at {s['company']})\n"
            response_text += f"<details><summary>Context Window (Reasoning & Web Data)</summary>\n\n> {s['reasoning']}\n\n> **Live Web Context:**\n> {s['web_context']}\n</details>\n\n"
            response_text += f"> {s['suggested_message'].replace(chr(10), chr(10) + '> ')}\n\n"
            
        return {"response": response_text}
    
    elif "voice" in message or "style" in message or "pitch" in message:
        from faheem_voice import FAHEEM_VOICE_PROFILE
        themes = "\n- ".join(FAHEEM_VOICE_PROFILE.get("core_themes", []))
        return {"response": f"Your voice profile is set to:\n\nThemes:\n- {themes}\n\nTone: {FAHEEM_VOICE_PROFILE.get('tone', {}).get('authenticity', 'Genuine')}"}

    elif "analyze" in message or "reference" in message or "pattern" in message:
        analysis = agent.analyze_reference_dms()
        if not analysis:
            return {"response": "No reference DMs found to analyze."}
        return {"response": f"I've analyzed {analysis['total_dms']} successful DMs. I look for patterns matching your focus on 'signals vs noise'."}
        
    else:
        return {"response": "I'm your LinkedIn outreach agent. I can:\n\n• **25 Connections to Text** — personalized messages for your network\n• **25 Connection Requests** — intro notes for new prospects\n• **Curated Texts** — manage your message templates\n• **Context Window** — see the AI reasoning behind each suggestion\n\nUse the sidebar buttons or type a command!"}

# ─────────────────────────────────────────────
# People management
# ─────────────────────────────────────────────

@app.get("/api/people")
async def get_people(connection_status: Optional[str] = None):
    """Get all people, optionally filtered"""
    try:
        people = agent.db.get_all_people(connection_status=connection_status)
        return {"status": "success", "total": len(people), "people": people}
    except Exception as e:
        return JSONResponse(status_code=500, content={"status": "error", "message": str(e)})

# Mount static files
static_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "static")
if not os.path.exists(static_dir):
    os.makedirs(static_dir)

app.mount("/static", StaticFiles(directory=static_dir), name="static")

@app.get("/", response_class=HTMLResponse)
async def read_index():
    index_path = os.path.join(static_dir, "index.html")
    if os.path.exists(index_path):
        with open(index_path, "r") as f:
            return f.read()
    return "UI not built yet."

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app:app", host="127.0.0.1", port=8000, reload=True)
