//! Craft RT NEON self-test. On the tablet it runs the NEON code of the crates Craft RT ports to 32-bit Arm and checks
//! it against scalar code or exact references, and times both where one program can hold both. Prints a report and
//! writes neon-check.txt beside the exe.
//!   neon-check.exe                 the checks (tiny-skia.rgba and pic-scale.ref beside the exe: x86 references)
//!   neon-check.exe --write-refs    (on x86) write tiny-skia.rgba and pic-scale.ref, the references for those checks
#![cfg_attr(target_arch = "arm", feature(stdarch_arm_neon_intrinsics))]
use std::path::PathBuf;
use std::time::Instant;

struct Report {
    lines: Vec<String>,
    fails: u32,
}

impl Report {
    fn line(&mut self, s: impl Into<String>) {
        let s = s.into();
        println!("{s}");
        self.lines.push(s);
    }
    fn check(&mut self, name: &str, ok: bool, detail: impl Into<String>) {
        if !ok {
            self.fails += 1;
        }
        let d = detail.into();
        self.line(format!("{} {name}{}{d}", if ok { "PASS" } else { "FAIL" }, if d.is_empty() { "" } else { ": " }));
    }
}

/// xorshift64*: the same numbers on every machine.
struct Rng(u64);

impl Rng {
    fn next(&mut self) -> u64 {
        self.0 ^= self.0 >> 12;
        self.0 ^= self.0 << 25;
        self.0 ^= self.0 >> 27;
        self.0.wrapping_mul(0x2545_F491_4F6C_DD1D)
    }
    fn below(&mut self, n: u64) -> u64 {
        self.next() % n.max(1)
    }
    fn f32_in(&mut self, lo: f32, hi: f32) -> f32 {
        lo + (self.next() >> 40) as f32 / (1u64 << 24) as f32 * (hi - lo)
    }
    fn bytes(&mut self, n: usize, alphabet: u8) -> Vec<u8> {
        (0..n).map(|_| (self.next() >> 56) as u8 % alphabet).collect()
    }
}

/// The best of `n` runs, in ms.
fn time<T>(n: u32, mut f: impl FnMut() -> T) -> (T, f64) {
    let mut best = f64::MAX;
    let mut out = None;
    for _ in 0..n {
        let t = Instant::now();
        let r = f();
        best = best.min(t.elapsed().as_secs_f64() * 1000.0);
        out = Some(r);
    }
    (out.unwrap(), best)
}

fn exe_dir() -> PathBuf {
    std::env::current_exe().ok().and_then(|p| p.parent().map(|p| p.to_path_buf())).unwrap_or_else(|| PathBuf::from("."))
}

// ---- the shim itself, lane by lane against scalar Rust ---------------------------------------------------------

#[cfg(target_arch = "arm")]
mod shim {
    use super::{Report, Rng};
    use core::mem::transmute;
    use neon_a32::*;

    fn f4(v: float32x4_t) -> [f32; 4] {
        unsafe { transmute(v) }
    }
    fn v4(a: [f32; 4]) -> float32x4_t {
        unsafe { transmute(a) }
    }
    /// Same bits, or both NaN.
    fn same(a: f32, b: f32) -> bool {
        a.to_bits() == b.to_bits() || (a.is_nan() && b.is_nan())
    }
    fn same64(a: f64, b: f64) -> bool {
        a.to_bits() == b.to_bits() || (a.is_nan() && b.is_nan())
    }

    /// Inputs: random normal numbers in several ranges, halves, the 2^23 border, zeros, infinities, NaN.
    fn inputs(r: &mut Rng) -> Vec<f32> {
        let mut v = vec![0.0, -0.0, 0.5, -0.5, 1.5, -1.5, 2.5, -2.5, 0.49999997, -0.49999997, 8388607.5, -8388607.5,
                         8388608.0, 8388609.0, 16777216.0, 1e30, -1e30, 4294967296.0, 2147483648.0, -2147483649.0,
                         f32::INFINITY, f32::NEG_INFINITY, f32::NAN, 1.0, -1.0, 0.3, -0.3, 0.7, -0.7];
        for i in 0..4000 {
            let range = [1.0f32, 100.0, 1e4, 1e7, 3e9][i % 5];
            let x = r.f32_in(-range, range);
            v.push(if i % 7 == 0 { x.trunc() + 0.5 } else { x });
        }
        v
    }

    fn unary(rep: &mut Report, name: &str, xs: &[f32], neon: unsafe fn(float32x4_t) -> float32x4_t, scalar: fn(f32) -> f32) {
        let mut bad = Vec::new();
        for c in xs.chunks_exact(4) {
            let got = f4(unsafe { neon(v4([c[0], c[1], c[2], c[3]])) });
            for i in 0..4 {
                if !same(got[i], scalar(c[i])) && bad.len() < 3 {
                    bad.push(format!("{}: {} vs {}", c[i], got[i], scalar(c[i])));
                }
            }
        }
        rep.check(name, bad.is_empty(), bad.join(", "));
    }

    fn binary(rep: &mut Report, name: &str, xs: &[f32], neon: unsafe fn(float32x4_t, float32x4_t) -> float32x4_t, scalar: fn(f32, f32) -> f32) {
        let mut bad = Vec::new();
        for (c, d) in xs.chunks_exact(4).zip(xs.chunks_exact(4).rev()) {
            let got = f4(unsafe { neon(v4([c[0], c[1], c[2], c[3]]), v4([d[0], d[1], d[2], d[3]])) });
            for i in 0..4 {
                if !same(got[i], scalar(c[i], d[i])) && bad.len() < 3 {
                    bad.push(format!("{}, {}: {} vs {}", c[i], d[i], got[i], scalar(c[i], d[i])));
                }
            }
        }
        rep.check(name, bad.is_empty(), bad.join(", "));
    }

