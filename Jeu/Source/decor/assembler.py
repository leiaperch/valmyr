"""assembler.py <a.vmsh,b.vmsh,...> <sortie.vmsh> : reunit plusieurs decors en un seul fichier."""
import json, struct, sys
O, C, d = [], [], 0
for f in sys.argv[1].split(','):
    b = open(f, 'rb').read(); n = 4+struct.unpack('<i', b[:4])[0]; o = json.loads(b[4:n])['objets']; assert len(b)-n == sum(q['sommets']*44+q['triangles']*12 for q in o), f
    for q in o: q['debut'] += d
    O += o; C.append(b[n:]); d += len(b)-n
h = json.dumps({'objets': O}).encode(); h += b' '*(-len(h) % 4); open(sys.argv[2], 'wb').write(struct.pack('<i', len(h))+h+b''.join(C)); print('ASSEMBLE', len(O), 'objets', sum(q['triangles'] for q in O), 'triangles')
