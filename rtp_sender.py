import socket
import time
import sys
from rtp_packet import RtpPacket

class RtpSender:
    def __init__(self, dest_ip: str, dest_port: int, input_file: str):
        self.dest_addr = (dest_ip, dest_port)
        self.input_file = input_file
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.sock.settimeout(0.01)
        
        self.window_size = 7
        self.rto = 1.0 
        self.segments = self._split_file()
        self.base = 0
        self.next_seq = 0
        self.in_flight_packets = {}

    def _split_file(self):
        with open(self.input_file, "rb") as f:
            data = f.read()
        chunks = [data[i:i + RtpPacket.MAX_DATA_SIZE] for i in range(0, len(data), RtpPacket.MAX_DATA_SIZE)]
        return chunks if chunks else [b""]

    def run(self):
        total_segments = len(self.segments)
        print(f"[*] Starting transfer: {len(self.segments)} segments.")

        while self.base < total_segments:
            while self.next_seq < total_segments and (self.next_seq - self.base) < self.window_size:
                pkt = RtpPacket(RtpPacket.TYPE_DATA, self.next_seq, 0, self.window_size, self.segments[self.next_seq])
                pkt_bytes = pkt.encode()
                try:
                    self.sock.sendto(pkt_bytes, self.dest_addr)
                except Exception:
                    pass
                self.in_flight_packets[self.next_seq] = (pkt_bytes, time.time())
                self.next_seq += 1

            try:
                data, _ = self.sock.recvfrom(2048)
                ack_pkt, valid = RtpPacket.decode(data)
                if valid and ack_pkt.msg_type == RtpPacket.TYPE_ACK:
                    if ack_pkt.ack_num > self.base:
                        for s in range(self.base, ack_pkt.ack_num):
                            self.in_flight_packets.pop(s, None)
                        self.base = ack_pkt.ack_num
            except socket.timeout:
                pass
            except ConnectionResetError:
                # نادیده گرفتن ارور ریست شدن سوکت
                pass
            except Exception:
                pass

            now = time.time()
            for seq, (pkt_bytes, send_time) in self.in_flight_packets.items():
                if now - send_time > self.rto:
                    print(f"[!] Timeout on seq {seq}. Retransmitting.")
                    try:
                        self.sock.sendto(pkt_bytes, self.dest_addr)
                    except Exception:
                        pass
                    self.in_flight_packets[seq] = (pkt_bytes, now)

        self._teardown(total_segments)

    def _teardown(self, total_seq):
        print("[*] All data sent. Sending FIN.")
        fin_pkt = RtpPacket(RtpPacket.TYPE_FIN, total_seq, 0, self.window_size).encode()
        while True:
            try:
                self.sock.sendto(fin_pkt, self.dest_addr)
            except Exception:
                pass
            
            try:
                data, _ = self.sock.recvfrom(2048)
                pkt, valid = RtpPacket.decode(data)
                if valid and pkt.msg_type == RtpPacket.TYPE_FINACK:
                    print("[+] Received FINACK. Transfer complete.")
                    break
            except socket.timeout:
                continue
            except ConnectionResetError:
                continue

if __name__ == "__main__":
    if len(sys.argv) != 4:
        print("Usage: python rtp_sender.py <ip> <port> <file>")
        sys.exit(1)
    sender = RtpSender(sys.argv[1], int(sys.argv[2]), sys.argv[3])
    sender.run()