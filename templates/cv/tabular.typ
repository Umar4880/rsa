#let data = json(sys.inputs.at("data_file", default: "data.json"))
#let personal = data.personal
#let accent = rgb("#2B4C7E")
#let muted = rgb("#4A5568")

#set page(
  paper: "a4",
  margin: (x: 15mm, y: 14mm),
  footer: context [
    #set text(size: 8pt, fill: muted)
    #personal.full_name — Curriculum Vitae
    #h(1fr)
    Page #counter(page).display() of #counter(page).final().at(0)
  ],
)

#set text(font: ("Calibri", "Liberation Sans", "DejaVu Sans", "Arial"), size: 9.5pt, fill: rgb("#111827"))
#set par(leading: 0.50em, spacing: 0.42em)
#show heading: set block(sticky: true)

#let sec(title) = block(sticky: true, above: 8pt, below: 4pt)[
  #text(size: 10pt, weight: "bold", fill: accent)[#upper(title)]
  #v(-4pt)
  #line(length: 100%, stroke: 0.6pt + rgb("#CBD5E0"))
]

#let row(left, right) = block(breakable: false, below: 5pt)[
  #grid(
    columns: (23%, 1fr),
    column-gutter: 10pt,
    [#text(size: 8.8pt, fill: muted)[#left]],
    [#right],
  )
]

#text(size: 16pt, weight: "bold", fill: accent)[#personal.full_name]
#if personal.at("headline", default: "") != "" [
  \ #text(size: 9.8pt, fill: muted)[#personal.headline]
]
#let contact_line = (
  personal.at("email", default: ""),
  personal.at("phone", default: ""),
  personal.at("location", default: ""),
  personal.at("nationality", default: ""),
).filter(x => x != "").join("  |  ")
\ #text(size: 8.5pt, fill: muted)[#contact_line]

#if data.at("summary", default: "") != "" [
  #sec("Profile")
  #data.summary
]

#if data.at("education", default: ()).len() > 0 [
  #sec("Education")
  #for edu in data.education [
    #row(edu.start_date + " - " + edu.end_date, [
      *#edu.degree* — #edu.institution#if edu.at("location", default: "") != "" [, #edu.location]
      #if edu.at("gpa", default: "") != "" [ | GPA: #edu.gpa ]
      #if edu.at("thesis", default: "") != "" [ \ Thesis: #edu.thesis ]
      #for hl in edu.at("highlights", default: ()) [ \ - #hl ]
    ])
  ]
]

#if data.at("research_experience", default: ()).len() > 0 [
  #sec("Research Experience")
  #for item in data.research_experience [
    #row(item.start_date + " - " + item.end_date, [
      *#item.role* — #item.institution
      #for b in item.bullets [ \ - #b ]
    ])
  ]
]

#if data.at("work_experience", default: ()).len() > 0 [
  #sec("Professional Experience")
  #for item in data.work_experience [
    #row(item.start_date + " - " + item.end_date, [
      *#item.role* — #item.organization
      #for b in item.bullets [ \ - #b ]
    ])
  ]
]

#if data.at("publications", default: ()).len() > 0 [
  #sec("Publications")
  #for pub in data.publications [
    #row(str(pub.year), [#pub.citation (#pub.status)])
  ]
]

#if data.at("projects", default: ()).len() > 0 [
  #sec("Projects")
  #for proj in data.projects [
    #row(proj.date, [
      *#proj.name*#if proj.at("context", default: "") != "" [ (#proj.context)]
      #for b in proj.bullets [ \ - #b ]
    ])
  ]
]

#if data.at("skills", default: ()).len() > 0 [
  #sec("Skills")
  #for grp in data.skills [
    #row(grp.category, [#grp.items.join(", ")])
  ]
]

#if data.at("languages", default: ()).len() > 0 [
  #sec("Languages")
  #for l in data.languages [
    #row(l.language, [#l.cefr_level#if l.at("certificate", default: "") != "" [ (#l.certificate #l.at("score", default: ""))]])
  ]
]

#if data.at("honors_awards", default: ()).len() > 0 [
  #sec("Awards")
  #for aw in data.honors_awards [
    #row(aw.date, [*#aw.title*#if aw.at("issuer", default: "") != "" [, #aw.issuer]])
  ]
]
