import re, sys

in_path, out_path = sys.argv[1], sys.argv[2]
s = open(in_path).read()

# 1. Benerin memory node (0,0,0,0 -> 4GB @ 0x80000000)
s = re.sub(
    r'(memory\s*\{[^}]*?reg\s*=\s*<)[^>]+(>;)',
    r'\g<1>0x00 0x80000000 0x01 0x00\g<2>',
    s, flags=re.S
)

# 2. Bersihin node ramoops biar cocok sama driver mainline 4.19
ramoops_new = """\tramoops {
\t\tstatus = "okay";
\t\tcompatible = "ramoops";
\t\tno-map;
\t\treg = <0x00 0xa0000000 0x00 0x400000>;
\t\trecord-size = <0x20000>;
\t\tconsole-size = <0x100000>;
\t\tpmsg-size = <0x100000>;
\t\tmax-reason = <0x4>;
\t};"""
s = re.sub(r'ramoops\s*\{[^}]*\};', ramoops_new, s, count=1, flags=re.S)

# 3. Kecilin splash region 0x9d400000 -> 0x2c00000 + no-map biar gak tabrakan ramoops
s = re.sub(
    r'(0x0+\s+0x9d400000\s+0x0+\s+)0x[0-9a-fA-F]+',
    r'\g<1>0x2c00000',
    s
)

def add_nomap(m):
    b = m.group(0)
    if 'no-map' not in b:
        b = re.sub(r'(\s*)\};$', r'\1\t\tno-map;\n\1};', b)
    return b

s = re.sub(
    r'[a-zA-Z0-9_,@-]+\s*\{[^{}]*0x9d400000[^{}]*\};',
    add_nomap, s, flags=re.S
)

# 4. Tambah simple-framebuffer di root
if 'simple-framebuffer' not in s:
    fb = """\tframebuffer@9d400000 {
\t\tcompatible = "simple-framebuffer";
\t\treg = <0x0 0x9d400000 0x0 0x8e6200>;
\t\twidth = <1080>;
\t\theight = <2160>;
\t\tstride = <4320>;
\t\tformat = "a8r8g8b8";
\t\tstatus = "okay";
\t};

"""
    s = s.replace('/ {', '/ {\n' + fb, 1)

# 5. Bersihin quiet & tambah console=tty0 ke bootargs chosen
def fix_bootargs(m):
    val = m.group(1).replace('quiet', '').strip()
    extra = "console=ttyMSM0,115200,n8 console=tty0 fbcon=map:0 ignore_loglevel loglevel=8"
    if 'console=tty0' not in val:
        val = (val + ' ' + extra).strip()
    return 'bootargs = "%s";' % val

s = re.sub(r'bootargs\s*=\s*"([^"]*)";', fix_bootargs, s, count=1)

open(out_path, "w").write(s)
print("Patched DTS ->", out_path)
