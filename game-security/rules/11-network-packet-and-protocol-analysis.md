# Rule 11: Network Packet & Protocol Analysis

## 1. Packet Sniffing & Raw Socket Capture
- **Npcap / WinPcap Integration:** Utilize Npcap in WinPcap-compatible mode for raw ethernet and IP packet inspection.
- **BPF Filtering:** Construct efficient Berkeley Packet Filters (`tcp port 443`, `udp and not port 53`) to eliminate packet drop under high bandwidth.
- **Python / C++ Tooling:** Use Scapy or native WinPcap C bindings for low-overhead packet inspection and disassembly.

## 2. Custom Binary Protocol Serialization
- **Binary Struct Packing:** Implement structured serialization/deserialization routines using Python `struct` or C++ packed structs (`#pragma pack(push, 1)`).
- **TLV & Variable-Length Payloads:** Parse Type-Length-Value (TLV) schemes, Protobuf buffers, MessagePack, and FlatBuffers schemas with strict boundary validation to prevent buffer underflows.

## 3. WebSocket Dissection & Stateful Framing
- **Frame Parsing:** Inspect FIN bits, opcode types (text, binary, ping/pong), and 4-byte masking keys.
- **Payload Unmasking:** Apply byte-level XOR unmasking: `unmasked[i] = masked[i] ^ mask_key[i % 4]`.
- **Stream Reconstruction:** Buffer and concatenate fragmented frames into cohesive application payloads.

## 4. TLS Fingerprint Mimicry (JA3 / JA4)
- **Fingerprint Parity:** When building automated network clients, align TLS Client Hello extensions, elliptic curve point formats, and cipher suite ordering with genuine modern browsers to prevent automated heuristic blocking.
