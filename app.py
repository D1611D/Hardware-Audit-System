import os
import uuid
import datetime
from flask import Flask, jsonify, request, send_from_directory, render_template, make_response
from scanner import scan_real_hardware, evaluate_workstation
from reporter import generate_pdf_report, calculate_signature

app = Flask(__name__, template_folder="templates", static_folder="static")

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
REPORTS_DIR = os.path.join(BASE_DIR, "reports")
os.makedirs(REPORTS_DIR, exist_ok=True)

# In-memory session DB for tracking scans
scans_db = {}

@app.route("/")
def index():
    """Serves the main dashboard application."""
    token = request.cookies.get("scan_token")
    if not token:
        token = str(uuid.uuid4())
        
    # Get host URL (e.g. http://192.168.1.100:8080 or https://xxx.trycloudflare.com)
    host_url = request.host_url.rstrip('/')
    
    response = make_response(render_template("index.html", token=token, host_url=host_url))
    response.set_cookie("scan_token", token, max_age=86400)
    return response

@app.route("/api/start-scan", methods=["POST"])
def api_start_scan():
    """Performs a real hardware scan of the local computer system."""
    token = request.cookies.get("scan_token")
    if not token:
        token = request.json.get("token") or str(uuid.uuid4())
        
    try:
        # Check if client submitted their own specifications (browser-based scan)
        req_data = request.json or {}
        specs = req_data.get("specs")
        if not specs:
            specs = scan_real_hardware()
            
        evaluation = evaluate_workstation(specs)
        
        # Save scan in database
        scans_db[token] = {
            "specs": specs,
            "evaluation": evaluation,
            "timestamp": datetime.datetime.now()
        }
        
        signature = calculate_signature(
            specs.get("motherboard_uuid"),
            specs.get("motherboard_serial"),
            specs.get("cpu_id")
        )
        
        return jsonify({
            "status": "success",
            "token": token,
            "specs": specs,
            "evaluation": evaluation,
            "signature": signature
        })
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500

@app.route("/api/submit-scan", methods=["POST"])
def api_submit_scan():
    """Receives physical hardware specifications from a remote client script."""
    token = request.args.get("token") or request.json.get("token")
    if not token:
        return jsonify({"status": "error", "message": "Missing session token parameter."}), 400
        
    try:
        specs = request.json
        if not specs:
            return jsonify({"status": "error", "message": "Empty hardware specifications payload."}), 400
            
        # Run compliance evaluation on the received specs
        evaluation = evaluate_workstation(specs)
        
        # Save in database
        scans_db[token] = {
            "specs": specs,
            "evaluation": evaluation,
            "timestamp": datetime.datetime.now()
        }
        
        signature = calculate_signature(
            specs.get("motherboard_uuid"),
            specs.get("motherboard_serial"),
            specs.get("cpu_id")
        )
        
        return jsonify({
            "status": "success",
            "message": "Specifications received and processed.",
            "token": token,
            "signature": signature
        })
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500

@app.route("/api/scan-status/<token>", methods=["GET"])
def api_scan_status(token):
    """Checks if a remote scan payload has been submitted for a given session token."""
    if token in scans_db:
        scan_data = scans_db[token]
        signature = calculate_signature(
            scan_data["specs"].get("motherboard_uuid"),
            scan_data["specs"].get("motherboard_serial"),
            scan_data["specs"].get("cpu_id")
        )
        return jsonify({
            "status": "ready",
            "token": token,
            "specs": scan_data["specs"],
            "evaluation": scan_data["evaluation"],
            "signature": signature
        })
    return jsonify({"status": "waiting"})

@app.route("/api/generate-report", methods=["GET"])
def api_generate_report():
    """Compiles the scanned session data into a downloadable PDF report."""
    token = request.cookies.get("scan_token") or request.args.get("token")
    
    if not token or token not in scans_db:
        return jsonify({"status": "error", "message": "No hardware scan session found. Run a scan first."}), 400
        
    scan_data = scans_db[token]
    specs = scan_data["specs"]
    evaluation = scan_data["evaluation"]
    
    timestamp = scan_data["timestamp"].strftime("%Y%m%d_%H%M%S")
    filename = f"workstation_certificate_{timestamp}.pdf"
    output_path = os.path.join(REPORTS_DIR, filename)
    
    try:
        generate_pdf_report(specs, evaluation, output_path)
    except Exception as e:
        return jsonify({"status": "error", "message": f"PDF compilation error: {str(e)}"}), 500
            
    return send_from_directory(REPORTS_DIR, filename, as_attachment=True)

@app.route("/reports/<path:filename>")
def serve_report(filename):
    """Serves the generated compliance reports (PDF)."""
    return send_from_directory(REPORTS_DIR, filename)

@app.route("/api/verify-report", methods=["POST"])
def api_verify_report():
    """Verifies a certificate key signature against host hardware metrics."""
    data = request.json or {}
    cert_key = data.get("cert_key", "").strip()
    
    if not cert_key:
        return jsonify({"status": "error", "message": "Verification Key required."}), 400
        
    # Check if this key corresponds to any signature in our active scans DB
    found_match = None
    for token, scan in scans_db.items():
        sig = calculate_signature(
            scan["specs"].get("motherboard_uuid"),
            scan["specs"].get("motherboard_serial"),
            scan["specs"].get("cpu_id")
        )
        if sig == cert_key:
            found_match = scan
            break
            
    if found_match:
        return jsonify({
            "status": "verified",
            "message": "Certificate signature verified! Hardware profile matches active audit log.",
            "specs": found_match["specs"],
            "evaluation": found_match["evaluation"],
            "timestamp": found_match["timestamp"].strftime("%Y-%m-%d %H:%M:%S")
        })
    else:
        # Fallback check against physical hardware to see if it's the host PC
        local_specs = scan_real_hardware()
        local_sig = calculate_signature(
            local_specs.get("motherboard_uuid"),
            local_specs.get("motherboard_serial"),
            local_specs.get("cpu_id")
        )
        
        if local_sig == cert_key:
            local_eval = evaluate_workstation(local_specs)
            return jsonify({
                "status": "verified",
                "message": "Signature verified! Code matches your physical PC hardware signature.",
                "specs": local_specs,
                "evaluation": local_eval,
                "timestamp": "Real-time Verification Scan"
            })
            
        return jsonify({
            "status": "invalid",
            "message": "Invalid certificate signature. The report has been altered or belongs to another PC."
        })

if __name__ == "__main__":
    print("=" * 60)
    print(" WORKPLACE PC SYSTEM TESTER & CERTIFIER STARTING...")
    print(" Access Web Dashboard: http://localhost:8080")
    print("=" * 60)
    app.run(host="localhost", port=8080, debug=True)
