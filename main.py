from fastapi import FastAPI, Depends, HTTPException, Request, Header
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, Session
from pydantic import BaseModel, Field
from typing import Optional, List, Literal, Any
from fastapi.staticfiles import StaticFiles
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from fastapi.security import OAuth2PasswordRequestForm
from jose import JWTError, jwt
from passlib.context import CryptContext
from datetime import datetime, timedelta, timezone

# Import models
from models import Base, User, ProductionProcessRecord, ProductionEquipmentRelation, RawMaterialTraceRelationAssoc

# Auth settings
SECRET_KEY = "change-this-secret-key"
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 60 * 8
pwd_context = CryptContext(schemes=["pbkdf2_sha256"], deprecated="auto")

# Database setup (SQLite)
SQLALCHEMY_DATABASE_URL = "sqlite:///./app.db"
engine = create_engine(
    SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False}
)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# Create tables
Base.metadata.create_all(bind=engine)

# Seed an admin user if none exists
with SessionLocal() as db:
    admin = db.query(User).filter(User.username == "admin").first()
    if not admin:
        hashed = pwd_context.hash("admin123")
        admin = User(username="admin", hashed_password=hashed, role="admin")
        db.add(admin)
        db.commit()

# Dependency

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

# Auth schemas
class Token(BaseModel):
    access_token: str
    token_type: str

class UserRead(BaseModel):
    id: int
    username: str
    role: str
    class Config:
        from_attributes = True

# 4.2.1 生产环节记录 schemas
class ProductionProcessCreate(BaseModel):
    processrecordid: str = Field(min_length=1, max_length=50)
    orderid: str = Field(min_length=1, max_length=50)
    partid: str = Field(min_length=1, max_length=50)
    processname: str = Field(min_length=1, max_length=50)
    workshopid: str = Field(min_length=1, max_length=50)
    starttime: Optional[datetime] = None
    endtime: Optional[datetime] = None
    equipmentids: str = Field(min_length=1, max_length=200)
    operatorid: str = Field(min_length=1, max_length=50)
    processstatus: Literal['待开始','进行中','已完成','异常终止'] = '待开始'
    abnormalreason: Optional[str] = None
    qualitycheckresult: Literal['合格','不合格','待检测'] = '待检测'
    processduration: Optional[int] = None

class ProductionProcessRead(BaseModel):
    processrecordid: str
    orderid: str
    partid: str
    processname: str
    workshopid: str
    starttime: datetime
    endtime: Optional[datetime]
    equipmentids: str
    operatorid: str
    processstatus: str
    abnormalreason: Optional[str]
    qualitycheckresult: str
    processduration: Optional[int]
    class Config:
        from_attributes = True

# 4.2.2 生产设备关联 schemas
class ProductionEquipmentRelationCreate(BaseModel):
    relationid: str = Field(min_length=1, max_length=50)
    processrecordid: str = Field(min_length=1, max_length=50)
    equipmentid: str = Field(min_length=1, max_length=50)
    usageduration_minutes: int = Field(ge=0)
    runningstatus: Literal['正常','异常'] = '正常'
    maintenanceneeded: Literal['有','无'] = '无'

class ProductionEquipmentRelationRead(BaseModel):
    relationid: str
    processrecordid: str
    equipmentid: str
    usageduration_minutes: int
    runningstatus: str
    maintenanceneeded: str
    class Config:
        from_attributes = True

# 4.2.2 原材料溯源关联 schemas
class RawMaterialTraceRelationCreate(BaseModel):
    relationid: str = Field(min_length=1, max_length=50)
    partid: str = Field(min_length=1, max_length=50)
    rawmaterialid: str = Field(min_length=1, max_length=50)
    rawmaterialusage: float = Field(ge=0)
    materialbatchno: str = Field(min_length=1, max_length=50)
    supplierid: str = Field(min_length=1, max_length=50)
    inboundtime: Optional[datetime] = None

class RawMaterialTraceRelationRead(BaseModel):
    relationid: str
    partid: str
    rawmaterialid: str
    rawmaterialusage: float
    materialbatchno: str
    supplierid: str
    inboundtime: datetime
    class Config:
        from_attributes = True

app = FastAPI()

# Mount static files and set up templates
app.mount("/static", StaticFiles(directory="static"), name="static")
templates = Jinja2Templates(directory="templates")

