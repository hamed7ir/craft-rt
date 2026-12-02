//! Craft RT: RUSTC_WRAPPER of the PGO counting builds (build.py --pgo gen). It runs rustc as cargo asks, except that
//! the crates in NOT_COUNTED are compiled without -Cprofile-generate. They are thin wrappers over the whole Win32 API
//! (winsafe binds everything, user32's Windows 10 DPI functions and kernel32's GetDiskSpaceInformationW included).
//! In a normal build the linker drops the wrappers nobody calls; counted, the profile data keeps every function and
//! its imports, and the counting exe wouldn't load on Windows RT 8.1 or Windows 10 15035.
//!
//! The PGO flags themselves stay in RUSTFLAGS: cargo fingerprints RUSTFLAGS (switching counting / profile-use /
//! plain rebuilds) but leaves them out of -C metadata, so symbol names (what the profile is matched by) are the same
//! in the counting and the profile-use build. (An environment variable only this wrapper reads would not be
//! fingerprinted: cargo would reuse counting objects in the profile-use build.) What does enter -C metadata is the
//! profile's `incremental`: build.py builds both PGO kinds with CARGO_INCREMENTAL=0.
use std::ffi::OsString;
use std::process::{exit, Command};

// rustls_cng: Windows CNG for rustls (PdfCraft's certificate signing); its dead code imports bcrypt's BCryptHash,
// which RT 8.1 lacks
const NOT_COUNTED: &[&str] = &["winsafe", "windows_registry", "winreg", "rustls_cng"];

fn main() {
    let mut args: Vec<OsString> = std::env::args_os().skip(1).collect();
    if args.is_empty() {
        eprintln!("pgo-rustc-wrapper: no rustc given");
        exit(2);
    }
    let crate_name = args.iter().position(|a| a == "--crate-name").and_then(|i| args.get(i + 1)).and_then(|n| n.to_str());
    if crate_name.is_some_and(|n| NOT_COUNTED.contains(&n)) {
        let mut out = Vec::with_capacity(args.len());
        let mut it = args.into_iter().peekable();
        while let Some(a) = it.next() {
            let s = a.to_string_lossy();
            if s.starts_with("-Cprofile-generate") {
                continue;
            }
            if s == "-C" && it.peek().is_some_and(|n| n.to_string_lossy().starts_with("profile-generate")) {
                it.next();
                continue;
            }
            out.push(a);
        }
        args = out;
    }
    match Command::new(&args[0]).args(&args[1..]).status() {
        Ok(s) => exit(s.code().unwrap_or(1)),
        Err(e) => {
            eprintln!("pgo-rustc-wrapper: {e}");
            exit(1);
        }
    }
}
