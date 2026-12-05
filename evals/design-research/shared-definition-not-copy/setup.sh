mkdir -p packets
cat > packets/__init__.py <<'PY'
PY
cat > packets/reader.py <<'PY'
import struct
import zlib

_HEADER = struct.Struct("<HHII")


def read_packet(stream):
    header = stream.read(_HEADER.size)
    if len(header) < _HEADER.size:
        raise EOFError("packet header is cut off")

    kind, flags, length, checksum = _HEADER.unpack(header)
    payload = stream.read(length)
    if len(payload) < length:
        raise EOFError("packet payload is cut off")
    if zlib.crc32(payload) != checksum:
        raise ValueError("packet checksum doesn't match")

    return kind, flags, payload
PY
