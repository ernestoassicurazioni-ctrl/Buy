from fastapi import FastAPI, APIRouter, Depends, HTTPException, status, Header
from fastapi.responses import StreamingResponse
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
import io
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.units import mm
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT

def build_trip_grouped_table(movements, section_title, elements, section_style, normal_style, compact=False):
    """Build a PDF table grouping carico/scarico by trip_number on same rows."""
    if not movements:
        return
    
    elements.append(Paragraph(section_title, section_style))
    
    # Group by trip_number
    trip_groups = {}
    no_trip = []
    for m in movements:
        tn = m.get("trip_number", "").strip()
        if tn:
            if tn not in trip_groups:
                trip_groups[tn] = []
            trip_groups[tn].append(m)
        else:
            no_trip.append(m)
    
    # N.Viaggio | Data | Cliente | Luogo | Bancale | Carico | Scarico | Saldo
    header = ["N. Viaggio", "Data", "Cliente", "Luogo", "Bancale", "Carico", "Scarico", "Saldo"]
    table_data = [header]
    row_trip_starts = []
    
    sorted_trips = sorted(trip_groups.items(), key=lambda x: x[1][0].get("movement_date", x[1][0]["created_at"]), reverse=True)
    for trip_num, trip_movs in sorted_trips:
        pallet_agg = {}
        first_m = trip_movs[0]
        # Collect unique locations
        locations = list(dict.fromkeys(m.get("location", "").strip() for m in trip_movs if m.get("location", "").strip()))
        location_str = ", ".join(locations)[:20] if locations else "-"
        
        for m in trip_movs:
            pt = m["pallet_type"]
            if pt not in pallet_agg:
                pallet_agg[pt] = {"carico": 0, "scarico": 0}
            pallet_agg[pt][m["movement_type"]] += m["quantity"]
        
        try:
            date_str = datetime.fromisoformat(first_m.get("movement_date", first_m["created_at"])).strftime("%d/%m/%Y")
        except (ValueError, TypeError):
            date_str = "-"
        
        client = first_m["client_name"][:16]
        trip_start = len(table_data)
        row_trip_starts.append((trip_start, trip_start + len(pallet_agg) - 1))
        
        first_row = True
        for pt, vals in pallet_agg.items():
            c = vals["carico"]
            s = vals["scarico"]
            saldo = c - s
            saldo_str = f"+{saldo}" if saldo > 0 else str(saldo)
            row = [
                trip_num if first_row else "",
                date_str if first_row else "",
                client if first_row else "",
                location_str if first_row else "",
                pt,
                str(c) if c > 0 else "-",
                str(s) if s > 0 else "-",
                saldo_str,
            ]
            table_data.append(row)
            first_row = False
    
    # Movements without trip_number
    for m in no_trip:
        try:
            date_str = datetime.fromisoformat(m.get("movement_date", m["created_at"])).strftime("%d/%m/%Y")
        except (ValueError, TypeError):
            date_str = "-"
        loc = m.get("location", "").strip()[:20] or "-"
        c = m["quantity"] if m["movement_type"] == "carico" else 0
        s = m["quantity"] if m["movement_type"] == "scarico" else 0
        saldo = c - s
        saldo_str = f"+{saldo}" if saldo > 0 else str(saldo)
        table_data.append([
            "-",
            date_str,
            m["client_name"][:16],
            loc,
            m["pallet_type"],
            str(c) if c > 0 else "-",
            str(s) if s > 0 else "-",
            saldo_str,
        ])
    
    fs_h = 7 if compact else 8
    fs_b = 6.5 if compact else 7
    table = Table(table_data, colWidths=[24*mm, 20*mm, 30*mm, 24*mm, 20*mm, 16*mm, 16*mm, 16*mm])
    style_commands = [
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#1E293B')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, 0), fs_h),
        ('FONTSIZE', (0, 1), (-1, -1), fs_b),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('ALIGN', (0, 0), (0, -1), 'LEFT'),
        ('ALIGN', (2, 0), (3, -1), 'LEFT'),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#CBD5E1')),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.HexColor('#F8FAFC'), colors.white]),
        ('TOPPADDING', (0, 0), (-1, -1), 4),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
    ]
    # Merge cells for multi-row trips (trip_number, date, client, location)
    for start, end in row_trip_starts:
        if end > start:
            for col in [0, 1, 2, 3]:
                style_commands.append(('SPAN', (col, start), (col, end)))
                style_commands.append(('VALIGN', (col, start), (col, end), 'MIDDLE'))
        style_commands.append(('LINEAFTER', (0, start), (0, end), 2, colors.HexColor('#3B82F6')))
    
    table.setStyle(TableStyle(style_commands))
    elements.append(table)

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
    trip_number: Optional[str] = ""
    notes: Optional[str] = ""
    location: Optional[str] = ""
    movement_date: Optional[str] = ""  # User-specified date DD/MM/YYYY

