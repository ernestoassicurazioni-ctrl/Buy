from fastapi import FastAPI, APIRouter, Depends, HTTPException, status, Header
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
import os
import logging
from pathlib import Path
from pydantic import BaseModel, Field
from typing import List, Optional
import uuid
from datetime import datetime, timezone, timedelta
import bcrypt
import jwt

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

# MongoDB connection
mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ['DB_NAME']]

JWT_SECRET = os.environ.get('JWT_SECRET', 'bancali-secret-key-2024')
JWT_ALGORITHM = "HS256"
JWT_EXPIRATION_HOURS = 72

app = FastAPI()
api_router = APIRouter(prefix="/api")

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# ==================== MODELS ====================

class UserCreate(BaseModel):
    name: str
    email: str
    password: str
    company: Optional[str] = ""

class UserLogin(BaseModel):
    email: str
    password: str

class UserResponse(BaseModel):
    id: str
    name: str
    email: str
    company: str

class TokenResponse(BaseModel):
    token: str
    user: UserResponse

class ClientCreate(BaseModel):
    name: str
    vat: Optional[str] = ""
    address: Optional[str] = ""
    contact: Optional[str] = ""
    phone: Optional[str] = ""
    email: Optional[str] = ""

class ClientResponse(BaseModel):
    id: str
    name: str
    vat: str
    address: str
    contact: str
    phone: str
    email: str
    user_id: str
    created_at: str

class PalletItem(BaseModel):
    pallet_type: str  # "EPAL", "EUR", "A PERDERE"
    quantity: int

class MovementCreate(BaseModel):
    movement_type: str  # "carico" or "scarico"
    pallet_type: str  # "EPAL", "EUR", "A PERDERE"
    quantity: int
    client_id: str
    client_name: str
    notes: Optional[str] = ""
    location: Optional[str] = ""

class BatchMovementCreate(BaseModel):
    movement_type: str
    items: List[PalletItem]
    client_id: str
    client_name: str
    notes: Optional[str] = ""
    location: Optional[str] = ""

class MovementResponse(BaseModel):
    id: str
    movement_type: str
    pallet_type: str
    quantity: int
    client_id: str
    client_name: str
    notes: str
    location: str
    user_id: str
    created_at: str

class DashboardStats(BaseModel):
    total_loaded: int
    total_unloaded: int
    balance: int
    today_movements: int
    active_clients: int
    by_type: dict
    recent_movements: List[MovementResponse]

class ReportData(BaseModel):
    total_loaded: int
    total_unloaded: int
    balance: int
    by_type: dict
    by_client: List[dict]
    movements: List[MovementResponse]

# ==================== AUTH HELPERS ====================

def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')

def verify_password(password: str, hashed: str) -> bool:
    return bcrypt.checkpw(password.encode('utf-8'), hashed.encode('utf-8'))

def create_token(user_id: str) -> str:
    payload = {
        "user_id": user_id,
        "exp": datetime.now(timezone.utc) + timedelta(hours=JWT_EXPIRATION_HOURS)
    }
    return jwt.encode(payload, JWT_SECRET, algorithm=JWT_ALGORITHM)

async def get_current_user(authorization: Optional[str] = Header(None)):
    if not authorization:
        raise HTTPException(status_code=401, detail="Token mancante")
    try:
        token = authorization
        if token.startswith("Bearer "):
            token = token[7:]
        payload = jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALGORITHM])
        user_id = payload.get("user_id")
        user = await db.users.find_one({"id": user_id}, {"_id": 0})
        if not user:
            raise HTTPException(status_code=401, detail="Utente non trovato")
        return user
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Token scaduto")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="Token non valido")

# ==================== AUTH ROUTES ====================

@api_router.post("/auth/register", response_model=TokenResponse)
async def register(data: UserCreate):
    existing = await db.users.find_one({"email": data.email.lower()}, {"_id": 0})
    if existing:
        raise HTTPException(status_code=400, detail="Email già registrata")
    
    user_id = str(uuid.uuid4())
    user_doc = {
        "id": user_id,
        "name": data.name,
        "email": data.email.lower(),
        "password": hash_password(data.password),
        "company": data.company or "",
        "created_at": datetime.now(timezone.utc).isoformat()
    }
    await db.users.insert_one(user_doc)
    token = create_token(user_id)
    return TokenResponse(
        token=token,
        user=UserResponse(id=user_id, name=data.name, email=data.email.lower(), company=data.company or "")
    )

