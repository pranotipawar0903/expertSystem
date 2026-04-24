import json
import sqlite3
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse


BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "diagnosis_history.db"
INDEX_PATH = BASE_DIR / "index.html"
APP_JS_PATH = BASE_DIR / "app.js"
HOST = "127.0.0.1"
PORT = 8000


CROPS = [
    {"id": "tomato", "name": "Tomato", "icon": "🍅", "description": "Warm-season fruit crop vulnerable to fungal blights, wilts, and leaf disorders."},
    {"id": "wheat", "name": "Wheat", "icon": "🌾", "description": "Cereal crop affected by rusts, smuts, and leaf diseases during humid conditions."},
    {"id": "rice", "name": "Rice", "icon": "🌾", "description": "Water-loving staple susceptible to blast, blight, sheath infections, and nutrient stress."},
    {"id": "grape", "name": "Grape", "icon": "🍇", "description": "Vine crop sensitive to downy mildew, powdery growth, and fruit rots in dense canopies."},
    {"id": "potato", "name": "Potato", "icon": "🥔", "description": "Tuber crop commonly impacted by blights, scab, wilts, and black lesion diseases."},
]


KNOWLEDGE_BASE = {
    "tomato": {
        "symptoms": ["yellow leaves", "brown spots", "leaf lesions", "wilting", "powdery coating", "stem cankers", "root rot", "stunted growth", "fruit rot", "moldy underside", "dark concentric rings", "leaf curl"],
        "diseases": [
            {
                "name": "Early Blight",
                "cause": "Fungal",
                "description": "A common tomato fungal disease causing concentric dark lesions on older leaves and weakening plant vigor.",
                "symptoms": ["brown spots", "leaf lesions", "yellow leaves", "dark concentric rings", "stunted growth"],
                "treatment": ["Remove heavily infected lower leaves and dispose of them away from the field.", "Apply a recommended fungicide labeled for early blight at the advised interval.", "Improve air circulation by spacing plants and pruning dense foliage."],
                "prevention": ["Rotate away from solanaceous crops for at least two seasons.", "Mulch around plants to reduce soil splash onto leaves.", "Water at the base early in the day to keep foliage dry."],
            },
            {
                "name": "Powdery Mildew",
                "cause": "Fungal",
                "description": "Creates white powdery growth on leaf surfaces, reducing photosynthesis and causing leaf yellowing.",
                "symptoms": ["powdery coating", "yellow leaves", "stunted growth", "leaf curl"],
                "treatment": ["Prune infected foliage to reduce spore pressure.", "Apply sulfur or potassium bicarbonate-based treatment according to label guidance.", "Avoid overhead irrigation and maintain dry leaf surfaces where possible."],
                "prevention": ["Maintain good ventilation between plants.", "Monitor regularly during warm days and cool nights.", "Use resistant tomato varieties when available."],
            },
        ],
    },
    "wheat": {
        "symptoms": ["yellow leaves", "rust pustules", "powdery coating", "stunted growth", "leaf lesions", "brown streaks", "spike discoloration", "wilting", "black spores", "root rot", "chlorosis", "necrotic patches"],
        "diseases": [
            {
                "name": "Leaf Rust",
                "cause": "Fungal",
                "description": "Leaf rust appears as orange-brown pustules on leaves and can reduce grain fill in susceptible crops.",
                "symptoms": ["rust pustules", "yellow leaves", "chlorosis", "stunted growth"],
                "treatment": ["Spray a systemic fungicide if disease pressure is high and crop stage justifies control.", "Scout surrounding plants to assess spread across the field.", "Maintain balanced nitrogen levels to avoid overly lush, susceptible growth."],
                "prevention": ["Plant resistant or tolerant wheat varieties.", "Avoid volunteer wheat that can carry inoculum between seasons.", "Use timely sowing windows suited to local disease forecasts."],
            },
            {
                "name": "Powdery Mildew of Wheat",
                "cause": "Fungal",
                "description": "Produces white powdery colonies on wheat leaves and stems, especially in dense humid canopies.",
                "symptoms": ["powdery coating", "yellow leaves", "stunted growth", "leaf lesions"],
                "treatment": ["Apply an approved foliar fungicide when infection is increasing rapidly.", "Reduce excess nitrogen applications if the crop is too dense.", "Improve field airflow where agronomically possible."],
                "prevention": ["Select varieties with mildew resistance.", "Avoid excessive seed rates that create dense crop canopies.", "Monitor susceptible fields during cool humid conditions."],
            },
        ],
    },
    "rice": {
        "symptoms": ["leaf lesions", "yellow leaves", "wilting", "brown spots", "stunted growth", "water-soaked streaks", "blighted tips", "sheath rot", "white lesions", "root rot", "neck rot", "leaf drying"],
        "diseases": [
            {
                "name": "Rice Blast",
                "cause": "Fungal",
                "description": "A destructive fungal disease causing spindle-shaped lesions on leaves and neck rot near panicle emergence.",
                "symptoms": ["leaf lesions", "brown spots", "neck rot", "stunted growth", "leaf drying"],
                "treatment": ["Apply a blast-specific fungicide at the recommended crop stage.", "Drain excess standing water temporarily if agronomically appropriate.", "Remove severely infected plant debris after harvest."],
                "prevention": ["Use blast-resistant rice varieties.", "Avoid excessive nitrogen topdressing.", "Maintain field sanitation and balanced nutrition."],
            },
            {
                "name": "Bacterial Leaf Blight",
                "cause": "Bacterial",
                "description": "Begins as water-soaked leaf margins that turn yellow to straw-colored and can spread rapidly in warm wet weather.",
                "symptoms": ["yellow leaves", "water-soaked streaks", "blighted tips", "wilting", "leaf drying"],
                "treatment": ["Improve drainage and avoid injury that helps bacterial entry.", "Use a recommended bactericide or copper-based spray where locally advised.", "Rogue badly affected patches if infection is localized."],
                "prevention": ["Use certified clean seed and resistant varieties.", "Do not overapply nitrogen fertilizer.", "Reduce mechanical injury during field operations."],
            },
        ],
    },
    "grape": {
        "symptoms": ["yellow leaves", "powdery coating", "brown spots", "fruit rot", "leaf curl", "moldy underside", "stunted growth", "leaf lesions", "wilting", "berry cracking", "black lesions", "defoliation"],
        "diseases": [
            {
                "name": "Downy Mildew",
                "cause": "Fungal",
                "description": "Appears as yellow oil spots on the upper leaf surface with moldy growth underneath in humid vineyard conditions.",
                "symptoms": ["yellow leaves", "moldy underside", "brown spots", "defoliation", "fruit rot"],
                "treatment": ["Spray a downy mildew fungicide according to the vineyard spray schedule.", "Remove infected leaves and clusters where practical.", "Open the canopy with pruning to lower humidity around foliage."],
                "prevention": ["Avoid prolonged leaf wetness through canopy management.", "Use preventive fungicide coverage during disease-favorable weather.", "Clear fallen infected debris after the season."],
            },
            {
                "name": "Powdery Mildew of Grape",
                "cause": "Fungal",
                "description": "Produces whitish powdery growth on leaves and berries, often causing berry cracking and reduced fruit quality.",
                "symptoms": ["powdery coating", "leaf curl", "berry cracking", "stunted growth", "black lesions"],
                "treatment": ["Apply sulfur or systemic mildew fungicide at labeled intervals.", "Remove heavily infected bunches to reduce inoculum.", "Increase sunlight penetration with selective canopy thinning."],
                "prevention": ["Begin preventive mildew protection early in the season.", "Avoid shaded overly dense vine growth.", "Plant cultivars with improved mildew tolerance where possible."],
            },
        ],
    },
    "potato": {
        "symptoms": ["yellow leaves", "brown spots", "wilting", "leaf lesions", "root rot", "stem blackening", "tuber scab", "stunted growth", "fruit rot", "dark water-soaked patches", "powdery coating", "sunken lesions"],
        "diseases": [
            {
                "name": "Late Blight",
                "cause": "Fungal-like Oomycete",
                "description": "A fast-spreading disease causing dark water-soaked patches on leaves and stems, often leading to severe crop loss.",
                "symptoms": ["dark water-soaked patches", "brown spots", "wilting", "leaf lesions", "stem blackening"],
                "treatment": ["Apply a late blight fungicide immediately when symptoms appear.", "Destroy severely infected foliage to reduce spread.", "Harvest carefully and avoid storing infected tubers."],
                "prevention": ["Use certified disease-free seed tubers.", "Avoid prolonged leaf wetness and monitor forecast-based blight warnings.", "Destroy cull piles and volunteer potato plants."],
            },
            {
                "name": "Common Scab",
                "cause": "Bacterial",
                "description": "Causes rough corky lesions on potato tubers and is favored by dry soil during tuber formation.",
                "symptoms": ["tuber scab", "sunken lesions", "stunted growth", "yellow leaves"],
                "treatment": ["Maintain even soil moisture during tuber initiation and development.", "Sort affected tubers from healthy ones before storage.", "Adjust soil management to reduce conditions favoring scab."],
                "prevention": ["Use resistant varieties and clean seed stock.", "Avoid liming soil immediately before planting potatoes.", "Rotate with non-host crops to lower pathogen buildup."],
            },
        ],
    },
}


