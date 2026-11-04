---
name: packet-network-analysis
description: Packet capture, protocol dissection, Wireshark/Npcap PCAP parsing, and low-level binary socket serialization.
---

# Network Protocol Analysis & Packet Dissection

This skill provides comprehensive methodologies and tools for capturing, dissecting, replaying, and manipulating network packets and application protocols.

---

## 1. Packet Capture & WinPcap / Npcap Integration

### Raw Socket & Sniffer Initialization
```python
from scapy.all import sniff, IP, TCP, UDP, Raw

def packet_handler(pkt):
    if pkt.haslayer(IP) and pkt.haslayer(TCP):
        src = f"{pkt[IP].src}:{pkt[TCP].sport}"
        dst = f"{pkt[IP].dst}:{pkt[TCP].dport}"
        payload_len = len(pkt[TCP].payload)
        
        if payload_len > 0:
            print(f"[TCP] {src} -> {dst} | Length: {payload_len} bytes")
            if pkt.haslayer(Raw):
                raw_bytes = bytes(pkt[Raw].load)
                print(f"      Hex: {raw_bytes[:32].hex()}")

def start_capture(interface: str, filter_exp: str = "tcp port 80 or tcp port 443"):
    print(f"Starting capture on {interface} with filter: '{filter_exp}'")
    sniff(iface=interface, filter=filter_exp, prn=packet_handler, store=False)
```

---

## 2. Binary Protocol Serialization & Deserialization

### Struct Packing / Unpacking Pattern
```python
import struct

class GamePacketHeader:
    # Schema: Magic (2B), Opcode (2B), Sequence (4B), PayloadLength (4B)
    FORMAT = "<HHII"
    SIZE = struct.calcsize(FORMAT)

    def __init__(self, magic: int, opcode: int, seq: int, length: int):
        self.magic = magic
        self.opcode = opcode
        self.seq = seq
        self.length = length

    def serialize(self) -> bytes:
        return struct.pack(self.FORMAT, self.magic, self.opcode, self.seq, self.length)

    @classmethod
    def deserialize(cls, data: bytes):
        if len(data) < cls.SIZE:
            raise ValueError("Buffer underflow while parsing header")
        magic, opcode, seq, length = struct.unpack(cls.FORMAT, data[:cls.SIZE])
        return cls(magic, opcode, seq, length), data[cls.SIZE:]
```

---

## 3. WebSocket Frame Dissection

### Frame Anatomy
- **FIN (1 bit):** Indicates the final fragment in a message.
- **Opcode (4 bits):** `0x1` (text), `0x2` (binary), `0x8` (close), `0x9` (ping), `0xA` (pong).
- **MASK (1 bit):** Client-to-server frames MUST be masked.
- **Masking-Key (4 bytes):** Used to unmask payload via XOR operation: `unmasked[i] = masked[i] ^ key[i % 4]`.

---

## 4. TLS Fingerprinting & JA3 / JA4 Alignment

- **JA3 Fingerprint Components:** `SSLVersion,Ciphers,Extensions,EllipticCurves,EllipticCurvePointFormats` joined by commas and MD5 hashed.
- **Client Hello Mimicry:** Use tools like `curl_cffi` or Go `tls-client` to replicate genuine browser TLS Client Hello structures, ALPN negotiations, and cipher suite priorities when interacting with network services.