    fn maxnm(a: f32, b: f32) -> f32 {
        if a.is_nan() { b } else if b.is_nan() { a } else if a == b { if a.is_sign_negative() { b } else { a } } else { a.max(b) }
    }
    fn minnm(a: f32, b: f32) -> f32 {
        if a.is_nan() { b } else if b.is_nan() { a } else if a == b { if a.is_sign_negative() { a } else { b } } else { a.min(b) }
    }
    /// NEON flushes denormals to zero: compare the arithmetic away from them.
    fn normal(x: &[f32]) -> Vec<f32> {
        x.iter().map(|v| if v.is_finite() && v.abs() < 1e-30 { 1.0 } else if v.abs() > 1e18 { v.signum() * 1e18 } else { *v }).collect()
    }

    pub fn run(rep: &mut Report) {
        let mut r = Rng(0x5EED_1234_ABCD_0001);
        let xs = inputs(&mut r);
        unary(rep, "shim vrndnq_f32 (ties to even)", &xs, vrndnq_f32, f32::round_ties_even);
        unary(rep, "shim vrndq_f32 (toward zero)", &xs, vrndq_f32, f32::trunc);
        unary(rep, "shim vrndmq_f32 (floor)", &xs, vrndmq_f32, f32::floor);
        unary(rep, "shim vrndpq_f32 (ceil)", &xs, vrndpq_f32, f32::ceil);
        let n = normal(&xs);
        unary(rep, "shim vsqrtq_f32", &n.iter().map(|x| x.abs()).collect::<Vec<_>>(), vsqrtq_f32, f32::sqrt);
        binary(rep, "shim vdivq_f32", &n, vdivq_f32, |a, b| a / b);
        binary(rep, "shim vmaxnmq_f32", &xs, vmaxnmq_f32, maxnm);
        binary(rep, "shim vminnmq_f32", &xs, vminnmq_f32, minnm);
        let small: Vec<f32> = (0..4000).map(|_| r.f32_in(-1000.0, 1000.0)).collect();
        let mut bad = 0;
        for c in small.chunks_exact(12) {
            let (a, b, d) = ([c[0], c[1], c[2], c[3]], [c[4], c[5], c[6], c[7]], [c[8], c[9], c[10], c[11]]);
            let fma = f4(unsafe { vfmaq_f32(v4(a), v4(b), v4(d)) });
            let fms = f4(unsafe { vfmsq_f32(v4(a), v4(b), v4(d)) });
            for i in 0..4 {
                bad += !same(fma[i], a[i] + b[i] * d[i]) as u32 + !same(fms[i], a[i] - b[i] * d[i]) as u32;
            }
        }
        rep.check("shim vfmaq_f32/vfmsq_f32 (VMLA/VMLS, unfused)", bad == 0, if bad > 0 { format!("{bad} lanes differ") } else { String::new() });
        // conversions
        let mut bad = Vec::new();
        for c in xs.chunks_exact(4) {
            let v = v4([c[0], c[1], c[2], c[3]]);
            let n: [i32; 4] = unsafe { transmute(vcvtnq_s32_f32(v)) };
            let a: [u32; 4] = unsafe { transmute(vcvtaq_u32_f32(v)) };
            for i in 0..4 {
                let (en, ea) = (c[i].round_ties_even() as i32, c[i].round() as u32);
                if (n[i] != en || a[i] != ea) && bad.len() < 3 {
                    bad.push(format!("{}: n {} vs {}, a {} vs {}", c[i], n[i], en, a[i], ea));
                }
            }
        }
        rep.check("shim vcvtnq_s32_f32/vcvtaq_u32_f32", bad.is_empty(), bad.join(", "));
        // integer reductions, widening, permutes
        let mut ok = true;
        for _ in 0..2000 {
            let b: [u8; 16] = core::array::from_fn(|_| r.next() as u8);
            let c: [u8; 16] = core::array::from_fn(|_| r.next() as u8);
            let pm: [u8; 16] = unsafe { transmute(vpmaxq_u8(transmute(b), transmute(c))) };
            let epm: [u8; 16] = core::array::from_fn(|i| if i < 8 { b[2 * i].max(b[2 * i + 1]) } else { c[2 * (i - 8)].max(c[2 * (i - 8) + 1]) });
            let u: [u32; 4] = core::array::from_fn(|_| r.next() as u32);
            let uv: uint32x4_t = unsafe { transmute(u) };
            let sum = unsafe { vaddvq_u32(uv) };
            let (mx, mn) = unsafe { (vmaxvq_u32(uv), vminvq_u32(uv)) };
            let h: [u16; 8] = core::array::from_fn(|_| r.next() as u16);
            let g: [u16; 8] = core::array::from_fn(|_| r.next() as u16);
            let ml: [u32; 4] = unsafe { transmute(vmlal_high_u16(uv, transmute(h), transmute(g))) };
            let eml: [u32; 4] = core::array::from_fn(|i| u[i].wrapping_add(h[4 + i] as u32 * g[4 + i] as u32));
            let s: [i16; 8] = core::array::from_fn(|_| r.next() as i16);
            let t: [i16; 8] = core::array::from_fn(|_| r.next() as i16);
            let acc: [i32; 4] = core::array::from_fn(|_| (r.next() as i32) >> 2);
            let lane: [i32; 4] = unsafe { transmute(vmlal_high_laneq_s16::<5>(transmute(acc), transmute(s), transmute(t))) };
            let elane: [i32; 4] = core::array::from_fn(|i| acc[i].wrapping_add(s[4 + i] as i32 * t[5] as i32));
            let z1: [i16; 8] = unsafe { transmute(vzip1q_s16(transmute(s), transmute(t))) };
            let z2: [i16; 8] = unsafe { transmute(vzip2q_s16(transmute(s), transmute(t))) };
            let u1: [i16; 8] = unsafe { transmute(vuzp1q_s16(transmute(s), transmute(t))) };
            let u2: [i16; 8] = unsafe { transmute(vuzp2q_s16(transmute(s), transmute(t))) };
            let ez1: [i16; 8] = core::array::from_fn(|i| if i % 2 == 0 { s[i / 2] } else { t[i / 2] });
            let ez2: [i16; 8] = core::array::from_fn(|i| if i % 2 == 0 { s[4 + i / 2] } else { t[4 + i / 2] });
            let eu1: [i16; 8] = core::array::from_fn(|i| if i < 4 { s[2 * i] } else { t[2 * (i - 4)] });
            let eu2: [i16; 8] = core::array::from_fn(|i| if i < 4 { s[2 * i + 1] } else { t[2 * (i - 4) + 1] });
            let l: [i64; 2] = [r.next() as i64, if r.next() & 1 == 0 { 7 } else { r.next() as i64 }];
            let m: [i64; 2] = [if r.next() & 1 == 0 { l[0] } else { l[0] ^ 1 << 40 }, 7];
            let t1: [i64; 2] = unsafe { transmute(vtrn1q_s64(transmute(l), transmute(m))) };
            let t2: [i64; 2] = unsafe { transmute(vtrn2q_s64(transmute(l), transmute(m))) };
            let eq: [u64; 2] = unsafe { transmute(vceqq_s64(transmute(l), transmute(m))) };
            let eeq: [u64; 2] = core::array::from_fn(|i| if l[i] == m[i] { u64::MAX } else { 0 });
            ok &= pm == epm && sum == u.iter().fold(0u32, |a, x| a.wrapping_add(*x)) && mx == *u.iter().max().unwrap()
                && mn == *u.iter().min().unwrap() && ml == eml && lane == elane && z1 == ez1 && z2 == ez2 && u1 == eu1
                && u2 == eu2 && t1 == [l[0], m[0]] && t2 == [l[1], m[1]] && eq == eeq;
        }
        rep.check("shim integer (vpmaxq, vaddvq/vmaxvq/vminvq, vmlal_high[_laneq], zip/uzp, trn, vceqq_s64)", ok, "");
        // f64
        let mut bad = Vec::new();
        for c in xs.chunks_exact(2) {
            let (a, b) = (c[0] as f64 * 1.000001, c[1] as f64 / 3.0);
            let x = float64x2_t([a, b]);
            let y = float64x2_t([b, a]);
            let checks: [(&str, f64, f64); 7] = unsafe {
                [("rndn", vrndnq_f64(x).0[0], a.round_ties_even()), ("rndm", vrndmq_f64(x).0[1], b.floor()),
                 ("rndp", vrndpq_f64(x).0[0], a.ceil()), ("rnd", vrndq_f64(x).0[1], b.trunc()),
                 ("maxnm", vmaxnmq_f64(x, y).0[0], if a.is_nan() { b } else if b.is_nan() { a } else { a.max(b) }),
                 ("div", vdivq_f64(x, y).0[1], a / b), ("sqrt", vsqrtq_f64(vabsq_f64(x)).0[0], a.abs().sqrt())]
            };
            for (n, g, e) in checks {
                if !same64(g, e) && !(g == 0.0 && e == 0.0) && bad.len() < 3 {
                    bad.push(format!("{n}({a}, {b}) = {g} vs {e}"));
                }
            }
        }
        rep.check("shim f64 vectors (VFP)", bad.is_empty(), bad.join(", "));
    }
}

