#set page(paper: "a4", margin: (x: 18mm, y: 15mm), numbering: "1")
#set text(font: "SNU Edge", size: 11pt, fill: rgb("183143"), top-edge: 0.95em, bottom-edge: -0.3em)
#set par(leading: 0.6em)

#let blue = rgb("315e82")
#let styles = (
  ("Thin", 100), ("Light", 300), ("Regular", 400), ("Medium", 500),
  ("SemiBold", 600), ("Bold", 700), ("ExtraBold", 800), ("Black", 900),
)
#let sample = "서울대학교 Research 2026 / RNA 128개"
#let line(body) = block(above: 0pt, below: 0pt, body)

#text(size: 24pt)[SNU Edge 0.6.4]
#v(3mm)
한글 advance 865 · 기본 숫자 고정폭 528 · 줄 메트릭 900 / −300 / 0
#v(6mm)
#for family in ("Apple SD Gothic Neo", "SNU Edge") [
  #text(size: 10pt, fill: blue)[#family · Regular]
  #v(1mm)
  #text(font: family, size: 21pt)[#sample]
  #v(4mm)
]
#text(size: 9pt, fill: blue)[Regular의 윤곽·전진폭은 승인한 Mac 1.003 시험판과 동일합니다.]
#v(4mm)
#line(text(size: 10pt, fill: blue)[SNU Edge 기본 고정폭])
#v(2pt)
#line(text(size: 23pt)[0123456789  111111  888888])
#v(3mm)
#line(text(size: 10pt, fill: blue)[SNU Edge 비례폭 옵션])
#v(2pt)
#line(text(size: 23pt, number-width: "proportional")[0123456789  111111  888888])
#v(6mm)
#line(text(size: 15pt)[12pt 본문 · 일부 단어 교체])
#v(3mm)
#set text(font: "Apple SD Gothic Neo", size: 12pt)
서울대학교 연구 노트에는 #text(font: "SNU Edge")[RNA sequencing]과 같은 영문 용어가
자주 나타납니다. #text(font: "SNU Edge")[연구 결과]를 정리할 때는 한글과 영문의 크기,
숫자의 폭, 단어 사이 공백을 함께 살펴봅니다. Figure 2에는 세포
#text(font: "SNU Edge")[128]개의 측정값을 표시하고, Table 1에는 평균과 표준편차를
정리합니다. #text(font: "SNU Edge")[서울대학교]의 연구와 교육을 함께 생각합니다.
#v(7mm)
#text(size: 9pt, fill: blue)[실제 OTF를 사용한 비교본입니다. Pages의 렌더링은 별도 확인이 필요합니다.]

#for italic in (false, true) [
  #pagebreak()
  #set text(font: "SNU Edge", size: 11pt)
  #text(size: 22pt)[SNU Edge · #if italic [Italic] else [Upright]]
  #v(2mm)
  #text(size: 10pt, fill: blue)[8개 굵기 · 같은 글자 크기 · 기본 숫자 고정폭]
  #v(5mm)
  #for (name, weight) in styles {
    block(height: 76pt, breakable: false, above: 0pt, below: 0pt)[
      #set par(leading: 0pt, spacing: 0pt)
      #line(text(size: 9pt, fill: blue)[#name])
      #v(4pt)
      #line(text(weight: weight, style: if italic { "italic" } else { "normal" }, size: 19pt)[#sample])
      #v(4pt)
      #line(text(weight: weight, style: if italic { "italic" } else { "normal" }, size: 13pt)[AV To Yo · 1,234.56 · 0123456789 · 한글과 English])
    ]
  }
]
