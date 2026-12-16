//! Chrome `DevTools` 프로토콜을 파이프로 말한다. 디버깅 포트를 열지 않는 이유: 포트는 이 기기의 아무 프로세스나
//! 붙어서 브라우저를 가로챌 수 있지만, 파이프는 Chrome 을 띄운 이 프로세스만 쥔다.
//! Chrome 은 fd 3 에서 명령을 읽고 fd 4 에 응답과 이벤트를 쓴다. 메시지는 NUL 바이트로 끝난다.

use std::collections::HashMap;
use std::io;
use std::os::fd::{AsRawFd, FromRawFd, OwnedFd};
use std::path::{Path, PathBuf};
use std::process::Stdio;
use std::sync::atomic::{AtomicU64, Ordering};
use std::sync::{Arc, Mutex as StdMutex};
use std::time::Duration;

use serde_json::{Value, json};
use tokio::io::{AsyncBufReadExt, AsyncWriteExt, BufReader};
use tokio::net::unix::pipe;
use tokio::process::{Child, Command};
use tokio::sync::{Mutex, mpsc, oneshot};

pub const NO_ANSWER: &str = "초 안에 답이 없습니다";
pub const DEFAULT_CHROME: &str = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome";

/// `Fresh` 는 `prefix` 로 시작하는 빈 임시 폴더를 만들고 끝나면 지운다. `Kept` 는 받은 폴더를 지우지 않고 이어 쓴다.
#[derive(Debug, Clone)]
pub enum Profile {
    Fresh { prefix: &'static str },
    Kept(PathBuf),
}

/// Chrome 을 어떻게 띄울지. `arguments` 는 도구가 정하는 옵션이고, 파이프와 프로필 폴더 옵션은 여기서 붙인다.
#[derive(Debug, Clone)]
pub struct Launch {
    pub chrome_path: String,
    pub profile: Profile,
    pub arguments: Vec<String>,
    pub call_timeout: Duration,
}

/// `Connection::call` 이 시간 초과로 끝났을 때의 오류인지. 이때 Chrome 은 멈춘 것으로 본다.
pub fn is_call_timeout(error: &str) -> bool {
    error.contains(NO_ANSWER)
}

#[derive(Debug)]
pub struct Event {
    pub method: String,
    pub params: Value,
    pub session_id: Option<String>,
}

type Pending = Arc<StdMutex<HashMap<u64, oneshot::Sender<Result<Value, String>>>>>;

fn lock_pending(
    pending: &Pending,
) -> std::sync::MutexGuard<'_, HashMap<u64, oneshot::Sender<Result<Value, String>>>> {
    pending
        .lock()
        .unwrap_or_else(std::sync::PoisonError::into_inner)
}

pub struct Connection {
    writer: Mutex<pipe::Sender>,
    pending: Pending,
    next_id: AtomicU64,
    timeout: Duration,
}

impl Connection {
    /// `session` 이 없으면 브라우저 자체에 보낸다.
    pub async fn call(
        &self,
        session: Option<&str>,
        method: &str,
        params: Value,
    ) -> Result<Value, String> {
        let id = self.next_id.fetch_add(1, Ordering::Relaxed);
        let mut message = json!({ "id": id, "method": method, "params": params });
        if let (Some(session), Some(fields)) = (session, message.as_object_mut()) {
            fields.insert("sessionId".to_owned(), json!(session));
        }
        let (reply_sender, reply) = oneshot::channel();
        lock_pending(&self.pending).insert(id, reply_sender);

        let mut bytes = serde_json::to_vec(&message).map_err(|error| error.to_string())?;
        bytes.push(0);
        let written = self.writer.lock().await.write_all(&bytes).await;
        if let Err(error) = written {
            lock_pending(&self.pending).remove(&id);
            return Err(format!("Chrome 에 보내지 못했습니다: {error}"));
        }

        let timeout = self.timeout;
        match tokio::time::timeout(timeout, reply).await {
            Ok(Ok(result)) => result.map_err(|error| format!("{method}: {error}")),
            Ok(Err(_)) => Err("Chrome 이 끝났습니다".to_owned()),
            Err(_) => {
                lock_pending(&self.pending).remove(&id);
                Err(format!("{method}: {}{NO_ANSWER}", timeout.as_secs()))
            }
        }
    }
}

