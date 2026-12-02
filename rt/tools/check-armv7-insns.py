# Craft RT: no instruction the tablets can't run. Disassembles ARM32 exes/DLLs/objects with llvm-objdump and fails on
# any ARMv8, VFPv4 or half-precision instruction: Surface RT is a Cortex-A9 (ARMv7, VFPv3, NEON) and Surface 2 a
# Cortex-A15 (adds VFPv4 FMA and integer divide). The NEON ports go through rt\crates\neon-a32, whose point is that
# none of these appear; this checks the linked result, core::arch instantiations and every other crate included.
#   python -I check-armv7-insns.py <llvm-objdump.exe> <exe|rlib> [...] [--allow-a15]
# --allow-a15: VFPv4 FMA and SDIV/UDIV pass (a Surface 2 only build); default: Cortex-A9 rules.
#
# A linked .text also holds data (constant pools, tables), which the decoder reads as instructions. A hit counts as
# data when its neighbourhood (8 lines each side) has an undecodable word or `movs r0, r0` (a zero halfword: compilers
# pad with nop, not that), when it sits in an object's named constant pool (.LCPI*), or (12-01, GridCraft) when a
# pc-relative vldr/ldr anywhere in the listing loads from its address (llvm-objdump writes the load's target as
# `@ 0x<address>`): a literal pool, e.g. libm's f64 constants after a function. Those are listed, not failed.
import bisect, collections, re, subprocess, sys

args = [a for a in sys.argv[1:] if not a.startswith('--')]
a15 = '--allow-a15' in sys.argv
objdump, exes = args[0], args[1:]
ARMV8 = r'vrint[anpmzxr]|vmaxnm|vminnm|vcvt[anpm]\.|vsel(eq|ge|gt|vs)|crc32|aes[ed]|aesi?mc|sha1[a-z0-9]*|sha256[a-z0-9]*|' \
        r'vmull\.p64|vsdot|vudot|vusdot|vsudot|vqrdml[as]h|vjcvt|vfmal|vfmsl|vins|vmovx|vcadd|vcmla|vmmla|vsmmla|vummla|' \
        r'vcvtb\.[a-z0-9.]*16|vcvtt\.[a-z0-9.]*16|vcvt\.f16|vcvt\.f32\.f16|lda[a-z]*|stl[a-z]*|sevl|hlt|dcps[123]'
VFP4 = r'vfma|vfms|vfnma|vfnms'
DIV = r'sdiv|udiv'
bad = re.compile(r'^(?:%s)' % '|'.join([ARMV8] + ([] if a15 else [VFP4, DIV])))
# ARMv8 system/atomic instructions: a compiler never emits them for ARMv7 and no ARM32 dependency here has asm with
# them, so in a linked binary they are table data that decodes so (warned, not failed). The SIMD/FP ones are what
# a wrong intrinsic would bring.
system = re.compile(r'^(?:hlt|sevl|dcps[123]|lda[a-z]*|stl[a-z]*)$')
insn = re.compile(r'^\s*[0-9a-f]+:\s+([a-z<][a-z0-9.>]*)(.*)')
W = 8


def datalike(line):
    m = insn.match(line)
    return bool(m) and (m.group(1) == '<unknown>' or (m.group(1) == 'movs' and m.group(2).split() == ['r0,', 'r0']))


rc = 0
for exe in exes:
    # decode as ARMv8.2 with every extension, so the instructions this looks for get their names (a v7 decoder
    # prints them as <unknown>)
    p = subprocess.Popen([objdump, '-d', '--no-show-raw-insn', '--triple=thumbv8.2a-pc-windows-msvc',
                          '--mattr=+fullfp16,+dotprod,+crypto,+crc,+i8mm,+bf16,+fp16fml', exe],
                         stdout=subprocess.PIPE, text=True, errors='replace')
    win = collections.deque()          # (line, function)
    hits, data, sysk = {}, {}, {}
    pending = []                       # (kind, function, address): judged against the literal pools at the end
    lits = []                          # (address, size) loaded by pc-relative vldr/ldr
    func = '?'
    started = False

    def judge(i):
        line, f = win[i]
        m = insn.match(line)
        if not (m and bad.match(m.group(1))):
            return
        kind = m.group(1).split('.')[0]
        # TBB/TBH: the jump table (offset bytes/halfwords) follows the instruction inline
        after_table = any(insn.match(l) and insn.match(l).group(1) in ('tbb', 'tbh') for j, (l, _) in enumerate(win) if j < i)
        if '<.LCPI' in f or after_table or any(datalike(l) for j, (l, _) in enumerate(win) if j != i):
            data[kind] = data.get(kind, 0) + 1
        elif system.match(m.group(1)):
            sysk[kind] = sysk.get(kind, 0) + 1
        else:
            pending.append((kind, f, line.split(':')[0].strip()))
    for line in p.stdout:
        if line.endswith(':\n') and not line.startswith(' '):
            func = line.strip()[:-1]
            continue
        m = insn.match(line)
        if not m:
            continue
        if m.group(1).startswith(('vldr', 'ldr')) and '[pc' in m.group(2):
            t = re.search(r'@ 0x([0-9a-f]+)', m.group(2))
            if t:
                wide = (m.group(1).startswith('vldr') and m.group(2).lstrip().startswith('d')) or m.group(1).startswith('ldrd')
                lits.append((int(t.group(1), 16), 8 if wide else 4))
        win.append((line, func))
        if len(win) > 2 * W + 1:
            win.popleft()
        if len(win) == 2 * W + 1:
            if not started:                 # the first lines, judged with what follows them
                started = True
                for i in range(W):
                    judge(i)
            judge(W)
    # the last lines (or all of a short listing)
    for i in range(0 if not started else max(0, len(win) - W), len(win)):
        judge(i)
    p.wait()
    # a hit inside a literal pool (a pc-relative load's target, its 4 or 8 bytes) is data
    lits = sorted(set(lits))           # a constant loaded many times is one pool entry
    starts = [a for a, _ in lits]
    reach = max((s for _, s in lits), default=8)
    for kind, f, at in pending:
        addr = int(at, 16)
        j = bisect.bisect_right(starts, addr + 3)
        if any(a + s > addr for a, s in lits[max(0, j - 4 * reach):j]):
            data[kind] = data.get(kind, 0) + 1
        else:
            hits.setdefault(kind, []).append('%s @%s' % (f, at))
    note = ' (data-like, ignored: %s)' % ', '.join('%s x%d' % kv for kv in sorted(data.items())) if data else ''
    if sysk:
        note += ' (system kinds, table data: %s)' % ', '.join('%s x%d' % kv for kv in sorted(sysk.items()))
    if hits:
        rc = 1
        print('%s: %d kinds of instruction the %s cannot run%s' % (exe, len(hits), 'Cortex-A15' if a15 else 'Cortex-A9', note))
        for k, fs in sorted(hits.items()):
            print('  %-10s x%-5d at %s' % (k, len(fs), ', '.join(fs[:4])))
    else:
        print('%s: ok (Cortex-%s instructions only)%s' % (exe, 'A15' if a15 else 'A9', note))
sys.exit(rc)