// ---- the ported crates ---------------------------------------------------------------------------------------------

fn memchr_check(rep: &mut Report) {
    let mut r = Rng(42);
    let mut bad = 0;
    for i in 0..3000 {
        let n = r.below(700) as usize + i % 3;
        let hay = r.bytes(n, 6 + (i % 20) as u8);
        let (a, b, c) = (r.below(30) as u8, r.below(30) as u8, r.below(30) as u8);
        bad += (memchr::memchr(a, &hay) != hay.iter().position(|&x| x == a)) as u32;
        bad += (memchr::memrchr(a, &hay) != hay.iter().rposition(|&x| x == a)) as u32;
        bad += (memchr::memchr2(a, b, &hay) != hay.iter().position(|&x| x == a || x == b)) as u32;
        bad += (memchr::memchr3(a, b, c, &hay) != hay.iter().position(|&x| x == a || x == b || x == c)) as u32;
        let nl = 1 + r.below(5) as usize;
        let start = r.below(hay.len().max(1) as u64) as usize;
        let needle: Vec<u8> = hay.iter().skip(start).take(nl).copied().collect();
        if !needle.is_empty() {
            let naive = hay.windows(needle.len()).position(|w| w == &needle[..]);
            bad += (memchr::memmem::find(&hay, &needle) != naive) as u32;
        }
        bad += (memchr::memchr_iter(a, &hay).count() != hay.iter().filter(|&&x| x == a).count()) as u32;
    }
    rep.check("memchr (memchr/memrchr/memchr2/memchr3/memmem/count vs naive)", bad == 0, if bad > 0 { format!("{bad} mismatches") } else { String::new() });
    let big = vec![b'a'; 32 << 20];
    let (_, t) = time(3, || memchr::memchr(b'z', &big));
    let (_, n) = time(3, || big.iter().position(|&x| x == b'z'));
    rep.line(format!("     memchr 32 MB: {t:.1} ms, plain loop {n:.1} ms ({:.1}x)", n / t));
}

