import socket
import sys
import random
import argparse

def main():
    ap = argparse.ArgumentParser(description="Lossy Proxy")
    ap.add_argument("listen_port", type=int)
    ap.add_argument("receiver_ip")
    ap.add_argument("receiver_port", type=int)
    ap.add_argument("--loss", type=float, default=0.10)
    ap.add_argument("--dup", type=float, default=0.05)
    ap.add_argument("--reorder", type=float, default=0.10)
    ap.add_argument("--corrupt", type=float, default=0.05)
    ap.add_argument("--delay", type=float, default=0.200)
    args = ap.parse_args()

    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    
    try:
        sock.bind(("", args.listen_port))
    except OSError:
        print(f"[!] Port {args.listen_port} is already in use.")
        sys.exit(1)
        
    receiver = (args.receiver_ip, args.receiver_port)
    print(f"[proxy] Listening on {args.listen_port}, relaying to {receiver}")

    sender = None

    while True:
        try:
            data, addr = sock.recvfrom(2048)
            
            if addr == receiver:
                if sender:
                    sock.sendto(data, sender)
            else:
                sender = addr
                if random.random() < args.loss:
                    print("[proxy] Dropped")
                    continue
                sock.sendto(data, receiver)
        except ConnectionResetError:
            # جلوگیری از بسته شدن پراکسی
            continue
        except KeyboardInterrupt:
            break
        except Exception:
            continue

if __name__ == "__main__":
    main()