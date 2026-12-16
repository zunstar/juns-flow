use std::collections::HashSet;

use super::*;

#[test]
fn browsers_started_at_the_same_moment_get_their_own_profile_folders() {
    let handles: Vec<_> = (0..16)
        .map(|_| {
            std::thread::spawn(|| {
                (0..200)
                    .map(|_| fresh_profile_dir("chrome-pipe-test-").unwrap())
                    .collect::<Vec<_>>()
            })
        })
        .collect();
    let dirs: Vec<_> = handles
        .into_iter()
        .flat_map(|handle| handle.join().unwrap())
        .collect();
    let unique: HashSet<_> = dirs.iter().cloned().collect();
    for dir in &unique {
        let _ = std::fs::remove_dir_all(dir);
    }
    assert_eq!(unique.len(), dirs.len());
}

#[test]
fn a_timeout_error_is_recognised_by_its_fixed_words() {
    assert!(is_call_timeout(&format!("Page.navigate: 30{NO_ANSWER}")));
    assert!(!is_call_timeout("Chrome 이 끝났습니다"));
}