fn adler_ref(data: &[u8]) -> u32 {
    let (mut a, mut b) = (1u32, 0u32);
    for c in data.chunks(5552) {
        for &x in c {
            a += x as u32;
            b += a;
        }
        a %= 65521;
        b %= 65521;
    }
    b << 16 | a
}

fn adler_check(rep: &mut Report) {
    let mut r = Rng(7);
    let mut bad = 0;
    for i in 0..400 {
        let n = r.below(70000) as usize + i;
        let data = r.bytes(n, 255);
        let e = adler_ref(&data);
        let off = (i % 16).min(data.len());
        bad += (simd_adler32::adler32(&&data[..]) != e) as u32;
        bad += (zlib_rs::adler32::adler32(1, &data) != e) as u32;
        bad += (zlib_rs::adler32::adler32(1, &data[off..]) != adler_ref(&data[off..])) as u32;
    }
    rep.check("adler32 (simd-adler32, zlib-rs; aligned and not, vs scalar)", bad == 0, if bad > 0 { format!("{bad} mismatches") } else { String::new() });
    let big = r.bytes(32 << 20, 255);
    let (_, s) = time(3, || simd_adler32::adler32(&&big[..]));
    let (_, z) = time(3, || zlib_rs::adler32::adler32(1, &big));
    let (_, n) = time(3, || adler_ref(&big));
    rep.line(format!("     adler32 32 MB: simd-adler32 {s:.1} ms, zlib-rs {z:.1} ms, scalar {n:.1} ms"));
}

fn zlib_check(rep: &mut Report) {
    let mut r = Rng(9);
    // compressible: text-like with repeats, so deflate's match finder (compare256) and window slides (slide_hash) run
    let words: Vec<Vec<u8>> = (0..300).map(|_| { let n = 2 + r.below(9) as usize; r.bytes(n, 26) }.iter().map(|b| b + b'a').collect()).collect();
    let mut text = Vec::new();
    while text.len() < 8 << 20 {
        text.extend_from_slice(&words[r.below(words.len() as u64) as usize]);
        text.push(b' ');
    }
    let mut ok = true;
    let mut times = (0.0, 0.0, 0usize);
    for level in [1, 6, 9] {
        let mut out = vec![0u8; zlib_rs::compress_bound(text.len())];
        let ((len, rc), tc) = time(1, || {
            let (c, rc) = zlib_rs::compress_slice(&mut out, &text, zlib_rs::DeflateConfig::new(level));
            (c.len(), rc)
        });
        let mut back = vec![0u8; text.len()];
        let ((blen, rc2), td) = time(1, || {
            let (d, rc) = zlib_rs::decompress_slice(&mut back, &out[..len], zlib_rs::InflateConfig::default());
            (d.len(), rc)
        });
        ok &= rc == zlib_rs::ReturnCode::Ok && rc2 == zlib_rs::ReturnCode::Ok && blen == text.len() && back == text;
        if level == 6 {
            times = (tc, td, len);
        }
    }
    rep.check("zlib-rs deflate levels 1/6/9 + inflate round trip (8 MB)", ok, "");
    rep.line(format!("     zlib-rs level 6: deflate {:.0} ms, inflate {:.0} ms, {} -> {} bytes", times.0, times.1, text.len(), times.2));
}

fn test_picture(w: u32, h: u32) -> Vec<u8> {
    let mut r = Rng(11);
    let mut px = vec![0u8; (w * h * 3) as usize];
    for y in 0..h {
        for x in 0..w {
            let i = ((y * w + x) * 3) as usize;
            let n = (r.next() >> 59) as u8;
            px[i] = ((x * 255 / w) as u8).wrapping_add(n);
            px[i + 1] = ((y * 255 / h) as u8) ^ if (x / 16 + y / 16) % 2 == 0 { 0 } else { 64 };
            px[i + 2] = (((x ^ y) & 0xff) as u8).wrapping_add(n);
        }
    }
    px
}

fn jpeg_check(rep: &mut Report) {
    let (w, h) = (1600u32, 1200u32);
    let px = test_picture(w, h);
    let mut jpg = Vec::new();
    let mut enc = image::codecs::jpeg::JpegEncoder::new_with_quality(&mut jpg, 90);
    if let Err(e) = enc.encode(&px, w, h, image::ExtendedColorType::Rgb8) {
        rep.check("zune-jpeg", false, format!("no test JPEG: {e}"));
        return;
    }
    let decode = |simd: bool| {
        let opts = zune_core::options::DecoderOptions::default().set_use_unsafe(simd);
        let mut d = zune_jpeg::JpegDecoder::new_with_options(zune_core::bytestream::ZCursor::new(&jpg[..]), opts);
        d.decode().ok()
    };
    let neon_on = zune_core::options::DecoderOptions::default().use_neon();
    let (a, ta) = time(3, || decode(true));
    let (b, tb) = time(3, || decode(false));
    match (a, b) {
        (Some(a), Some(b)) if a.len() == b.len() => {
            let max = a.iter().zip(&b).map(|(x, y)| x.abs_diff(*y)).max().unwrap_or(0);
            let differ = a.iter().zip(&b).filter(|(x, y)| x != y).count();
            rep.check("zune-jpeg NEON decode vs scalar decode (1600x1200, 4:2:2)", max <= 2,
                      format!("use_neon {neon_on}, max diff {max}, {differ} of {} values differ", a.len()));
            rep.line(format!("     zune-jpeg decode: NEON {ta:.0} ms, scalar {tb:.0} ms ({:.2}x)", tb / ta));
        }
        _ => rep.check("zune-jpeg", false, "decode failed"),
    }
}

