import sys, struct

FDT_MAGIC = b"\xd0\x0d\xfe\xed"

def u32(b, o): return struct.unpack_from("<I", b, o)[0]
def p32(b, o, v): struct.pack_into("<I", b, o, v)

def parse_qcdt(data):
    if data[:4] != b"QCDT":
        return None
    ver = u32(data, 4)
    num = u32(data, 8)
    fdt_off = data.find(FDT_MAGIC)
    hl = es = None
    for h in (16, 12):
        if fdt_off > h and (fdt_off - h) % num == 0:
            e = (fdt_off - h) // num
            if e >= 16:
                hl, es = h, e
                break
    entries = []
    for i in range(num):
        eo = hl + i * es
        off = u32(data, eo + es - 8)
        sz = u32(data, eo + es - 4)
        entries.append((eo, off, sz))
    return ver, num, hl, es, entries

def extract_first(data, out):
    q = parse_qcdt(data)
    if q:
        _, _, _, _, entries = q
        _, off, sz = entries[0]
        fdt = data[off:off+sz]
    else:
        fdt = data
    open(out, "wb").write(fdt)
    print(f"FDT -> {out} ({len(fdt)} bytes)")

def wrap_qcdt(stock, new_fdt, out):
    data = open(stock, "rb").read()
    q = parse_qcdt(data)
    if not q:
        raise RuntimeError("Stock file is not QCDT")
    ver, num, hl, es, entries = q
    table_end = hl + num * es
    prefix = bytearray(data[:table_end])
    nf = open(new_fdt, "rb").read()
    offset = (table_end + 4095) & ~4095
    total = offset + len(nf)
    for i in range(num):
        eo = hl + i * es
        p32(prefix, eo + es - 8, offset)
        p32(prefix, eo + es - 4, len(nf))
    if hl == 16:
        p32(prefix, 12, total)
    out_b = bytearray(prefix)
    out_b.extend(b"\x00" * (offset - len(out_b)))
    out_b.extend(nf)
    open(out, "wb").write(out_b)
    print(f"QCDT wrapped -> {out} ({len(out_b)} bytes)")

def inject_ids(stock_dts, target_dts, out_dts):
    props = []
    for l in open(stock_dts):
        s = l.strip()
        if s.startswith(("qcom,msm-id", "qcom,board-id", "qcom,pmic-id")):
            props.append(l.rstrip())
    out = []
    ins = False
    for l in open(target_dts).read().splitlines():
        s = l.strip()
        if s.startswith(("qcom,msm-id", "qcom,board-id", "qcom,pmic-id")):
            continue
        out.append(l)
        if not ins and s in ("/ {", "/{"):
            out.extend(props)
            ins = True
    open(out_dts, "w").write("\n".join(out) + "\n")
    print("Injected IDs:", props)

cmd = sys.argv[1]
if cmd == "extract":
    extract_first(open(sys.argv[2], "rb").read(), sys.argv[3])
elif cmd == "wrap":
    wrap_qcdt(sys.argv[2], sys.argv[3], sys.argv[4])
elif cmd == "inject":
    inject_ids(sys.argv[2], sys.argv[3], sys.argv[4])
