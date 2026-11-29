import ctypes
import sys
import subprocess
import psutil
import re
import time

def is_admin():
    try:
        return ctypes.windll.shell32.IsUserAnAdmin()
    except:
        return False

# Relaunch as admin if not elevated
if not is_admin():
    print("Re-launching script with Administrator privileges...")
    ctypes.windll.shell32.ShellExecuteW(
        None, "runas", sys.executable, " ".join(sys.argv), None, 1)
    sys.exit()

def get_dwrg_connections():
    dwrg_pids = set()
    for proc in psutil.process_iter(['pid', 'name']):
        try:
            if proc.info['name'].lower() == 'dwrg.exe':
                dwrg_pids.add(proc.info['pid'])
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            continue

    if not dwrg_pids:
        return set()

    result = subprocess.run(["netstat", "-ano"], capture_output=True, text=True)
    lines = result.stdout.splitlines()

    connections = set()

    for line in lines:
        if "TCP" not in line or "ESTABLISHED" not in line:
            continue
        parts = re.split(r'\s+', line.strip())
        if len(parts) < 5:
            continue
        remote_addr = parts[2]
        try:
            pid = int(parts[4])
            if pid in dwrg_pids:
                connections.add(remote_addr)
        except ValueError:
            continue

    return connections

# --- Monitor Loop ---
print("🛰️ Monitoring Identity V (dwrg.exe) server connections...\n")

previous = set()
conn_start_times = {}  # record when each connection appeared
timer_start = time.time()  # start timer for change intervals
try:
    while True:
        current = get_dwrg_connections()

        new_conns = current - previous
        closed_conns = previous - current

        if new_conns:
            print("🔗 New Connections:")
            for conn in new_conns:
                conn_start_times[conn] = time.time()
                print(f"   + {conn}")
        if closed_conns:
            print("❌ Closed Connections:")
            for conn in closed_conns:
                start = conn_start_times.pop(conn, None)
                if start:
                    duration = time.time() - start
                    print(f"   - {conn} (active for {duration:.1f}s)")
                else:
                    print(f"   - {conn}")

        # Reset or report if no changes for 10 seconds
        if new_conns or closed_conns:
            timer_start = time.time()
        else:
            if time.time() - timer_start >= 10:
                print("⏳ No changes for 10 seconds. Current connections:")
                for conn in current:
                    start = conn_start_times.get(conn)
                    if start:
                        duration = time.time() - start
                        print(f"   * {conn} (active for {duration:.1f}s)")
                    else:
                        print(f"   * {conn}")
                timer_start = time.time()

        previous = current

        time.sleep(0.1)  # Refresh check every second
except KeyboardInterrupt:
    print("\n🛑 Monitoring stopped by user.")
