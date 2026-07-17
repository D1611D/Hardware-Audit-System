import os
import sys
import json
import subprocess
import platform
import psutil

def run_powershell(command):
    """Executes a PowerShell command and returns the trimmed output string."""
    try:
        startupinfo = None
        if platform.system() == 'Windows':
            startupinfo = subprocess.STARTUPINFO()
            startupinfo.dwFlags |= subprocess.STARTF_USESHOWWINDOW
            
        process = subprocess.Popen(
            ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", command],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            startupinfo=startupinfo
        )
        stdout, stderr = process.communicate()
        if process.returncode == 0:
            return stdout.strip()
        else:
            print(f"PowerShell error: {stderr.strip()}", file=sys.stderr)
            return ""
    except Exception as e:
        print(f"Failed to execute PowerShell: {str(e)}", file=sys.stderr)
        return ""

def get_system_uuid():
    """Retrieves the unchangeable Motherboard UUID."""
    uuid = run_powershell("(Get-CimInstance Win32_ComputerSystemProduct).UUID")
    if not uuid or "00000000" in uuid:
        # Fallback query
        uuid = run_powershell("wmic path win32_computersystemproduct get uuid")
        lines = [line.strip() for line in uuid.split('\n') if line.strip()]
        if len(lines) > 1:
            uuid = lines[1]
    return uuid if uuid else "NOT_FOUND_OR_BLOCKED"

def get_motherboard_serial():
    """Retrieves the motherboard hardware serial number."""
    serial = run_powershell("(Get-CimInstance Win32_BaseBoard).SerialNumber")
    if not serial:
        serial = run_powershell("wmic baseboard get serialnumber")
        lines = [line.strip() for line in serial.split('\n') if line.strip()]
        if len(lines) > 1:
            serial = lines[1]
    return serial if serial else "NOT_AVAILABLE"

def get_cpu_id():
    """Retrieves the CPU Processor ID."""
    cpu_id = run_powershell("(Get-CimInstance Win32_Processor).ProcessorId")
    if not cpu_id:
        cpu_id = run_powershell("wmic cpu get processorid")
        lines = [line.strip() for line in cpu_id.split('\n') if line.strip()]
        if len(lines) > 1:
            cpu_id = lines[1]
    return cpu_id if cpu_id else "NOT_AVAILABLE"

def get_mac_address():
    """Retrieves the MAC Address of the active physical network card."""
    mac = run_powershell("Get-CimInstance Win32_NetworkAdapterConfiguration -Filter 'IPEnabled=True' | Select-Object -First 1 -ExpandProperty MACAddress")
    if not mac:
        # standard uuid mac fetcher fallback
        import uuid
        mac_hex = iter(f"{uuid.getnode():012x}")
        mac = ":".join(a+b for a,b in zip(mac_hex, mac_hex))
    return mac

