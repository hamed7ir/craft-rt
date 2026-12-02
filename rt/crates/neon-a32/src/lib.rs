//! Craft RT: the aarch64 NEON intrinsics that 32-bit Arm (`core::arch::arm`, ARMv7-A + NEON) lacks, built from
//! ARMv7 NEON, for crates whose NEON code is written for aarch64 only. Use `use neon_a32::*;` in place of
//! `use core::arch::aarch64::*;`: everything `core::arch::arm` has comes through, plus the names below.
//!
//! The CPUs: Surface RT (Tegra 3, Cortex-A9: VFPv3 + NEON) and Surface 2 (Tegra 4, Cortex-A15: VFPv4 + NEON).
//! `core::arch::arm` also has intrinsics for later CPUs (fused multiply-add = VFPv4; VRINT, VMAXNM, VCVTA = ARMv8).
//! They compile, then stop with an undefined instruction on a Cortex-A9 (the ARMv8 ones on the A15 too), so this crate
//! also shadows the ones the ported crates use with ARMv7 sequences (an item defined here hides the glob re-export of
//! the same name).
//!
//! Like aarch64's, the intrinsics here are safe functions that need the NEON target feature ("neon,v7" on 32-bit Arm:
//! callers list both), unsafe only where they take a pointer; the f64 ones are plain functions.
//!
//! Semantics follow the aarch64 instructions, with ARMv7 NEON's own float rules: denormals flush to zero and NaN
//! results are the default NaN. `vfmaq_f32`/`vfmsq_f32` are not fused here (VMLA/VMLS round twice); the ported crates'
//! scalar fallbacks compute their mul_add unfused as well. Division and square roots are exact (VFP, lane by lane).
//! The f64 vectors (ARMv7 NEON has no f64 lanes) are VFP doubles.
#![no_std]
#![cfg(target_arch = "arm")]
#![feature(stdarch_arm_neon_intrinsics, arm_target_feature, core_float_math)]
#![allow(non_camel_case_types, clippy::missing_safety_doc)]

pub use core::arch::arm::*;
use core::mem::transmute;

const SIGN: u32 = 0x8000_0000;
const TWO23: f32 = 8_388_608.0; // from here on every f32 is a whole number
const TWO52: f64 = 4_503_599_627_370_496.0; // the same for f64

