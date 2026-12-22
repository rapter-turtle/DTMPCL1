# Dynamic Tube-Based Model Predictive Control With an Online-Optimized L1 Compensation Bandwidth

*International Journal of Robust and Nonlinear Control*(Wiley) 투고 원고입니다. Wiley의 2단 조판 클래스 `USG.cls`를 쓰며, GitHub Actions와 Overleaf에서 그대로 빌드됩니다.

`main.tex` 위쪽의 스위치로 두 가지 모양을 고릅니다.

| 설정 | 모양 |
|---|---|
| `\submissiontrue` (기본값) | 투고 규정에 맞춘 원고, 15쪽. 규정의 참고문헌 형식을 쓰고, 그림 설명 목록과 표를 참고문헌 뒤에 둡니다. |
| `\submissionfalse` | 최근 게재 논문과 같은 모양, 13쪽. 표가 본문 안에 있습니다. |

> 이 저장소는 공개 상태입니다. 원고는 아직 게재 전이며, `USG.cls`와 Wiley 로고는 Wiley의 파일("All rights reserved")입니다.

## 투고 전에 끝낼 일

`main.tex`와 `novelty.tex`에서 `\todo`를 검색하면 모두 찾을 수 있습니다. PDF에는 빨간 대괄호로 표시됩니다.

**저자가 결정할 내용**