def init_db():
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS diagnoses (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                crop_id TEXT NOT NULL,
                crop_name TEXT NOT NULL,
                symptoms_json TEXT NOT NULL,
                results_json TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
            """
        )
        conn.commit()


def json_response(handler, status, payload):
    data = json.dumps(payload).encode("utf-8")
    handler.send_response(status)
    handler.send_header("Content-Type", "application/json; charset=utf-8")
    handler.send_header("Content-Length", str(len(data)))
    handler.send_header("Access-Control-Allow-Origin", "*")
    handler.send_header("Cache-Control", "no-store")
    handler.end_headers()
    handler.wfile.write(data)


def text_response(handler, status, text, content_type="text/plain; charset=utf-8"):
    data = text.encode("utf-8")
    handler.send_response(status)
    handler.send_header("Content-Type", content_type)
    handler.send_header("Content-Length", str(len(data)))
    handler.end_headers()
    handler.wfile.write(data)


def severity_from_confidence(confidence):
    if confidence >= 80:
        return "Severe"
    if confidence >= 55:
        return "Moderate"
    return "Mild"


def generate_report(crop, symptoms, results):
    lines = [
        "PLANT DISEASE DIAGNOSIS REPORT",
        "================================",
        f"Crop: {crop['name']}",
        f"Symptoms Entered: {', '.join(symptoms) if symptoms else 'None'}",
        f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
        "",
    ]
    for index, result in enumerate(results, start=1):
        lines.extend([
            f"Result {index}: {result['name']}",
            f"Confidence: {result['confidence']}%",
            f"Severity: {result['severity']}",
            f"Cause: {result['cause']}",
            f"Description: {result['description']}",
            "Treatment Steps:",
        ])
        lines.extend(f"{step_index}. {step}" for step_index, step in enumerate(result["treatment"], start=1))
        lines.append("Prevention Tips:")
        lines.extend(f"{tip_index}. {tip}" for tip_index, tip in enumerate(result["prevention"], start=1))
        lines.append("")
    return "\n".join(lines).strip()


def diagnose(crop_id, selected_symptoms):
    if crop_id not in KNOWLEDGE_BASE:
        raise ValueError("Unknown crop.")
    if not selected_symptoms:
        raise ValueError("At least one symptom is required.")

    facts = set(selected_symptoms)
    rules = KNOWLEDGE_BASE[crop_id]["diseases"]
    results = []
    for rule in rules:
        matched = sum(1 for symptom in rule["symptoms"] if symptom in facts)
        if matched == 0:
            continue
        coverage = matched / len(rule["symptoms"])
        intensity = matched / len(selected_symptoms)
        confidence = round(((coverage * 0.72) + (intensity * 0.28)) * 100)
        result = dict(rule)
        result["matched"] = matched
        result["confidence"] = confidence
        result["severity"] = severity_from_confidence(confidence)
        results.append(result)

    if not results:
        results = [{
            "name": "No strong match found",
            "confidence": 25,
            "severity": "Mild",
            "cause": "Undetermined",
            "description": "The selected symptom pattern does not strongly match the current rule base for this crop.",
            "treatment": ["Inspect the crop again and add more visible symptoms if possible.", "Check environmental conditions such as irrigation, humidity, and nutrient stress.", "Consult a local agronomist if symptoms continue to spread."],
            "prevention": ["Monitor the field daily for new symptoms.", "Keep records of weather, irrigation, and disease history.", "Use clean tools and good field sanitation practices."],
            "matched": 0,
        }]
    else:
        results.sort(key=lambda item: item["confidence"], reverse=True)
        results = results[:2]

    crop = next(item for item in CROPS if item["id"] == crop_id)
    report_text = generate_report(crop, selected_symptoms, results)
    return crop, results, report_text


def save_history(crop, symptoms, results):
    created_at = datetime.now().isoformat(timespec="seconds")
    with sqlite3.connect(DB_PATH) as conn:
        cursor = conn.execute(
            """
            INSERT INTO diagnoses (crop_id, crop_name, symptoms_json, results_json, created_at)
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                crop["id"],
                crop["name"],
                json.dumps(symptoms),
                json.dumps(results),
                created_at,
            ),
        )
        conn.commit()
        return cursor.lastrowid, created_at


