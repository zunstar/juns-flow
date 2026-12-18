# JUNS Flow

[한국어](#한국어) · [English](#english)

## 한국어

[보안](SECURITY.md) · [기여 방법](CONTRIBUTING.md)

컴퓨터에 있는 MP4 클립에 자막과 소리를 넣어 세로 영상으로 만듭니다.

JUNS Browser 없이 로컬 영상을 편집할 수 있습니다. Google Flow를 조작할 때만 Browser를 연결하세요. `production_guide("producer")`에 12초 영상 예시가 있습니다. 새 Flow 주소를 사용할 때는 JUNS Browser 확장을 0.3.0 이상으로 업데이트하세요.

![막차 영상에서 뽑은 정류장, 달빛이 비친 강, 노을 진 하늘 장면과 한국어 자막](docs/screenshots/last-bus-ko.jpg)

*〈막차〉는 3초짜리 클립 세 개와 JUNS Flow Music의 리듬 스케치를 합친 9초 영상입니다. 위 장면은 720×1280 MP4에서 추출했습니다.*

### 알파 설치

아래 명령 중 사용하는 AI 앱에 맞는 한 줄만 실행하고 앱을 다시 시작하세요.

```sh
codex mcp add juns-flow -- npx -y @zunstar/flow@alpha
claude mcp add --scope user juns-flow -- npx -y @zunstar/flow@alpha
```

### 실행 환경

2026-12-16 기준 [macOS 27](https://support.apple.com/en-us/109033)과 [Windows 11 26H2](https://learn.microsoft.com/en-us/windows/release-health/windows11-release-information) 클라이언트(빌드 26300)에서 실행합니다. 같은 계열의 패치 번호는 제한하지 않습니다. 26H1은 별도 계열입니다. 버전을 확인할 수 없으면 실행을 중단합니다. 같은 빌드 계열의 시험판은 이 검사로 구분할 수 없습니다.

새로 설치할 때는 Node.js 26 LTS의 최신 패치를 권장합니다. 기존 22·24 LTS도 사용할 수 있습니다. npm 실행기는 별도 Python 3.15 환경을 준비합니다. Windows ARM64에서는 x64 에뮬레이션을 사용하므로 실제 동작 확인이 필요합니다. 소스 실행은 정식 Python 3.11~3.15를 지원합니다. 개인 환경의 기본 Node와 Python 설정은 바꾸지 않습니다.

배포 전 공식 지원표와 대조해 platform.mjs, juns_platform.py, 소스 설치 스크립트와 테스트를 함께 갱신합니다. 지원 계열은 패키지에 고정되며 실행 중 인터넷으로 바뀌지 않습니다. 의존성을 변경할 때는 npm audit과 uv audit --locked를 실행한 후 잠금 파일과 실제 설치 결과를 확인합니다.

*From idea to video. Just go with the flow.*

Google과 제휴하지 않은 독립 오픈소스 프로젝트입니다.

AI에게 장면을 설명하고, 내 컴퓨터에서 세로 영상을 편집하세요.
0.1 개발판은 로컬 MP4에 장면별 자막과 선택한 음성을 입힙니다.
개인 자료 수집 서버, API 키, Google 계정 없이 데모를 만들 수 있습니다.

[Chrome에서 Google Flow 연결하기](HANDS.md) · [제작 스킬](skills/juns-flow-producer/SKILL.md)

### 클론 없이 MCP 추가하기

개발판은 Node.js 26 LTS(기존 22·24 LTS도 지원)과 전달받은 tgz 한 개가 필요합니다. 로컬 파일을 쓰는 방법입니다.
아래 경로를 실제 파일의 절대 경로로 바꾸고 사용하는 앱의 한 줄만 실행하세요.
Windows에서는 C:/Downloads/zunstar-flow-0.3.0.tgz 같은 경로를 사용하세요.

```sh
claude mcp add --scope user juns-flow -- npx -y --package="/path/zunstar-flow-0.3.0.tgz" juns-flow
```

```sh
codex mcp add juns-flow -- npx -y --package="/path/zunstar-flow-0.3.0.tgz" juns-flow
```

등록 후 AI 앱을 다시 시작하세요. npx가 재실행할 때 필요하므로 tgz는 보관하세요.
최초 서버 시작 때 인터넷에서 uv, Python 3.15와 의존성을 내려받습니다. FFmpeg가 없으면 Python 패키지에 포함된 실행 파일을 씁니다.
초기 다운로드로 연결 시간이 초과되면 같은 npx 명령 끝에 doctor를 붙여 먼저 설치를 마치세요.

```sh
npx -y --package="/path/zunstar-flow-0.3.0.tgz" juns-flow doctor
```

Chrome 연결은 [JUNS Browser](HANDS.md)를 한 번 설치하면 됩니다.
영상은 ~/.juns-flow/projects에, 실행 환경과 스킬은 ~/.juns-flow/runtime에 둡니다.
이 방식은 전역 스킬 디렉터리를 수정하지 않습니다. AI에게 “juns-flow에서 production_guide로 producer를 읽고 작업해 줘”라고 요청하세요.
macOS용 Rust 미리보기는 개발자 설치 전용입니다. 완성된 파일은 기본 플레이어로 열 수 있습니다.

### 개발자용 소스 설치

Claude Code 또는 Codex 명령줄 도구와 uv, FFmpeg가 준비된 Mac 또는 Windows에서 저장소 폴더를 열고 한 줄을 실행하세요.

```sh
node init.mjs
```

설치 프로그램이 발견한 **모든 Claude Code와 Codex CLI에 사용자 범위로** juns-flow MCP와 제작 스킬 3개를 등록합니다.
프로젝트 폴더를 옮기면 등록한 경로가 달라지므로 설치 위치를 먼저 정하세요.
같은 이름으로 다른 경로가 등록돼 있거나 스킬 내용이 다르면 기존 파일을 유지하고 충돌을 알립니다.

1. 사용 중인 AI 앱을 다시 시작합니다.
2. Chrome 조작이 필요하면 JUNS Browser를 설치하세요.
3. 작업할 Google Flow 탭마다 JUNS Browser 아이콘을 누르세요. AI에게 “flow_tabs로 승인한 탭을 보여 줘”라고 요청한 뒤, 원하는 탭 번호로 화면 확인을 요청하세요.

Node.js 없이도 macOS에서 `./juns-flow setup`, Windows에서 `.\juns-flow.cmd setup`으로 같은 등록을 실행할 수 있습니다.
Windows는 실기 검증 전입니다.

<details>
<summary>uv 또는 FFmpeg가 없을 때</summary>

macOS Homebrew

```sh
brew install uv ffmpeg
```

Windows PowerShell

```powershell
winget install --id astral-sh.uv -e
winget install --id Gyan.FFmpeg -e
```

설치 후 터미널을 다시 열고 설치 명령을 실행하세요.

</details>

### 첫 영상 만들기

macOS에서는 `./juns-flow demo`, Windows에서는 `.\juns-flow.cmd demo`를 실행하세요.
이후 예제에서 Windows 사용자는 `./juns-flow` 대신 `.\juns-flow.cmd`를 쓰세요.

마지막 줄에 출력된 MP4를 여세요. 4초짜리 움직이는 테스트 패턴에
JUNS Flow! 자막과 종소리가 들어갑니다. 결과는 work/ 아래에 남습니다.
다시 실행하면 새 폴더를 만듭니다. 첫 설치에는 인터넷이 필요합니다.

두 OS에서 Chrome 미리보기는 기본으로 임시 프로필을 엽니다. 확인 후 창을 직접 닫으세요. macOS에서 60초 후 자동으로 닫으려면 선택 기능인 Rust 모듈을 빌드하세요.

```sh
brew install rust
./juns-flow setup --pipe
```

[JUNS Flow Pipe](chrome-pipe/src/lib.rs)는 별도 프로필로 Chrome을 실행하는 독립 Rust 라이브러리입니다.
Rust 빌드가 있으면 preview는 로컬 결과를 60초 동안 엽니다. 필요하면 재생을 누르세요.
기존 로그인 탭에는 연결하지 않습니다. Chrome 경로가 다르면 JUNS_FLOW_CHROME 환경변수에 실행 파일 경로를 지정하세요.

Windows에서는 별도 Rust 빌드 없이 미리보기 창을 열며 확인 후 직접 닫습니다.

### AI에게 요청하기

> juns-flow-producer 스킬로 내가 제공한 두 클립을 편집해 줘. 각 장면은 4초로 하고 첫 장면에는 질문을, 둘째에는 답을 넣어 줘.

등록 상태는 `codex mcp get juns-flow` 또는 `claude mcp get juns-flow`로 확인합니다.
스킬은 Codex의 ~/.agents/skills 및 Claude의 설정 폴더 아래 skills에 설치됩니다.
MCP는 표준 입출력을 사용합니다. 스킬과 MCP를 등록하지 않고 편집만 하려면 `uv sync --locked` 후 데모를 실행하세요.

| 호출 | 결과 |
|---|---|
| doctor() | 작업 경로와 설치된 도구를 보여 줍니다. |
| create_project(name, scenes) | 새 작업 폴더와 story.json을 만듭니다. |
| status(name) | 부족한 클립과 완성본 목록을 돌려줍니다. |
| render_video(name) | 고유 이름으로 MP4를 저장합니다. |
| preview(name, filename) | 선택한 완성본을 별도 Chrome에서 엽니다. |

### 내 영상으로 편집하기

work/coffee 폴더에 01.mp4와 02.mp4를 복사하고 아래 내용을 story.json으로 저장하세요.
파일명은 영문, 숫자, 밑줄, 하이픈을 사용합니다.

```json
[
  {"clip":"01.mp4","seconds":4,"caption":"커피 한 잔에\\n얼음은 몇 개?","prompt":"Close-up of a glass"},
  {"clip":"02.mp4","seconds":4,"caption":"하나씩 세어 볼까요?"}
]
```

`./juns-flow render coffee`를 실행하세요. 수정할 때는 story.json을 편집하고 다시 실행합니다.
한 편은 최대 40장면, 장면당 최대 60초입니다. 가로 영상은 중앙을 잘라 720×1280, 30fps로 맞춥니다.
짧은 클립은 반복하고 긴 클립은 자릅니다. 원래 소리는 제거합니다.
내레이션은 전체 길이의 voice.wav 하나로 넣으세요. 길면 잘리고 짧으면 끝에 무음이 붙습니다.
음성은 -14 LUFS를 목표로 보정합니다. 완전한 무음 파일은 빼세요.
자막 폭 오류가 나면 줄바꿈을 넣거나 문장을 줄이세요. 최대 세 줄입니다.
설치 진단은 `./juns-flow doctor`로 다시 볼 수 있습니다.

### 제작 범위

- [기획과 조립](skills/juns-flow-producer/SKILL.md)에서 자료 출처를 남기고 장면을 설계합니다.
- [Flow](skills/juns-flow-flow/SKILL.md)는 별도 설치한 [JUNS Browser](HANDS.md)로 Flow 탭을 연결하는 절차입니다.
  실제 Flow 연결은 아직 검증 전입니다. 직접 만든 MP4도 사용할 수 있습니다.
- [검수](skills/juns-flow-review/SKILL.md)에서 화면과 소리를 확인합니다.
- 음성 합성, 게시, 백업은 아직 포함하지 않습니다. 작업 폴더는 Git에서 제외됩니다.
  신뢰할 수 있는 로컬 미디어만 넣으세요.

### 기여하기

오류를 보고할 때 운영체제, 실패한 단계, 재현 가능한 최소 장면을 적어 주세요.
계정 정보와 개인 경로는 가려 주세요. 코드에는 MIT 라이선스를 적용합니다.
사용자가 가져온 미디어와 외부 도구는 각각의 사용 조건을 따릅니다.

### 독립 설치

이 패키지는 개인용 Capture 앱이나 기존 MCP 설정을 가져오지 않습니다. 패키지 이름은 `@zunstar/flow`이며 현재 로컬 배포용입니다. 브라우저 없이도 로컬 제작과 데모가 동작합니다.

---

## English

[한국어](#한국어) · [Security](SECURITY.md) · [Contributing](CONTRIBUTING.md)

Turn local MP4 clips into a vertical video with captions and audio. Google Flow is optional. This project is independent of Google.

Edit local clips independently. Only Chrome automation needs JUNS Browser. Use extension 0.3.0 or newer for the new Flow origin. See `production_guide("producer")` for a 12-second storyboard.

![Three captioned frames from Last Bus showing a bus stop, a moonlit river and a sunset](docs/screenshots/last-bus-en.jpg)

*Last Bus combines three 3-second clips with a rhythm sketch from JUNS Flow Music. These frames come from the rendered 9-second MP4 at 720 × 1280.*

### Alpha quick start

Requires macOS 27 or Windows 11 26H2 (build 26300). Windows desktop testing is pending. Use Node 26 LTS or an existing Node 22 or 24 LTS. The first run downloads a managed Python environment into your home directory. No repository clone is needed for the npm alpha.

```sh
npx -y @zunstar/flow@alpha doctor
```

Choose one client, then restart it.

```sh
codex mcp add juns-flow -- npx -y @zunstar/flow@alpha
claude mcp add --scope user juns-flow -- npx -y @zunstar/flow@alpha
```

For other local stdio clients, use command `npx` and arguments `["-y", "@zunstar/flow@alpha"]`. If the alpha is not yet available, run `npm pack --ignore-scripts` in a source checkout and replace `npx -y @zunstar/flow@alpha` with `npx -y --package="/absolute/path/zunstar-flow-0.3.0.tgz" juns-flow`.

### Try a local demo

```sh
npx -y @zunstar/flow@alpha demo
```

The demo renders a four-second MP4. Start with `production_guide` and `create_project`. Projects stay in `~/.juns-flow/projects`. Keep a backup before removing your runtime.

### Optional browser access

Install [JUNS Browser](https://github.com/zunstar/juns-browser) once for both apps. Approve each target tab with the Chrome toolbar icon. Call `flow_tabs()` and pass the chosen `tab` to `flow_inspect`, `flow_fill` and `flow_click`. You can omit the ID when only one matching tab is approved. Click again to revoke. Local editing works without Chrome. Never share sensitive tabs. Your AI provider may receive tool results. Confirm credit usage before generating content.
