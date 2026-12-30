# f:\12_prj_raspi5\benchmark\switch_wifi_5g.py
import os
import shlex
import sys
import time
import subprocess
import paramiko

PI_HOST = os.environ.get("PI5_HOST") or "raspi678.local"
PI_USER = "pi"
KEY_PATH = os.environ.get("PI5_SSH_KEY") or os.path.expanduser("~/.ssh/id_rsa_pi5")
WIFI_5G_SSID = os.environ.get("PI5_WIFI_SSID", "")
WIFI_5G_PWD = os.environ.get("PI5_WIFI_PASSWORD", "")

def switch_pi5():
    print(f"[*] Connecting to Pi 5 ({PI_HOST})...")
    ssh = paramiko.SSHClient()
    ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    ssh.connect(PI_HOST, 22, username=PI_USER, key_filename=KEY_PATH, timeout=10)

    # Command to connect to 5G; if that fails, go back to the Wi-Fi the box was on
    cmd = (
        "prev=$(nmcli -e no -g GENERAL.CONNECTION device show wlan0); "
        f"echo andrew | sudo -S nmcli dev wifi connect {shlex.quote(WIFI_5G_SSID)} password {shlex.quote(WIFI_5G_PWD)} > /home/pi/wifi_5g.log 2>&1; "
        "if [ $? -eq 0 ]; then "
        "  echo '5G_CONNECTED'; "
        "  echo on | echo andrew | sudo -S tee /sys/class/net/wlan0/device/power/control > /dev/null 2>&1; "
        "else "
        "  echo '5G_FAILED_FALLBACK'; "
        "  echo andrew | sudo -S nmcli connection up \"$prev\" > /dev/null 2>&1; "
        "fi"
    )

    print(f"[*] Triggering Pi 5 switch to '{WIFI_5G_SSID}'...")
    stdin, stdout, stderr = ssh.exec_command(cmd, timeout=30)
    try:
        out = stdout.read().decode('utf-8', errors='ignore')
        err = stderr.read().decode('utf-8', errors='ignore')
        print(f"[✓] Pi 5 Result:\n{out.strip()}\n{err.strip()}")
    except Exception as e:
        print(f"[*] Note: Connection closed during Wi-Fi re-association (expected): {e}")
    finally:
        try: ssh.close()
        except: pass

def switch_windows():
    print(f"[*] Switching Windows host Wi-Fi to '{WIFI_5G_SSID}'...")
    res = subprocess.run(["netsh", "wlan", "connect", f"name={WIFI_5G_SSID}"], capture_output=True, text=True)
    print(res.stdout.strip())
    print("[*] Waiting 6 seconds for DHCP assignment...")
    time.sleep(6)

def verify():
    print("[*] Verifying connectivity to Pi 5...")
    res = subprocess.run(["ping", "-n", "4", PI_HOST], capture_output=True, text=True)
    print(res.stdout)

if __name__ == "__main__":
    if not (WIFI_5G_SSID and WIFI_5G_PWD):
        raise SystemExit("沒設 Wi-Fi 名稱或密碼。先設好再執行，PowerShell：$env:PI5_WIFI_SSID='<Wi-Fi 名稱>'; $env:PI5_WIFI_PASSWORD='<密碼>'")
    switch_pi5()
    switch_windows()
    verify()
