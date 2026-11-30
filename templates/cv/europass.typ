#let data = json(sys.inputs.at("data_file", default: "data.json"))
#let personal = data.personal
#let accent = rgb("#0E4D92")
#let muted = rgb("#4A5568")
#let sidebar_bg = rgb("#F4F7FA")

#set page(
  paper: "a4",
  margin: (x: 12mm, y: 12mm),
  footer: context [
    #set text(size: 8pt, fill: muted)
    #personal.full_name — Europass Curriculum Vitae
    #h(1fr)
    Page #counter(page).display() of #counter(page).final().at(0)
  ],
)

#set text(font: ("Calibri", "Liberation Sans", "DejaVu Sans", "Arial"), size: 9.5pt, fill: rgb("#1A202C"))
#set par(leading: 0.52em, spacing: 0.45em)
#show heading: set block(sticky: true)

#let section_title(title) = block(sticky: true, above: 8pt, below: 4pt)[
  #text(size: 10.5pt, weight: "bold", fill: accent, tracking: 0.5pt)[#upper(title)]
  #v(-4pt)
  #line(length: 100%, stroke: 0.8pt + accent)
]

#let contact_items = (
  if personal.at("email", default: "") != "" { "Email: " + personal.email } else { "" },
  if personal.at("phone", default: "") != "" { "Phone: " + personal.phone } else { "" },
  if personal.at("location", default: "") != "" { "Location: " + personal.location } else { "" },
  if personal.at("nationality", default: "") != "" { "Nationality: " + personal.nationality } else { "" },
  if personal.at("github", default: "") != "" { "GitHub: " + personal.github } else { "" },
  if personal.at("linkedin", default: "") != "" { "LinkedIn: " + personal.linkedin } else { "" },
  if personal.at("orcid", default: "") != "" { "ORCID: " + personal.orcid } else { "" },
).filter(x => x != "")

#block(width: 100%, fill: sidebar_bg, inset: 10pt, radius: 3pt, stroke: (left: 3pt + accent))[
  #text(size: 17pt, weight: "bold", fill: accent)[#personal.full_name]
  #if personal.at("headline", default: "") != "" [
    \ #text(size: 10pt, weight: "medium", fill: muted)[#personal.headline]
  ]
  #v(3pt)
  #text(size: 8.5pt, fill: rgb("#2D3748"))[#contact_items.join("  |  ")]
]

#v(4pt)

#if data.at("summary", default: "") != "" [
  #section_title("Personal Profile")
  #data.summary
]

#if data.at("education", default: ()).len() > 0 [
  #section_title("Education and Training")
  #for edu in data.education [
    #block(breakable: false, below: 6pt)[
      #grid(
        columns: (24%, 1fr),
        column-gutter: 10pt,
        [#text(size: 8.8pt, weight: "bold", fill: accent)[#edu.start_date - #edu.end_date]],
        [
          #text(weight: "bold")[#edu.degree]
          #if edu.at("gpa", default: "") != "" [ #text(fill: muted)[(#edu.gpa)] ]
          \ #text(style: "italic")[#edu.institution#if edu.at("location", default: "") != "" [, #edu.location]]
          #if edu.at("thesis", default: "") != "" [ \ #text(size: 9pt)[Thesis: #edu.thesis] ]
          #for hl in edu.at("highlights", default: ()) [
            \ - #hl
          ]
        ]
      )
    ]
  ]
]

#if data.at("research_experience", default: ()).len() > 0 [
  #section_title("Research Experience")
  #for item in data.research_experience [
    #block(breakable: false, below: 6pt)[
      #grid(
        columns: (24%, 1fr),
        column-gutter: 10pt,
        [#text(size: 8.8pt, weight: "bold", fill: accent)[#item.start_date - #item.end_date]],
        [
          #text(weight: "bold")[#item.role] — #item.institution
          #if item.at("lab", default: "") != "" [ (#item.lab)]
          #for b in item.bullets [
            \ - #b
          ]
        ]
      )
    ]
  ]
]

#if data.at("work_experience", default: ()).len() > 0 [
  #section_title("Work Experience")
  #for item in data.work_experience [
    #block(breakable: false, below: 6pt)[
      #grid(
        columns: (24%, 1fr),
        column-gutter: 10pt,
        [#text(size: 8.8pt, weight: "bold", fill: accent)[#item.start_date - #item.end_date]],
        [
          #text(weight: "bold")[#item.role] — #item.organization#if item.at("location", default: "") != "" [, #item.location]
          #for b in item.bullets [
            \ - #b
          ]
        ]
      )
    ]
  ]
]

#if data.at("projects", default: ()).len() > 0 [
  #section_title("Selected Projects")
  #for proj in data.projects [
    #block(breakable: false, below: 5pt)[
      #grid(
        columns: (24%, 1fr),
        column-gutter: 10pt,
        [#text(size: 8.8pt, weight: "bold", fill: accent)[#proj.date]],
        [
          #text(weight: "bold")[#proj.name]
          #if proj.at("context", default: "") != "" [ (#proj.context)]
          #for b in proj.bullets [
            \ - #b
          ]
        ]
      )
    ]
  ]
]

#if data.at("publications", default: ()).len() > 0 [
  #section_title("Publications & Manuscripts")
  #for pub in data.publications [
    #block(breakable: false, below: 4pt)[
      - #pub.citation #text(fill: muted, size: 8.5pt)[(#pub.status, #pub.year)]
    ]
  ]
]

#if data.at("languages", default: ()).len() > 0 or data.at("skills", default: ()).len() > 0 [
  #section_title("Language & Technical Skills")
  #if data.at("languages", default: ()).len() > 0 [
    #block(breakable: false, below: 4pt)[
      *Languages:*
      #data.languages.map(l => l.language + " (" + l.cefr_level + if l.at("certificate", default: "") != "" { ", " + l.certificate + " " + l.at("score", default: "") } else { "" } + ")").join(" | ")
    ]
  ]
  #for grp in data.at("skills", default: ()) [
    #block(breakable: false, below: 3pt)[
      *#grp.category:* #grp.items.join(", ")
    ]
  ]
]

#if data.at("honors_awards", default: ()).len() > 0 [
  #section_title("Honors & Awards")
  #for aw in data.honors_awards [
    #block(breakable: false, below: 3pt)[
      - *#aw.title*#if aw.at("issuer", default: "") != "" [, #aw.issuer] (#aw.date)#if aw.at("details", default: "") != "" [: #aw.details]
    ]
  ]
]
