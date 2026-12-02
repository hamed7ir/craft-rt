# Craft RT: patches that let the aarch64-only NEON code of registry crates build and run on 32-bit Arm (thumbv7a:
# Tegra 3 = Cortex-A9, Tegra 4 = Cortex-A15), through the neon-a32 shim crate (rt\crates\neon-a32: core::arch::arm plus
# the aarch64 intrinsics ARMv7 lacks, and ARMv7 versions of the ARMv8/VFPv4 ones it can't run).
#
# The same transform for each crate, on the files listed for it:
#   - core::arch::aarch64 / std::arch::aarch64 paths -> crate::__craft_rt_neon (aarch64: that module; arm: neon_a32)
#   - cfg target_arch = "aarch64" -> any(target_arch = "aarch64", target_arch = "arm")
#   - is_aarch64_feature_detected!(f) -> __craft_rt_detect!(f) (arm: true for "neon", false for the rest)
#   - #[target_feature(enable = "...")] asking for more than neon (rdm, fp16, dotprod...) -> aarch64 only; that code
#     only runs after a detection that is false on ARMv7
# plus, in src/lib.rs, the arm feature gates (stdarch_arm_neon_intrinsics, arm_target_feature), the alias and the
# macro, and in Cargo.toml the arm-only path dependency on neon-a32. Crate-specific edits are listed per crate.
#   python -I make-neon-patches.py <cargo registry cache dir> <work dir> <patches\crates dir> [crate-version ...]
import glob, os, re, subprocess, sys, tarfile

FEATURES = '#![cfg_attr(target_arch = "arm", feature(stdarch_arm_neon_intrinsics, arm_target_feature))]\n'
SHIM_DEP = ('\n# Craft RT: the aarch64 NEON code also builds for 32-bit Arm, through this shim\n'
            '[target.\'cfg(target_arch = "arm")\'.dependencies.neon-a32]\npath = "../../../rt/crates/neon-a32"\n')
ALIAS = '''
// Craft RT: the aarch64 NEON code also builds for 32-bit Arm (Windows RT), through the neon-a32 shim.
#[cfg(target_arch = "aarch64")]
#[allow(unused_imports)]
pub(crate) use core::arch::aarch64 as __craft_rt_neon;
#[cfg(target_arch = "arm")]
#[allow(unused_imports)]
pub(crate) use neon_a32 as __craft_rt_neon;
'''
DETECT = '''#[cfg(target_arch = "aarch64")]
#[allow(unused_macros)]
macro_rules! __craft_rt_detect {
    ($f:tt) => { std::arch::is_aarch64_feature_detected!($f) };
}
#[cfg(target_arch = "arm")]
#[allow(unused_macros)]
macro_rules! __craft_rt_detect {
    ("neon") => { cfg!(target_feature = "neon") };
    ($f:tt) => { false };
}
'''
ALL = 'src/**/*.rs'

# per crate: files to transform (glob or list), shim (alias + dependency), detect macro, extra exact edits
# (file, old, new[, count]) applied after the transform
CRATES = {
    'memchr-2.8.3': dict(files=ALL),
    'simd-adler32-0.3.10': dict(files=[], shim=False, edits=[
        # its ARMv7 NEON path exists already (core::arch::arm), behind its `nightly` feature: take it on arm
        ('src/imp/neon.rs', 'any(target_arch = "aarch64", feature = "nightly")',
         'any(target_arch = "aarch64", target_arch = "arm", feature = "nightly")', 3),
    ]),
    'zlib-rs-0.6.8': dict(files=['src/adler32.rs', 'src/adler32/neon.rs', 'src/deflate/compare256.rs',
                                 'src/deflate/slide_hash.rs'], edits=[
        # 32-bit Arm aligns 128-bit NEON vectors to 8 bytes (AAPCS); align_to still splits right, loads don't care
        ('src/adler32/neon.rs', 'const _: () = assert!(core::mem::align_of::<uint8x16_t>() == 16);',
         'const _: () = assert!(core::mem::align_of::<uint8x16_t>() == 16 || cfg!(target_arch = "arm"));'),
        # crc32 stays aarch64 only (ACLE CRC32 is ARMv8)
        ('src/cpu_features.rs', 'pub fn is_enabled_neon() -> bool {\n',
         'pub fn is_enabled_neon() -> bool {\n    // Craft RT: Windows on 32-bit Arm always has NEON\n'
         '    #[cfg(all(target_arch = "arm", target_feature = "neon"))]\n    return true;\n\n'),
    ]),
    'zune-jpeg-0.5.15': dict(files=ALL),
    # zune-jpeg asks zune-core's DecoderOptions::use_neon(), true on aarch64 only
    'zune-core-0.5.3': dict(files=[], shim=False, edits=[
        ('src/options/decoder.rs', '        #[cfg(target_arch = "aarch64")]\n        {\n            // aarch64 implies neon',
         '        #[cfg(any(target_arch = "aarch64", all(target_arch = "arm", target_feature = "neon")))]\n'
         '        {\n            // aarch64 implies neon (Craft RT: and so does Windows on 32-bit Arm)'),
    ]),
    'tiny-skia-0.11.4': dict(files=ALL),
    # stage 2 (GridCraft and most other Craft apps, via resvg 0.48): the same src/wide NEON code as 0.11.4
    'tiny-skia-0.12.0': dict(files=ALL),
    'moxcms-0.8.1': dict(files=ALL, detect=True),
    'fearless_simd-0.4.1': dict(files=['src/lib.rs', 'src/generated.rs', 'src/macros.rs', 'src/core_arch/mod.rs',
                                       'src/generated/neon.rs'], detect=True),
    # pic-scale: its NEON module and the dispatchers; not the aarch64 choices that need aarch64 hardware or registers:
    # FMA-based mla/mlaf and double-double math (no FMA on the Cortex-A9), f32::round (FRINTA, a libm call on ARMv7),
    # the 64-accumulator scalar column loop (31 GPRs on aarch64, 13 on ARMv7), the nightly f16 code
    'pic-scale-0.7.12': dict(files=ALL, detect=True,
                             exclude=['src/mlaf.rs', 'src/math/dd.rs', 'src/math/consts.rs', 'src/mixed_storage.rs',
                                      'src/f16.rs', 'src/fixed_point_vertical.rs'], edits=[
        # prefer_vfmaq_f32 has its own 32-bit Arm branch (VMLA): keep its FMA branch aarch64 only
        ('src/neon/utils.rs', '        #[cfg(any(target_arch = "aarch64", target_arch = "arm"))]\n        {\n            vfmaq_f32(a, b, c)\n        }',
         '        #[cfg(target_arch = "aarch64")]\n        {\n            vfmaq_f32(a, b, c)\n        }'),
    ]),
}

