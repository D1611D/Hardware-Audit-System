import os
import sys
import scanner
import reporter

def test_diagnostics_and_reports():
    print("=== STARTING NATIVE BACKEND INTEGRATION TEST ===")
    
    # 1. Test Real Hardware Spec Collection (Self check of local host)
    print("1. Scanning local physical hardware specs directly...")
    real_specs = scanner.scan_real_hardware()
    assert real_specs is not None
    assert "motherboard_uuid" in real_specs
    assert "cpu_name" in real_specs
    print(f"   [PASS] Physical motherboard UUID scanned: {real_specs['motherboard_uuid']}")
    print(f"   [PASS] Physical CPU scanned: {real_specs['cpu_name']}")
    print(f"   [PASS] Physical RAM: {real_specs['ram_total_gb']} GB")
    print(f"   [PASS] Physical Disks: {len(real_specs['disks'])} drive(s) detected")
    
    # 2. Test Workplace Evaluation Logic
    print("2. Running workplace standards compliance assessment...")
    evaluation = scanner.evaluate_workstation(real_specs)
    assert evaluation is not None
    assert "status" in evaluation
    assert "score" in evaluation
    assert "upgrade_message" in evaluation
    print(f"   [PASS] Assessment Score: {evaluation['score']}, Status: {evaluation['status']}")
    print(f"   [PASS] Upgrade Advice: {evaluation['upgrade_message']}")
    
    # 3. Generate PDF Report
    reports_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "reports")
    os.makedirs(reports_dir, exist_ok=True)
    
    print("3. Generating certified PDF report for this host...")
    pdf_path = os.path.join(reports_dir, "test_host_report.pdf")
    if os.path.exists(pdf_path):
        os.remove(pdf_path)
    reporter.generate_pdf_report(real_specs, evaluation, pdf_path)
    assert os.path.exists(pdf_path)
    assert os.path.getsize(pdf_path) > 0
    print(f"   [PASS] PDF report generated successfully at: {pdf_path}")
    
    print("\n=== ALL CORE SYSTEMS FUNCTIONING: BACKEND VERIFIED! ===")
    return True

if __name__ == "__main__":
    try:
        test_diagnostics_and_reports()
    except Exception as e:
        print(f"\n[TEST FAILED] Error: {str(e)}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