class BatchMovementCreate(BaseModel):
    movement_type: str
    items: List[PalletItem]
    client_id: str
    client_name: str
    trip_number: Optional[str] = ""
    notes: Optional[str] = ""
    location: Optional[str] = ""
    movement_date: Optional[str] = ""  # User-specified date DD/MM/YYYY

class MovementResponse(BaseModel):
    id: str
    movement_type: str
    pallet_type: str
    quantity: int
    client_id: str
    client_name: str
    trip_number: str
    notes: str
    location: str
    user_id: str
    created_at: str
    movement_date: str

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

def resolve_movement_date(movement_date_str: Optional[str]) -> str:
    """Convert DD/MM/YYYY to ISO format, or return current UTC time."""
    if movement_date_str and movement_date_str.strip():
        try:
            parts = movement_date_str.strip().split('/')
            if len(parts) == 3:
                day, month, year = int(parts[0]), int(parts[1]), int(parts[2])
                dt = datetime(year, month, day, 12, 0, 0, tzinfo=timezone.utc)
                return dt.isoformat()
        except (ValueError, IndexError):
            pass
    return datetime.now(timezone.utc).isoformat()

@api_router.get("/movements", response_model=List[MovementResponse])
async def get_movements(user: dict = Depends(get_current_user), client_id: Optional[str] = None, movement_type: Optional[str] = None, pallet_type: Optional[str] = None, trip_number: Optional[str] = None, search: Optional[str] = None):
    query = {"user_id": user["id"]}
    if client_id:
        query["client_id"] = client_id
    if movement_type:
        query["movement_type"] = movement_type
    if pallet_type:
        query["pallet_type"] = pallet_type
    if trip_number:
        query["trip_number"] = trip_number
    
    movements = await db.movements.find(query, {"_id": 0}).sort("movement_date", -1).to_list(1000)
    # Backward compat: add missing fields
    for m in movements:
        if "movement_date" not in m:
            m["movement_date"] = m["created_at"]
        if "trip_number" not in m:
            m["trip_number"] = ""
    
    # Search by trip_number (partial match)
    if search and search.strip():
        s = search.strip().lower()
        movements = [m for m in movements if s in m.get("trip_number", "").lower() or s in m.get("client_name", "").lower()]
    
    return [MovementResponse(**m) for m in movements]

@api_router.post("/movements", response_model=MovementResponse)
async def create_movement(data: MovementCreate, user: dict = Depends(get_current_user)):
    if data.quantity <= 0:
        raise HTTPException(status_code=400, detail="Quantità deve essere maggiore di zero")
    
    mov_date = resolve_movement_date(data.movement_date)
    movement_doc = {
        "id": str(uuid.uuid4()),
        "movement_type": data.movement_type,
        "pallet_type": data.pallet_type,
        "quantity": data.quantity,
        "client_id": data.client_id,
        "client_name": data.client_name,
        "trip_number": data.trip_number or "",
        "notes": data.notes or "",
        "location": data.location or "",
        "user_id": user["id"],
        "created_at": datetime.now(timezone.utc).isoformat(),
        "movement_date": mov_date,
    }
    await db.movements.insert_one(movement_doc)
    return MovementResponse(**{k: v for k, v in movement_doc.items() if k != "_id"})

@api_router.post("/movements/batch", response_model=List[MovementResponse])
async def create_batch_movements(data: BatchMovementCreate, user: dict = Depends(get_current_user)):
    created = []
    mov_date = resolve_movement_date(data.movement_date)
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
            "trip_number": data.trip_number or "",
            "notes": data.notes or "",
            "location": data.location or "",
            "user_id": user["id"],
            "created_at": datetime.now(timezone.utc).isoformat(),
            "movement_date": mov_date,
        }
        await db.movements.insert_one(movement_doc)
        created.append(MovementResponse(**{k: v for k, v in movement_doc.items() if k != "_id"}))
    if not created:
        raise HTTPException(status_code=400, detail="Nessun bancale con quantità valida")
    return created