pub struct Chrome {
    pub connection: Arc<Connection>,
    child: Child,
    profile_dir: PathBuf,
    removes_profile: bool,
}

impl Chrome {
    /// 헤드리스 Chrome 을 띄운다. 이벤트는 돌려주는 수신기로 온다.
    #[allow(unsafe_code)]
    pub async fn launch(
        options: Launch,
    ) -> Result<(Chrome, mpsc::UnboundedReceiver<Event>), String> {
        let chrome_path = options.chrome_path;
        let (profile_dir, removes_profile) = match options.profile {
            Profile::Fresh { prefix } => (
                fresh_profile_dir(prefix)
                    .map_err(|error| format!("프로필 폴더를 만들지 못했습니다: {error}"))?,
                true,
            ),
            Profile::Kept(dir) => (dir, false),
        };
        let remove_on_failure = |dir: &Path| {
            if removes_profile {
                let _ = std::fs::remove_dir_all(dir);
            }
        };

        let (to_chrome_read, to_chrome_write) =
            cloexec_pipe().map_err(|error| error.to_string())?;
        let (from_chrome_read, from_chrome_write) =
            cloexec_pipe().map_err(|error| error.to_string())?;

        let mut command = Command::new(&chrome_path);
        command
            .arg("--remote-debugging-pipe")
            .arg(format!("--user-data-dir={}", profile_dir.display()))
            .args(&options.arguments)
            .arg("about:blank")
            .stdin(Stdio::null())
            .stdout(Stdio::null())
            .stderr(Stdio::null())
            .kill_on_drop(true);
        let child_read = to_chrome_read.as_raw_fd();
        let child_write = from_chrome_write.as_raw_fd();
        // Safety: pre_exec 안에서는 async-signal-safe 함수(fcntl, dup2)만 부른다.
        unsafe {
            command.pre_exec(move || {
                // 먼저 높은 번호로 옮겨 두어야, 원래 번호가 3 이나 4 일 때 서로 덮어쓰지 않는다.
                let read = libc::fcntl(child_read, libc::F_DUPFD_CLOEXEC, 10);
                let write = libc::fcntl(child_write, libc::F_DUPFD_CLOEXEC, 10);
                if read < 0 || write < 0 {
                    return Err(io::Error::last_os_error());
                }
                // dup2 로 만든 3 과 4 는 close-on-exec 가 꺼져 Chrome 에 넘어간다.
                if libc::dup2(read, 3) < 0 || libc::dup2(write, 4) < 0 {
                    return Err(io::Error::last_os_error());
                }
                Ok(())
            });
        }
        let child = match command.spawn() {
            Ok(child) => child,
            Err(error) => {
                remove_on_failure(&profile_dir);
                return Err(format!(
                    "Chrome 을 띄우지 못했습니다({chrome_path}): {error}"
                ));
            }
        };
        drop(to_chrome_read);
        drop(from_chrome_write);

        let writer =
            pipe::Sender::from_owned_fd(to_chrome_write).map_err(|error| error.to_string())?;
        let reader =
            pipe::Receiver::from_owned_fd(from_chrome_read).map_err(|error| error.to_string())?;

        let pending: Pending = Arc::default();
        let (event_sender, events) = mpsc::unbounded_channel();
        tokio::spawn(read_messages(reader, pending.clone(), event_sender));

        let connection = Arc::new(Connection {
            writer: Mutex::new(writer),
            pending,
            next_id: AtomicU64::new(1),
            timeout: options.call_timeout,
        });
        let chrome = Chrome {
            connection,
            child,
            profile_dir,
            removes_profile,
        };
        // 첫 명령이 답하면 Chrome 이 파이프를 읽고 있는 것이다.
        chrome
            .connection
            .call(None, "Browser.getVersion", json!({}))
            .await?;
        Ok((chrome, events))
    }

