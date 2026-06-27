import socket
import sys
from rtp_packet import RtpPacket

class RtpReceiver:
    def __init__(self, port: int, output_file: str):
        self.port = port
        self.output_file = output_file
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self.sock.bind(("", self.port))
        
        self.expected_sequence = 0
        self.packet_buffer = {}
        self.window_size = 64
        self.transfer_complete = False

    def send_cumulative_ack(self, client_address):
        ack_packet = RtpPacket(
            msg_type=RtpPacket.TYPE_ACK,
            seq_num=0, ack_num=self.expected_sequence, window_size=self.window_size
        )
        try:
            self.sock.sendto(ack_packet.encode(), client_address)
        except Exception:
            pass # نادیده گرفتن ارور در صورت دراپ شدن در شبکه

    def start_listening(self):
        print(f"[*] Receiver listening on port {self.port} | Writing to: {self.output_file}")
        with open(self.output_file, "wb") as file_writer:
            while not self.transfer_complete:
                try:
                    self.sock.settimeout(30.0)
                    raw_bytes, address = self.sock.recvfrom(2048)
                except socket.timeout:
                    print("[-] Idle timeout reached. Closing receiver.")
                    break
                except ConnectionResetError:
                    # این خطای معروف ویندوز را نادیده می‌گیریم تا کرش نکند
                    continue
                except Exception:
                    continue

                packet, is_valid = RtpPacket.decode(raw_bytes)
                if not packet or not is_valid:
                    continue

                if packet.msg_type == RtpPacket.TYPE_START:
                    self.send_cumulative_ack(address)
                
                elif packet.msg_type == RtpPacket.TYPE_DATA:
                    if packet.seq_num == self.expected_sequence:
                        file_writer.write(packet.payload)
                        self.expected_sequence += 1
                        while self.expected_sequence in self.packet_buffer:
                            buffered_payload = self.packet_buffer.pop(self.expected_sequence)
                            file_writer.write(buffered_payload)
                            self.expected_sequence += 1
                        file_writer.flush()
                    elif packet.seq_num > self.expected_sequence:
                        if packet.seq_num < (self.expected_sequence + self.window_size):
                            if packet.seq_num not in self.packet_buffer:
                                self.packet_buffer[packet.seq_num] = packet.payload
                    self.send_cumulative_ack(address)

                elif packet.msg_type == RtpPacket.TYPE_FIN:
                    if self.expected_sequence >= packet.seq_num:
                        finack_packet = RtpPacket(
                            msg_type=RtpPacket.TYPE_FINACK,
                            seq_num=0, ack_num=self.expected_sequence, window_size=self.window_size
                        )
                        try:
                            self.sock.sendto(finack_packet.encode(), address)
                        except Exception:
                            pass
                        print("[+] Transfer FINISHED successfully.")
                        self.transfer_complete = True
                    else:
                        self.send_cumulative_ack(address)
        self.sock.close()

if __name__ == "__main__":
    if len(sys.argv) != 3:
        print("Usage: python rtp_receiver.py <listen_port> <output_file>")
        sys.exit(1)
    app = RtpReceiver(int(sys.argv[1]), sys.argv[2])
    app.start_listening()