def scan_real_hardware():
    """Scans physical hardware details of the host Windows PC."""
    specs = {}
    
    # 1. OS Info
    specs["os_caption"] = f"{platform.system()} {platform.release()}"
    specs["os_architecture"] = platform.machine()
    specs["os_version"] = platform.version()
    
    os_json = run_powershell("Get-CimInstance Win32_OperatingSystem | Select-Object Caption, Version, OSArchitecture | ConvertTo-Json")
    if os_json:
        try:
            os_data = json.loads(os_json)
            if isinstance(os_data, dict):
                specs["os_caption"] = os_data.get("Caption", specs["os_caption"])
                specs["os_architecture"] = os_data.get("OSArchitecture", specs["os_architecture"])
                specs["os_version"] = os_data.get("Version", specs["os_version"])
        except Exception:
            pass

    # 2. CPU Info
    specs["cpu_name"] = platform.processor()
    specs["cpu_cores"] = psutil.cpu_count(logical=False) or 4
    specs["cpu_threads"] = psutil.cpu_count(logical=True) or 4
    
    cpu_name = run_powershell("(Get-CimInstance Win32_Processor).Name")
    if cpu_name:
        specs["cpu_name"] = cpu_name
        
    specs["cpu_id"] = get_cpu_id()

    # 3. RAM Info
    total_mem = psutil.virtual_memory().total
    specs["ram_total_gb"] = round(total_mem / (1024 ** 3), 2)
    
    ram_speed = run_powershell("(Get-CimInstance Win32_PhysicalMemory | Select-Object -First 1).Speed")
    specs["ram_speed_mhz"] = int(ram_speed) if ram_speed and ram_speed.isdigit() else 2666
    
    ram_manufacturer = run_powershell("(Get-CimInstance Win32_PhysicalMemory | Select-Object -First 1).Manufacturer")
    specs["ram_manufacturer"] = ram_manufacturer if ram_manufacturer else "Generic Memory"

    # 4. Storage Info
    disks = []
    # Query disk drive and correlate with PhysicalDisk MediaType
    disk_json = run_powershell(
        "Get-CimInstance Win32_DiskDrive | ForEach-Object { "
        "$d = $_; $p = Get-PhysicalDisk | Where-Object { $_.DeviceID -eq $d.Index }; "
        "[PSCustomObject]@{ "
        "Model = $d.Model; "
        "SerialNumber = $d.SerialNumber; "
        "Size = $d.Size; "
        "Status = $d.Status; "
        "MediaType = if ($p) { $p.MediaType } else { 'Unspecified' } "
        "} "
        "} | ConvertTo-Json"
    )
    if disk_json:
        try:
            disk_data = json.loads(disk_json)
            # Ensure it is a list
            if isinstance(disk_data, dict):
                disk_data = [disk_data]
            for d in disk_data:
                size_gb = round(int(d.get("Size", 0)) / (1024 ** 3), 2) if d.get("Size") else 0
                media_type_code = d.get("MediaType", "Unspecified")
                # Normalize media type (3 = HDD, 4 = SSD)
                media_type = "SSD" if str(media_type_code) in ["4", "SSD"] else (
                    "HDD" if str(media_type_code) in ["3", "HDD"] else "Unspecified"
                )
                disks.append({
                    "model": d.get("Model", "Unknown Disk"),
                    "serial": d.get("SerialNumber", "N/A").strip(),
                    "size_gb": size_gb,
                    "status": d.get("Status", "OK"),
                    "media_type": media_type
                })
        except Exception:
            pass
            
    if not disks:
        # fallback using psutil
        for partition in psutil.disk_partitions():
            try:
                usage = psutil.disk_usage(partition.mountpoint)
                disks.append({
                    "model": f"Disk Partition ({partition.device})",
                    "serial": "N/A",
                    "size_gb": round(usage.total / (1024 ** 3), 2),
                    "status": "OK",
                    "media_type": "SSD" if "ssd" in partition.device.lower() else "Unspecified"
                })
            except Exception:
                continue
                
    specs["disks"] = disks

    # 5. Motherboard Info
    specs["motherboard_mfg"] = "Unknown"
    specs["motherboard_product"] = "Unknown Baseboard"
    
    mb_mfg = run_powershell("(Get-CimInstance Win32_BaseBoard).Manufacturer")
    mb_prod = run_powershell("(Get-CimInstance Win32_BaseBoard).Product")
    
    if mb_mfg: specs["motherboard_mfg"] = mb_mfg.strip()
    if mb_prod: specs["motherboard_product"] = mb_prod.strip()
    
    specs["motherboard_uuid"] = get_system_uuid()
    specs["motherboard_serial"] = get_motherboard_serial()
    
    # 6. Network Info
    specs["mac_address"] = get_mac_address()
    
    # 7. Add current usage details
    specs["cpu_usage_pct"] = psutil.cpu_percent(interval=None)
    specs["ram_usage_pct"] = psutil.virtual_memory().percent
    
    return specs

def is_disk_ssd(model, media_type):
    """Helper to detect if a disk is an SSD based on model name or media type."""
    model_l = model.lower()
    mt_l = str(media_type).lower() if media_type else ""
    if "ssd" in mt_l or "solid state" in mt_l or "nvme" in mt_l:
        return True
    if "ssd" in model_l or "nvme" in model_l or "solid state" in model_l or "m.2" in model_l:
        return True
    if "ct" in model_l and "ssd" in model_l:
        return True
    return False

def is_min_cpu_i3(cpu_name, logical_cores):
    """Verifies that the processor is at least an Intel Core i3 or AMD Ryzen 3."""
    cpu_name_l = cpu_name.lower()
    
    # Processors that fail minimum standard
    blocklist = ["celeron", "pentium", "atom", "athlon", "sempron", "core 2", "core2", "duo", "quad", "d-series", "e-series"]
    
    # Processors that immediately pass standard
    allowlist = ["i3", "i5", "i7", "i9", "ryzen", "xeon", "threadripper", "ultra", "m1", "m2", "m3", "m4", "apple", "epyc", "amd a8", "amd a10", "amd a12"]
    
    is_blocked = any(b in cpu_name_l for b in blocklist)
    is_allowed = any(a in cpu_name_l for a in allowlist)
    
    if is_blocked:
        return False
    if is_allowed:
        return True
        
    # Fallback to cores count if name is unrecognized
    return logical_cores >= 4

