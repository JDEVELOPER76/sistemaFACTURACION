import sys
import os
from fastapi import FastAPI, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from fastapi.middleware.cors import CORSMiddleware
from jose import JWTError, jwt
from passlib.context import CryptContext
from datetime import datetime, timedelta
from pydantic import BaseModel
import json
import sqlite3

# Add the project root to the Python path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')))

# --- Configuration ---
SECRET_KEY = "your-secret-key"
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 30

# --- Database Paths ---
BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
DB_DIR = os.path.join(BASE_DIR, "BASE DE DATOS")
JSON_DIR = os.path.join(BASE_DIR, "JSON")

DB_PRODUCTOS = os.path.join(DB_DIR, "productos.db")
DB_VENTAS = os.path.join(DB_DIR, "ventas.db")
ADMIN_FILE = os.path.join(JSON_DIR, "admin.json")
USERS_FILE = os.path.join(JSON_DIR, "usuarios.json")
EMPRESA_FILE = os.path.join(JSON_DIR, "empresa.json")
COUNTER_FILE = os.path.join(JSON_DIR, "factura_counter.json")

# --- FastAPI App ---
app = FastAPI()

@app.on_event("startup")
async def startup_event():
    """
    Initializes necessary data files on application startup,
    mimicking the behavior of the original desktop application.
    """
    os.makedirs(JSON_DIR, exist_ok=True)

    # Create admin.json if it doesn't exist
    if not os.path.exists(ADMIN_FILE):
        default_admin = [{"id": "0", "nombre": "PREDETERMINADO", "usuario": "admin", "contraseña": "admin"}]
        with open(ADMIN_FILE, 'w', encoding='utf-8') as f:
            json.dump(default_admin, f, indent=4, ensure_ascii=False)

    # Create usuarios.json if it doesn't exist
    if not os.path.exists(USERS_FILE):
        with open(USERS_FILE, 'w', encoding='utf-8') as f:
            json.dump([], f, indent=4, ensure_ascii=False)

    # Create empresa.json if it doesn't exist
    if not os.path.exists(EMPRESA_FILE):
        default_empresa = {
            "nombre": "NOMBRE DE LA EMPRESA",
            "direccion": "Tu dirección aquí",
            "telefono": "TELEFONO",
            "email": "sftucan@ejemplo.com"
        }
        with open(EMPRESA_FILE, 'w', encoding='utf-8') as f:
            json.dump(default_empresa, f, indent=4, ensure_ascii=False)

    # Create factura_counter.json if it doesn't exist
    if not os.path.exists(COUNTER_FILE):
        with open(COUNTER_FILE, 'w', encoding='utf-8') as f:
            json.dump({"ultimo": 0}, f, indent=4, ensure_ascii=False)

# --- CORS Middleware ---
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# --- Security ---
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="token")

# --- Models ---
class Token(BaseModel):
    access_token: str
    token_type: str

class TokenData(BaseModel):
    username: str | None = None

class User(BaseModel):
    username: str
    password: str
    role: str

class Product(BaseModel):
    id: int | None = None
    nombre: str
    descripcion: str
    stock: int
    precio_1: float
    precio_2: float
    precio_3: float

class Sale(BaseModel):
    productos: list
    total: float
    tipo_precio: str

class Company(BaseModel):
    nombre: str
    direccion: str
    telefono: str
    email: str

# --- Helper Functions ---
def get_user(username: str):
    # Check admin users
    with open(ADMIN_FILE, 'r') as f:
        admins = json.load(f)
    for admin in admins:
        if admin["usuario"] == username:
            return {"username": admin["usuario"], "password": admin["contraseña"], "role": "admin"}
    # Check sales users
    with open(USERS_FILE, 'r') as f:
        users = json.load(f)
    for user in users:
        if user["usuario"] == username:
            return {"username": user["usuario"], "password": user["contraseña"], "role": "sales"}
    return None

def verify_password(plain_password, hashed_password):
    # For this project, passwords are not hashed
    return plain_password == hashed_password

def create_access_token(data: dict, expires_delta: timedelta | None = None):
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(minutes=15)
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt

async def get_current_user(token: str = Depends(oauth2_scheme)):
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        username: str = payload.get("sub")
        if username is None:
            raise credentials_exception
        token_data = TokenData(username=username)
    except JWTError:
        raise credentials_exception
    user = get_user(token_data.username)
    if user is None:
        raise credentials_exception
    return user

# --- Routes ---
@app.post("/token", response_model=Token)
async def login_for_access_token(form_data: OAuth2PasswordRequestForm = Depends()):
    user = get_user(form_data.username)
    if not user or not verify_password(form_data.password, user["password"]):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    access_token_expires = timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = create_access_token(
        data={"sub": user["username"]}, expires_delta=access_token_expires
    )
    return {"access_token": access_token, "token_type": "bearer"}

# --- Product Routes ---
@app.post("/productos", response_model=Product, status_code=status.HTTP_201_CREATED)
def create_product(product: Product, current_user: User = Depends(get_current_user)):
    if current_user["role"] != "admin":
        raise HTTPException(status_code=403, detail="Not authorized")
    conn = sqlite3.connect(DB_PRODUCTOS)
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO productos (nombre, descripcion, stock, precio_1, precio_2, precio_3) VALUES (?, ?, ?, ?, ?, ?)",
        (product.nombre, product.descripcion, product.stock, product.precio_1, product.precio_2, product.precio_3)
    )
    conn.commit()
    product.id = cursor.lastrowid
    conn.close()
    return product