# bytemuck: Pod/Zeroable for the 32-bit Arm NEON types too, under its aarch64_simd feature (tiny-skia casts NEON
# vectors with bytemuck and turns that feature on everywhere); all of these exist in core::arch::arm
ARM_TYPES = ', '.join(t + s + '_t' for t in ['int8x8', 'int8x16', 'int16x4', 'int16x8', 'int32x2', 'int32x4',
                                             'int64x1', 'int64x2', 'uint8x8', 'uint8x16', 'uint16x4', 'uint16x8',
                                             'uint32x2', 'uint32x4', 'uint64x1', 'uint64x2', 'float32x2', 'float32x4',
                                             'poly8x8', 'poly8x16', 'poly16x4', 'poly16x8', 'poly64x1', 'poly64x2']
                       for s in ['', 'x2', 'x3', 'x4'])
BLOCK_END = '    uint8x8x3_t, uint8x8x4_t,\n  }\n);\n'


def bytemuck_impl(trait):
    return (BLOCK_END + '\n// Craft RT: the same for 32-bit Arm NEON (core::arch::arm), under the same feature\n'
            'impl_unsafe_marker_for_simd!(\n  #[cfg(all(target_arch = "arm", feature = "aarch64_simd"))]\n'
            '  unsafe impl %s for arm::{\n    %s,\n  }\n);\n' % (trait, ARM_TYPES))


CRATES['bytemuck-1.25.2'] = dict(files=[], shim=False, edits=[
    ('src/lib.rs', '#[cfg(all(target_arch = "aarch64", feature = "aarch64_simd"))]\nuse core::arch::aarch64;\n',
     '#[cfg(all(target_arch = "aarch64", feature = "aarch64_simd"))]\nuse core::arch::aarch64;\n'
     '#[cfg(all(target_arch = "arm", feature = "aarch64_simd"))]\nuse core::arch::arm;\n'),
    ('src/pod.rs', BLOCK_END, bytemuck_impl('Pod')),
    ('src/zeroable.rs', BLOCK_END, bytemuck_impl('Zeroable')),
])

WIDE = 'any(target_arch = "aarch64", target_arch = "arm")'
# aarch64 target features that 32-bit Arm doesn't have (rustc refuses them there); x86 ones stay as they are
A64_ONLY = {'rdm', 'fp16', 'fhm', 'dotprod', 'i8mm', 'bf16', 'sha3', 'sm4', 'frintts', 'fcma', 'jsconv', 'lse',
            'rcpc', 'rcpc2', 'sve', 'sve2', 'f32mm', 'f64mm', 'flagm', 'dit', 'ssbs', 'sb', 'dpb', 'dpb2', 'rand',
            'bti', 'paca', 'pacg', 'mte', 'tme', 'lor', 'pan', 'ras', 'vh', 'pmuv3', 'spe'}