/// sRGB -> Display P3 in f64 from the primaries (both D65, so no adaptation), the reference for moxcms.
fn srgb_to_p3_ref() -> impl Fn([u8; 3]) -> [u8; 3] {
    fn xyz_matrix(p: [[f64; 2]; 3], w: [f64; 2]) -> [[f64; 3]; 3] {
        let col = |xy: [f64; 2]| [xy[0] / xy[1], 1.0, (1.0 - xy[0] - xy[1]) / xy[1]];
        let (r, g, b, wp) = (col(p[0]), col(p[1]), col(p[2]), col(w));
        let m = [[r[0], g[0], b[0]], [r[1], g[1], b[1]], [r[2], g[2], b[2]]];
        let s = mul(inv(m), wp);
        [[m[0][0] * s[0], m[0][1] * s[1], m[0][2] * s[2]], [m[1][0] * s[0], m[1][1] * s[1], m[1][2] * s[2]],
         [m[2][0] * s[0], m[2][1] * s[1], m[2][2] * s[2]]]
    }
    fn mul(m: [[f64; 3]; 3], v: [f64; 3]) -> [f64; 3] {
        core::array::from_fn(|i| m[i][0] * v[0] + m[i][1] * v[1] + m[i][2] * v[2])
    }
    fn mm(a: [[f64; 3]; 3], b: [[f64; 3]; 3]) -> [[f64; 3]; 3] {
        core::array::from_fn(|i| core::array::from_fn(|j| (0..3).map(|k| a[i][k] * b[k][j]).sum()))
    }
    fn inv(m: [[f64; 3]; 3]) -> [[f64; 3]; 3] {
        let d = m[0][0] * (m[1][1] * m[2][2] - m[1][2] * m[2][1]) - m[0][1] * (m[1][0] * m[2][2] - m[1][2] * m[2][0])
            + m[0][2] * (m[1][0] * m[2][1] - m[1][1] * m[2][0]);
        let c = |a: usize, b: usize, c: usize, d2: usize| m[a][b] * m[c][d2] - m[a][d2] * m[c][b];
        [[c(1, 1, 2, 2) / d, -c(0, 1, 2, 2) / d, c(0, 1, 1, 2) / d],
         [-c(1, 0, 2, 2) / d, c(0, 0, 2, 2) / d, -c(0, 0, 1, 2) / d],
         [c(1, 0, 2, 1) / d, -c(0, 0, 2, 1) / d, c(0, 0, 1, 1) / d]]
    }
    let d65 = [0.3127, 0.3290];
    let srgb = xyz_matrix([[0.64, 0.33], [0.30, 0.60], [0.15, 0.06]], d65);
    let p3 = xyz_matrix([[0.680, 0.320], [0.265, 0.690], [0.150, 0.060]], d65);
    let m = mm(inv(p3), srgb);
    move |c: [u8; 3]| {
        let lin = |v: u8| {
            let v = v as f64 / 255.0;
            if v <= 0.04045 { v / 12.92 } else { ((v + 0.055) / 1.055).powf(2.4) }
        };
        let enc = |v: f64| {
            let v = v.clamp(0.0, 1.0);
            let e = if v <= 0.0031308 { v * 12.92 } else { 1.055 * v.powf(1.0 / 2.4) - 0.055 };
            (e * 255.0).round() as u8
        };
        let o = mul(m, [lin(c[0]), lin(c[1]), lin(c[2])]);
        [enc(o[0]), enc(o[1]), enc(o[2])]
    }
}

fn moxcms_check(rep: &mut Report) {
    use moxcms::{ColorProfile, Layout, TransformExecutor, TransformOptions};
    let reference = srgb_to_p3_ref();
    let mut r = Rng(13);
    let n = 1 << 20;
    let src: Vec<u8> = (0..n * 3).map(|_| (r.next() >> 56) as u8).collect();
    let srgb = ColorProfile::new_srgb();
    let p3 = ColorProfile::new_display_p3();
    for (fixed, layout) in [(true, Layout::Rgb), (false, Layout::Rgb), (true, Layout::Rgba), (false, Layout::Rgba)] {
        let ch = if matches!(layout, Layout::Rgba) { 4 } else { 3 };
        let input: Vec<u8> = if ch == 4 { src.chunks_exact(3).flat_map(|c| [c[0], c[1], c[2], 200]).collect() } else { src.clone() };
        let opts = TransformOptions { prefer_fixed_point: fixed, ..Default::default() };
        let t = match srgb.create_transform_8bit(layout, &p3, layout, opts) {
            Ok(t) => t,
            Err(e) => {
                rep.check("moxcms", false, format!("no transform: {e:?}"));
                continue;
            }
        };
        let mut out = vec![0u8; input.len()];
        let (res, ms) = time(3, || t.transform(&input, &mut out));
        let mut max = 0u8;
        let mut alpha_ok = true;
        for (i, o) in out.chunks_exact(ch).enumerate() {
            let e = reference([src[i * 3], src[i * 3 + 1], src[i * 3 + 2]]);
            max = max.max(o[0].abs_diff(e[0])).max(o[1].abs_diff(e[1])).max(o[2].abs_diff(e[2]));
            alpha_ok &= ch == 3 || o[3] == 200;
        }
        rep.check(&format!("moxcms sRGB -> Display P3 ({}, {})", if fixed { "fixed point" } else { "float" }, if ch == 4 { "RGBA" } else { "RGB" }),
                  res.is_ok() && max <= 3 && alpha_ok, format!("max diff {max} against f64 math, {ms:.0} ms per 1 MP"));
    }
}

