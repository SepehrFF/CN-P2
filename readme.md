# Lite-RTP: Object-Oriented Reliable Transport Protocol over UDP

Lite-RTP is a custom, application-layer transport protocol built on top of raw UDP. It implements essential TCP-like reliability features to guarantee 100% data integrity over lossy networks.

## 🧠 Code Architecture (How it Works)
The protocol is heavily Object-Oriented (OOP) to encapsulate logic and states cleanly:
* **`rtp_packet.py`:** Defines the 13-byte custom header (`>HBHHHHH`). It handles encoding, decoding, and computing the Internet Checksum to detect corrupted bits.
* **`rtp_receiver.py`:** Listens for packets. It uses an Out-of-Order Buffer (`packet_buffer`) to store packets that arrive early, ensuring data is written to the file sequentially. It strictly sends Cumulative ACKs.
* **`rtp_sender.py`:** Implements a Sliding Window (Size = 7) and a Go-Back-N (GBN) retransmission logic. It tracks `in_flight_packets` and uses a timer (`Timeout`) to retransmit lost segments.
* **`lossy_proxy.py`:** Acts as a malicious middleman to artificially drop, delay, duplicate, and corrupt packets for testing purposes.

---

## 🚀 How to Run the Tests

First, generate a 1MB dummy file for testing.
* **Windows (PowerShell):** `fsutil file createnew input.bin 1048576`
* **Linux/macOS:** `head -c 1048576 /dev/urandom > input.bin`

Open **three separate terminals** and run the commands in the order provided for each scenario.

### 🟢 Scenario 1: Ideal Network (No Drops)
Validates baseline performance in a perfect network.
1. `python rtp_receiver.py 9000 received_t1.bin`
2. `python lossy_proxy.py 8000 127.0.0.1 9000 --loss 0 --dup 0 --reorder 0 --corrupt 0 --delay 0`
3. `python rtp_sender.py 127.0.0.1 8000 input.bin`

**Expected Output:** Transfer finishes in under 2 seconds. No timeouts.

### 🟡 Scenario 2: Lossy Network (10% Packet Loss + Delay)
Validates the Retransmission Timer (RTO) mechanism.
1. `python rtp_receiver.py 9000 received_t2.bin`
2. `python lossy_proxy.py 8000 127.0.0.1 9000 --loss 0.10 --delay 0.2`
3. `python rtp_sender.py 127.0.0.1 8000 input.bin`

**Expected Output & Reason:** The sender terminal will print multiple `[!] Timeout on seq X. Retransmitting.` messages. This is the intended behavior. The proxy drops 10% of packets, causing the sender's timer to expire and trigger a retransmission. The transfer will take 1-3 minutes to complete. Do not interrupt it.

### 🔴 Scenario 3: Complete Network Chaos (Loss + Dup + Reorder + Corrupt)
Validates Out-of-Order buffering and Checksum validation.
1. `python rtp_receiver.py 9000 received_t3.bin`
2. `python lossy_proxy.py 8000 127.0.0.1 9000 --loss 0.10 --dup 0.05 --reorder 0.10 --corrupt 0.05 --delay 0.2`
3. `python rtp_sender.py 127.0.0.1 8000 input.bin`

**Expected Output & Reason:** Similar to Test 2, numerous timeouts will occur. The receiver will silently drop corrupted packets (caught by Checksum) and buffer out-of-order packets. Once `[+] Received FINACK` appears, the transfer is complete.

---

## 🔒 Verifying Data Integrity
After tests are complete, verify the SHA-256 hashes to prove 100% reliability.
* **Windows:**
1. `CertUtil -hashfile input.bin SHA256`
2. `CertUtil -hashfile received_t1.bin SHA256`
3. `CertUtil -hashfile received_t2.bin SHA256`
4. `CertUtil -hashfile received_t3.bin SHA256`
* **Linux:**
1. `sha256sum input.bin received_t*.bin`
2. `sha256sum received_t1.bin received_t1*.bin`
3. `sha256sum received_t2.bin received_t2*.bin`
4. `sha256sum received_t3.bin received_t3*.bin`

All output files will have the exact same hash as the source `input.bin`.
