from fastapi import FastAPI, HTTPException
from supabase import create_client
from pydantic import BaseModel
import os

app = FastAPI()

# Pulled from Vercel's Environment Variables
url = os.environ.get("SUPABASE_URL")
key = os.environ.get("SUPABASE_SERVICE_ROLE_KEY")
supabase = create_client(url, key)

class SetupData(BaseModel):
    username: str
    password: str
    mode: str  # 'login' or 'submit'

class SyncData(BaseModel):
    user_id: str
    password: str
    chants: int
    streak: int

@app.get("/")
def home():
    return {"message": "Chanter API is operational"}

@app.post("/setup")
async def setup_user(data: SetupData):
    if data.mode == "submit":
        check = supabase.table("profiles").select("username").eq("username", data.username).execute()
        if check.data:
            raise HTTPException(status_code=400, detail="Username already taken")
        
        res = supabase.table("profiles").insert({
            "username": data.username, 
            "key": data.password
        }).execute()
        return {"status": "created", "user_id": res.data[0]['id']}

    elif data.mode == "login":
        res = supabase.table("profiles").select("*") \
            .eq("username", data.username).eq("key", data.password).execute()
        if not res.data:
            raise HTTPException(status_code=401, detail="Invalid credentials")
        
        user = res.data[0]
        return {
            "status": "success",
            "user_id": user['id'],
            "chants": user['chants'],
            "streak": user['streak']
        }

@app.post("/sync")
async def sync_and_pull(data: SyncData):
    # 1. Update the user's score in Supabase
    supabase.table("profiles").update({
        "chants": data.chants,
        "streak": data.streak
    }).eq("id", data.user_id).eq("key", data.password).execute()

    # 2. Fetch Top 10 for the leaderboard
    ranks = supabase.table("profiles") \
        .select("username, chants, streak") \
        .order("chants", desc=True).limit(10).execute()

    return {"leaderboard": ranks.data}
