#let data = json(sys.inputs.at("data_file", default: "data.json"))
#let accent = rgb("#1B365D")
#let muted = rgb("#4A5568")

#set page(
  paper: "a4",
  margin: (x: 22mm, y: 20mm),
  header: context [
    #set text(size: 8.5pt, fill: muted)
    #data.program_name
    #h(1fr)
    #data.doc_label
  ],
  footer: context [
    #set text(size: 8.5pt, fill: muted)
    #if data.at("applicant_name", default: "") != "" [#data.applicant_name]
    #h(1fr)
    Word Count: #data.word_count  |  Page #counter(page).display() of #counter(page).final().at(0)
  ],
)

#set text(font: ("Libertinus Serif", "Georgia", "Times New Roman", "Liberation Serif"), size: 11pt, fill: rgb("#1A202C"))
#set par(leading: 0.65em, spacing: 0.85em, justify: true)
#show heading: set block(sticky: true)

#block(below: 12pt)[
  #text(size: 15pt, weight: "bold", fill: accent)[#data.title]
  #if data.at("applicant_name", default: "") != "" [
    \ #text(size: 9.5pt, fill: muted)[Applicant: #data.applicant_name  |  Program: #data.program_name]
  ]
  #v(2pt)
  #line(length: 100%, stroke: 0.8pt + accent)
]

#for blk in data.blocks [
  #if blk.kind == "heading" [
    #block(sticky: true, above: 10pt, below: 4pt)[
      #text(size: 11.5pt, weight: "bold", fill: accent)[#blk.text]
    ]
  ] else if blk.kind == "subheading" [
    #block(sticky: true, above: 8pt, below: 3pt)[
      #text(size: 10.8pt, weight: "bold", fill: rgb("#2D3748"))[#blk.text]
    ]
  ] else if blk.kind == "bullet" [
    - #blk.text
  ] else [
    #blk.text
  ]
]
