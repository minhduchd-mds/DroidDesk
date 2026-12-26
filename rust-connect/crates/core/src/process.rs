use std::{path::Path, time::Duration};
use tokio::{io::{AsyncRead, AsyncReadExt, AsyncWriteExt}, process::Command, time::timeout};

pub type Result<T> = std::result::Result<T, String>;
pub const COMMAND_LIMIT: usize = 8_000_000;

pub fn command(exe: &Path, args: &[String]) -> Command {
    let mut cmd = Command::new(exe);
    cmd.args(args).kill_on_drop(true)
        .env_remove("SCRCPY_SERVER_PATH").env_remove("DROIDDESK_LAB_SUSPEND")
        .env_remove("DROIDDESK_LAB_ADAPTIVE");
    #[cfg(windows)]
    cmd.creation_flags(0x08000000);
    cmd
}
pub async fn read_bounded<R: AsyncRead + Unpin>(mut reader: R, limit: usize) -> Result<Vec<u8>> {
    let mut out = Vec::new();
    let mut buf = [0u8; 16384];
    loop {
        let n = reader.read(&mut buf).await.map_err(|e| e.to_string())?;
        if n == 0 { return Ok(out); }
        if n > limit.saturating_sub(out.len()) { return Err("Output exceeds resource budget".into()); }
        out.extend_from_slice(&buf[..n]);
    }
}
pub async fn run(exe: &Path, args: &[String], limit: usize, seconds: u64, input: Option<String>) -> Result<String> {
    if limit > COMMAND_LIMIT || input.as_ref().is_some_and(|s| s.len() > 4096) { return Err("Invalid I/O budget".into()); }
    let mut cmd = command(exe, args);
    cmd.stdout(std::process::Stdio::piped()).stderr(std::process::Stdio::piped())
        .stdin(if input.is_some() { std::process::Stdio::piped() } else { std::process::Stdio::null() });
    let mut child = cmd.spawn().map_err(|e| e.to_string())?;
    let stdout = child.stdout.take().ok_or("Missing stdout")?;
    let stderr = child.stderr.take().ok_or("Missing stderr")?;
    let mut stdin = child.stdin.take();
    let result = timeout(Duration::from_secs(seconds), async {
        let writer = async move {
            if let (Some(mut pipe), Some(data)) = (stdin.take(), input) {
                pipe.write_all(data.as_bytes()).await.map_err(|e| e.to_string())?;
            }
            Ok::<(),String>(())
        };
        let waiter = async { child.wait().await.map_err(|e| e.to_string()) };
        let (out, err, _, status) = tokio::try_join!(read_bounded(stdout, limit), read_bounded(stderr, 64*1024), writer, waiter)?;
        if !status.success() {
            let detail:String=String::from_utf8_lossy(&err).chars().rev().take(1000).collect::<Vec<_>>().into_iter().rev().collect();
            return Err(if detail.trim().is_empty(){format!("Process failed: {status}")}else{detail});
        }
        Ok(String::from_utf8_lossy(&out).into_owned())
    }).await;
    match result {
        Ok(Ok(out)) => Ok(out),
        Ok(Err(e)) => { let _ = child.kill().await; Err(e) },
        Err(_) => { let _ = child.kill().await; Err("Command timed out".into()) }
    }
}
#[cfg(test)]
mod tests {
    use super::*;
    #[tokio::test] async fn bounds() {
        assert_eq!(read_bounded(&b"abc"[..],3).await.unwrap(),b"abc");
        assert!(read_bounded(&b"abcd"[..],3).await.is_err());
    }
}
