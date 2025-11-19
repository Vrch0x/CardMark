from fastapi import FastAPI
from pydantic import BaseModel
import sqlite3, datetime, uuid, json, os, smtplib
from email.mime.text import MIMEText

DB = "db.sqlite3"
ADMIN_EMAIL = os.getenv("ADMIN_EMAIL", "ops@example.com")
SMTP_HOST = os.getenv("SMTP_HOST", "localhost")
SMTP_PORT = int(os.getenv("SMTP_PORT", "25"))

app = FastAPI()

def init_db():
    with sqlite3.connect(DB) as c:
        c.execute("""CREATE TABLE IF NOT EXISTS orders (
            order_id TEXT PRIMARY KEY,
            card_id TEXT,
            name TEXT,
            price TEXT,
            customer_address TEXT,
            status TEXT,
            created_at TEXT,
            meta TEXT
        )""")
init_db()

class OrderIn(BaseModel):
    card_id: str
    name: str
    price: str
    customer_address: str

def send_order_email(order_id, order: OrderIn):
    body = f"""Nuovo ordine {order_id}

Carta: {order.name}
Prezzo: {order.price}
Indirizzo cliente:
{order.customer_address}
"""
    msg = MIMEText(body)
    msg['Subject'] = f"Nuovo ordine {order_id}"
    msg['From'] = ADMIN_EMAIL
    msg['To'] = ADMIN_EMAIL

    try:
        with smtplib.SMTP(SMTP_HOST, SMTP_PORT) as s:
            s.sendmail(ADMIN_EMAIL, [ADMIN_EMAIL], msg.as_string())
    except Exception as e:
        print("Errore invio email:", e)

@app.post("/api/order")
async def create_order(o: OrderIn):
    oid = str(uuid.uuid4())
    now = datetime.datetime.utcnow().isoformat()

    with sqlite3.connect(DB) as c:
        c.execute("INSERT INTO orders VALUES (?,?,?,?,?,?,?,?)",
                  (oid, o.card_id, o.name, o.price, o.customer_address, "pending", now, json.dumps({})))

    send_order_email(oid, o)
    return {"order_id": oid}

@app.get("/admin/orders")
def list_orders():
    with sqlite3.connect(DB) as c:
        rows = c.execute("SELECT * FROM orders").fetchall()
    return rows
