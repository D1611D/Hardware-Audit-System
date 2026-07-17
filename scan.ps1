# Gathers physical hardware specifications and uploads them to the central workplace audit server.
# This script executes locally on the target machine being audited.

$s = $s.TrimEnd('/')
Write-Host "=============================================" -ForegroundColor Cyan
Write-Host " WORKSTATION COMPLIANCE AUDIT SCANNER AGENT" -ForegroundColor Cyan
Write-Host "=============================================" -ForegroundColor Cyan
Write-Host "Connecting to audit server at: $s" -ForegroundColor Yellow

if (-not $t) {
    Write-Error "Session token not provided. Please run the script using the exact command from the dashboard."
    Exit
}

Write-Host "Scanning system hardware specs directly (WMI & physical components)..." -ForegroundColor Gray

# 1. OS Details
$os = Get-CimInstance Win32_OperatingSystem
$os_caption = $os.Caption
$os_arch = $os.OSArchitecture
$os_ver = $os.Version

# 2. CPU Details
$cpu = Get-CimInstance Win32_Processor
$cpu_name = $cpu.Name
$cpu_cores = $cpu.NumberOfCores
$cpu_threads = $cpu.NumberOfLogicalProcessors
$cpu_id = $cpu.ProcessorId

# 3. RAM Details
$physical_mem = Get-CimInstance Win32_PhysicalMemory
$ram_total_gb = [math]::Round((Get-CimInstance Win32_ComputerSystem).TotalPhysicalMemory / 1GB, 2)
$ram_speed = ($physical_mem | Select-Object -First 1).Speed
$ram_manufacturer = ($physical_mem | Select-Object -First 1).Manufacturer
if (-not $ram_manufacturer) { $ram_manufacturer = "Generic Memory" }
if (-not $ram_speed) { $ram_speed = 2666 }

# 4. Disks Details
$disks = @()
$disk_drives = Get-CimInstance Win32_DiskDrive
foreach ($d in $disk_drives) {
    $p = Get-PhysicalDisk | Where-Object { $_.DeviceID -eq $d.Index }
    $media_type = "Unspecified"
    if ($p) {
        if ($p.MediaType -eq 4 -or $p.MediaType -eq "SSD") { $media_type = "SSD" }
        elseif ($p.MediaType -eq 3 -or $p.MediaType -eq "HDD") { $media_type = "HDD" }
    }
    $size_gb = [math]::Round($d.Size / 1GB, 2)
    $disks += @{
        model = $d.Model
        serial = $d.SerialNumber.Trim()
        size_gb = $size_gb
        status = $d.Status
        media_type = $media_type
    }
}

# 5. Motherboard Details
$board = Get-CimInstance Win32_BaseBoard
$motherboard_mfg = $board.Manufacturer
$motherboard_product = $board.Product
$motherboard_uuid = (Get-CimInstance Win32_ComputerSystemProduct).UUID
$motherboard_serial = $board.SerialNumber

# 6. Network Details
$mac = Get-CimInstance Win32_NetworkAdapterConfiguration -Filter "IPEnabled=True" | Select-Object -First 1 -ExpandProperty MACAddress

# 7. Package Payload
$payload = @{
    os_caption = $os_caption
    os_architecture = $os_arch
    os_version = $os_ver
    cpu_name = $cpu_name
    cpu_cores = $cpu_cores
    cpu_threads = $cpu_threads
    cpu_id = $cpu_id
    ram_total_gb = $ram_total_gb
    ram_speed_mhz = $ram_speed
    ram_manufacturer = $ram_manufacturer
    disks = $disks
    motherboard_mfg = $motherboard_mfg
    motherboard_product = $motherboard_product
    motherboard_uuid = $motherboard_uuid
    motherboard_serial = $motherboard_serial
    mac_address = $mac
} | ConvertTo-Json -Depth 5

Write-Host "Uploading scanned specifications to server..." -ForegroundColor Yellow

try {
    $response = Invoke-RestMethod -Uri "$s/api/submit-scan?token=$t" -Method Post -Body $payload -ContentType "application/json"
    if ($response.status -eq "success") {
        Write-Host "Scan successfully uploaded! You can close this window now." -ForegroundColor Green
    } else {
        Write-Host "Error from server: $($response.message)" -ForegroundColor Red
    }
} catch {
    Write-Host "Failed to upload scan: $_" -ForegroundColor Red
}