@api_router.post("/auth/login", response_model=TokenResponse)
async def login(data: UserLogin):
    user = await db.users.find_one({"email": data.email.lower()}, {"_id": 0})
    if not user or not verify_password(data.password, user["password"]):
        raise HTTPException(status_code=401, detail="Credenziali non valide")
    
    token = create_token(user["id"])
    return TokenResponse(
        token=token,
        user=UserResponse(id=user["id"], name=user["name"], email=user["email"], company=user.get("company", ""))
    )

# ==================== CLIENT ROUTES ====================

@api_router.get("/clients", response_model=List[ClientResponse])
async def get_clients(user: dict = Depends(get_current_user)):
    clients = await db.clients.find({"user_id": user["id"]}, {"_id": 0}).sort("name", 1).to_list(1000)
    return [ClientResponse(**c) for c in clients]

@api_router.post("/clients", response_model=ClientResponse)
async def create_client(data: ClientCreate, user: dict = Depends(get_current_user)):
    client_doc = {
        "id": str(uuid.uuid4()),
        "name": data.name,
        "vat": data.vat or "",
        "address": data.address or "",
        "contact": data.contact or "",
        "phone": data.phone or "",
        "email": data.email or "",
        "user_id": user["id"],
        "created_at": datetime.now(timezone.utc).isoformat()
    }
    await db.clients.insert_one(client_doc)
    return ClientResponse(**{k: v for k, v in client_doc.items() if k != "_id"})

@api_router.put("/clients/{client_id}", response_model=ClientResponse)
async def update_client(client_id: str, data: ClientCreate, user: dict = Depends(get_current_user)):
    existing = await db.clients.find_one({"id": client_id, "user_id": user["id"]}, {"_id": 0})
    if not existing:
        raise HTTPException(status_code=404, detail="Cliente non trovato")
    
    update_data = {
        "name": data.name,
        "vat": data.vat or "",
        "address": data.address or "",
        "contact": data.contact or "",
        "phone": data.phone or "",
        "email": data.email or "",
    }
    await db.clients.update_one({"id": client_id}, {"$set": update_data})
    updated = await db.clients.find_one({"id": client_id}, {"_id": 0})
    return ClientResponse(**updated)

@api_router.delete("/clients/{client_id}")
async def delete_client(client_id: str, user: dict = Depends(get_current_user)):
    result = await db.clients.delete_one({"id": client_id, "user_id": user["id"]})
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Cliente non trovato")
    return {"message": "Cliente eliminato"}

# ==================== MOVEMENT ROUTES ====================

@api_router.get("/movements", response_model=List[MovementResponse])
async def get_movements(user: dict = Depends(get_current_user), client_id: Optional[str] = None, movement_type: Optional[str] = None, pallet_type: Optional[str] = None):
    query = {"user_id": user["id"]}
    if client_id:
        query["client_id"] = client_id
    if movement_type:
        query["movement_type"] = movement_type
    if pallet_type:
        query["pallet_type"] = pallet_type
    
    movements = await db.movements.find(query, {"_id": 0}).sort("created_at", -1).to_list(1000)
    return [MovementResponse(**m) for m in movements]

@api_router.post("/movements", response_model=MovementResponse)
async def create_movement(data: MovementCreate, user: dict = Depends(get_current_user)):
    if data.quantity <= 0:
        raise HTTPException(status_code=400, detail="Quantità deve essere maggiore di zero")
    
    movement_doc = {
        "id": str(uuid.uuid4()),
        "movement_type": data.movement_type,
        "pallet_type": data.pallet_type,
        "quantity": data.quantity,
        "client_id": data.client_id,
        "client_name": data.client_name,
        "notes": data.notes or "",
        "location": data.location or "",
        "user_id": user["id"],
        "created_at": datetime.now(timezone.utc).isoformat()
    }
    await db.movements.insert_one(movement_doc)
    return MovementResponse(**{k: v for k, v in movement_doc.items() if k != "_id"})

@api_router.post("/movements/batch", response_model=List[MovementResponse])
async def create_batch_movements(data: BatchMovementCreate, user: dict = Depends(get_current_user)):
    created = []
    for item in data.items:
        if item.quantity <= 0:
            continue
        movement_doc = {
            "id": str(uuid.uuid4()),
            "movement_type": data.movement_type,
            "pallet_type": item.pallet_type,
            "quantity": item.quantity,
            "client_id": data.client_id,
            "client_name": data.client_name,
            "notes": data.notes or "",
            "location": data.location or "",
            "user_id": user["id"],
            "created_at": datetime.now(timezone.utc).isoformat()
        }
        await db.movements.insert_one(movement_doc)
        created.append(MovementResponse(**{k: v for k, v in movement_doc.items() if k != "_id"}))
    if not created:
        raise HTTPException(status_code=400, detail="Nessun bancale con quantità valida")
    return created