    /// Chrome 을 끝내고, 빈 프로필이었으면 지운다. 쿠키와 저장소가 다음 세션으로 넘어가지 않는다.
    pub async fn close(mut self) {
        let _ = tokio::time::timeout(
            Duration::from_secs(3),
            self.connection.call(None, "Browser.close", json!({})),
        )
        .await;
        if tokio::time::timeout(Duration::from_secs(3), self.child.wait())
            .await
            .is_err()
        {
            let _ = self.child.kill().await;
        }
        self.remove_fresh_profile();
    }

    fn remove_fresh_profile(&self) {
        if self.removes_profile {
            let _ = std::fs::remove_dir_all(&self.profile_dir);
        }
    }
}

impl Drop for Chrome {
    fn drop(&mut self) {
        // close 를 거치지 않고 버려진 경우. kill_on_drop 이 프로세스를 끝낸다.
        self.remove_fresh_profile();
    }
}

static PROFILE_SEQUENCE: AtomicU64 = AtomicU64::new(0);

fn fresh_profile_dir(prefix: &str) -> io::Result<PathBuf> {
    let nanos = std::time::SystemTime::now()
        .duration_since(std::time::UNIX_EPOCH)
        .map(|elapsed| elapsed.as_nanos())
        .unwrap_or_default();
    // 시계가 마이크로초 단위라 같은 순간에 뜬 두 호출이 같은 폴더를 쓰면, 둘째 Chrome 은 첫째에 붙으려다 끝나 버린다.
    let sequence = PROFILE_SEQUENCE.fetch_add(1, Ordering::Relaxed);
    let dir =
        std::env::temp_dir().join(format!("{prefix}{}-{nanos}-{sequence}", std::process::id()));
    std::fs::create_dir_all(&dir)?;
    Ok(dir)
}

#[allow(unsafe_code)]
fn cloexec_pipe() -> io::Result<(OwnedFd, OwnedFd)> {
    let mut fds = [0; 2];
    // Safety: fds 는 정수 두 개를 담을 배열이다.
    if unsafe { libc::pipe(fds.as_mut_ptr()) } < 0 {
        return Err(io::Error::last_os_error());
    }
    // Safety: pipe 가 방금 연 두 fd 의 주인은 이 함수뿐이다.
    let (read, write) = unsafe { (OwnedFd::from_raw_fd(fds[0]), OwnedFd::from_raw_fd(fds[1])) };
    for fd in [&read, &write] {
        // Safety: 살아 있는 fd 에 close-on-exec 를 켤 뿐이다.
        if unsafe { libc::fcntl(fd.as_raw_fd(), libc::F_SETFD, libc::FD_CLOEXEC) } < 0 {
            return Err(io::Error::last_os_error());
        }
    }
    Ok((read, write))
}

async fn read_messages(
    reader: pipe::Receiver,
    pending: Pending,
    events: mpsc::UnboundedSender<Event>,
) {
    let mut reader = BufReader::new(reader);
    let mut buffer = Vec::new();
    loop {
        buffer.clear();
        match reader.read_until(0, &mut buffer).await {
            Ok(0) | Err(_) => break,
            Ok(_) => {}
        }
        if buffer.last() == Some(&0) {
            buffer.pop();
        }
        let Ok(message) = serde_json::from_slice::<Value>(&buffer) else {
            continue;
        };
        if let Some(id) = message.get("id").and_then(Value::as_u64) {
            let Some(reply) = lock_pending(&pending).remove(&id) else {
                continue;
            };
            let result = match message.get("error") {
                Some(error) => Err(error
                    .get("message")
                    .and_then(Value::as_str)
                    .unwrap_or("알 수 없는 오류")
                    .to_owned()),
                None => Ok(message.get("result").cloned().unwrap_or(Value::Null)),
            };
            let _ = reply.send(result);
        } else if let Some(method) = message.get("method").and_then(Value::as_str) {
            let event = Event {
                method: method.to_owned(),
                params: message.get("params").cloned().unwrap_or(Value::Null),
                session_id: message
                    .get("sessionId")
                    .and_then(Value::as_str)
                    .map(str::to_owned),
            };
            if events.send(event).is_err() {
                break;
            }
        }
    }
    // 끝난 Chrome 을 기다리는 호출들을 풀어 준다.
    lock_pending(&pending).clear();
}

#[cfg(test)]
mod tests;
