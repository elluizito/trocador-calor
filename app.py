from flask import Flask, request, jsonify, render_template
from datetime import datetime
import sqlite3
import os

app = Flask(__name__)
DB_PATH = "trocador.db"

# ================================================================
# BANCO DE DADOS
# ================================================================
def init_db():
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS leituras (
                id            INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp     TEXT    NOT NULL,
                T_qente_in    REAL,
                T_qente_out   REAL,
                T_frio_in     REAL,
                T_frio_out    REAL,
                vazao1_Lmin   REAL,
                vazao2_Lmin   REAL,
                potencia_W    REAL,
                eficiencia    REAL,
                lmtd          REAL
            )
        """)

def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

# ================================================================
# ROTAS DA API
# ================================================================

# Recebe dados do ESP32
@app.route("/api/trocador", methods=["POST"])
def receber_dados():
    data = request.get_json()
    if not data:
        return jsonify({"erro": "JSON inválido"}), 400

    campos = ["T_qente_in", "T_qente_out", "T_frio_in", "T_frio_out",
              "vazao1_Lmin", "vazao2_Lmin", "potencia_W", "eficiencia", "lmtd"]

    for campo in campos:
        if campo not in data:
            return jsonify({"erro": f"Campo ausente: {campo}"}), 400

    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    with get_db() as conn:
        conn.execute("""
            INSERT INTO leituras
                (timestamp, T_qente_in, T_qente_out, T_frio_in, T_frio_out,
                 vazao1_Lmin, vazao2_Lmin, potencia_W, eficiencia, lmtd)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            timestamp,
            data["T_qente_in"],  data["T_qente_out"],
            data["T_frio_in"],   data["T_frio_out"],
            data["vazao1_Lmin"], data["vazao2_Lmin"],
            data["potencia_W"],  data["eficiencia"],
            data["lmtd"]
        ))

    print(f"[{timestamp}] Dados recebidos: {data}")
    return jsonify({"status": "ok", "timestamp": timestamp}), 200


# Retorna as últimas N leituras em JSON (para o dashboard)
@app.route("/api/leituras")
def listar_leituras():
    limite = request.args.get("limite", 50, type=int)
    with get_db() as conn:
        rows = conn.execute(
            "SELECT * FROM leituras ORDER BY id DESC LIMIT ?", (limite,)
        ).fetchall()
    return jsonify([dict(r) for r in rows])


# Retorna apenas a leitura mais recente
@app.route("/api/leituras/ultima")
def ultima_leitura():
    with get_db() as conn:
        row = conn.execute(
            "SELECT * FROM leituras ORDER BY id DESC LIMIT 1"
        ).fetchone()
    if row is None:
        return jsonify({"erro": "Nenhuma leitura encontrada"}), 404
    return jsonify(dict(row))


# Dashboard HTML
@app.route("/")
def dashboard():
    return render_template("dashboard.html")


# ================================================================
# INICIALIZAÇÃO
# ================================================================
if __name__ == "__main__":
    init_db()
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)
