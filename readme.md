**بخش ۸: خروجی‌های الزامی - فایل README.md**


```markdown
# Lite-RTP: Object-Oriented Reliable Transport Protocol over UDP

Lite-RTP is a custom, application-layer transport protocol built on top of raw UDP. It introduces essential TCP-like features including **reliable delivery, sliding-window flow control, per-packet retransmission timers, cumulative acknowledgments, out-of-order buffering, and connection teardown**. 

Unlike procedural alternatives, this implementation utilizes a robust **Object-Oriented Programming (OOP)** architecture to encapsulate packet serialization, network states, and error resilience.

---

## 1. Project Directory Structure


```

.
├── rtp_packet.py      # OOP Packet layout, Internet checksum, encode/decode routines
├── rtp_receiver.py    # Receiver class: handles out-of-order buffering and cumulative ACKs
├── rtp_sender.py      # Sender class: manages sliding window, per-packet timers, and FIN
└── lossy_proxy.py     # Network impairment emulator (Loss, Dup, Reorder, Corrupt, Delay)

```

---

## 2. Protocol Specifications

### 2.1 Packet Header Layout (13-Byte Wire Format)
Every segment encapsulates a tight 13-byte header serialized using Python's standard `struct` library (`>HBHHHHH` format string):


```

0               1               2               3
0 1 2 3 4 5 6 7 8 9 0 1 2 3 4 5 6 7 8 9 0 1 2 3 4 5 6 7 8 9 0 1
+---------------+-------+-------------------------------+
| Magic = 0xCAFE| Type  | Sequence Number               |
+---------------+-------+-------------------------------+
| Ack Number    | Payload Length | Window Size          |
+---------------+----------------+----------------------+
| Checksum      | Payload (<= 1000 bytes) ...           |
+---------------+---------------------------------------+

```

### 2.2 Architectural Highlights
* **Cumulative ACK Policy:** The receiver strictly requests the *next expected in-order segment* (`expected_sequence`). If drops occur, duplicate ACKs alert the sender.
* **Out-of-Order Buffering:** Non-contiguous packets falling within the receiving window are held securely in memory (`packet_buffer`) and flushed sequentially to disk as gaps fill.
* **Robust Exception Layer:** The implementation actively catches and dampens host-level network signals (e.g., Windows socket resets like `ConnectionResetError / WinError 10054`), shifting reliability logic entirely to the protocol's transport layer.

---

## 3. Environment Prerequisites
* **Python 3.8+** (Standard library only; no external dependencies required).
* Works natively across **Windows**, **Linux**, and **macOS**.

---

## 4. Operational Guide & Testing Scenarios

Before launching tests, generate a standard 1 MiB testing file in your working directory.
* **On Windows (PowerShell):**
  ```powershell
  fsutil file createnew input.bin 1048576

```

* **On Linux / macOS (Terminal):**
```bash
head -c 1048576 /dev/urandom > input.bin

```



Always perform execution using three distinct terminal windows in the precise order specified below.

### 🟢 Test Scenario 1: Ideal Link Baseline (No Impairments)

Validates protocol performance over a perfect relay network.

1. **Terminal 1 (Receiver):**
```bash
python rtp_receiver.py 9000 received_t1.bin

```


2. **Terminal 2 (Proxy):**
```bash
python lossy_proxy.py 8000 127.0.0.1 9000 --loss 0 --dup 0 --reorder 0 --corrupt 0 --delay 0

```


3. **Terminal 3 (Sender):**
```bash
python rtp_sender.py 127.0.0.1 8000 input.bin

```



### 🟡 Test Scenario 2: Drop & Latency Stress (10% Loss + 200ms Delay)

Validates the sender's per-packet retransmission timeout (`RTO = 500ms`) mechanics.

1. **Terminal 1 (Receiver):**
```bash
python rtp_receiver.py 9000 received_t2.bin

```


2. **Terminal 2 (Proxy):**
```bash
python lossy_proxy.py 8000 127.0.0.1 9000 --loss 0.10 --delay 0.2

```


3. **Terminal 3 (Sender):**
```bash
python rtp_sender.py 127.0.0.1 8000 input.bin

```



### 🔴 Test Scenario 3: Complete Network Chaos (Combined Impairments)

Validates Internet Checksum integrity, duplicate discarding, and out-of-order assembly.

1. **Terminal 1 (Receiver):**
```bash
python rtp_receiver.py 9000 received_t3.bin

```


2. **Terminal 2 (Proxy):**
```bash
python lossy_proxy.py 8000 127.0.0.1 9000 --loss 0.10 --dup 0.05 --reorder 0.10 --corrupt 0.05 --delay 0.2

```


3. **Terminal 3 (Sender):**
```bash
python rtp_sender.py 127.0.0.1 8000 input.bin

```



---

## 5. Verifying Integrity (Hash Evaluation)

Upon a successful termination status (`[+] Received FINACK. Transfer complete.`), verify that the generated outputs are byte-for-byte identical to your original source binary.

* **On Windows (PowerShell):**
```powershell
CertUtil -hashfile input.bin SHA256
CertUtil -hashfile received_t1.bin SHA256
CertUtil -hashfile received_t2.bin SHA256
CertUtil -hashfile received_t3.bin SHA256

```


* **On Linux / macOS (Terminal):**
```bash
sha256sum input.bin received_t1.bin received_t2.bin received_t3.bin

```



*All hashes must match perfectly, yielding a `hash_match = YES` evaluation status.*