- [ ] **6.4절 끝:** 4.2 rad/s로 고정한 컷오프도 30회를 모두 통과하고, 보상 노력이 제안 기법과 거의 같습니다(16.07 대 16.05). 이 비교를 본문에 넣을지, 아니면 설계를 바꿔 차이를 벌릴지 정해야 합니다. 두 경우의 문장과 수치가 바로 아래 주석에 있습니다.
- [ ] **6.5절 끝:** 고정 컷오프를 스위칭 마진 없이 인증하면 필요한 값이 7.1에서 4.0 rad/s로 내려갑니다.
- [ ] **신규성 문장(서론, `novelty.tex`):** 가장 가까운 두 논문 [Qin 외(IEEE TVT 2026)](https://doi.org/10.1109/TVT.2026.3734587)와 [Xu 외(Ocean Engineering 2026)](https://doi.org/10.1016/j.oceaneng.2026.128145)는 초록만 확인했습니다. 전문을 읽고 문장을 확정하세요.

**저자가 채울 내용**

- [ ] `novelty.tex`: 저널이 필수로 요구하는 파일의 초안입니다. 이전 쿼드로터 원고의 상태(게재, 심사 중, 미발표)를 밝히고 내용을 확인하세요.
- [ ] ORCID(저널 필수): `\author` 바로 위 주석에 형식이 있습니다.
- [ ] 연구비: `\fundingInfo`와 Funding 절, 두 곳입니다.
- [ ] Author Contributions(CRediT 역할)
- [ ] Acknowledgments: 생성형 AI 사용 고지 예문이 주석으로 있습니다.
- [ ] Conflicts of Interest 확인
- [ ] Data Availability Statement: 공개 저장소 이름과 URL 또는 DOI(저널 필수)
- [ ] 연구를 수행한 기관과 현재 소속이 다른 저자가 있으면 `\contributed`에 현재 주소 추가

## 컴파일

```
latexmk              # pdfLaTeX로 main.pdf와 novelty.pdf 생성
latexmk -pdfxe       # XeLaTeX로 생성 (Wiley 권장)
latexmk -C           # 생성된 파일 삭제
```

TeX Live 2026에서 두 엔진 모두 확인했습니다. 로그에 남는 `Overfull` 경고 13개(`while \output is active`)는 클래스의 머리글과 바닥글에서 나오며, 결과물에는 영향이 없습니다.

## 수정한 내용을 GitHub에 올리기

```
git pull                            # 작업을 시작하기 전에
git add .
git commit -m "Revise Section 6"
git push
```

다른 컴퓨터에서는 `git clone https://github.com/rapter-turtle/DTMPCL1.git`으로 먼저 내려받습니다.

`main`에 푸시할 때마다 `.github/workflows/latex.yml`이 두 PDF를 만듭니다. 저장소의 **Actions** 탭에서 해당 실행을 열고 `manuscript`를 내려받으면 됩니다.

## Overleaf와 연결하기

1. Overleaf에서 **New project → Import from GitHub**를 누르고 이 저장소를 고릅니다.
2. 컴파일러는 pdfLaTeX, 메인 문서는 `main.tex`입니다.
3. 이후에는 Overleaf의 GitHub 메뉴에서 직접 pull과 push를 합니다. 자동으로 동기화되지 않습니다.

- GitHub 동기화는 Overleaf 유료 기능입니다. 무료 계정에서는 저장소를 ZIP으로 받아 **New project → Upload project**로 올립니다.
- 이미 있는 Overleaf 프로젝트를 이 저장소에 연결할 수는 없습니다. 반드시 1번처럼 새로 가져와야 합니다.

## 파일 구성

| 경로 | 내용 |
|---|---|
| `main.tex`, `references.bib` | 원고와 참고문헌 |
| `novelty.tex` | novelty 파일 초안 |
| `figures/*.pdf` | 본문 그림 |
| `figures/eps/` | 업로드용 EPS. 본문 그림과 내용이 같습니다. |
| `figures/src/` | 그림 원본, 그림 데이터, 시뮬레이션 코드(Python) |
| `ijrnc-layout.sty` | 게재 논문에서 잰 간격, 캡션 모양, 알고리즘 글꼴을 맞추는 선택 파일. `main.tex`에서 `\usepackage{ijrnc-layout}` 한 줄을 지우면 클래스 기본 모양으로 돌아갑니다. |
| `ijrnc-submission.sty` | `\submissiontrue`일 때의 배치(인용 형식, 짧은 제목, 그림 설명 목록, 표 위치) |
| `WileyNJD-VANCOUVER.bst`, `wileyNJD-Chicago.bst` | 새로 쓴 참고문헌 스타일. 앞의 것은 투고 규정, 뒤의 것은 게재 논문의 형식입니다. 클래스가 이 이름으로 불러오므로 파일 이름을 바꾸면 안 됩니다. |
| `USG.cls`, `NJDnatbib.sty`, `algorithm.sty`, `algorithmicx.sty`, `amssymb.sty`, `lettersp.sty`, `images/` | Wiley 템플릿 파일(수정하지 않음) |
| `latexmkrc`, `.github/` | 빌드 설정 |

첫 페이지의 OPEN ACCESS 표시는 클래스가 항상 출력하며, 출판 방식 선택과는 관계가 없습니다.

## 그림과 수치 재현

`figures/src/dtmpc.py`는 MATLAB 코드를 Python으로 옮긴 것이며, QP는 PIQP로 풉니다. 표 2의 비용과 통과율은 MATLAB 결과와 일치합니다. 6.6절의 계산 시간은 MATLAB에서 잰 값이라 여기서 재현되지 않습니다.

```
cd figures/src
pip install -r requirements.txt
python make_figures.py       # data/*.csv로 그림 2-5를 다시 그리고 EPS도 저장
python export_data.py        # 시뮬레이션을 다시 돌려 data/*.csv를 갱신
python monte_carlo.py        # 표 2와 추가 설계 두 가지
python check_stability.py    # Theorem 2의 비용 감소 부등식 확인
pdflatex architecture.tex    # 그림 1 (PDF를 figures/로 옮긴 뒤 make_figures.py를 실행하면 EPS도 갱신)
```

그림 1의 EPS 변환에는 Poppler의 `pdftops`가 필요합니다.

6.5절에서 고정 컷오프를 마진 없이 비교하기로 하면, `make_figures.py`의 `CONSTANT_CUTOFF_CURVE`를 `True`로 바꿔 그림 5에 곡선을 추가할 수 있습니다.

## 투고하기

투고처는 [Wiley Research Exchange](https://authors.wiley.com/journal/RNC)입니다. `\submissiontrue` 상태로 컴파일하고 커밋한 뒤 보조 파일을 묶습니다.

```
git archive --format=zip --add-file=main.bbl -o supplementary.zip HEAD references.bib "*.cls" "*.sty" "*.bst" images "figures/*.pdf"
```

| 올릴 파일 | 파일 종류 |
|---|---|
| `main.tex` | Main Document – LaTeX .tex File |
| `main.pdf` | Main Document – LaTeX PDF (심사용) |
| `supplementary.zip` | LaTeX Supplementary File |
| `figures/eps/Park_Figure1.eps` – `Park_Figure5.eps` | 그림 |
| `novelty.pdf` | novelty 파일 |

올리기 전에 확인할 것:

- [ ] `\todo`가 하나도 남지 않았는지 확인
- [ ] 새로 나온 유사 논문이 있는지 마지막으로 검색
- [ ] 코드와 데이터를 공개 저장소에 올리고 Data Availability Statement에 링크 기입. 대상은 MATLAB 코드와 `figures/src/`입니다.
- [ ] [Wiley의 AI 사용 지침](https://www.wiley.com/en-us/publishing/article/ai-guidelines)에 따라 사용 도구와 범위를 고지
- [ ] 투고 화면에 입력할 정보 준비: 짧은 제목(70자 이하, `Bandwidth-Optimized Dynamic Tube MPC`), 연구비 번호, 교정을 볼 저자의 주소·이메일·전화·팩스

수정본 단계에서는 표도 별도 파일로 내야 합니다. 게재료는 없으며, 최종 조판은 Wiley가 다시 합니다.

규정이 바뀌었는지는 [투고 규정](https://onlinelibrary.wiley.com/page/journal/10991239/homepage/forauthors.html)에서 확인하세요. 이 저장소는 2026년 12월 규정에 맞췄습니다. 주요 한도는 초록 250단어(현재 203), 키워드 6개(현재 5), 짧은 제목 40자 미만(현재 36)입니다.
