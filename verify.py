"""Run: python3 verify.py (after rendering out and out2)."""
import ast
import binascii
import hashlib
from pathlib import Path
import stat
import struct
import zlib


def validate(data):
    assert data[:8] == b'\x89PNG\r\n\x1a\n'
    assert len(data) <= 1048576
    pos, kinds, packed = 8, [], b''
    while pos < len(data):
        size = struct.unpack_from('>I', data, pos)[0]
        kind = data[pos + 4:pos + 8]
        payload = data[pos + 8:pos + 8 + size]
        crc = struct.unpack_from('>I', data, pos + 8 + size)[0]
        assert binascii.crc32(kind + payload) & 0xffffffff == crc
        kinds.append(kind)
        if kind == b'IHDR':
            assert struct.unpack('>IIBBBBB', payload) == (1024, 1024, 8, 2, 0, 0, 0)
        if kind == b'IDAT': packed += payload
        if kind == b'IEND': assert payload == b''
        pos += size + 12
    assert pos == len(data) and kinds == [b'IHDR', b'IDAT', b'IEND']
    decoder = zlib.decompressobj()
    raw = decoder.decompress(packed) + decoder.flush()
    assert decoder.eof and not decoder.unused_data
    assert len(raw) == 1024 * 3073
    assert all(raw[y * 3073] == 0 for y in range(1024))


a, b = Path('out/entry.png'), Path('out2/entry.png')
data = a.read_bytes()
validate(data)
assert data == b.read_bytes()
assert stat.S_IMODE(a.stat().st_mode) == stat.S_IMODE(b.stat().st_mode) == 0o644
bad = bytearray(data)
bad[45] ^= 1
try:
    validate(bad)
except AssertionError:
    pass
else:
    raise AssertionError('Corrupt PNG accepted')
assert Path('.makefun/owner.json').read_bytes() == (
    b'{"wallet": "87bZzCYxv3u2WZuWACP8RCbwvBX1hq1Ja7aRiHqW6Hpt"}\n')
tree = ast.parse(Path('main.py').read_text())
for node in ast.walk(tree):
    if isinstance(node, ast.Import):
        assert all(n.name in {'os', 'math', 'struct', 'zlib', 'binascii'} for n in node.names)
    if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == 'open':
        assert len(node.args) == 2 and isinstance(node.args[1], ast.Constant) and node.args[1].value == 'wb'
print('PASS: 1024x1024 RGB8; PNG CRCs, filter 0, cap, chmod, owner, corruption rejection')
print('Bytes:', len(data))
print('SHA-256:', hashlib.sha256(data).hexdigest())
print('Two renders byte-identical')
