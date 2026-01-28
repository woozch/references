# BibTeX 참고문헌 관리 유틸리티

이 저장소는 topic 단위 BibTeX 파일을 번들로 결합하고, 중복 제거 후 CSL 기반 포맷(예: MLA)으로 변환하는 파일 기반 워크플로우입니다.
Google Scholar BibTeX 복사/붙여넣기와 재현성 있는 출력에 최적화되어 있습니다.

## 구조

```
bib/
  topics/      # 수동 편집 BibTeX
  bundles/     # 자동 생성 BibTeX
scripts/
  bundle_bib.py
  bib2format.py
bundle.yaml
modern-language-association.csl
```

## 번들 생성 (topic → bundle BibTeX)

`bundle.yaml`에 번들 구성을 정의합니다.

```yaml
bundles:
  example_bundle:
    topics:
      - biomedical/drug_discovery_review
      - language_models/scientific_research
```

실행:

```bash
python3 scripts/bundle_bib.py --config bundle.yaml
```

## 포맷 변환 (bundle BibTeX → Markdown/DOCX)

```bash
python3 scripts/bib2format.py \
  --bib bib/bundles/example_bundle.bib \
  --to md \
  --out bib/bundles/example_bundle.md \
  --title "References"
```

DOCX 출력은 `--to docx`와 `.docx` 확장자를 사용하면 됩니다.

## Dedup 규칙 요약

- DOI → arXiv ID → (title+year+first author) 순으로 fingerprint 생성
- 동일 fingerprint는 더 풍부한 메타데이터 우선
- 동률이면 bundle 내 topic 순서가 빠른 항목 우선
- BibTeX ID는 변경하지 않음

## MLA 스타일 파일 다운로드

아래 명령어로 MLA 스타일(.csl) 파일을 다운로드할 수 있습니다. (Python SSL이 아닌 curl 사용 권장)

```bash
curl -L -o modern-language-association.csl \
https://raw.githubusercontent.com/citation-style-language/styles/master/modern-language-association.csl
```

## 요구 사항

- Python 3.11+
- pandoc (PATH에 필요)

의존성 설치:

```bash
python3 -m pip install -r requirements.txt
```

## 테스트

```bash
python3 -m pytest -q
```