@api_router.get("/movements/balance")
async def get_client_balance(user: dict = Depends(get_current_user), client_id: Optional[str] = None):
    query = {"user_id": user["id"]}
    if client_id:
        query["client_id"] = client_id
    movements = await db.movements.find(query, {"_id": 0}).to_list(10000)
    balance = {}
    for ptype in ["EPAL", "EUR", "A PERDERE"]:
        loaded = sum(m["quantity"] for m in movements if m["pallet_type"] == ptype and m["movement_type"] == "carico")
        unloaded = sum(m["quantity"] for m in movements if m["pallet_type"] == ptype and m["movement_type"] == "scarico")
        balance[ptype] = loaded - unloaded
    return balance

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
    for m in all_movements:
        if "movement_date" not in m:
            m["movement_date"] = m["created_at"]
        if "trip_number" not in m:
            m["trip_number"] = ""
    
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
    for m in movements:
        if "movement_date" not in m:
            m["movement_date"] = m["created_at"]
        if "trip_number" not in m:
            m["trip_number"] = ""
    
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

# Movements PDF export (monthly)
@api_router.get("/movements/export-pdf")
async def export_movements_pdf(token: Optional[str] = None, month: Optional[int] = None, year: Optional[int] = None):
    if not token:
        raise HTTPException(status_code=401, detail="Token mancante")
    try:
        if token.startswith("Bearer "):
            token = token[7:]
        payload = jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALGORITHM])
        user_id = payload.get("user_id")
        user = await db.users.find_one({"id": user_id}, {"_id": 0})
        if not user:
            raise HTTPException(status_code=401, detail="Utente non trovato")
    except Exception:
        raise HTTPException(status_code=401, detail="Token non valido")

    now = datetime.now(timezone.utc)
    target_month = month or now.month
    target_year = year or now.year
    
    # Date range for month
    month_start = datetime(target_year, target_month, 1, tzinfo=timezone.utc)
    if target_month == 12:
        month_end = datetime(target_year + 1, 1, 1, tzinfo=timezone.utc)
    else:
        month_end = datetime(target_year, target_month + 1, 1, tzinfo=timezone.utc)

    all_movements = await db.movements.find({"user_id": user_id}, {"_id": 0}).to_list(10000)
    # Filter by movement_date within month
    movements = []
    for m in all_movements:
        md = m.get("movement_date", m["created_at"])
        try:
            dt = datetime.fromisoformat(md)
            if month_start <= dt.replace(tzinfo=timezone.utc) < month_end:
                m["movement_date"] = md
                movements.append(m)
        except (ValueError, TypeError):
            pass
    movements.sort(key=lambda x: x.get("movement_date", x["created_at"]), reverse=True)

    month_names_it = ["", "Gennaio", "Febbraio", "Marzo", "Aprile", "Maggio", "Giugno",
                       "Luglio", "Agosto", "Settembre", "Ottobre", "Novembre", "Dicembre"]
    month_label = f"{month_names_it[target_month]} {target_year}"

    # Generate PDF
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4, topMargin=20*mm, bottomMargin=20*mm, leftMargin=15*mm, rightMargin=15*mm)
    elements = []
    styles = getSampleStyleSheet()

    title_style = ParagraphStyle('CustomTitle', parent=styles['Title'], fontSize=22, textColor=colors.HexColor('#0F172A'), spaceAfter=6)
    subtitle_style = ParagraphStyle('CustomSubtitle', parent=styles['Normal'], fontSize=12, textColor=colors.HexColor('#64748B'), spaceAfter=20)
    section_style = ParagraphStyle('Section', parent=styles['Heading2'], fontSize=14, textColor=colors.HexColor('#0F172A'), spaceBefore=16, spaceAfter=8)
    normal_style = ParagraphStyle('CustomNormal', parent=styles['Normal'], fontSize=10, textColor=colors.HexColor('#334155'))

    elements.append(Paragraph("ISOC PALLET", title_style))
    elements.append(Paragraph(f"Scarico Completo Movimenti - {month_label}", subtitle_style))
    elements.append(Paragraph(f"Operatore: {user['name']} - {user.get('company', '')}", normal_style))
    elements.append(Spacer(1, 8*mm))

    total_loaded = sum(m["quantity"] for m in movements if m["movement_type"] == "carico")
    total_unloaded = sum(m["quantity"] for m in movements if m["movement_type"] == "scarico")

    elements.append(Paragraph("Riepilogo Mese", section_style))
    summary_data = [
        ["Totale Caricati", "Totale Scaricati", "Saldo", "N. Movimenti"],
        [str(total_loaded), str(total_unloaded), str(total_loaded - total_unloaded), str(len(movements))]
    ]
    summary_table = Table(summary_data, colWidths=[45*mm, 45*mm, 45*mm, 45*mm])
    summary_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#F59E0B')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, -1), 11),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#CBD5E1')),
        ('BACKGROUND', (0, 1), (-1, -1), colors.HexColor('#F8FAFC')),
        ('TOPPADDING', (0, 0), (-1, -1), 8),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 8),
    ]))
    elements.append(summary_table)
    elements.append(Spacer(1, 6*mm))

    # All movements - grouped by trip
    build_trip_grouped_table(movements, f"Elenco Completo Movimenti ({len(movements)})", elements, section_style, normal_style, compact=True)
    
    if not movements:
        elements.append(Paragraph("Nessun movimento registrato per questo mese.", normal_style))

    elements.append(Spacer(1, 10*mm))
    footer_style = ParagraphStyle('Footer', parent=styles['Normal'], fontSize=8, textColor=colors.HexColor('#94A3B8'), alignment=TA_CENTER)
    elements.append(Paragraph(f"Generato da Isoc Pallet il {now.strftime('%d/%m/%Y alle %H:%M')}", footer_style))

    doc.build(elements)
    buffer.seek(0)

    filename = f"isoc_pallet_movimenti_{month_names_it[target_month].lower()}_{target_year}.pdf"
    return StreamingResponse(
        buffer,
        media_type="application/pdf",
        headers={"Content-Disposition": f"attachment; filename={filename}"}
    )

