#let data = json(sys.inputs.at("data_file", default: "data.json"))
#let personal = data.personal
#let brand_purple = rgb("#6A2C91")
#let eu_blue = rgb("#003399")
#let header_bg = rgb("#F2F3F5")
#let rail_gray = rgb("#A0AEC0")
#let rule_gray = rgb("#CBD5E0")
#let ink = rgb("#2D3748")
#let muted = rgb("#5A6577")

#let eu_flag = box(width: 32pt, height: 21pt, fill: eu_blue, clip: true)[
  #for i in range(12) {
    let angle = i * 30deg
    let cx = 16pt + 6.4pt * calc.cos(angle)
    let cy = 10.5pt + 6.4pt * calc.sin(angle)
    place(left + top, dx: cx - 0.9pt, dy: cy - 0.9pt, circle(radius: 0.9pt, fill: rgb("#FFCC00")))
  }
]

#set page(
  paper: "a4",
  margin: (x: 15mm, y: 14mm),
  footer: context [
    #set text(size: 8pt, fill: muted)
    #personal.full_name — Europass Curriculum Vitae
    #h(1fr)
    Page #counter(page).display() of #counter(page).final().at(0)
  ],
)

#set text(font: ("Calibri", "Liberation Sans", "DejaVu Sans", "Arial"), size: 9.6pt, fill: ink)
#set par(leading: 0.58em, spacing: 0.52em)
#set list(spacing: 3.5pt, indent: 4pt, body-indent: 6pt)
#show heading: set block(sticky: true)

#let section_title(title) = block(sticky: true, above: 13pt, below: 7pt)[
  #grid(
    columns: (13pt, 1fr),
    column-gutter: 3pt,
    align: (left + horizon, left + top),
    [#circle(radius: 2.5pt, fill: rail_gray)],
    [
      #box(width: 100%, stroke: (bottom: 0.85pt + rail_gray), inset: (bottom: 3.5pt))[
        #text(size: 10.5pt, weight: "bold", fill: rgb("#1A202C"), tracking: 0.5pt)[#upper(title)]
      ]
    ],
  )
]

#let entry_header(date_loc, title_line) = block(sticky: true, below: 4.5pt)[
  #text(size: 8.5pt, fill: muted)[#date_loc]
  #v(1.5pt)
  #box(width: 100%, stroke: (bottom: 0.5pt + rule_gray), inset: (bottom: 3.5pt))[
    #title_line
  ]
]

#let photo_file = personal.at("photo_file", default: "")
#let address_val = if personal.at("address", default: "") != "" {
  personal.address
} else {
  personal.at("location", default: "")
}

// Upper Europass Header Band: Circular white-bg portrait + Contact Block + EU/europass badge
#block(width: 100%, fill: header_bg, inset: (x: 14pt, y: 12pt), radius: 2pt, below: 6pt)[
  #grid(
    columns: (84pt, 1fr),
    column-gutter: 14pt,
    align: (center + horizon, left + top),
    [
      #box(
        width: 78pt,
        height: 78pt,
        radius: 50%,
        fill: white,
        stroke: 1.5pt + rgb("#D0D5DD"),
        clip: true,
      )[
        #if photo_file != "" [
          #image(photo_file, width: 78pt, height: 78pt, fit: "cover")
        ] else [
          #align(center + horizon)[
            #text(size: 7.5pt, weight: "bold", fill: muted)[PHOTO\ (White BG)]
          ]
        ]
      ]
    ],
    [
      #grid(
        columns: (1fr, auto),
        column-gutter: 10pt,
        align: (left + top, right + top),
        [
          #text(size: 16.5pt, weight: "bold", fill: rgb("#1A202C"))[#personal.full_name]
          #if personal.at("headline", default: "") != "" [
            #v(2pt)
            #text(size: 9.2pt, fill: muted)[#personal.headline]
          ]
        ],
        [
          #grid(
            columns: (auto, auto),
            column-gutter: 6pt,
            align: (horizon, horizon),
            [#eu_flag],
            [#text(size: 16pt, weight: "bold", fill: brand_purple)[europass]],
          )
        ],
      )
      #v(5pt)
      #line(length: 100%, stroke: 0.6pt + rule_gray)
      #v(5pt)
      #set text(size: 8.6pt, fill: ink)
      #set par(leading: 0.62em)
      #let row1 = (
        if personal.at("nationality", default: "") != "" { [*Nationality:* ] + personal.nationality } else { none },
        if personal.at("phone", default: "") != "" { [*Phone number:* ] + personal.phone } else { none },
        if personal.at("email", default: "") != "" { [*Email address:* ] + personal.email } else { none },
      ).filter(x => x != none)
      #if row1.len() > 0 [ #row1.join([  |  ]) \ ]
      #let row2 = (
        if personal.at("linkedin", default: "") != "" { [*LinkedIn:* ] + personal.linkedin } else { none },
        if personal.at("github", default: "") != "" { [*GitHub:* ] + personal.github } else { none },
        if personal.at("orcid", default: "") != "" { [*ORCID:* ] + personal.orcid } else { none },
        if personal.at("website", default: "") != "" { [*Web:* ] + personal.website } else { none },
      ).filter(x => x != none)
      #if row2.len() > 0 [ #row2.join([  |  ]) \ ]
      #if address_val != "" [ *Address:* #address_val ]
    ],
  )
]

#if data.at("summary", default: "") != "" [
  #section_title("About Me")
  #pad(left: 16pt)[#data.summary]
]

