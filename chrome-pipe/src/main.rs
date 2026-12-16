use juns_flow_pipe::{Chrome, Launch, Profile, DEFAULT_CHROME};
use std::time::Duration;

fn main() -> Result<(), String> {
    let url = std::env::args().nth(1).ok_or("Expected local MP4")?;
    if !url.starts_with("file:///") || !url.ends_with(".mp4") {
        return Err("Expected local MP4".into());
    }
    tokio::runtime::Builder::new_current_thread().enable_all().build()
        .map_err(|e| e.to_string())?.block_on(async {
            let (chrome, _events) = Chrome::launch(Launch {
                chrome_path: std::env::var("JUNS_FLOW_CHROME").unwrap_or_else(|_| DEFAULT_CHROME.into()),
                profile: Profile::Fresh { prefix: "juns-flow-preview" },
                arguments: vec!["--no-first-run".into(), "--no-default-browser-check".into(), url],
                call_timeout: Duration::from_secs(10),
            }).await?;
            tokio::time::sleep(Duration::from_secs(60)).await;
            chrome.close().await;
            Ok(())
        })
}