def fetch_history(limit=5):
    with sqlite3.connect(DB_PATH) as conn:
        conn.row_factory = sqlite3.Row
        rows = conn.execute(
            """
            SELECT id, crop_id, crop_name, symptoms_json, results_json, created_at
            FROM diagnoses
            ORDER BY id DESC
            LIMIT ?
            """,
            (limit,),
        ).fetchall()

    history = []
    for row in rows:
        results = json.loads(row["results_json"])
        top = results[0] if results else {}
        history.append({
            "id": row["id"],
            "crop_id": row["crop_id"],
            "crop_name": row["crop_name"],
            "symptoms": json.loads(row["symptoms_json"]),
            "top_disease": top.get("name", "Unknown"),
            "confidence": top.get("confidence", 0),
            "severity": top.get("severity", "Mild"),
            "created_at": row["created_at"],
        })
    return history


class ExpertSystemHandler(BaseHTTPRequestHandler):
    def do_OPTIONS(self):
        self.send_response(204)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.end_headers()

    def do_GET(self):
        parsed = urlparse(self.path)
        path = parsed.path
        query = parse_qs(parsed.query)

        if path in ("/", "/index.html"):
            return self.serve_index()
        if path == "/app.js":
            return self.serve_app_js()
        if path == "/api/health":
            return json_response(self, 200, {"status": "ok", "timestamp": datetime.now().isoformat(timespec="seconds")})
        if path == "/api/crops":
            return json_response(self, 200, {"crops": CROPS})
        if path == "/api/symptoms":
            crop_id = query.get("crop", [""])[0]
            if crop_id not in KNOWLEDGE_BASE:
                return json_response(self, 400, {"error": "A valid crop query parameter is required."})
            return json_response(self, 200, {"crop": crop_id, "symptoms": KNOWLEDGE_BASE[crop_id]["symptoms"]})
        if path == "/api/history":
            limit = int(query.get("limit", ["5"])[0] or "5")
            return json_response(self, 200, {"history": fetch_history(limit=max(1, min(limit, 25)))})
        return json_response(self, 404, {"error": "Not found"})

    def do_POST(self):
        parsed = urlparse(self.path)
        if parsed.path != "/api/diagnose":
            return json_response(self, 404, {"error": "Not found"})

        try:
            content_length = int(self.headers.get("Content-Length", "0"))
            body = self.rfile.read(content_length).decode("utf-8")
            payload = json.loads(body or "{}")
            crop_id = payload.get("crop", "")
            symptoms = payload.get("symptoms", [])
            if not isinstance(symptoms, list):
                raise ValueError("Symptoms must be an array.")
            crop, results, report_text = diagnose(crop_id, symptoms)
            diagnosis_id, created_at = save_history(crop, symptoms, results)
            response = {
                "diagnosis_id": diagnosis_id,
                "created_at": created_at,
                "crop": crop,
                "symptoms": symptoms,
                "results": results,
                "report_text": report_text,
            }
            return json_response(self, 200, response)
        except ValueError as exc:
            return json_response(self, 400, {"error": str(exc)})
        except json.JSONDecodeError:
            return json_response(self, 400, {"error": "Invalid JSON payload."})
        except Exception as exc:
            return json_response(self, 500, {"error": f"Server error: {exc}"})

    def serve_index(self):
        if not INDEX_PATH.exists():
            return json_response(self, 500, {"error": "Frontend file not found."})
        return text_response(self, 200, INDEX_PATH.read_text(encoding="utf-8"), "text/html; charset=utf-8")

    def serve_app_js(self):
        if not APP_JS_PATH.exists():
            return json_response(self, 500, {"error": "Frontend script file not found."})
        return text_response(self, 200, APP_JS_PATH.read_text(encoding="utf-8"), "application/javascript; charset=utf-8")

    def log_message(self, format, *args):
        return


def main():
    init_db()
    server = ThreadingHTTPServer((HOST, PORT), ExpertSystemHandler)
    print(f"Plant Disease Expert System running at http://{HOST}:{PORT}")
    server.serve_forever()


if __name__ == "__main__":
    main()
