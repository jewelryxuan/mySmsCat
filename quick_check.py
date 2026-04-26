"""Quick SIM & Network check after reboot"""
import serial, time, sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
ser = serial.Serial("COM3", 115200, timeout=5)
def cmd(c, w=2):
    ser.write((c+"\r\n").encode()); time.sleep(w)
    r=b""; d=time.time()+w
    while time.time()<d:
        if ser.in_waiting>0: r+=ser.read(ser.in_waiting)
        else: time.sleep(0.05)
    s=r.decode("utf-8",errors="replace").strip()
    print(f">>> {c}\n<<< {s}\n"); return s

print("=== Quick Post-Reboot Check ===\n")
cmd("AT")
r1 = cmd("AT+CPIN?")
cmd("AT+CIMI")
cmd("AT+CSQ")
cmd("AT+CREG=2", 1); cmd("AT+CREG?", 3)
cmd("AT+COPS?", 2)
sim_ok = "READY" in r1
print(f"\nRESULT: SIM={'OK' if sim_ok else 'FAIL (CME ERROR:10)'}")
ser.close()
