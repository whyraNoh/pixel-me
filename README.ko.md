# pixel-me

**읽을 수 있고, 비교할 수 있고, AI에게 넘길 수 있는 픽셀 아트.** pixel-me는 그림을 평범한 JSON으로 저장하는 브라우저 픽셀 아트 툴이에요. 픽셀 하나가 글자 하나이고, 팔레트가 글자를 색으로 바꿔요. 직접 그려도 되고, AI에게 JSON으로 주고 JSON으로 받아도 되고, 작은 파이썬 스크립트로 미리 볼 수도 있어요.

**바로 쓰기:** https://whyranoh.github.io/pixel-me/ · **사용 설명:** [한국어](https://whyranoh.github.io/pixel-me/guide/) · [English](https://whyranoh.github.io/pixel-me/guide/en.html) · [README English](README.md)

![레이어와 명암 도우미가 있는 스프라이트 편집 화면](guide/img/screens/sprite.png)

## 할 수 있는 것

- **AI와 함께 그리기**: 그림을 JSON으로 담은 프롬프트를 복사해서 채팅 AI에 보내고, 답을 그대로 붙여넣어요. [튜토리얼](https://whyranoh.github.io/pixel-me/guide/#s3)을 보세요.
- **갤러리**: 그림 앱처럼 폴더와 프로젝트로 정리해요. 작품을 폴더나 다른 작품 위로 끌어서 정리하고, 누르면 크게 보는 상세보기가 열려요. 작업은 브라우저에 저장되고, 다른 기기로 옮길 때는 전체 백업을 내보내요.
- **스프라이트**: 레이어와 애니메이션 프레임. 펜(굵기, 픽셀 퍼펙트, 알파 잠금, 디더), 지우개, 채우기, 스포이드, 선, 사각형, 원, 영역 선택(이동, 뒤집기), 좌우 대칭, 앞 프레임 비추기, FPS 재생, 레이어 잠금과 투명도(스프라이트와 맵 모두).
- **명암 도우미** (명암 넣기가 어려운 사람을 위해):
  - *명암 단계 만들기*: 색 하나로 어두운 단계와 밝은 단계를 만들어요. 그림자는 파랑·보라, 밝은 곳은 노랑 쪽으로 색조가 살짝 돌아가요.
  - *명암 붓*: 칠한 곳을 문지르면 한 단계 어둡게나 밝게 바뀌어요.
  - *자동 명암*: 빛 방향을 고르면 *입체* 모드는 공처럼 둥근 명암(반사광 포함)을, *가장자리* 모드는 테두리에 그림자와 밝은 테두리를 넣어요. 바로 미리 보면서 조절해요.
- **아이패드**: Apple Pencil, 두 손가락으로 확대·이동, 두 손가락 톡으로 되돌리기. 단축키 기능은 모두 버튼으로도 있어요.
- **팔레트 두 종류**: 그리는 팔레트(색 고르는 판, 프로젝트마다 여러 개)와 JSON 팔레트(글자 → 색). JSON 팔레트에는 **테마**가 있어서 낮/밤처럼 색만 통째로 바꿀 수 있어요.
- **팔레트 라이브러리**: 모든 프로젝트가 같이 써요. `.hex`(Lospec), `.gpl`(GIMP), `.pal`, Paint.NET `.txt`, `.json`, `.png`를 불러오고, `.hex`나 `.gpl`로 복사·저장해요. Endesga 32, Sweetie 16, PICO-8, Pastel Farm 28이 들어 있어요.
- **복사와 붙여넣기**: 스프라이트, 맵, 레이어, 픽셀. 프로젝트끼리도 돼요. 색은 hex로 옮겨요.
- **타일맵**: 타일 크기와 같은 스프라이트가 타일이 돼요. 맵 레이어에 찍기, 채우기, 사각형, 스포이드.
- **사진 픽셀화**: 사진의 원하는 영역을 잡으면 그 영역 비율대로 크기가 정해져서 늘어나지 않아요. 색은 자동으로 줄이거나 내 팔레트에 맞춰요.
- **AI 프롬프트 내보내기**: 같은 형식으로 답하라는 규칙과 함께 스프라이트를 짧은 JSON으로 복사해요. 답을 그대로 붙여넣으면 줄 길이가 틀린 곳과 모르는 글자를 알려줘요.
- **PNG**: 스프라이트 프레임 띠, 전체 시트, 맵 전체.

## 예시 그림

`examples/farm.json`은 무료 16×16 농장 세트예요. 바닥 타일, 울타리, 밀·양배추·가지 성장 4단계, 아이템, 소품, 양, 그리고 낮/노을 테마가 있는 농장 맵이 들어 있어요. 새 프로젝트로 가져오거나 [설명서](https://whyranoh.github.io/pixel-me/guide/)에서 보세요. `examples/fruits.json`과 `examples/field.json`은 에디터를 처음 열 때 들어 있는 예시예요.

![examples/farm.json의 농장 맵](guide/img/farm/farm_map.png)

## 내 컴퓨터에서 쓰기

저장소를 받아서 `index.html`을 열면 끝이에요. 빌드도, 서버도, 설치도 없어요.

```sh
git clone https://github.com/whyraNoh/pixel-me.git
```

### 명령줄 도구

`tools/pixeljson.py`(파이썬 3, 추가 설치 없음)로 브라우저 없이 미리 봐요.

```sh
python tools/pixeljson.py render examples/farm.json --scale 8 --grid    # 스프라이트와 타일맵마다 PNG
python tools/pixeljson.py check  answer.txt
python tools/pixeljson.py fromimg drawing.png --cell 32x32 --key "#ff00ff"
```

## 형식: pixel-json/1

| 키 | 뜻 |
|---|---|
| `palette` | 글자 하나 → 색 하나. `.`은 항상 투명 |
| `sprites.<이름>.rows` | 픽셀 한 줄이 문자열 하나, 모든 줄 길이가 같아요 |
| `sprites.<이름>.frames` | 애니메이션: `rows`의 목록 |
| `w`, `h`, `fps` | 크기, 재생 속도 |
| `layers` | `[{"name", "visible", "frames": [[rows], ...]}]`, 아래 레이어가 먼저. `rows`/`frames`에는 항상 합친 그림이 들어 있어서 레이어를 모르는 도구도 그대로 그려요 |
| `tint`, `gold` | `x`는 tint 색, `X`는 30% 어둡게. `gold: true`면 `o`를 뺀 모든 색이 금색으로 |
| `tilemaps.<이름>` | `{"tw", "th", "cols", "rows", "layers": [{"name", "data": [[스프라이트 이름 또는 null, ...], ...]}]}` |
| `themes`, `theme` | 팔레트 테마: 같은 글자, 다른 색. `palette`는 항상 지금 테마 |
| `drawPalettes`, `ramps` | 그리는 팔레트, 명암 단계(어두운 → 밝은) |

## 개발

```sh
python tools/build.py   # 예시 아트(examples/*.json)를 그리고 src/index.template.html로 index.html을 만들어요
python tools/test.py    # 헤드리스 Chrome이나 Edge로 브라우저 테스트 (화면 너비 두 가지)
```

## 라이선스와 출처

- 코드와 예시 아트: [MIT](LICENSE)
- [갈무리11](https://github.com/quiple/galmuri) 글꼴: 이민서(quiple), SIL 오픈 폰트 라이선스, `fonts/Galmuri-OFL.md`
- 기본 팔레트: Endesga 32 (ENDESGA), Sweetie 16 (GrafxKid), PICO-8 (Lexaloffle), [Lospec](https://lospec.com/palette-list)
- 예전 pixel-me(텍스트→픽셀, 이모지 도구)는 태그 `legacy-v1`에 남아 있어요.
