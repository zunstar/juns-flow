# Google Flow 탭 연결

1. [JUNS Browser 설치 안내](https://github.com/zunstar/juns-browser#한국어)를 따라 Chrome 확장과 MCP 서버를 연결하세요. Flow Music과 같은 연결을 사용합니다.
2. 작업할 Google Flow 탭마다 강아지 아이콘을 누르세요. 기존 Google Labs의 Flow 경로와 `https://flow.google.com`을 지원합니다.
3. `flow_tabs()`로 번호를 확인한 뒤 `flow_inspect(tab=7)`처럼 요청하세요. 숫자 7은 예시입니다. 승인한 Flow 탭이 하나면 번호를 생략할 수 있습니다.
4. 입력과 클릭에도 같은 `tab` 번호와 해당 탭의 최신 `snapshot`을 사용하세요. 탭을 새로고침하거나 이동하면 다시 승인하세요.

탭을 여러 개 열어도 생성 간격과 크레딧 승인 범위는 유지하세요. 제출 결과가 불명확하면 다시 누르지 말고 결과를 먼저 확인하세요.
