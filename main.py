from fastapi import FastAPI, Request, Form, Depends, HTTPException, status
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from fastapi.security import HTTPBasic, HTTPBasicCredentials
from sqlalchemy import Column, Integer, String, create_engine
from sqlalchemy.orm import sessionmaker, declarative_base, Session
import secrets

app = FastAPI(title="Symbiosis Free Fire Tournament")

# ---------- Database setup (SQLite, persists on disk) ----------

DATABASE_URL = "sqlite:///./tournament.db"

engine = create_engine(
    DATABASE_URL, connect_args={"check_same_thread": False}
)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()


class Registration(Base):
    __tablename__ = "registrations"

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String, index=True)
    unique_id = Column(String, index=True)


# Create tables
Base.metadata.create_all(bind=engine)


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# ---------- Static files & templates ----------

app.mount("/static", StaticFiles(directory="static"), name="static")
templates = Jinja2Templates(directory="templates")

security = HTTPBasic()

ADMIN_USERNAME = "admin"
ADMIN_PASSWORD = "symbiosis123"


def get_current_admin(credentials: HTTPBasicCredentials = Depends(security)):
    correct_username = secrets.compare_digest(credentials.username, ADMIN_USERNAME)
    correct_password = secrets.compare_digest(credentials.password, ADMIN_PASSWORD)
    if not (correct_username and correct_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid credentials",
            headers={"WWW-Authenticate": "Basic"},
        )
    return credentials.username


# ---------- Routes ----------

@app.get("/", response_class=HTMLResponse)
async def landing(request: Request):
    """Home page with intro + CTA."""
    return templates.TemplateResponse(
        "home.html",
        {
            "request": request,
            "event_name": "Symbiosis College of Engineering Free Fire Tournament",
            "prize_pool": "₹50,000",
        },
    )


@app.get("/register", response_class=HTMLResponse)
async def register_page(request: Request):
    """Registration page with form."""
    return templates.TemplateResponse(
        "register.html",
        {
            "request": request,
            "event_name": "Symbiosis College of Engineering Free Fire Tournament",
            "prize_pool": "₹50,000",
        },
    )


@app.post("/register", response_class=HTMLResponse)
async def register_submit(
    request: Request,
    email: str = Form(...),
    unique_id: str = Form(...),
    agree_rules: bool = Form(False),
    db: Session = Depends(get_db),
):
    # Ensure they agreed to rules
    if not agree_rules:
        return templates.TemplateResponse(
            "register.html",
            {
                "request": request,
                "event_name": "Symbiosis College of Engineering Free Fire Tournament",
                "prize_pool": "₹50,000",
                "error": "You must agree to the rules to register.",
                "email": email,
                "unique_id": unique_id,
            },
            status_code=400,
        )

    # Save to database
    reg = Registration(email=email, unique_id=unique_id)
    db.add(reg)
    db.commit()
    db.refresh(reg)

    return templates.TemplateResponse(
        "success.html",
        {"request": request, "email": email, "unique_id": unique_id},
    )


@app.get("/admin", response_class=HTMLResponse)
async def admin_dashboard(
    request: Request,
    admin: str = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    registrations = db.query(Registration).order_by(Registration.id.asc()).all()
    return templates.TemplateResponse(
        "admin.html",
        {
            "request": request,
            "registrations": registrations,
            "total": len(registrations),
        },
    )