def transform(s):
    s = re.sub(r'\b(?:core|std)::arch::aarch64\b', 'crate::__craft_rt_neon', s)
    s = re.sub(r'\b(?:std::arch::)?is_aarch64_feature_detected!', '__craft_rt_detect!', s)
    s = s.replace('target_arch = "aarch64"', WIDE)

    # On 32-bit Arm the NEON intrinsics are safe only where the caller lists "neon" AND "v7" (v7 being on for the
    # whole target doesn't count), and aarch64-only features don't exist: those functions get neon,v7 there (their
    # extra-feature code only runs after a detection that is false on ARMv7).
    def tf(m):
        feats = [f.strip() for f in m.group(1).split(',')]
        if any(f in A64_ONLY for f in feats):
            return ('#[cfg_attr(target_arch = "aarch64", target_feature(enable = "%s"))]'
                    ' #[cfg_attr(target_arch = "arm", target_feature(enable = "neon,v7"))]' % m.group(1))
        if 'neon' in feats:
            return m.group(0) + ' #[cfg_attr(target_arch = "arm", target_feature(enable = "v7"))]'
        return m.group(0)
    return '\n'.join(l if l.lstrip().startswith('//') else re.sub(r'#\[target_feature\(enable = "([^"]+)"\)\]', tf, l)
                     for l in s.split('\n'))


def after_inner_attributes(s, text):
    """Insert `text` before the first item of a crate root: after its inner attributes, inner doc comments (also
    `/*! */` blocks) and plain comments."""
    i, n, last = 0, len(s), 0
    while i < n:
        if s[i].isspace():
            i += 1
        elif (s.startswith('///', i) and not s.startswith('////', i)) or (s.startswith('/**', i) and not s.startswith('/***', i) and not s.startswith('/**/', i)):
            break                       # an outer doc comment belongs to the first item
        elif s.startswith('//', i):
            i = s.find('\n', i)
            i = n if i < 0 else i + 1
            last = i
        elif s.startswith('/*', i):
            depth, i = 1, i + 2
            while i < n and depth:
                if s.startswith('/*', i):
                    depth, i = depth + 1, i + 2
                elif s.startswith('*/', i):
                    depth, i = depth - 1, i + 2
                else:
                    i += 1
            last = i
        elif s.startswith('#![', i):
            depth, i = 0, i + 2
            while i < n:
                c = s[i]
                if c == '"':
                    i += 1
                    while i < n and s[i] != '"':
                        i += 2 if s[i] == '\\' else 1
                elif c == '[':
                    depth += 1
                elif c == ']':
                    depth -= 1
                    if depth == 0:
                        i += 1
                        break
                i += 1
            last = i
        else:
            break
    return s[:last] + '\n' + text + s[last:]


def main():
    cache, work, out = sys.argv[1:4]
    only = sys.argv[4:]
    for crate, cfg in CRATES.items():
        if only and crate not in only:
            continue
        base = os.path.join(work, crate + '-neon')
        for d in ('a', 'b'):
            if not os.path.isdir(os.path.join(base, d, crate)):
                os.makedirs(os.path.join(base, d), exist_ok=True)
                with tarfile.open(os.path.join(cache, crate + '.crate'), 'r:gz') as t:
                    t.extractall(os.path.join(base, d), filter='data')
        src_a, src_b = os.path.join(base, 'a', crate), os.path.join(base, 'b', crate)
        files = cfg['files']
        if isinstance(files, str):
            files = [os.path.relpath(p, src_a).replace('\\', '/') for p in glob.glob(os.path.join(src_a, files), recursive=True)]
        files = [f for f in files if f not in cfg.get('exclude', [])]
        changed = {}

        def get(rel):
            if rel not in changed:
                changed[rel] = open(os.path.join(src_a, rel), encoding='utf-8', newline='').read()
            return changed[rel]
        for rel in files:
            s = get(rel)
            t = transform(s)
            if t != s:
                changed[rel] = t
            else:
                del changed[rel]
        root = get('src/lib.rs')
        if FEATURES not in root:
            root = FEATURES + root
        if cfg.get('shim', True):
            root = after_inner_attributes(root, ALIAS + (DETECT if cfg.get('detect') else ''))
            toml = get('Cargo.toml')
            changed['Cargo.toml'] = toml.rstrip('\n') + '\n' + SHIM_DEP
        changed['src/lib.rs'] = root
        for e in cfg.get('edits', []):
            rel, old, new = e[:3]
            n = e[3] if len(e) > 3 else 1
            s = get(rel)
            assert s.count(old) == n, (crate, rel, old[:70], s.count(old))
            changed[rel] = s.replace(old, new)
        diff = ''
        for rel in sorted(changed):
            p = os.path.join(src_b, rel)
            open(p, 'w', encoding='utf-8', newline='').write(changed[rel])
            d = subprocess.run(['git', '-c', 'core.autocrlf=false', 'diff', '--no-index', '--src-prefix=a/', '--dst-prefix=b/',
                                'a/%s/%s' % (crate, rel), 'b/%s/%s' % (crate, rel)],
                               cwd=base, capture_output=True, text=True, encoding='utf-8').stdout
            diff += d.replace('a/a/%s/' % crate, 'a/').replace('b/b/%s/' % crate, 'b/')
        with open(os.path.join(out, crate + '.patch'), 'w', encoding='utf-8', newline='\n') as f:
            f.write(diff)
        print('%s.patch: %d files, %d lines' % (crate, len(changed), diff.count('\n')))


main()