fn skia_scene() -> Option<tiny_skia::Pixmap> {
    use tiny_skia::*;
    let (w, h) = (800u32, 600u32);
    let mut pm = Pixmap::new(w, h)?;
    pm.fill(Color::from_rgba8(240, 240, 235, 255));
    let mut r = Rng(17);
    for i in 0..120 {
        let mut pb = PathBuilder::new();
        let (x, y) = (r.f32_in(0.0, w as f32), r.f32_in(0.0, h as f32));
        pb.move_to(x, y);
        for _ in 0..3 {
            pb.cubic_to(r.f32_in(0.0, w as f32), r.f32_in(0.0, h as f32), r.f32_in(0.0, w as f32), r.f32_in(0.0, h as f32),
                        r.f32_in(0.0, w as f32), r.f32_in(0.0, h as f32));
        }
        pb.close();
        let path = pb.finish()?;
        let mut paint = Paint::default();
        paint.anti_alias = true;
        if i % 3 == 0 {
            paint.shader = LinearGradient::new(Point::from_xy(x, y), Point::from_xy(x + 200.0, y + 100.0),
                vec![GradientStop::new(0.0, Color::from_rgba8(200, 30, 60, 180)), GradientStop::new(1.0, Color::from_rgba8(20, 90, 220, 120))],
                SpreadMode::Pad, Transform::identity())?;
        } else if i % 3 == 1 {
            paint.shader = RadialGradient::new(Point::from_xy(x, y), Point::from_xy(x, y), 120.0,
                vec![GradientStop::new(0.0, Color::from_rgba8(250, 200, 0, 200)), GradientStop::new(1.0, Color::from_rgba8(0, 120, 80, 60))],
                SpreadMode::Reflect, Transform::identity())?;
        } else {
            paint.set_color_rgba8((r.next() >> 56) as u8, (r.next() >> 56) as u8, (r.next() >> 56) as u8, 150);
        }
        if i % 4 == 0 {
            let stroke = Stroke { width: r.f32_in(1.0, 9.0), ..Default::default() };
            pm.stroke_path(&path, &paint, &stroke, Transform::from_rotate(r.f32_in(-3.0, 3.0)), None);
        } else {
            pm.fill_path(&path, &paint, FillRule::EvenOdd, Transform::identity(), None);
        }
    }
    Some(pm)
}

fn skia_check(rep: &mut Report, write_refs: bool) {
    let (pm, ms) = time(3, skia_scene);
    let Some(pm) = pm else {
        rep.check("tiny-skia", false, "scene failed");
        return;
    };
    let path = exe_dir().join("tiny-skia.rgba");
    if write_refs {
        let ok = std::fs::write(&path, pm.data()).is_ok();
        rep.check("tiny-skia reference written", ok, path.display().to_string());
        return;
    }
    match std::fs::read(&path) {
        Ok(reference) if reference.len() == pm.data().len() => {
            let max = pm.data().iter().zip(&reference).map(|(a, b)| a.abs_diff(*b)).max().unwrap_or(0);
            let differ = pm.data().chunks_exact(4).zip(reference.chunks_exact(4)).filter(|(a, b)| a != b).count();
            rep.check("tiny-skia NEON render vs the x86 (SSE2) render", max <= 2,
                      format!("max diff {max}, {differ} of {} pixels differ, {ms:.0} ms", pm.data().len() / 4));
        }
        _ => rep.check("tiny-skia", false, format!("no reference {}", path.display())),
    }
}

