import struct

class RtpPacket:
    MAGIC_NUMBER = 0xCAFE
    HEADER_FORMAT = ">HBHHHHH"
    HEADER_SIZE = 13
    MAX_DATA_SIZE = 1000

    TYPE_START = 1
    TYPE_DATA = 2
    TYPE_ACK = 3
    TYPE_FIN = 4
    TYPE_FINACK = 5

    def __init__(self, msg_type: int, seq_num: int, ack_num: int, window_size: int, payload: bytes = b""):
        self.msg_type = msg_type
        self.seq_num = seq_num & 0xFFFF
        self.ack_num = ack_num & 0xFFFF
        self.window_size = window_size & 0xFFFF
        self.payload = payload
        self.payload_length = len(payload)
        self.checksum = 0

    @staticmethod
    def compute_checksum(data_bytes: bytes) -> int:
        if len(data_bytes) % 2 == 1:
            data_bytes += b'\x00'
        total_sum = 0
        for i in range(0, len(data_bytes), 2):
            word = (data_bytes[i] << 8) + data_bytes[i + 1]
            total_sum += word
            total_sum = (total_sum & 0xFFFF) + (total_sum >> 16)
        return (~total_sum) & 0xFFFF

    def encode(self) -> bytes:
        temp_header = struct.pack(
            self.HEADER_FORMAT, self.MAGIC_NUMBER, self.msg_type,
            self.seq_num, self.ack_num, self.payload_length, self.window_size, 0
        )
        self.checksum = self.compute_checksum(temp_header + self.payload)
        final_header = struct.pack(
            self.HEADER_FORMAT, self.MAGIC_NUMBER, self.msg_type,
            self.seq_num, self.ack_num, self.payload_length, self.window_size, self.checksum
        )
        return final_header + self.payload

    @classmethod
    def decode(cls, raw_data: bytes):
        if len(raw_data) < cls.HEADER_SIZE:
            return None, False
        magic, m_type, seq, ack, p_len, win, recv_checksum = struct.unpack(
            cls.HEADER_FORMAT, raw_data[:cls.HEADER_SIZE]
        )
        if magic != cls.MAGIC_NUMBER:
            return None, False
        payload = raw_data[cls.HEADER_SIZE:cls.HEADER_SIZE + p_len]
        header_for_check = struct.pack(cls.HEADER_FORMAT, magic, m_type, seq, ack, p_len, win, 0)
        calculated_checksum = cls.compute_checksum(header_for_check + payload)
        is_valid = (calculated_checksum == recv_checksum)
        packet = cls(m_type, seq, ack, win, payload)
        packet.checksum = recv_checksum
        return packet, is_valid