# PdfCraft RT: single instance on every Windows. Upstream's handoff runs over a Unix domain socket (uds_windows),
# which Windows has only since 10 1803: Windows RT 8.1 and Windows 10 build 15035 (the Surface 2's) don't, so every
# launch opened its own window there. This swaps the Windows transport for a loopback TCP port plus a token in the
# instance file (same private %LOCALAPPDATA% folder, same name); claim_at / hand_off / serve / receive and the
# one-line protocol stay as they are. Run once: python -I pdfcraft-single-instance.py <tree>
import os, sys
T = sys.argv[1]
p = os.path.join(T, 'apps/pdfcraft/src/single_instance.rs')
s = open(p, encoding='utf-8', newline='').read()


def rep(old, new):
    global s
    assert s.count(old) == 1, old[:70]
    s = s.replace(old, new)


rep('''#[cfg(windows)]
use uds_windows::{UnixListener, UnixStream};
''', '''// PdfCraft RT: a loopback TCP port and the instance file instead of uds_windows' Unix domain sockets, which
// Windows has only since 10 1803 (Windows RT 8.1 and Windows 10 build 15035 have none): see `loopback`.
#[cfg(windows)]
use loopback::{UnixListener, UnixStream};
''')

MODULE = r'''/// PdfCraft RT: the single-instance channel on Windows without Unix domain sockets. The first PdfCraft RT listens
/// on a loopback TCP port (127.0.0.1, so nothing outside the PC reaches it and the firewall doesn't ask) and
/// writes `{"port", "token", "pid"}` to the instance file, where upstream has its socket: in this user's
/// private `%LOCALAPPDATA%\PdfCraft RT`. A launch connects only while that pid is a running pdfcraft.exe (a
/// file left by one that crashed never sends paths to whatever program has the port now), and its first line is
/// the token: other accounts can reach the port but can't read the file, so they can't hand files over. The
/// types carry the socket types' names, so the code above uses them unchanged.
#[cfg(windows)]
mod loopback {
    use std::io::{Read, Write};
    use std::net::{Ipv4Addr, SocketAddr, TcpListener, TcpStream};
    use std::path::Path;
    use std::time::Duration;

    /// A launch's connection to the first PdfCraft RT, or the first one's end of it.
    pub struct UnixStream(TcpStream);

    /// The first PdfCraft RT's port and the token launches must send.
    pub struct UnixListener {
        inner: TcpListener,
        token: String,
    }

    fn refused(why: &str) -> std::io::Error {
        std::io::Error::new(std::io::ErrorKind::ConnectionRefused, why.to_string())
    }

    impl UnixStream {
        /// Connect to the PdfCraft RT the instance file at `path` names, and send its token.
        pub fn connect(path: &Path) -> std::io::Result<Self> {
            let text = std::fs::read_to_string(path)?;
            let v: serde_json::Value = serde_json::from_str(&text).map_err(|e| std::io::Error::new(std::io::ErrorKind::InvalidData, e))?;
            let port = v.get("port").and_then(serde_json::Value::as_u64).and_then(|p| u16::try_from(p).ok()).filter(|p| *p != 0);
            let token = v.get("token").and_then(serde_json::Value::as_str).filter(|t| !t.is_empty() && t.len() <= 64);
            let pid = v.get("pid").and_then(serde_json::Value::as_u64).and_then(|p| u32::try_from(p).ok());
            let (Some(port), Some(token), Some(pid)) = (port, token, pid) else { return Err(refused("not an instance file")) };
            if pid == std::process::id() || !is_running_pdfcraft(pid) {
                return Err(refused("the PdfCraft RT it names isn't running"));
            }
            let stream = TcpStream::connect_timeout(&SocketAddr::from((Ipv4Addr::LOCALHOST, port)), Duration::from_secs(2))?;
            let _ = stream.set_nodelay(true);
            stream.set_write_timeout(Some(super::TIMEOUT))?;
            (&stream).write_all(format!("{token}\n").as_bytes())?;
            Ok(Self(stream))
        }

        pub fn set_read_timeout(&self, d: Option<Duration>) -> std::io::Result<()> {
            self.0.set_read_timeout(d)
        }

        pub fn set_write_timeout(&self, d: Option<Duration>) -> std::io::Result<()> {
            self.0.set_write_timeout(d)
        }
    }

    impl Read for &UnixStream {
        fn read(&mut self, buf: &mut [u8]) -> std::io::Result<usize> {
            (&self.0).read(buf)
        }
    }

    impl Write for &UnixStream {
        fn write(&mut self, buf: &[u8]) -> std::io::Result<usize> {
            (&self.0).write(buf)
        }

        fn flush(&mut self) -> std::io::Result<()> {
            (&self.0).flush()
        }
    }

    impl UnixListener {
        /// Listen on a free loopback port and publish it, with a new token, in the instance file at `path`.
        pub fn bind(path: &Path) -> std::io::Result<Self> {
            let inner = TcpListener::bind((Ipv4Addr::LOCALHOST, 0))?;
            let port = inner.local_addr()?.port();
            let token = random_token();
            write_instance_file(path, port, &token)?;
            Ok(Self { inner, token })
        }

        /// The launches that sent the right token first; any other connection is an error (and dropped).
        pub fn incoming(&self) -> impl Iterator<Item = std::io::Result<UnixStream>> + '_ {
            self.inner.incoming().map(move |stream| {
                let stream = stream?;
                stream.set_read_timeout(Some(super::TIMEOUT))?;
                let sent = read_token_line(&stream)?;
                if constant_time_eq(&sent, &self.token) { Ok(UnixStream(stream)) } else { Err(std::io::Error::new(std::io::ErrorKind::PermissionDenied, "a connection without the token")) }
            })
        }
    }

    /// The first line, byte by byte so nothing of the request after it is read here.
    fn read_token_line(stream: &TcpStream) -> std::io::Result<String> {
        let mut line = Vec::with_capacity(33);
        let mut byte = [0u8; 1];
        let mut reader = stream;
        while line.len() <= 64 {
            if reader.read(&mut byte)? == 0 {
                break;
            }
            if byte[0] == b'\n' {
                return Ok(String::from_utf8_lossy(&line).into_owned());
            }
            line.push(byte[0]);
        }
        Err(std::io::Error::new(std::io::ErrorKind::InvalidData, "no token line"))
    }

    fn constant_time_eq(a: &str, b: &str) -> bool {
        a.len() == b.len() && a.bytes().zip(b.bytes()).fold(0u8, |acc, (x, y)| acc | (x ^ y)) == 0
    }

    /// 128 bits, hex: `RandomState` is keyed from the operating system's random source (as main.rs's
    /// control file names), and nobody outside this process sees the keys.
    fn random_token() -> String {
        use std::hash::BuildHasher;
        let random = std::hash::RandomState::new();
        format!("{:016x}{:016x}", random.hash_one(1u8), random.hash_one(2u8))
    }

    /// The instance file, written whole to a new file beside it and renamed over it (a reader never sees half
    /// of it). Its folder is the user's own `%LOCALAPPDATA%`, as for upstream's socket.
    fn write_instance_file(path: &Path, port: u16, token: &str) -> std::io::Result<()> {
        if let Some(dir) = path.parent() {
            std::fs::create_dir_all(dir)?;
        }
        let json = serde_json::json!({ "port": port, "token": token, "pid": std::process::id() }).to_string();
        let staged = path.with_extension(format!("{}.tmp", std::process::id()));
        let written = std::fs::write(&staged, json).and_then(|()| std::fs::rename(&staged, path));
        if written.is_err() {
            let _ = std::fs::remove_file(&staged);
        }
        written
    }

    /// Whether `pid` is a running process with this program's file name (pdfcraft.exe).
    fn is_running_pdfcraft(pid: u32) -> bool {
        use winsafe::{HPROCESS, co};
        const STILL_ACTIVE: u32 = 259;
        let Ok(process) = HPROCESS::OpenProcess(co::PROCESS::QUERY_LIMITED_INFORMATION, false, pid) else { return false };
        if process.GetExitCodeProcess().map_or(true, |code| code != STILL_ACTIVE) {
            return false;
        }
        let Ok(image) = process.QueryFullProcessImageName(co::PROCESS_NAME::WIN32) else { return false };
        let ours = std::env::current_exe().ok().and_then(|p| p.file_name().map(std::ffi::OsStr::to_os_string));
        match (Path::new(&image).file_name(), ours) {
            (Some(theirs), Some(ours)) => theirs.eq_ignore_ascii_case(&ours),
            _ => false,
        }
    }
}

#[cfg(test)]
mod tests {'''
rep('#[cfg(test)]\nmod tests {', MODULE)
open(p, 'w', encoding='utf-8', newline='').write(s)
print('single instance ok')