/// pic-scale resizes in every format the NEON module covers: (name, output bytes, 0 = u8 / 1 = u16 / 2 = f32, tolerance).
fn picscale_outputs() -> Vec<(String, Vec<u8>, u8, f64)> {
    use pic_scale::{ImageSize, ImageStore, ImageStoreMut, ResamplingFunction, Scaler, WorkloadStrategy};
    let (w, h) = (512usize, 384usize);
    let rgb = test_picture(w as u32, h as u32);
    let rgba: Vec<u8> = rgb.chunks_exact(3).enumerate().flat_map(|(i, c)| [c[0], c[1], c[2], (i % 251) as u8]).collect();
    let gray: Vec<u8> = rgb.chunks_exact(3).map(|c| c[1]).collect();
    let (src, down, up) = (ImageSize::new(w, h), ImageSize::new(251, 187), ImageSize::new(777, 583));
    let le16 = |v: &[u16]| v.iter().flat_map(|x| x.to_le_bytes()).collect::<Vec<u8>>();
    let lef = |v: &[f32]| v.iter().flat_map(|x| x.to_le_bytes()).collect::<Vec<u8>>();
    let mut out = Vec::new();
    for (strategy, sn) in [(WorkloadStrategy::PreferSpeed, "speed"), (WorkloadStrategy::PreferQuality, "quality")] {
        let mut s = Scaler::new(ResamplingFunction::Lanczos3);
        s.set_workload_strategy(strategy);
        let mut b = Scaler::new(ResamplingFunction::Bilinear);
        b.set_workload_strategy(strategy);
        if let (Ok(st), Ok(plan)) = (ImageStore::<u8, 4>::from_slice(&rgba, w, h), s.plan_rgba_resampling(src, down, true)) {
            let mut d = ImageStoreMut::<u8, 4>::alloc(down.width, down.height);
            if plan.resample(&st, &mut d).is_ok() {
                out.push((format!("pic-scale RGBA8 Lanczos3 down, premultiplied ({sn})"), d.as_bytes().to_vec(), 0, 2.0));
            }
        }
        if let (Ok(st), Ok(plan)) = (ImageStore::<u8, 3>::from_slice(&rgb, w, h), b.plan_rgb_resampling(src, up)) {
            let mut d = ImageStoreMut::<u8, 3>::alloc(up.width, up.height);
            if plan.resample(&st, &mut d).is_ok() {
                out.push((format!("pic-scale RGB8 bilinear up ({sn})"), d.as_bytes().to_vec(), 0, 2.0));
            }
        }
        if let (Ok(st), Ok(plan)) = (ImageStore::<u8, 1>::from_slice(&gray, w, h), s.plan_planar_resampling(src, down)) {
            let mut d = ImageStoreMut::<u8, 1>::alloc(down.width, down.height);
            if plan.resample(&st, &mut d).is_ok() {
                out.push((format!("pic-scale gray8 Lanczos3 down ({sn})"), d.as_bytes().to_vec(), 0, 2.0));
            }
        }
        for bd in [10usize, 16] {
            let v16: Vec<u16> = rgba.iter().map(|&x| if bd == 10 { (x as u16) << 2 | (x as u16) >> 6 } else { (x as u16) << 8 | x as u16 }).collect();
            if let (Ok(mut st), Ok(plan)) = (ImageStore::<u16, 4>::from_slice(&v16, w, h), s.plan_rgba_resampling16(src, down, true, bd)) {
                st.bit_depth = bd;
                let mut d = ImageStoreMut::<u16, 4>::alloc(down.width, down.height);
                d.bit_depth = bd;
                if plan.resample(&st, &mut d).is_ok() {
                    let tol = if bd == 10 { 8.0 } else { 256.0 };
                    out.push((format!("pic-scale RGBA16 ({bd}-bit) Lanczos3 down ({sn})"), le16(d.as_bytes()), 1, tol));
                }
            }
        }
        let vf: Vec<f32> = rgba.iter().map(|&x| x as f32 / 255.0).collect();
        if let (Ok(st), Ok(plan)) = (ImageStore::<f32, 4>::from_slice(&vf, w, h), s.plan_rgba_resampling_f32(src, down, true)) {
            let mut d = ImageStoreMut::<f32, 4>::alloc(down.width, down.height);
            if plan.resample(&st, &mut d).is_ok() {
                out.push((format!("pic-scale RGBA f32 Lanczos3 down ({sn})"), lef(d.as_bytes()), 2, 2e-3));
            }
        }
    }
    out
}

fn picscale_check(rep: &mut Report, write_refs: bool) {
    let path = exe_dir().join("pic-scale.ref");
    let outs = picscale_outputs();
    if write_refs {
        let mut all = Vec::new();
        for (_, o, _, _) in &outs {
            all.extend_from_slice(&(o.len() as u32).to_le_bytes());
            all.extend_from_slice(o);
        }
        rep.check(&format!("pic-scale reference written ({} cases)", outs.len()), std::fs::write(&path, all).is_ok(), path.display().to_string());
        return;
    }
    let Ok(all) = std::fs::read(&path) else {
        rep.check("pic-scale", false, format!("no reference {}", path.display()));
        return;
    };
    let mut refs = Vec::new();
    let mut at = 0usize;
    while at + 4 <= all.len() {
        let n = u32::from_le_bytes([all[at], all[at + 1], all[at + 2], all[at + 3]]) as usize;
        refs.push(&all[(at + 4).min(all.len())..(at + 4 + n).min(all.len())]);
        at += 4 + n;
    }
    if refs.len() != outs.len() {
        rep.check("pic-scale", false, format!("{} results, the reference has {}", outs.len(), refs.len()));
    }
    for ((name, o, kind, tol), r) in outs.iter().zip(refs) {
        let max = match kind {
            0 => o.iter().zip(r).map(|(a, b)| a.abs_diff(*b) as f64).fold(0.0, f64::max),
            1 => o.chunks_exact(2).zip(r.chunks_exact(2)).map(|(a, b)| u16::from_le_bytes([a[0], a[1]]).abs_diff(u16::from_le_bytes([b[0], b[1]])) as f64).fold(0.0, f64::max),
            _ => o.chunks_exact(4).zip(r.chunks_exact(4)).map(|(a, b)| (f32::from_le_bytes([a[0], a[1], a[2], a[3]]) - f32::from_le_bytes([b[0], b[1], b[2], b[3]])).abs() as f64).fold(0.0, f64::max),
        };
        rep.check(&format!("{name} vs x86"), o.len() == r.len() && max <= *tol, format!("max diff {max}"));
    }
    // a photo-sized resize, for the time
    use pic_scale::{ImageSize, ImageStore, ImageStoreMut, ResamplingFunction, Scaler};
    let (w, h) = (3000usize, 2000usize);
    let big: Vec<u8> = test_picture(w as u32, h as u32).chunks_exact(3).flat_map(|c| [c[0], c[1], c[2], 255]).collect();
    let s = Scaler::new(ResamplingFunction::Lanczos3);
    if let (Ok(st), Ok(plan)) = (ImageStore::<u8, 4>::from_slice(&big, w, h), s.plan_rgba_resampling(ImageSize::new(w, h), ImageSize::new(1000, 667), false)) {
        let mut d = ImageStoreMut::<u8, 4>::alloc(1000, 667);
        let (_, ms) = time(3, || plan.resample(&st, &mut d));
        rep.line(format!("     pic-scale 3000x2000 -> 1000x667 RGBA8 Lanczos3: {ms:.0} ms"));
    }
}