@app.get("/", response_model=dict)
async def root():
    return {"message": "Hello World"}

# Auth helpers
def verify_password(plain_password: str, hashed_password: str) -> bool:
    return pwd_context.verify(plain_password, hashed_password)

def get_password_hash(password: str) -> str:
    return pwd_context.hash(password)

def create_access_token(data: dict, expires_delta: Optional[timedelta] = None) -> str:
    to_encode = data.copy()
    expire = datetime.now(timezone.utc) + (expires_delta or timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES))
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)

def get_current_user(authorization: Optional[str] = Header(None), db: Session = Depends(get_db)) -> Any:
    token = (authorization or "").replace("Bearer ", "")
    if not token:
        raise HTTPException(status_code=401, detail="Not authenticated")
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        username: str = payload.get("sub")
        if username is None:
            raise HTTPException(status_code=401, detail="Invalid token")
    except JWTError:
        raise HTTPException(status_code=401, detail="Invalid token")
    user = db.query(User).filter(User.username == username).first()
    if user is None:
        raise HTTPException(status_code=401, detail="User not found")
    return user

def require_admin(user: Any = Depends(get_current_user)) -> Any:
    if user.role != "admin":
        raise HTTPException(status_code=403, detail="Admin privileges required")
    return user

@app.post("/auth/login", response_model=Token)
def login(form_data: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    user = db.query(User).filter(User.username == form_data.username).first()
    if not user or not verify_password(form_data.password, user.hashed_password):
        raise HTTPException(status_code=401, detail="Incorrect username or password")
    access_token = create_access_token({"sub": user.username})
    return {"access_token": access_token, "token_type": "bearer"}

@app.get("/me", response_model=UserRead)
def me(current: User = Depends(get_current_user)):
    return current

# Dashboard route
@app.get("/dashboard", response_class=HTMLResponse)
async def dashboard(request: Request):
    return templates.TemplateResponse("index.html", {"request": request})

# CRUD: 生产环节记录
@app.post("/production-process-records", response_model=ProductionProcessRead, status_code=201)
def create_production_process(payload: ProductionProcessCreate, db: Session = Depends(get_db), _: User = Depends(require_admin)):
    if db.query(ProductionProcessRecord).filter(ProductionProcessRecord.processrecordid == payload.processrecordid).first():
        raise HTTPException(status_code=400, detail="processrecordid already exists")
    starttime = payload.starttime or datetime.now(timezone.utc)
    rec = ProductionProcessRecord(
        processrecordid=payload.processrecordid,
        orderid=payload.orderid,
        partid=payload.partid,
        processname=payload.processname,
        workshopid=payload.workshopid,
        starttime=starttime,
        endtime=payload.endtime,
        equipmentids=payload.equipmentids,
        operatorid=payload.operatorid,
        processstatus=payload.processstatus,
        abnormalreason=payload.abnormalreason,
        qualitycheckresult=payload.qualitycheckresult,
        processduration=payload.processduration,
    )
    db.add(rec)
    db.commit()
    db.refresh(rec)
    return rec

@app.get("/production-process-records", response_model=List[ProductionProcessRead])
def list_production_process(db: Session = Depends(get_db)):
    return db.query(ProductionProcessRecord).order_by(ProductionProcessRecord.starttime.desc()).all()

@app.get("/production-process-records/{processrecordid}", response_model=ProductionProcessRead)
def get_production_process(processrecordid: str, db: Session = Depends(get_db)):
    rec = db.query(ProductionProcessRecord).filter(ProductionProcessRecord.processrecordid == processrecordid).first()
    if not rec:
        raise HTTPException(status_code=404, detail="ProductionProcessRecord not found")
    return rec

@app.delete("/production-process-records/{processrecordid}", status_code=204)
def delete_production_process(processrecordid: str, db: Session = Depends(get_db), _: User = Depends(require_admin)):
    rec = db.query(ProductionProcessRecord).filter(ProductionProcessRecord.processrecordid == processrecordid).first()
    if not rec:
        raise HTTPException(status_code=404, detail="ProductionProcessRecord not found")
    db.delete(rec)
    db.commit()
    return None

# CRUD: 生产设备关联
@app.post("/production-equipment-relations", response_model=ProductionEquipmentRelationRead, status_code=201)
def create_production_equipment_relation(payload: ProductionEquipmentRelationCreate, db: Session = Depends(get_db), _: User = Depends(require_admin)):
    if db.query(ProductionEquipmentRelation).filter(ProductionEquipmentRelation.relationid == payload.relationid).first():
        raise HTTPException(status_code=400, detail="relationid already exists")
    # ensure processrecord exists
    if not db.query(ProductionProcessRecord).filter(ProductionProcessRecord.processrecordid == payload.processrecordid).first():
        raise HTTPException(status_code=400, detail="processrecordid not found")
    rel = ProductionEquipmentRelation(
        relationid=payload.relationid,
        processrecordid=payload.processrecordid,
        equipmentid=payload.equipmentid,
        usageduration_minutes=payload.usageduration_minutes,
        runningstatus=payload.runningstatus,
        maintenanceneeded=payload.maintenanceneeded,
    )
    db.add(rel)
    db.commit()
    db.refresh(rel)
    return rel

@app.get("/production-equipment-relations", response_model=List[ProductionEquipmentRelationRead])
def list_production_equipment_relations(db: Session = Depends(get_db)):
    return db.query(ProductionEquipmentRelation).order_by(ProductionEquipmentRelation.relationid.desc()).all()

@app.get("/production-equipment-relations/{relationid}", response_model=ProductionEquipmentRelationRead)
def get_production_equipment_relation(relationid: str, db: Session = Depends(get_db)):
    rel = db.query(ProductionEquipmentRelation).filter(ProductionEquipmentRelation.relationid == relationid).first()
    if not rel:
        raise HTTPException(status_code=404, detail="ProductionEquipmentRelation not found")
    return rel

@app.delete("/production-equipment-relations/{relationid}", status_code=204)
def delete_production_equipment_relation(relationid: str, db: Session = Depends(get_db), _: User = Depends(require_admin)):
    rel = db.query(ProductionEquipmentRelation).filter(ProductionEquipmentRelation.relationid == relationid).first()
    if not rel:
        raise HTTPException(status_code=404, detail="ProductionEquipmentRelation not found")
    db.delete(rel)
    db.commit()
    return None

# CRUD: 原材料溯源关联
@app.post("/raw-material-trace-relations", response_model=RawMaterialTraceRelationRead, status_code=201)
def create_raw_material_trace_relation(payload: RawMaterialTraceRelationCreate, db: Session = Depends(get_db), _: User = Depends(require_admin)):
    if db.query(RawMaterialTraceRelationAssoc).filter(RawMaterialTraceRelationAssoc.relationid == payload.relationid).first():
        raise HTTPException(status_code=400, detail="relationid already exists")
    inboundtime = payload.inboundtime or datetime.now(timezone.utc)
    rel = RawMaterialTraceRelationAssoc(
        relationid=payload.relationid,
        partid=payload.partid,
        rawmaterialid=payload.rawmaterialid,
        rawmaterialusage=payload.rawmaterialusage,
        materialbatchno=payload.materialbatchno,
        supplierid=payload.supplierid,
        inboundtime=inboundtime,
    )
    db.add(rel)
    db.commit()
    db.refresh(rel)
    return rel

@app.get("/raw-material-trace-relations", response_model=List[RawMaterialTraceRelationRead])
def list_raw_material_trace_relations(db: Session = Depends(get_db)):
    return db.query(RawMaterialTraceRelationAssoc).order_by(RawMaterialTraceRelationAssoc.inboundtime.desc()).all()

@app.get("/raw-material-trace-relations/{relationid}", response_model=RawMaterialTraceRelationRead)
def get_raw_material_trace_relation(relationid: str, db: Session = Depends(get_db)):
    rel = db.query(RawMaterialTraceRelationAssoc).filter(RawMaterialTraceRelationAssoc.relationid == relationid).first()
    if not rel:
        raise HTTPException(status_code=404, detail="RawMaterialTraceRelation not found")
    return rel

@app.delete("/raw-material-trace-relations/{relationid}", status_code=204)
def delete_raw_material_trace_relation(relationid: str, db: Session = Depends(get_db), _: User = Depends(require_admin)):
    rel = db.query(RawMaterialTraceRelationAssoc).filter(RawMaterialTraceRelationAssoc.relationid == relationid).first()
    if not rel:
        raise HTTPException(status_code=404, detail="RawMaterialTraceRelation not found")
    db.delete(rel)
    db.commit()
    return None

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8000)