@api_router.delete("/movements/{movement_id}")
async def delete_movement(movement_id: str, user: dict = Depends(get_current_user)):
    result = await db.movements.delete_one({"id": movement_id, "user_id": user["id"]})
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Movimento non trovato")
    return {"message": "Movimento eliminato"}

# ==================== DASHBOARD ROUTES ====================

@api_router.get("/dashboard/stats", response_model=DashboardStats)
async def get_dashboard_stats(user: dict = Depends(get_current_user)):
    user_id = user["id"]
    
    all_movements = await db.movements.find({"user_id": user_id}, {"_id": 0}).sort("created_at", -1).to_list(10000)
    
    total_loaded = sum(m["quantity"] for m in all_movements if m["movement_type"] == "carico")
    total_unloaded = sum(m["quantity"] for m in all_movements if m["movement_type"] == "scarico")
    
    today_start = datetime.now(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0).isoformat()
    today_movements = len([m for m in all_movements if m["created_at"] >= today_start])
    
    active_clients = await db.clients.count_documents({"user_id": user_id})
    
    by_type = {}
    for ptype in ["EPAL", "EUR", "A PERDERE"]:
        loaded = sum(m["quantity"] for m in all_movements if m["pallet_type"] == ptype and m["movement_type"] == "carico")
        unloaded = sum(m["quantity"] for m in all_movements if m["pallet_type"] == ptype and m["movement_type"] == "scarico")
        by_type[ptype] = {"loaded": loaded, "unloaded": unloaded, "balance": loaded - unloaded}
    
    recent = all_movements[:5]
    
    return DashboardStats(
        total_loaded=total_loaded,
        total_unloaded=total_unloaded,
        balance=total_loaded - total_unloaded,
        today_movements=today_movements,
        active_clients=active_clients,
        by_type=by_type,
        recent_movements=[MovementResponse(**m) for m in recent]
    )

# ==================== REPORT ROUTES ====================

@api_router.get("/reports", response_model=ReportData)
async def get_reports(user: dict = Depends(get_current_user), period: Optional[str] = "monthly", client_id: Optional[str] = None):
    user_id = user["id"]
    
    now = datetime.now(timezone.utc)
    if period == "weekly":
        start_date = (now - timedelta(days=7)).isoformat()
    elif period == "yearly":
        start_date = (now - timedelta(days=365)).isoformat()
    else:
        start_date = (now - timedelta(days=30)).isoformat()
    
    query = {"user_id": user_id, "created_at": {"$gte": start_date}}
    if client_id:
        query["client_id"] = client_id
    
    movements = await db.movements.find(query, {"_id": 0}).sort("created_at", -1).to_list(10000)
    
    total_loaded = sum(m["quantity"] for m in movements if m["movement_type"] == "carico")
    total_unloaded = sum(m["quantity"] for m in movements if m["movement_type"] == "scarico")
    
    by_type = {}
    for ptype in ["EPAL", "EUR", "A PERDERE"]:
        loaded = sum(m["quantity"] for m in movements if m["pallet_type"] == ptype and m["movement_type"] == "carico")
        unloaded = sum(m["quantity"] for m in movements if m["pallet_type"] == ptype and m["movement_type"] == "scarico")
        by_type[ptype] = {"loaded": loaded, "unloaded": unloaded, "balance": loaded - unloaded}
    
    client_map = {}
    for m in movements:
        cid = m["client_id"]
        if cid not in client_map:
            client_map[cid] = {"client_name": m["client_name"], "loaded": 0, "unloaded": 0}
        if m["movement_type"] == "carico":
            client_map[cid]["loaded"] += m["quantity"]
        else:
            client_map[cid]["unloaded"] += m["quantity"]
    
    by_client = [{"client_id": k, **v, "balance": v["loaded"] - v["unloaded"]} for k, v in client_map.items()]
    
    return ReportData(
        total_loaded=total_loaded,
        total_unloaded=total_unloaded,
        balance=total_loaded - total_unloaded,
        by_type=by_type,
        by_client=by_client,
        movements=[MovementResponse(**m) for m in movements]
    )

# Health check
@api_router.get("/health")
async def health():
    return {"status": "ok"}

app.include_router(api_router)

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.on_event("shutdown")
async def shutdown_db_client():
    client.close()