#if data.at("work_experience", default: ()).len() > 0 [
  #section_title("Work Experience")
  #pad(left: 16pt)[
    #for item in data.work_experience [
      #block(breakable: false, below: 9pt)[
        #let date_loc = item.start_date + " - " + item.end_date + if item.at("location", default: "") != "" { "  |  " + item.location } else { "" }
        #entry_header(
          date_loc,
          [#text(weight: "bold")[#upper(item.role)] #text(fill: muted)[— #item.organization]],
        )
        #for b in item.bullets [
          - #b
        ]
      ]
    ]
  ]
]

#if data.at("research_experience", default: ()).len() > 0 [
  #section_title("Research Experience")
  #pad(left: 16pt)[
    #for item in data.research_experience [
      #block(breakable: false, below: 9pt)[
        #let date_loc = item.start_date + " - " + item.end_date + if item.at("location", default: "") != "" { "  |  " + item.location } else { "" }
        #entry_header(
          date_loc,
          [#text(weight: "bold")[#upper(item.role)] #text(fill: muted)[— #item.institution#if item.at("lab", default: "") != "" [ (#item.lab)]]],
        )
        #for b in item.bullets [
          - #b
        ]
      ]
    ]
  ]
]

#if data.at("education", default: ()).len() > 0 [
  #section_title("Education and Training")
  #pad(left: 16pt)[
    #for edu in data.education [
      #block(breakable: false, below: 9pt)[
        #let date_loc = edu.start_date + " - " + edu.end_date + if edu.at("location", default: "") != "" { "  |  " + edu.location } else { "" }
        #entry_header(
          date_loc,
          [#text(weight: "bold")[#upper(edu.degree)] #text(fill: muted)[— #edu.institution]],
        )
        #if edu.at("gpa", default: "") != "" [ *Final grade:* #edu.gpa \ ]
        #if edu.at("thesis", default: "") != "" [ *Thesis:* #edu.thesis \ ]
        #for hl in edu.at("highlights", default: ()) [
          - #hl
        ]
      ]
    ]
  ]
]

#if data.at("projects", default: ()).len() > 0 [
  #section_title("Projects")
  #pad(left: 16pt)[
    #for proj in data.projects [
      #block(breakable: false, below: 8pt)[
        #let date_ctx = proj.date + if proj.at("context", default: "") != "" { "  |  " + proj.context } else { "" }
        #entry_header(
          date_ctx,
          [#text(weight: "bold")[#proj.name]],
        )
        #for b in proj.bullets [
          - #b
        ]
      ]
    ]
  ]
]

#if data.at("publications", default: ()).len() > 0 [
  #section_title("Publications & Manuscripts")
  #pad(left: 16pt)[
    #for pub in data.publications [
      #block(breakable: false, below: 5pt)[
        - #pub.citation #text(fill: muted, size: 8.6pt)[(#pub.status, #pub.year)]
      ]
    ]
  ]
]

#if data.at("languages", default: ()).len() > 0 [
  #block(breakable: false)[
    #section_title("Language Skills")
    #pad(left: 16pt)[
      #let native_langs = data.languages.filter(l => l.at("mother_tongue", default: false) == true)
      #let other_langs = data.languages.filter(l => l.at("mother_tongue", default: false) == false)
      #if native_langs.len() > 0 [
        *Mother tongue(s):* #native_langs.map(l => upper(l.language)).join(", ")
        #v(3pt)
      ]
      #if other_langs.len() > 0 [
        *Other language(s):*
        #v(4pt)
        #table(
          columns: (1.25fr, 1fr, 1fr, 1.15fr, 1.15fr, 1fr),
          stroke: 0.45pt + rule_gray,
          inset: 5pt,
          align: (left + horizon, center + horizon, center + horizon, center + horizon, center + horizon, center + horizon),
          fill: (x, y) => if y <= 1 { header_bg } else if calc.odd(y) { rgb("#FAFAFB") } else { white },
          table.header(
            [],
            table.cell(colspan: 2)[#text(size: 8pt, weight: "bold")[UNDERSTANDING]],
            table.cell(colspan: 2)[#text(size: 8pt, weight: "bold")[SPEAKING]],
            [#text(size: 8pt, weight: "bold")[WRITING]],
            [],
            [#text(size: 7.8pt)[Listening]],
            [#text(size: 7.8pt)[Reading]],
            [#text(size: 7.8pt)[Spoken production]],
            [#text(size: 7.8pt)[Spoken interaction]],
            [],
          ),
          ..other_langs.map(l => (
            [#text(weight: "bold", size: 8.6pt)[#upper(l.language)]#if l.at("certificate", default: "") != "" [ \ #text(size: 7.5pt, fill: muted)[(#l.certificate #l.at("score", default: ""))]]],
            [#l.at("listening", default: l.cefr_level)],
            [#l.at("reading", default: l.cefr_level)],
            [#l.at("spoken_production", default: l.cefr_level)],
            [#l.at("spoken_interaction", default: l.cefr_level)],
            [#l.at("writing", default: l.cefr_level)],
          )).flatten(),
        )
        #v(2pt)
        #text(size: 7.8pt, style: "italic", fill: muted)[Levels: A1 and A2: Basic user; B1 and B2: Independent user; C1 and C2: Proficient user]
      ]
    ]
  ]
]

#if data.at("skills", default: ()).len() > 0 [
  #section_title("Digital & Technical Skills")
  #pad(left: 16pt)[
    #for grp in data.skills [
      #block(breakable: false, below: 4pt)[
        *#grp.category:* #grp.items.join("  |  ")
      ]
    ]
  ]
]

#if data.at("honors_awards", default: ()).len() > 0 [
  #section_title("Honors & Awards")
  #pad(left: 16pt)[
    #for aw in data.honors_awards [
      #block(breakable: false, below: 4pt)[
        - *#aw.title*#if aw.at("issuer", default: "") != "" [, #aw.issuer] (#aw.date)#if aw.at("details", default: "") != "" [: #aw.details]
      ]
    ]
  ]
]