/// Declares NEON functions: safe, `#[target_feature(enable = "neon,v7")]`, `#[inline]` (as core::arch's).
macro_rules! neon {
    ($($(#[$m:meta])* pub fn $name:ident $(<$(const $c:ident: i32),*>)? ($($a:ident: $t:ty),*) -> $r:ty $body:block)*) => {$(
        $(#[$m])*
        #[inline]
        #[target_feature(enable = "neon,v7")]
        pub fn $name $(<$(const $c: i32),*>)? ($($a: $t),*) -> $r $body
    )*};
}

#[inline]
#[target_feature(enable = "neon,v7")]
fn is_nan(a: float32x4_t) -> uint32x4_t {
    vmvnq_u32(vceqq_f32(a, a))
}

/// `r` with the sign bit of `a`.
#[inline]
#[target_feature(enable = "neon,v7")]
fn with_sign_of(a: float32x4_t, r: float32x4_t) -> float32x4_t {
    vbslq_f32(vdupq_n_u32(SIGN), a, r)
}

/// Where `|a| < 2^23` (a NaN is not), `r`, else `a` itself (already whole, infinite or NaN).
#[inline]
#[target_feature(enable = "neon,v7")]
fn small_or_self(a: float32x4_t, r: float32x4_t) -> float32x4_t {
    vbslq_f32(vcaltq_f32(a, vdupq_n_f32(TWO23)), r, a)
}

/// Toward zero through a 32-bit integer (VCVT truncates); the caller keeps `|a| < 2^23`. Sign kept (-0.5 -> -0.0).
#[inline]
#[target_feature(enable = "neon,v7")]
fn trunc_small(a: float32x4_t) -> float32x4_t {
    with_sign_of(a, vcvtq_f32_s32(vcvtq_s32_f32(a)))
}

// ---- intrinsics core::arch::arm has but the tablets can't run ---------------------------------------------------

neon! {
    /// `a + b * c`, not fused (VMLA): the Tegra 3's Cortex-A9 has no VFPv4 fused multiply-add.
    pub fn vfmaq_f32(a: float32x4_t, b: float32x4_t, c: float32x4_t) -> float32x4_t {
        vmlaq_f32(a, b, c)
    }
    /// `a - b * c`, not fused (VMLS).
    pub fn vfmsq_f32(a: float32x4_t, b: float32x4_t, c: float32x4_t) -> float32x4_t {
        vmlsq_f32(a, b, c)
    }
    /// IEEE maxNum (VMAXNM, ARMv8): a NaN operand gives the other one.
    pub fn vmaxnmq_f32(a: float32x4_t, b: float32x4_t) -> float32x4_t {
        vbslq_f32(is_nan(a), b, vbslq_f32(is_nan(b), a, vmaxq_f32(a, b)))
    }
    /// IEEE minNum (VMINNM, ARMv8): a NaN operand gives the other one.
    pub fn vminnmq_f32(a: float32x4_t, b: float32x4_t) -> float32x4_t {
        vbslq_f32(is_nan(a), b, vbslq_f32(is_nan(b), a, vminq_f32(a, b)))
    }
    /// Round to nearest, ties to even (VRINTN, ARMv8): `|a| + 2^23 - 2^23` in NEON's round-to-nearest-even.
    pub fn vrndnq_f32(a: float32x4_t) -> float32x4_t {
        let m = vdupq_n_f32(TWO23);
        small_or_self(a, with_sign_of(a, vsubq_f32(vaddq_f32(vabsq_f32(a), m), m)))
    }
}

// ---- aarch64-only float intrinsics -----------------------------------------------------------------------------

neon! {
    /// Round toward zero (FRINTZ).
    pub fn vrndq_f32(a: float32x4_t) -> float32x4_t {
        small_or_self(a, trunc_small(a))
    }
    /// Round toward minus infinity (FRINTM).
    pub fn vrndmq_f32(a: float32x4_t) -> float32x4_t {
        let t = trunc_small(a);
        let one = vandq_u32(vcgtq_f32(t, a), vreinterpretq_u32_f32(vdupq_n_f32(1.0)));
        // floor and ceil keep the sign of a, also as a zero: floor(-0.0) = -0.0, ceil(-0.3) = -0.0
        small_or_self(a, with_sign_of(a, vsubq_f32(t, vreinterpretq_f32_u32(one))))
    }
    /// Round toward plus infinity (FRINTP).
    pub fn vrndpq_f32(a: float32x4_t) -> float32x4_t {
        let t = trunc_small(a);
        let one = vandq_u32(vcltq_f32(t, a), vreinterpretq_u32_f32(vdupq_n_f32(1.0)));
        small_or_self(a, with_sign_of(a, vaddq_f32(t, vreinterpretq_f32_u32(one))))
    }
    /// To i32, round to nearest with ties to even (FCVTNS): saturating, NaN -> 0.
    pub fn vcvtnq_s32_f32(a: float32x4_t) -> int32x4_t {
        vcvtq_s32_f32(vrndnq_f32(a))
    }
    /// To u32, round to nearest with ties away from zero (FCVTAU): saturating, negatives and NaN -> 0.
    pub fn vcvtaq_u32_f32(a: float32x4_t) -> uint32x4_t {
        let t = vcvtq_u32_f32(a);
        let frac = vsubq_f32(a, vcvtq_f32_u32(t));
        // only below 2^23 can there be a fraction (and t can't be at the saturated end)
        let up = vandq_u32(vcgeq_f32(frac, vdupq_n_f32(0.5)), vcltq_f32(a, vdupq_n_f32(TWO23)));
        vsubq_u32(t, up)
    }
    /// Lane by lane VFP division (exact, like FDIV).
    pub fn vdivq_f32(a: float32x4_t, b: float32x4_t) -> float32x4_t {
        let (x, y): ([f32; 4], [f32; 4]) = unsafe { (transmute(a), transmute(b)) };
        unsafe { transmute([x[0] / y[0], x[1] / y[1], x[2] / y[2], x[3] / y[3]]) }
    }
    /// Lane by lane VFP square root (exact, like FSQRT).
    pub fn vsqrtq_f32(a: float32x4_t) -> float32x4_t {
        let x: [f32; 4] = unsafe { transmute(a) };
        let s = core::f32::math::sqrt;
        unsafe { transmute([s(x[0]), s(x[1]), s(x[2]), s(x[3])]) }
    }
    /// `(a0 + a1) + (a2 + a3)`, FADDP's order.
    pub fn vaddvq_f32(a: float32x4_t) -> f32 {
        let p = vpadd_f32(vget_low_f32(a), vget_high_f32(a));
        vget_lane_f32::<0>(vpadd_f32(p, p))
    }
    /// `[a0+a1, a2+a3, b0+b1, b2+b3]`.
    pub fn vpaddq_f32(a: float32x4_t, b: float32x4_t) -> float32x4_t {
        vcombine_f32(vpadd_f32(vget_low_f32(a), vget_high_f32(a)), vpadd_f32(vget_low_f32(b), vget_high_f32(b)))
    }
    /// Lanes equal to zero (-0.0 too).
    pub fn vceqzq_f32(a: float32x4_t) -> uint32x4_t {
        vceqq_f32(a, vdupq_n_f32(0.0))
    }
    /// `a` with lane LANE1 set to `b[LANE2]`.
    pub fn vcopyq_laneq_f32<const LANE1: i32, const LANE2: i32>(a: float32x4_t, b: float32x4_t) -> float32x4_t {
        vsetq_lane_f32::<LANE1>(vgetq_lane_f32::<LANE2>(b), a)
    }
    /// `a + b * c[LANE]`, not fused (VMLA by scalar).
    pub fn vfmaq_lane_f32<const LANE: i32>(a: float32x4_t, b: float32x4_t, c: float32x2_t) -> float32x4_t {
        vmlaq_lane_f32::<LANE>(a, b, c)
    }
    /// `a + b * c[LANE]` with LANE 0..=3, not fused.
    pub fn vfmaq_laneq_f32<const LANE: i32>(a: float32x4_t, b: float32x4_t, c: float32x4_t) -> float32x4_t {
        vmlaq_n_f32(a, b, vgetq_lane_f32::<LANE>(c))
    }
}

// ---- aarch64-only integer intrinsics ---------------------------------------------------------------------------

neon! {
    /// Pairwise maximum of 16 bytes: a's pairs in the low half, b's in the high half.
    pub fn vpmaxq_u8(a: uint8x16_t, b: uint8x16_t) -> uint8x16_t {
        vcombine_u8(vpmax_u8(vget_low_u8(a), vget_high_u8(a)), vpmax_u8(vget_low_u8(b), vget_high_u8(b)))
    }
    /// Sum of the four lanes (wrapping).
    pub fn vaddvq_u32(a: uint32x4_t) -> u32 {
        let p = vpadd_u32(vget_low_u32(a), vget_high_u32(a));
        vget_lane_u32::<0>(vpadd_u32(p, p))
    }
    /// Sum of the four lanes (wrapping).
    pub fn vaddvq_s32(a: int32x4_t) -> i32 {
        let p = vpadd_s32(vget_low_s32(a), vget_high_s32(a));
        vget_lane_s32::<0>(vpadd_s32(p, p))
    }
    /// Sum of the eight lanes, modulo 2^16 (ADDV).
    pub fn vaddvq_s16(a: int16x8_t) -> i16 {
        vaddvq_s32(vpaddlq_s16(a)) as i16
    }
    /// The largest of the four lanes.
    pub fn vmaxvq_u32(a: uint32x4_t) -> u32 {
        let p = vpmax_u32(vget_low_u32(a), vget_high_u32(a));
        vget_lane_u32::<0>(vpmax_u32(p, p))
    }
    /// The smallest of the four lanes.
    pub fn vminvq_u32(a: uint32x4_t) -> u32 {
        let p = vpmin_u32(vget_low_u32(a), vget_high_u32(a));
        vget_lane_u32::<0>(vpmin_u32(p, p))
    }
    /// `[a0+a1, a2+a3, b0+b1, b2+b3]`, wrapping.
    pub fn vpaddq_s32(a: int32x4_t, b: int32x4_t) -> int32x4_t {
        vcombine_s32(vpadd_s32(vget_low_s32(a), vget_high_s32(a)), vpadd_s32(vget_low_s32(b), vget_high_s32(b)))
    }
    pub fn vceqzq_u16(a: uint16x8_t) -> uint16x8_t {
        vceqq_u16(a, vdupq_n_u16(0))
    }
    pub fn vceqzq_u32(a: uint32x4_t) -> uint32x4_t {
        vceqq_u32(a, vdupq_n_u32(0))
    }
    /// The high halves, widened.
    pub fn vmovl_high_u8(a: uint8x16_t) -> uint16x8_t {
        vmovl_u8(vget_high_u8(a))
    }
    pub fn vmovl_high_u16(a: uint16x8_t) -> uint32x4_t {
        vmovl_u16(vget_high_u16(a))
    }
    pub fn vmull_high_u8(a: uint8x16_t, b: uint8x16_t) -> uint16x8_t {
        vmull_u8(vget_high_u8(a), vget_high_u8(b))
    }
    pub fn vmull_high_u16(a: uint16x8_t, b: uint16x8_t) -> uint32x4_t {
        vmull_u16(vget_high_u16(a), vget_high_u16(b))
    }
    /// `a + widen(high(b) * high(c))`.
    pub fn vmlal_high_u16(a: uint32x4_t, b: uint16x8_t, c: uint16x8_t) -> uint32x4_t {
        vmlal_u16(a, vget_high_u16(b), vget_high_u16(c))
    }
    pub fn vmlal_high_s16(a: int32x4_t, b: int16x8_t, c: int16x8_t) -> int32x4_t {
        vmlal_s16(a, vget_high_s16(b), vget_high_s16(c))
    }
    /// `a + widen(high(b) * c[LANE])`, LANE 0..=3.
    pub fn vmlal_high_lane_s16<const LANE: i32>(a: int32x4_t, b: int16x8_t, c: int16x4_t) -> int32x4_t {
        vmlal_lane_s16::<LANE>(a, vget_high_s16(b), c)
    }
    /// `a + widen(high(b) * c[LANE])`, LANE 0..=7.
    pub fn vmlal_high_laneq_s16<const LANE: i32>(a: int32x4_t, b: int16x8_t, c: int16x8_t) -> int32x4_t {
        vmlal_n_s16(a, vget_high_s16(b), vgetq_lane_s16::<LANE>(c))
    }
    pub fn vqdmlal_high_s16(a: int32x4_t, b: int16x8_t, c: int16x8_t) -> int32x4_t {
        vqdmlal_s16(a, vget_high_s16(b), vget_high_s16(c))
    }
    /// Saturating `a + 2 * high(b) * c[LANE]`, LANE 0..=3.
    pub fn vqdmlal_high_lane_s16<const LANE: i32>(a: int32x4_t, b: int16x8_t, c: int16x4_t) -> int32x4_t {
        vqdmlal_lane_s16::<LANE>(a, vget_high_s16(b), c)
    }
    /// Saturating `a + 2 * high(b) * c[LANE]`, LANE 0..=7.
    pub fn vqdmlal_high_laneq_s16<const LANE: i32>(a: int32x4_t, b: int16x8_t, c: int16x8_t) -> int32x4_t {
        vqdmlal_n_s16(a, vget_high_s16(b), vgetq_lane_s16::<LANE>(c))
    }
    /// Saturating `a + 2 * b * c[LANE]`, LANE 0..=7.
    pub fn vqdmlal_laneq_s16<const LANE: i32>(a: int32x4_t, b: int16x4_t, c: int16x8_t) -> int32x4_t {
        vqdmlal_n_s16(a, b, vgetq_lane_s16::<LANE>(c))
    }
    /// `high(a) << N`, widened.
    pub fn vshll_high_n_s16<const N: i32>(a: int16x8_t) -> int32x4_t {
        vshll_n_s16::<N>(vget_high_s16(a))
    }
    pub fn vshll_high_n_u16<const N: i32>(a: uint16x8_t) -> uint32x4_t {
        vshll_n_u16::<N>(vget_high_u16(a))
    }
    /// 16-byte table lookup; an index of 16 or more gives 0 (TBL, and ARMv7 VTBL with two registers).
    pub fn vqtbl1q_u8(t: uint8x16_t, idx: uint8x16_t) -> uint8x16_t {
        let tab = uint8x8x2_t(vget_low_u8(t), vget_high_u8(t));
        vcombine_u8(vtbl2_u8(tab, vget_low_u8(idx)), vtbl2_u8(tab, vget_high_u8(idx)))
    }
    /// `[a0, b0]`.
    pub fn vtrn1q_s64(a: int64x2_t, b: int64x2_t) -> int64x2_t {
        vcombine_s64(vget_low_s64(a), vget_low_s64(b))
    }
    /// `[a1, b1]`.
    pub fn vtrn2q_s64(a: int64x2_t, b: int64x2_t) -> int64x2_t {
        vcombine_s64(vget_high_s64(a), vget_high_s64(b))
    }
    /// 64-bit lane equality: both 32-bit halves equal.
    pub fn vceqq_s64(a: int64x2_t, b: int64x2_t) -> uint64x2_t {
        let e = vceqq_u32(vreinterpretq_u32_s64(a), vreinterpretq_u32_s64(b));
        vreinterpretq_u64_u32(vandq_u32(e, vrev64q_u32(e)))
    }
}

/// zip1/zip2 = the low/high halves interleaved (ARMv7 VZIP gives both); uzp1/uzp2 = the even/odd lanes of a then b
/// (VUZP gives both).
macro_rules! zip_uzp {
    ($($t:ty, $zip:ident, $uzp:ident, $zip1:ident, $zip2:ident, $uzp1:ident, $uzp2:ident;)*) => {$(
        neon! {
            pub fn $zip1(a: $t, b: $t) -> $t { $zip(a, b).0 }
            pub fn $zip2(a: $t, b: $t) -> $t { $zip(a, b).1 }
            pub fn $uzp1(a: $t, b: $t) -> $t { $uzp(a, b).0 }
            pub fn $uzp2(a: $t, b: $t) -> $t { $uzp(a, b).1 }
        }
    )*};
}

zip_uzp! {
    int8x16_t, vzipq_s8, vuzpq_s8, vzip1q_s8, vzip2q_s8, vuzp1q_s8, vuzp2q_s8;
    uint8x16_t, vzipq_u8, vuzpq_u8, vzip1q_u8, vzip2q_u8, vuzp1q_u8, vuzp2q_u8;
    int16x8_t, vzipq_s16, vuzpq_s16, vzip1q_s16, vzip2q_s16, vuzp1q_s16, vuzp2q_s16;
    uint16x8_t, vzipq_u16, vuzpq_u16, vzip1q_u16, vzip2q_u16, vuzp1q_u16, vuzp2q_u16;
    int32x4_t, vzipq_s32, vuzpq_s32, vzip1q_s32, vzip2q_s32, vuzp1q_s32, vuzp2q_s32;
    uint32x4_t, vzipq_u32, vuzpq_u32, vzip1q_u32, vzip2q_u32, vuzp1q_u32, vuzp2q_u32;
    float32x4_t, vzipq_f32, vuzpq_f32, vzip1q_f32, vzip2q_f32, vuzp1q_f32, vuzp2q_f32;
    int16x4_t, vzip_s16, vuzp_s16, vzip1_s16, vzip2_s16, vuzp1_s16, vuzp2_s16;
    uint16x4_t, vzip_u16, vuzp_u16, vzip1_u16, vzip2_u16, vuzp1_u16, vuzp2_u16;
    uint8x8_t, vzip_u8, vuzp_u8, vzip1_u8, vzip2_u8, vuzp1_u8, vuzp2_u8;
    uint32x2_t, vzip_u32, vuzp_u32, vzip1_u32, vzip2_u32, vuzp1_u32, vuzp2_u32;
}

// ---- ARMv8.1 RDM (SQRDMLAH/SQRDMLSH): exact, lane by lane --------------------------------------------------------
// The ported crates call these only after an "rdm" check, which is false on ARMv7; they are here so that code builds,
// and they give the instruction's exact result anyway: sat((acc << esize) +/- 2*b*c + (1 << (esize - 1)) >> esize).

#[inline(always)]
fn rdm16(acc: i16, b: i16, c: i16, sub: bool) -> i16 {
    let p = 2 * (b as i64) * (c as i64);
    let r = (((acc as i64) << 16) + if sub { -p } else { p } + (1 << 15)) >> 16;
    r.clamp(i16::MIN as i64, i16::MAX as i64) as i16
}

#[inline(always)]
fn rdm32(acc: i32, b: i32, c: i32, sub: bool) -> i32 {
    let p = 2 * (b as i128) * (c as i128);
    let r = (((acc as i128) << 32) + if sub { -p } else { p } + (1 << 31)) >> 32;
    r.clamp(i32::MIN as i128, i32::MAX as i128) as i32
}

macro_rules! rdm {
    ($($name:ident, $t:ty, $e:ty, $n:literal, $f:ident, $sub:literal;)*) => {$(
        neon! {
            pub fn $name(a: $t, b: $t, c: $t) -> $t {
                let (a, b, c): ([$e; $n], [$e; $n], [$e; $n]) = unsafe { (transmute(a), transmute(b), transmute(c)) };
                let mut r = [0 as $e; $n];
                for i in 0..$n {
                    r[i] = $f(a[i], b[i], c[i], $sub);
                }
                unsafe { transmute(r) }
            }
        }
    )*};
}

rdm! {
    vqrdmlah_s16, int16x4_t, i16, 4, rdm16, false;
    vqrdmlahq_s16, int16x8_t, i16, 8, rdm16, false;
    vqrdmlah_s32, int32x2_t, i32, 2, rdm32, false;
    vqrdmlahq_s32, int32x4_t, i32, 4, rdm32, false;
    vqrdmlsh_s16, int16x4_t, i16, 4, rdm16, true;
    vqrdmlshq_s16, int16x8_t, i16, 8, rdm16, true;
    vqrdmlsh_s32, int32x2_t, i32, 2, rdm32, true;
    vqrdmlshq_s32, int32x4_t, i32, 4, rdm32, true;
}

neon! {
    /// `vqrdmlahq_s16(a, b, c[LANE])`, LANE 0..=3.
    pub fn vqrdmlahq_lane_s16<const LANE: i32>(a: int16x8_t, b: int16x8_t, c: int16x4_t) -> int16x8_t {
        vqrdmlahq_s16(a, b, vdupq_n_s16(vget_lane_s16::<LANE>(c)))
    }
    /// `vqrdmlahq_s32(a, b, c[LANE])`, LANE 0..=3.
    pub fn vqrdmlahq_laneq_s32<const LANE: i32>(a: int32x4_t, b: int32x4_t, c: int32x4_t) -> int32x4_t {
        vqrdmlahq_s32(a, b, vdupq_n_s32(vgetq_lane_s32::<LANE>(c)))
    }
}

// ---- f64 vectors: VFP doubles ----------------------------------------------------------------------------------

/// One f64 lane (aarch64's `float64x1_t`).
#[derive(Clone, Copy, Debug)]
#[repr(C, align(8))]
pub struct float64x1_t(pub f64);

/// Two f64 lanes (aarch64's `float64x2_t`; ARMv7 NEON has no f64 lanes, so VFP does the work).
#[derive(Clone, Copy, Debug)]
#[repr(C, align(16))]
pub struct float64x2_t(pub [f64; 2]);

/// Two `float64x2_t`.
#[derive(Clone, Copy, Debug)]
#[repr(C)]
pub struct float64x2x2_t(pub float64x2_t, pub float64x2_t);

/// Four `float64x2_t`.
#[derive(Clone, Copy, Debug)]
#[repr(C)]
pub struct float64x2x4_t(pub float64x2_t, pub float64x2_t, pub float64x2_t, pub float64x2_t);

#[inline(always)]
fn map2(a: float64x2_t, f: impl Fn(f64) -> f64) -> float64x2_t {
    float64x2_t([f(a.0[0]), f(a.0[1])])
}

#[inline(always)]
fn zip2f(a: float64x2_t, b: float64x2_t, f: impl Fn(f64, f64) -> f64) -> float64x2_t {
    float64x2_t([f(a.0[0], b.0[0]), f(a.0[1], b.0[1])])
}

#[inline]
#[target_feature(enable = "neon,v7")]
fn mask2(a: float64x2_t, b: float64x2_t, f: impl Fn(f64, f64) -> bool) -> uint64x2_t {
    let m = |x: bool| if x { u64::MAX } else { 0 };
    unsafe { transmute([m(f(a.0[0], b.0[0])), m(f(a.0[1], b.0[1]))]) }
}

/// FMAX: NaN in, NaN out; max(-0, +0) = +0.
fn fmax(a: f64, b: f64) -> f64 {
    if a.is_nan() || b.is_nan() {
        f64::NAN
    } else if a == b {
        if a.is_sign_negative() { b } else { a }
    } else if a > b {
        a
    } else {
        b
    }
}

/// FMIN: NaN in, NaN out; min(-0, +0) = -0.
fn fmin(a: f64, b: f64) -> f64 {
    if a.is_nan() || b.is_nan() {
        f64::NAN
    } else if a == b {
        if a.is_sign_negative() { a } else { b }
    } else if a < b {
        a
    } else {
        b
    }
}

/// FMAXNM: a NaN operand gives the other one.
fn fmaxnm(a: f64, b: f64) -> f64 {
    if a.is_nan() { b } else if b.is_nan() { a } else { fmax(a, b) }
}

/// FMINNM: a NaN operand gives the other one.
fn fminnm(a: f64, b: f64) -> f64 {
    if a.is_nan() { b } else if b.is_nan() { a } else { fmin(a, b) }
}

/// FRINTN: ties to even, `|x| + 2^52 - 2^52` in VFP's round-to-nearest; sign kept.
fn rintn(x: f64) -> f64 {
    if x.abs() < TWO52 { ((x.abs() + TWO52) - TWO52).copysign(x) } else { x }
}

/// Plain functions (scalar VFP; no NEON needed).
macro_rules! plain {
    ($($(#[$m:meta])* pub fn $name:ident $(<$(const $c:ident: i32),*>)? ($($a:ident: $t:ty),*) -> $r:ty $body:block)*) => {$(
        $(#[$m])*
        #[inline(always)]
        pub fn $name $(<$(const $c: i32),*>)? ($($a: $t),*) -> $r $body
    )*};
}

plain! {
    pub fn vdupq_n_f64(a: f64) -> float64x2_t { float64x2_t([a, a]) }
    pub fn vdup_n_f64(a: f64) -> float64x1_t { float64x1_t(a) }
    pub fn vaddq_f64(a: float64x2_t, b: float64x2_t) -> float64x2_t { zip2f(a, b, |x, y| x + y) }
    pub fn vsubq_f64(a: float64x2_t, b: float64x2_t) -> float64x2_t { zip2f(a, b, |x, y| x - y) }
    pub fn vmulq_f64(a: float64x2_t, b: float64x2_t) -> float64x2_t { zip2f(a, b, |x, y| x * y) }
    pub fn vdivq_f64(a: float64x2_t, b: float64x2_t) -> float64x2_t { zip2f(a, b, |x, y| x / y) }
    /// `a + b * c`, not fused (as vfmaq_f32 here).
    pub fn vfmaq_f64(a: float64x2_t, b: float64x2_t, c: float64x2_t) -> float64x2_t { vaddq_f64(a, vmulq_f64(b, c)) }
    /// `a - b * c`, not fused.
    pub fn vfmsq_f64(a: float64x2_t, b: float64x2_t, c: float64x2_t) -> float64x2_t { vsubq_f64(a, vmulq_f64(b, c)) }
    /// `a + b * c`, not fused.
    pub fn vfma_f64(a: float64x1_t, b: float64x1_t, c: float64x1_t) -> float64x1_t { float64x1_t(a.0 + b.0 * c.0) }
    /// `a + b * c[LANE]`, LANE 0..=1, not fused.
    pub fn vfmaq_laneq_f64<const LANE: i32>(a: float64x2_t, b: float64x2_t, c: float64x2_t) -> float64x2_t {
        let s = c.0[LANE as usize & 1];
        float64x2_t([a.0[0] + b.0[0] * s, a.0[1] + b.0[1] * s])
    }
    pub fn vnegq_f64(a: float64x2_t) -> float64x2_t { map2(a, |x| -x) }
    pub fn vabsq_f64(a: float64x2_t) -> float64x2_t { map2(a, f64::abs) }
    pub fn vsqrtq_f64(a: float64x2_t) -> float64x2_t { map2(a, core::f64::math::sqrt) }
    pub fn vmaxq_f64(a: float64x2_t, b: float64x2_t) -> float64x2_t { zip2f(a, b, fmax) }
    pub fn vminq_f64(a: float64x2_t, b: float64x2_t) -> float64x2_t { zip2f(a, b, fmin) }
    pub fn vmaxnmq_f64(a: float64x2_t, b: float64x2_t) -> float64x2_t { zip2f(a, b, fmaxnm) }
    pub fn vminnmq_f64(a: float64x2_t, b: float64x2_t) -> float64x2_t { zip2f(a, b, fminnm) }
    pub fn vrndq_f64(a: float64x2_t) -> float64x2_t { map2(a, core::f64::math::trunc) }
    pub fn vrndmq_f64(a: float64x2_t) -> float64x2_t { map2(a, core::f64::math::floor) }
    pub fn vrndpq_f64(a: float64x2_t) -> float64x2_t { map2(a, core::f64::math::ceil) }
    pub fn vrndnq_f64(a: float64x2_t) -> float64x2_t { map2(a, rintn) }
    /// With two lanes zip1 = uzp1 = `[a0, b0]` and zip2 = uzp2 = `[a1, b1]`.
    pub fn vzip1q_f64(a: float64x2_t, b: float64x2_t) -> float64x2_t { float64x2_t([a.0[0], b.0[0]]) }
    pub fn vzip2q_f64(a: float64x2_t, b: float64x2_t) -> float64x2_t { float64x2_t([a.0[1], b.0[1]]) }
    pub fn vuzp1q_f64(a: float64x2_t, b: float64x2_t) -> float64x2_t { float64x2_t([a.0[0], b.0[0]]) }
    pub fn vuzp2q_f64(a: float64x2_t, b: float64x2_t) -> float64x2_t { float64x2_t([a.0[1], b.0[1]]) }
    pub fn vget_low_f64(a: float64x2_t) -> float64x1_t { float64x1_t(a.0[0]) }
    pub fn vget_high_f64(a: float64x2_t) -> float64x1_t { float64x1_t(a.0[1]) }
    pub fn vcombine_f64(lo: float64x1_t, hi: float64x1_t) -> float64x2_t { float64x2_t([lo.0, hi.0]) }
    /// `a0 + a1`.
    pub fn vpaddd_f64(a: float64x2_t) -> f64 { a.0[0] + a.0[1] }
}

neon! {
    pub fn vceqq_f64(a: float64x2_t, b: float64x2_t) -> uint64x2_t { mask2(a, b, |x, y| x == y) }
    pub fn vcgeq_f64(a: float64x2_t, b: float64x2_t) -> uint64x2_t { mask2(a, b, |x, y| x >= y) }
    pub fn vcgtq_f64(a: float64x2_t, b: float64x2_t) -> uint64x2_t { mask2(a, b, |x, y| x > y) }
    pub fn vcleq_f64(a: float64x2_t, b: float64x2_t) -> uint64x2_t { mask2(a, b, |x, y| x <= y) }
    pub fn vcltq_f64(a: float64x2_t, b: float64x2_t) -> uint64x2_t { mask2(a, b, |x, y| x < y) }
    /// Bitwise select: `mask ? a : b` bit by bit.
    pub fn vbslq_f64(mask: uint64x2_t, a: float64x2_t, b: float64x2_t) -> float64x2_t {
        unsafe { transmute(vbslq_u64(mask, transmute::<float64x2_t, uint64x2_t>(a), transmute::<float64x2_t, uint64x2_t>(b))) }
    }
    pub fn vcvtq_f64_s64(a: int64x2_t) -> float64x2_t {
        let x: [i64; 2] = unsafe { transmute(a) };
        float64x2_t([x[0] as f64, x[1] as f64])
    }
    /// Toward zero, saturating, NaN -> 0 (FCVTZS; Rust's `as` does the same).
    pub fn vcvtq_s64_f64(a: float64x2_t) -> int64x2_t {
        unsafe { transmute([a.0[0] as i64, a.0[1] as i64]) }
    }
    pub fn vreinterpretq_f32_f64(a: float64x2_t) -> float32x4_t {
        unsafe { transmute(a) }
    }
    pub fn vreinterpretq_f64_f32(a: float32x4_t) -> float64x2_t {
        unsafe { transmute(a) }
    }
    /// Widen two f32 lanes (exact).
    pub fn vcvt_f64_f32(a: float32x2_t) -> float64x2_t {
        let x: [f32; 2] = unsafe { transmute(a) };
        float64x2_t([x[0] as f64, x[1] as f64])
    }
    /// Widen the high two f32 lanes (exact).
    pub fn vcvt_high_f64_f32(a: float32x4_t) -> float64x2_t {
        vcvt_f64_f32(vget_high_f32(a))
    }
    /// Narrow to f32, round to nearest (FCVTN; Rust's `as` does the same).
    pub fn vcvt_f32_f64(a: float64x2_t) -> float32x2_t {
        unsafe { transmute([a.0[0] as f32, a.0[1] as f32]) }
    }
}

#[inline(always)]
pub unsafe fn vld1q_f64(p: *const f64) -> float64x2_t {
    float64x2_t([p.read_unaligned(), p.add(1).read_unaligned()])
}
#[inline(always)]
pub unsafe fn vld1_dup_f64(p: *const f64) -> float64x1_t {
    float64x1_t(p.read_unaligned())
}
#[inline(always)]
pub unsafe fn vld1q_dup_f64(p: *const f64) -> float64x2_t {
    let v = p.read_unaligned();
    float64x2_t([v, v])
}
/// `src` with lane LANE (0..=1) loaded from `p`.
#[inline(always)]
pub unsafe fn vld1q_lane_f64<const LANE: i32>(p: *const f64, src: float64x2_t) -> float64x2_t {
    let mut r = src;
    r.0[LANE as usize & 1] = p.read_unaligned();
    r
}
#[inline(always)]
pub unsafe fn vst1q_f64(p: *mut f64, a: float64x2_t) {
    p.write_unaligned(a.0[0]);
    p.add(1).write_unaligned(a.0[1]);
}