def evaluate_workstation(specs):
    """
    Evaluates system specifications for Workplace Readiness.
    Requires: RAM >= 8GB, SSD >= 512GB, CPU >= Core i3 / Ryzen 3
    """
    checks = []
    upgrades_needed = []
    
    # 1. CPU / Processor Compliance Check
    cpu_name = specs.get("cpu_name", "Unknown CPU")
    threads = specs.get("cpu_threads", 1)
    cpu_pass = is_min_cpu_i3(cpu_name, threads)
    
    if not cpu_pass:
        upgrades_needed.append("Upgrade Processor to minimum Intel Core i3 or AMD Ryzen 3")
        
    checks.append({
        "name": "Processor Classification",
        "detail": cpu_name,
        "status": "pass" if cpu_pass else "fail",
        "recommendation": "Requirement fulfilled" if cpu_pass else "Upgrade Processor to minimum Intel Core i3 or AMD Ryzen 3"
    })
    
    # 2. RAM Compliance Check (Minimum 8GB)
    ram = specs.get("ram_total_gb", 0)
    ram_pass = ram >= 8.0
    
    if not ram_pass:
        upgrades_needed.append("Upgrade RAM to at least 8 GB")
        
    checks.append({
        "name": "Memory (RAM) Capacity",
        "detail": f"Total RAM: {ram} GB",
        "status": "pass" if ram_pass else "fail",
        "recommendation": "Requirement fulfilled" if ram_pass else "Upgrade RAM to at least 8 GB"
    })
    
    # 3. SSD Compliance Check (Minimum 512GB SSD)
    disks = specs.get("disks", [])
    has_512gb_ssd = False
    
    for d in disks:
        is_ssd = is_disk_ssd(d.get("model", ""), d.get("media_type", ""))
        size_gb = d.get("size_gb", 0)
        # Formatted 512GB drives appear around 476GB, so we allow >= 440GB
        if is_ssd and size_gb >= 440.0:
            has_512gb_ssd = True
            break
            
    if not has_512gb_ssd:
        upgrades_needed.append("Install a 512 GB (or larger) SSD")
        
    checks.append({
        "name": "Solid State Storage (SSD)",
        "detail": "SSD >= 512 GB Detected" if has_512gb_ssd else "No compliant 512 GB SSD found",
        "status": "pass" if has_512gb_ssd else "fail",
        "recommendation": "Requirement fulfilled" if has_512gb_ssd else "Install a 512 GB (or larger) SSD"
    })
    
    # 4. Storage SMART Health Check
    disk_health_pass = True
    failing_disks = []
    for d in disks:
        if d.get("status", "OK").upper() not in ["OK", "HEALTHY", "PRED FAIL"]:
            disk_health_pass = False
            failing_disks.append(d.get("model"))
            
    checks.append({
        "name": "Storage SMART Health",
        "detail": f"Scanned {len(disks)} drives. Health status: OK" if disk_health_pass else f"Drive failure warning on: {', '.join(failing_disks)}",
        "status": "pass" if disk_health_pass else "fail",
        "recommendation": "Requirement fulfilled" if disk_health_pass else "Replace failing storage drive"
    })
    
    if not disk_health_pass:
        upgrades_needed.append("Replace failing storage drive")

    # 5. OS Check
    os_name = specs.get("os_caption", "").lower()
    os_pass = "windows 10" in os_name or "windows 11" in os_name or "darwin" in os_name or "mac" in os_name or "linux" in os_name
    checks.append({
        "name": "Operating System Compatibility",
        "detail": specs.get("os_caption", "Unknown OS"),
        "status": "pass" if os_pass else "fail",
        "recommendation": "Requirement fulfilled" if os_pass else "Upgrade Operating System to Windows 10/11 or macOS"
    })
    
    if not os_pass:
        upgrades_needed.append("Upgrade Operating System to Windows 10/11 or macOS")

    # Score calculation
    score = 100
    if not cpu_pass: score -= 25
    if not ram_pass: score -= 30
    if not has_512gb_ssd: score -= 25
    if not disk_health_pass: score -= 30
    if not os_pass: score -= 20
    
    score = max(0, min(100, score))
    
    # Set status and upgrade message
    if len(upgrades_needed) > 0:
        status = "FAILED"
        upgrades_str = ", ".join(upgrades_needed)
        upgrade_message = f"Update these things to get certified and use this system for continuous working: {upgrades_str}."
    else:
        status = "APPROVED"
        upgrade_message = "All system hardware meets standard workstation requirements. Certified for continuous remote work."
        
    return {
        "status": status,
        "score": score,
        "checks": checks,
        "upgrade_message": upgrade_message
    }
