import ctypes
import sys
import subprocess
import psutil
import re

def is_admin():
    try:
        return ctypes.windll.shell32.IsUserAnAdmin()
    except:
        return False

# Relaunch the script as admin if not elevated
if not is_admin():
    print("Re-launching script with Administrator privileges...")
    ctypes.windll.shell32.ShellExecuteW(
        None, "runas", sys.executable, " ".join(sys.argv), None, 1)
    sys.exit()

def get_dwrg_connections():
    # Step 1: Get PIDs of dwrg.exe
    dwrg_pids = set()
    for proc in psutil.process_iter(['pid', 'name']):
        try:
            if proc.info['name'].lower() == 'dwrg.exe':
                dwrg_pids.add(proc.info['pid'])
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            continue

    if not dwrg_pids:
        print("⚠️ No process named 'dwrg.exe' found.")
        return []

    # Step 2: Run netstat and filter by those PIDs
    result = subprocess.run(["netstat", "-ano"], capture_output=True, text=True)
    lines = result.stdout.splitlines()

    connections = []

    for line in lines:
        if "TCP" not in line or "ESTABLISHED" not in line:
            continue
        parts = re.split(r'\s+', line.strip())
        if len(parts) < 5:
            continue
        local_addr, remote_addr, state, pid = parts[1], parts[2], parts[3], parts[4]
        try:
            pid = int(pid)
            if pid in dwrg_pids:
                connections.append({
                    'local': local_addr,
                    'remote': remote_addr,
                    'pid': pid
                })
        except ValueError:
            continue

    return connections

# === Run the analysis ===
print("🔍 Searching for active TCP connections of Identity V (dwrg.exe)...")
connections = get_dwrg_connections()

if connections:
    print(f"\n✅ Found {len(connections)} active connections:")
    for conn in connections:
        print(f"→ Remote Server: {conn['remote']} (PID {conn['pid']})")
else:
    print("\n❌ No active TCP connections found for dwrg.exe.")
