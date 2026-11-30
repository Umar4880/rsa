#let data = json(sys.inputs.at("data_file", default: "data.json"))
#let personal = data.personal
#let ink = rgb("#1A202C")
#let accent = rgb("#1B365D")
#let muted = rgb("#4A5568")

#set page(
  paper: "a4",
  margin: (x: 15mm, y: 14mm),
  footer: context [
    #set text(size: 8pt, fill: muted)
    #personal.full_name — Academic Curriculum Vitae
    #h(1fr)
    Page #counter(page).display() of #counter(page).final().at(0)
  ],
)

#set text(font: ("Libertinus Serif", "Georgia", "Times New Roman", "Liberation Serif"), size: 10pt, fill: ink)
#set par(leading: 0.52em, spacing: 0.45em)
#show heading: set block(sticky: true)

#let section_heading(label) = block(sticky: true, above: 9pt, below: 4pt)[
  #text(size: 10.5pt, weight: "bold", fill: accent)[#upper(label)]
  #v(-4pt)
  #line(length: 100%, stroke: 0.7pt + accent)
]

#align(center)[
  #text(size: 18pt, weight: "bold", fill: accent)[#personal.full_name]
  #if personal.at("headline", default: "") != "" [
    \ #text(size: 10pt, style: "italic", fill: muted)[#personal.headline]
  ]
  #v(3pt)
  #let links = (
    personal.at("email", default: ""),
    personal.at("location", default: ""),
    if personal.at("orcid", default: "") != "" { "ORCID: " + personal.orcid } else { "" },
    if personal.at("scholar", default: "") != "" { "Scholar: " + personal.scholar } else { "" },
    if personal.at("github", default: "") != "" { "GitHub: " + personal.github } else { "" },
  ).filter(x => x != "")
  #text(size: 8.8pt, fill: muted)[#links.join("  |  ")]
]

#if data.at("summary", default: "") != "" [
  #section_heading("Research Interests & Profile")
  #data.summary
]

#if data.at("education", default: ()).len() > 0 [
  #section_heading("Education")
  #for edu in data.education [
    #block(breakable: false, below: 6pt)[
      *#edu.degree* #h(1fr) #text(size: 9pt, fill: muted)[#edu.start_date - #edu.end_date]
      \ #text(style: "italic")[#edu.institution#if edu.at("location", default: "") != "" [, #edu.location]]
      #if edu.at("gpa", default: "") != "" [ — GPA: #edu.gpa ]
      #if edu.at("thesis", default: "") != "" [ \ Thesis: #text(style: "italic")[#edu.thesis] ]
      #for hl in edu.at("highlights", default: ()) [
        \ - #hl
      ]
    ]
  ]
]

#if data.at("publications", default: ()).len() > 0 [
  #section_heading("Publications & Preprints")
  #for (i, pub) in data.publications.enumerate() [
    #block(breakable: false, below: 4pt)[
      \[#{i + 1}\] #pub.citation #text(size: 8.8pt, fill: muted)[(#pub.status, #pub.year)]
    ]
  ]
]

#if data.at("research_experience", default: ()).len() > 0 [
  #section_heading("Research Experience")
  #for item in data.research_experience [
    #block(breakable: false, below: 6pt)[
      *#item.role*, #item.institution#if item.at("lab", default: "") != "" [ (#item.lab)] #h(1fr) #text(size: 9pt, fill: muted)[#item.start_date - #item.end_date]
      #if item.at("supervisor", default: "") != "" [ \ #text(size: 9pt, fill: muted)[Supervisor: #item.supervisor] ]
      #for b in item.bullets [
        \ - #b
      ]
    ]
  ]
]

#if data.at("projects", default: ()).len() > 0 [
  #section_heading("Technical & Research Projects")
  #for proj in data.projects [
    #block(breakable: false, below: 5pt)[
      *#proj.name*#if proj.at("context", default: "") != "" [ — #proj.context] #h(1fr) #text(size: 9pt, fill: muted)[#proj.date]
      #for b in proj.bullets [
        \ - #b
      ]
    ]
  ]
]

#if data.at("work_experience", default: ()).len() > 0 [
  #section_heading("Industry & Teaching Experience")
  #for item in data.work_experience [
    #block(breakable: false, below: 5pt)[
      *#item.role*, #item.organization #h(1fr) #text(size: 9pt, fill: muted)[#item.start_date - #item.end_date]
      #for b in item.bullets [
        \ - #b
      ]
    ]
  ]
]

#if data.at("skills", default: ()).len() > 0 [
  #section_heading("Technical Methods & Skills")
  #for grp in data.skills [
    #block(breakable: false, below: 3pt)[
      *#grp.category:* #grp.items.join(", ")
    ]
  ]
]

#if data.at("honors_awards", default: ()).len() > 0 [
  #section_heading("Honors, Fellowships & Awards")
  #for aw in data.honors_awards [
    #block(breakable: false, below: 3pt)[
      *#aw.title*#if aw.at("issuer", default: "") != "" [, #aw.issuer] #h(1fr) #text(size: 9pt, fill: muted)[#aw.date]
      #if aw.at("details", default: "") != "" [ \ #aw.details ]
    ]
  ]
]

#if data.at("languages", default: ()).len() > 0 [
  #section_heading("Languages")
  #data.languages.map(l => l.language + " (" + l.cefr_level + if l.at("certificate", default: "") != "" { ", " + l.certificate + " " + l.at("score", default: "") } else { "" } + ")").join("  |  ")
]