@app.get("/productos", response_model=list[Product])
def get_products():
    conn = sqlite3.connect(DB_PRODUCTOS)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    cursor.execute("SELECT id, nombre, descripcion, stock, precio_1, precio_2, precio_3 FROM productos")
    products = [Product(**row) for row in cursor.fetchall()]
    conn.close()
    return products

@app.put("/productos/{product_id}", response_model=Product)
def update_product(product_id: int, product: Product, current_user: User = Depends(get_current_user)):
    if current_user["role"] != "admin":
        raise HTTPException(status_code=403, detail="Not authorized")
    conn = sqlite3.connect(DB_PRODUCTOS)
    cursor = conn.cursor()
    cursor.execute(
        "UPDATE productos SET nombre=?, descripcion=?, stock=?, precio_1=?, precio_2=?, precio_3=? WHERE id=?",
        (product.nombre, product.descripcion, product.stock, product.precio_1, product.precio_2, product.precio_3, product_id)
    )
    conn.commit()
    conn.close()
    return {**product.dict(), "id": product_id}

@app.delete("/productos/{product_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_product(product_id: int, current_user: User = Depends(get_current_user)):
    if current_user["role"] != "admin":
        raise HTTPException(status_code=403, detail="Not authorized")
    conn = sqlite3.connect(DB_PRODUCTOS)
    cursor = conn.cursor()
    cursor.execute("DELETE FROM productos WHERE id=?", (product_id,))
    conn.commit()
    conn.close()
    return

# --- Sales Routes ---
@app.post("/ventas", status_code=status.HTTP_201_CREATED)
def create_sale(sale: Sale, current_user: User = Depends(get_current_user)):
    conn_ventas = sqlite3.connect(DB_VENTAS)
    cursor_ventas = conn_ventas.cursor()
    productos_str = "|".join([f"{p['nombre']}({p['cantidad']} x ${p['precio']:.2f})" for p in sale.productos])
    fecha_hora_actual = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    cursor_ventas.execute("INSERT INTO ventas (fecha, total, productos, tipo_precio) VALUES (?, ?, ?, ?)",
                           (fecha_hora_actual, sale.total, productos_str, sale.tipo_precio))
    conn_ventas.commit()
    conn_ventas.close()
    # Update stock
    conn_productos = sqlite3.connect(DB_PRODUCTOS)
    cursor_productos = conn_productos.cursor()
    for producto in sale.productos:
        cursor_productos.execute("UPDATE productos SET stock = stock - ? WHERE nombre = ?", (producto['cantidad'], producto['nombre']))
    conn_productos.commit()
    conn_productos.close()
    return {"message": "Sale created successfully"}

@app.get("/ventas")
def get_sales(current_user: User = Depends(get_current_user)):
    if current_user["role"] != "admin":
        raise HTTPException(status_code=403, detail="Not authorized")
    conn = sqlite3.connect(DB_VENTAS)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    cursor.execute("SELECT fecha, total, productos, tipo_precio FROM ventas ORDER BY fecha DESC")
    sales = cursor.fetchall()
    conn.close()
    return sales

# --- User Management Routes ---
@app.get("/usuarios", response_model=list[User])
def get_users(current_user: User = Depends(get_current_user)):
    if current_user["role"] != "admin":
        raise HTTPException(status_code=403, detail="Not authorized")
    with open(USERS_FILE, 'r') as f:
        users = json.load(f)
    return [User(username=u["usuario"], password="", role="sales") for u in users]

@app.post("/usuarios", response_model=User, status_code=status.HTTP_201_CREATED)
def create_user(user: User, current_user: User = Depends(get_current_user)):
    if current_user["role"] != "admin":
        raise HTTPException(status_code=403, detail="Not authorized")
    with open(USERS_FILE, 'r+') as f:
        users = json.load(f)
        new_user = {
            "id": str(len(users) + 1),
            "nombre": user.username,
            "usuario": user.username,
            "contraseña": user.password
        }
        users.append(new_user)
        f.seek(0)
        json.dump(users, f, indent=4)
    return User(username=user.username, password="", role="sales")

@app.delete("/usuarios/{username}", status_code=status.HTTP_204_NO_CONTENT)
def delete_user(username: str, current_user: User = Depends(get_current_user)):
    if current_user["role"] != "admin":
        raise HTTPException(status_code=403, detail="Not authorized")
    with open(USERS_FILE, 'r+') as f:
        users = json.load(f)
        updated_users = [u for u in users if u["usuario"] != username]
        f.seek(0)
        f.truncate()
        json.dump(updated_users, f, indent=4)
    return

# --- Company Info Routes ---
@app.get("/empresa", response_model=Company)
def get_company_info():
    with open(EMPRESA_FILE, 'r') as f:
        company_data = json.load(f)
    return Company(**company_data)

@app.put("/empresa", status_code=status.HTTP_204_NO_CONTENT)
def update_company_info(company: Company, current_user: User = Depends(get_current_user)):
    if current_user["role"] != "admin":
        raise HTTPException(status_code=403, detail="Not authorized")
    with open(EMPRESA_FILE, 'w') as f:
        json.dump(company.dict(), f, indent=4)
    return

# --- Root ---
@app.get("/")
def read_root():
    return {"message": "Welcome to the TUCAN API"}