fn vello_scene(level: vello_cpu::Level) -> Vec<u8> {
    use vello_cpu::kurbo::{Affine, BezPath, Circle, Point, Rect, Shape, Stroke};
    use vello_cpu::peniko::{Color, ColorStop, Gradient};
    let (w, h) = (1024u16, 768u16);
    let mut ctx = vello_cpu::RenderContext::new_with(w, h, vello_cpu::RenderSettings { level, num_threads: 0 });
    let mut r = Rng(19);
    ctx.set_paint(Color::from_rgba8(250, 250, 245, 255));
    ctx.fill_rect(&Rect::new(0.0, 0.0, w as f64, h as f64));
    for i in 0..300 {
        let rnd = |r: &mut Rng, m: f64| (r.next() >> 11) as f64 / (1u64 << 53) as f64 * m;
        let mut p = BezPath::new();
        p.move_to(Point::new(rnd(&mut r, w as f64), rnd(&mut r, h as f64)));
        for _ in 0..3 {
            p.curve_to(Point::new(rnd(&mut r, w as f64), rnd(&mut r, h as f64)), Point::new(rnd(&mut r, w as f64), rnd(&mut r, h as f64)),
                       Point::new(rnd(&mut r, w as f64), rnd(&mut r, h as f64)));
        }
        p.close_path();
        let c = Color::from_rgba8((r.next() >> 56) as u8, (r.next() >> 56) as u8, (r.next() >> 56) as u8, 60 + (r.next() >> 58) as u8);
        if i % 5 == 0 {
            let x = rnd(&mut r, w as f64);
            let g = Gradient::new_linear(Point::new(x, 0.0), Point::new(x + 300.0, h as f64))
                .with_stops([ColorStop::from((0.0, c)), ColorStop::from((1.0, Color::from_rgba8(20, 160, 90, 140)))]);
            ctx.set_paint(g);
        } else {
            ctx.set_paint(c);
        }
        if i % 4 == 0 {
            ctx.set_stroke(Stroke::new(1.0 + rnd(&mut r, 8.0)));
            ctx.stroke_path(&p);
        } else {
            ctx.set_transform(Affine::rotate_about(rnd(&mut r, 0.2) - 0.1, Point::new(512.0, 384.0)));
            ctx.fill_path(&p);
            ctx.set_transform(Affine::IDENTITY);
        }
    }
    ctx.set_paint(Color::from_rgba8(10, 10, 10, 200));
    ctx.fill_path(&Circle::new(Point::new(300.0, 300.0), 120.5).to_path(0.1));
    ctx.flush();
    let mut target = vello_cpu::Pixmap::new(w, h);
    ctx.render(&mut target, &mut vello_cpu::Resources::new());
    target.data_as_u8_slice().to_vec()
}

fn vello_check(rep: &mut Report) {
    let neon = vello_cpu::Level::try_detect().unwrap_or(vello_cpu::Level::fallback());
    let scalar = vello_cpu::Level::fallback();
    let (a, ta) = time(3, || vello_scene(neon));
    let (b, tb) = time(3, || vello_scene(scalar));
    let max = a.iter().zip(&b).map(|(x, y)| x.abs_diff(*y)).max().unwrap_or(0);
    let differ = a.chunks_exact(4).zip(b.chunks_exact(4)).filter(|(x, y)| x != y).count();
    rep.check(&format!("vello_cpu {neon:?} render vs {scalar:?} render (fearless_simd)"), max <= 2,
              format!("max diff {max}, {differ} of {} pixels differ", a.len() / 4));
    rep.line(format!("     vello_cpu 1024x768 scene: SIMD {ta:.0} ms, scalar {tb:.0} ms ({:.2}x)", tb / ta));
}

fn main() {
    let write_refs = std::env::args().any(|a| a == "--write-refs");
    let mut rep = Report { lines: Vec::new(), fails: 0 };
    rep.line(format!("Craft RT neon-check {} ({}, {} threads), {}", env!("CARGO_PKG_VERSION"), std::env::consts::ARCH,
                     std::thread::available_parallelism().map(|n| n.get()).unwrap_or(1),
                     if cfg!(target_feature = "neon") { "NEON on" } else { "no NEON" }));
    let t0 = Instant::now();
    if write_refs {
        skia_check(&mut rep, true);
        picscale_check(&mut rep, true);
    } else {
        #[cfg(target_arch = "arm")]
        shim::run(&mut rep);
        memchr_check(&mut rep);
        adler_check(&mut rep);
        zlib_check(&mut rep);
        jpeg_check(&mut rep);
        moxcms_check(&mut rep);
        skia_check(&mut rep, false);
        picscale_check(&mut rep, false);
        vello_check(&mut rep);
    }
    rep.line(format!("{} failed, {:.1} s", rep.fails, t0.elapsed().as_secs_f64()));
    let out = exe_dir().join(if write_refs { "neon-check-refs.txt" } else { "neon-check.txt" });
    let _ = std::fs::write(&out, rep.lines.join("\r\n") + "\r\n");
    std::process::exit(if rep.fails == 0 { 0 } else { 1 });
}