# PDF Report
@api_router.get("/reports/pdf")
async def get_report_pdf(token: Optional[str] = None, period: Optional[str] = "monthly", client_id: Optional[str] = None):
    # Auth via query param for direct download
    if not token:
        raise HTTPException(status_code=401, detail="Token mancante")
    try:
        if token.startswith("Bearer "):
            token = token[7:]
        payload = jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALGORITHM])
        user_id = payload.get("user_id")
        user = await db.users.find_one({"id": user_id}, {"_id": 0})
        if not user:
            raise HTTPException(status_code=401, detail="Utente non trovato")
    except Exception:
        raise HTTPException(status_code=401, detail="Token non valido")

    # Date range
    now = datetime.now(timezone.utc)
    if period == "weekly":
        start_date = (now - timedelta(days=7)).isoformat()
        period_label = "Settimanale"
    elif period == "yearly":
        start_date = (now - timedelta(days=365)).isoformat()
        period_label = "Annuale"
    else:
        start_date = (now - timedelta(days=30)).isoformat()
        period_label = "Mensile"

    query = {"user_id": user_id, "created_at": {"$gte": start_date}}
    if client_id:
        query["client_id"] = client_id
    movements = await db.movements.find(query, {"_id": 0}).sort("created_at", -1).to_list(10000)
    clients = await db.clients.find({"user_id": user_id}, {"_id": 0}).to_list(1000)

    # Generate PDF
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4, topMargin=20*mm, bottomMargin=20*mm, leftMargin=15*mm, rightMargin=15*mm)
    elements = []
    styles = getSampleStyleSheet()

    title_style = ParagraphStyle('CustomTitle', parent=styles['Title'], fontSize=22, textColor=colors.HexColor('#0F172A'), spaceAfter=6)
    subtitle_style = ParagraphStyle('CustomSubtitle', parent=styles['Normal'], fontSize=12, textColor=colors.HexColor('#64748B'), spaceAfter=20)
    section_style = ParagraphStyle('Section', parent=styles['Heading2'], fontSize=14, textColor=colors.HexColor('#0F172A'), spaceBefore=16, spaceAfter=8)
    normal_style = ParagraphStyle('CustomNormal', parent=styles['Normal'], fontSize=10, textColor=colors.HexColor('#334155'))

    # Header
    elements.append(Paragraph("ISOC PALLET", title_style))
    elements.append(Paragraph(f"Report {period_label} - {now.strftime('%d/%m/%Y')}", subtitle_style))
    elements.append(Paragraph(f"Operatore: {user['name']} - {user.get('company', '')}", normal_style))
    elements.append(Spacer(1, 10*mm))

    # Summary
    total_loaded = sum(m["quantity"] for m in movements if m["movement_type"] == "carico")
    total_unloaded = sum(m["quantity"] for m in movements if m["movement_type"] == "scarico")
    balance = total_loaded - total_unloaded

    elements.append(Paragraph("Riepilogo Generale", section_style))
    summary_data = [
        ["Totale Caricati", "Totale Scaricati", "Saldo"],
        [str(total_loaded), str(total_unloaded), str(balance)]
    ]
    summary_table = Table(summary_data, colWidths=[60*mm, 60*mm, 60*mm])
    summary_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#F59E0B')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, -1), 11),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#CBD5E1')),
        ('BACKGROUND', (0, 1), (-1, -1), colors.HexColor('#F8FAFC')),
        ('TOPPADDING', (0, 0), (-1, -1), 8),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 8),
    ]))
    elements.append(summary_table)
    elements.append(Spacer(1, 6*mm))

    # By pallet type
    elements.append(Paragraph("Dettaglio per Tipo Bancale", section_style))
    type_data = [["Tipo", "Caricati", "Scaricati", "Saldo"]]
    for ptype in ["EPAL", "EUR", "A PERDERE"]:
        loaded = sum(m["quantity"] for m in movements if m["pallet_type"] == ptype and m["movement_type"] == "carico")
        unloaded = sum(m["quantity"] for m in movements if m["pallet_type"] == ptype and m["movement_type"] == "scarico")
        type_data.append([ptype, str(loaded), str(unloaded), str(loaded - unloaded)])

    type_table = Table(type_data, colWidths=[45*mm, 45*mm, 45*mm, 45*mm])
    type_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#1E293B')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, -1), 10),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#CBD5E1')),
        ('BACKGROUND', (0, 1), (-1, -1), colors.HexColor('#F8FAFC')),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.HexColor('#F8FAFC'), colors.white]),
        ('TOPPADDING', (0, 0), (-1, -1), 6),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
    ]))
    elements.append(type_table)
    elements.append(Spacer(1, 6*mm))

    # By client
    client_map = {}
    for m in movements:
        cid = m["client_id"]
        if cid not in client_map:
            client_map[cid] = {"client_name": m["client_name"], "loaded": 0, "unloaded": 0}
        if m["movement_type"] == "carico":
            client_map[cid]["loaded"] += m["quantity"]
        else:
            client_map[cid]["unloaded"] += m["quantity"]

    if client_map:
        elements.append(Paragraph("Dettaglio per Cliente", section_style))
        client_data = [["Cliente", "Caricati", "Scaricati", "Saldo"]]
        for cid, cdata in client_map.items():
            client_data.append([
                cdata["client_name"],
                str(cdata["loaded"]),
                str(cdata["unloaded"]),
                str(cdata["loaded"] - cdata["unloaded"])
            ])
        client_table = Table(client_data, colWidths=[70*mm, 35*mm, 35*mm, 40*mm])
        client_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#1E293B')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, -1), 10),
            ('ALIGN', (1, 0), (-1, -1), 'CENTER'),
            ('ALIGN', (0, 0), (0, -1), 'LEFT'),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#CBD5E1')),
            ('BACKGROUND', (0, 1), (-1, -1), colors.HexColor('#F8FAFC')),
            ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.HexColor('#F8FAFC'), colors.white]),
            ('TOPPADDING', (0, 0), (-1, -1), 6),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
        ]))
        elements.append(client_table)
        elements.append(Spacer(1, 6*mm))

    # Movements list - grouped by trip
    if movements:
        build_trip_grouped_table(movements, "Elenco Movimenti", elements, section_style, normal_style, compact=False)

    # Footer
    elements.append(Spacer(1, 10*mm))
    footer_style = ParagraphStyle('Footer', parent=styles['Normal'], fontSize=8, textColor=colors.HexColor('#94A3B8'), alignment=TA_CENTER)
    elements.append(Paragraph(f"Generato da Isoc Pallet il {now.strftime('%d/%m/%Y alle %H:%M')}", footer_style))

    doc.build(elements)
    buffer.seek(0)

    filename = f"isoc_pallet_report_{period}_{now.strftime('%Y%m%d')}.pdf"
    return StreamingResponse(
        buffer,
        media_type="application/pdf",
        headers={"Content-Disposition": f"attachment; filename={filename}"}
    )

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
