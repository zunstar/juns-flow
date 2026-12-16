# JUNS Flow

## 공통 브라우저 연결

JUNS Browser가 Chrome 연결을 담당합니다. 영상과 음악 제작 앱은 별도 확장을 설치하거나 등록하지 않습니다. 처음 한 번만 사용하는 AI 앱에 맞는 명령을 실행하세요. 파일 경로는 실제 로컬 배포 파일 위치로 바꿉니다.

```sh
codex mcp add juns-browser -- npx -y --package="/path/zunstar-browser-0.1.0-alpha.2.tgz" juns-browser
claude mcp add --scope user juns-browser -- npx -y --package="/path/zunstar-browser-0.1.0-alpha.2.tgz" juns-browser
```

앱을 다시 시작한 뒤 Chrome의 chrome://extensions에서 개발자 모드를 켜고 압축해제된 확장 프로그램 로드로 홈 폴더의 `.juns-browser/runtime/packages/extension`을 선택합니다. 사용하려는 HTTPS 탭에서 JUNS Browser 아이콘을 눌러 ON을 확인합니다. 같은 제품의 탭은 하나만 승인하세요. 아이콘을 다시 누르거나 주소가 바뀌면 해제됩니다. 기존 개별 확장은 자동 이전하지 않습니다. AI 앱에 JUNS Browser가 연결돼 있어도 Chrome 탭 승인은 별도입니다.
