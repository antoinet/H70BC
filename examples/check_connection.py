#!/usr/bin/env python3
"""Find Govee lights on the network and read their status. Python 3.8+, no dependencies.

  python check_connection.py                       scan by multicast, then query each device
  python check_connection.py --ip 192.168.1.23    also ask this address directly
  python check_connection.py --iface 192.168.1.5   use this local network address (VPN, several NICs)
  python check_connection.py --blink               also switch the light off and on again

Ports are fixed by Govee (all UDP):
  4001  device listens for scans, on multicast group 239.255.255.250
  4002  this computer listens here; every reply arrives on this port
  4003  device listens for commands
"""
import argparse
import base64
import json
import socket
import time

GROUP = "239.255.255.250"
SCAN_PORT, REPLY_PORT, CONTROL_PORT = 4001, 4002, 4003


def message(cmd, data):
    return json.dumps({"msg": {"cmd": cmd, "data": data}}).encode()


def default_iface():
    """Local address the OS would use to reach the multicast group (sends nothing)."""
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        try:
            s.connect((GROUP, SCAN_PORT))
            return s.getsockname()[0]
        except OSError:
            return "0.0.0.0"


def open_socket(iface):
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    s.bind(("", REPLY_PORT))
    local = socket.inet_aton(iface)
    s.setsockopt(socket.IPPROTO_IP, socket.IP_ADD_MEMBERSHIP, socket.inet_aton(GROUP) + local)
    s.setsockopt(socket.IPPROTO_IP, socket.IP_MULTICAST_IF, local)
    return s


def replies(sock, cmd, seconds):
    """Yield (sender_ip, data) for each reply to `cmd` until time runs out."""
    end = time.monotonic() + seconds
    while (left := end - time.monotonic()) > 0:
        sock.settimeout(left)
        try:
            raw, (sender, _) = sock.recvfrom(4096)
            msg = json.loads(raw)["msg"]
            if msg["cmd"] == cmd:
                yield sender, msg["data"]
        except (ValueError, KeyError, TypeError):
            continue  # not a Govee message
        except ConnectionResetError:
            continue  # Windows: an earlier packet was refused
        except socket.timeout:
            return


def scan(sock, extra_ip=None, seconds=3):
    request = message("scan", {"account_topic": "reserve"})
    for target in filter(None, (GROUP, extra_ip)):
        sock.sendto(request, (target, SCAN_PORT))
    return {sender: data for sender, data in replies(sock, "scan", seconds)}


def ask(sock, ip, cmd, seconds=2):
    """Send a query to the control port; return the reply's data, or None."""
    sock.sendto(message(cmd, {}), (ip, CONTROL_PORT))
    for sender, data in replies(sock, cmd, seconds):
        if sender == ip:
            return data
    return None


def razer_state(data):
    """Decode the unofficial 'status' reply: BB 00 01 B2 <0|1> <xor>."""
    try:
        p = base64.b64decode(data["pt"])
    except (TypeError, KeyError, ValueError):
        return None
    if len(p) == 6 and p[:4] == b"\xbb\x00\x01\xb2" and p[4] < 2 and p[5] == 0xBB ^ 0x01 ^ 0xB2 ^ p[4]:
        return bool(p[4])
    return None


def main():
    ap = argparse.ArgumentParser(description="Govee LAN API connectivity check")
    ap.add_argument("--ip", help="also scan this device address directly")
    ap.add_argument("--iface", help="local IP address of the network card to use")
    ap.add_argument("--blink", action="store_true", help="switch the light off and on again")
    args = ap.parse_args()

    iface = args.iface or default_iface()
    try:
        sock = open_socket(iface)
    except OSError as e:
        raise SystemExit(f"Cannot listen on UDP {REPLY_PORT} via {iface}: {e}\n"
                         "Is another Govee program running (SignalRGB, LedFx, Home Assistant)?")

    with sock:
        print(f"[1] Scanning {GROUP}:{SCAN_PORT} from {iface} ...")
        try:
            devices = scan(sock, args.ip)
        except OSError as e:
            raise SystemExit(f"Could not send the scan: {e}. Try --iface with your own IP address.")
        if not devices:
            raise SystemExit("No reply. Check that LAN Control is on, that both are on the same\n"
                             "network (no guest Wi-Fi or VPN), and that your firewall allows\n"
                             f"incoming UDP {REPLY_PORT}. Then try --ip with the curtain's address.")

        for ip, d in devices.items():
            print(f"\n    {d.get('sku')} at {ip}")
            print(f"    firmware: wifi {d.get('wifiVersionSoft')}, ble {d.get('bleVersionSoft')}")

            print(f"[2] Asking {ip}:{CONTROL_PORT} for its status ...")
            status = ask(sock, ip, "devStatus")
            print(f"    {json.dumps(status)}" if status else "    no reply")

            print("[3] Asking whether it knows razer mode (unofficial, read-only) ...")
            armed = razer_state(ask(sock, ip, "status"))
            print("    no usable answer; this alone does not rule razer out" if armed is None
                  else f"    yes; razer mode is currently {'on' if armed else 'off'}")

            if args.blink:
                if status and status.get("onOff") == 1:
                    print("[4] Off for 2 seconds, then on again ...")
                    sock.sendto(message("turn", {"value": 0}), (ip, CONTROL_PORT))
                    time.sleep(2)
                    sock.sendto(message("turn", {"value": 1}), (ip, CONTROL_PORT))
                else:
                    print("[4] Skipped blink: the light is off or did not report its status")


if __name__ == "__main__":
    main()
