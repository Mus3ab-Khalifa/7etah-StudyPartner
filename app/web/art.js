/* Subject covers: one flat colour and one moving picture each. The pictures only move while they are being looked at. */
"use strict";
const SUB = {
  "Physics":          {k: "PH", art: `<g class="ln">
      <path d="M52 60H148"/><path d="M52 60C68 22 132 22 148 60"/><path d="M52 60C68 98 132 98 148 60"/><path d="M52 60C58 -12 142 -12 148 60"/><path d="M52 60C58 132 142 132 148 60"/>
      <path d="M52 60H-10M52 60C30 40 10 34 -10 32M52 60C30 80 10 86 -10 88M148 60H210M148 60C170 40 190 34 210 32M148 60C170 80 190 86 210 88"/></g>
      <g class="go1"><circle cx="52" cy="60" r="4.500"/><circle cx="52" cy="60" r="4.500"/><circle cx="52" cy="60" r="4.500"/></g>
      <circle class="hi" cx="52" cy="60" r="17"/><path class="cut" d="M44 60H60M52 52V68"/><circle class="lo" cx="148" cy="60" r="17"/><path class="cut2" d="M140 60H156"/>`},
  "Chemistry":        {k: "CH", art: `<g class="spin"><path class="bd" d="M100 18L136 39V81L100 102L64 81V39Z"/><path class="bd2" d="M100 27L128 43.500M128 76.500L100 93M72 76.500V43.500"/>
      <path class="bd" d="M136 39L166 22M64 81L34 98M100 102V132M64 39L34 22M136 81L166 98"/><circle class="hi" cx="166" cy="22" r="11"/><circle class="hi" cx="34" cy="98" r="11"/><circle class="lo" cx="34" cy="22" r="8"/><circle class="lo" cx="166" cy="98" r="8"/></g>`},
  "Biology":          {k: "BI", art: `<g class="dna">${Array.from({length: 13}, (_, i) => { const x = 4 + i * 16, p = i * .62, a = 60 + 34 * Math.sin(p), b = 60 - 34 * Math.sin(p), d = Math.cos(p) > 0;
      return `<g style="--i:${i}"><path class="ln2" d="M${x} ${a.toFixed(1)}V${b.toFixed(1)}"/><circle class="${d ? "hi" : "lo"}" cx="${x}" cy="${a.toFixed(1)}" r="7"/><circle class="${d ? "lo" : "hi"}" cx="${x}" cy="${b.toFixed(1)}" r="7"/></g>`; }).join("")}</g>`},
  "Math":             {k: "MA", art: `<path class="ax" d="M-10 84H210M100 -10V130"/><path class="cv" d="M20 130C46 -30 76 12 100 62S150 128 186 -10"/><g class="tan"><path class="tl" d="M-34 0H34"/><circle class="hi" r="7"/></g>`},
  "Mechanics":        {k: "ME", art: `<path class="fl" d="M6 104H132V34Z"/><g class="blk"><path class="hi" d="M58 58L80 46L91 66L69 78Z"/></g><path class="rope" d="M85 52L128 28"/><circle class="lo" cx="136" cy="30" r="13"/><circle class="cutf" cx="136" cy="30" r="4"/><g class="wt"><path class="rope" d="M149 30V66"/><path class="hi2" d="M136 66H162V92H136Z"/></g>`},
  "Earth Science":    {k: "ES", art: `<g class="ctr">${[0, 1, 2, 3, 4].map(i => `<path style="--i:${i}" d="M${100 - 84 + i * 15} ${62 + i}C${100 - 80 + i * 14} ${12 + i * 9} ${118 - i * 3} ${2 + i * 11} ${166 - i * 13} ${30 + i * 5}S${176 - i * 15} ${104 - i * 8} ${112 - i * 2} ${110 - i * 9}S${22 + i * 15} ${98 - i * 6} ${100 - 84 + i * 15} ${62 + i}Z"/>`).join("")}</g><path class="riv" d="M-6 24C24 40 40 26 62 52S88 118 126 98S170 76 208 104"/>`},
  "Computer Science": {k: "CS", art: `<path class="ln2" d="M100 60L40 28M100 60L36 92M100 60L164 26M100 60L160 96M40 28L36 92M164 26L160 96"/><g class="pk"><rect x="-6" y="-6" width="12" height="12" rx="2"/></g><rect class="hi" x="84" y="44" width="32" height="32" rx="5"/><g class="lo"><circle cx="40" cy="28" r="12"/><circle cx="36" cy="92" r="12"/><circle cx="164" cy="26" r="12"/><circle cx="160" cy="96" r="12"/></g>`},
};
const code = s => SUB[s]?.k || "";
const art = s => `<svg class="art a-${code(s)}" viewBox="0 0 200 120" preserveAspectRatio="xMidYMid slice" aria-hidden="true">${SUB[s].art}</svg>`;

/* the mark: three steps and a ball that climbs them */
const steps = (cls = "") => `<svg class="steps ${cls}" viewBox="0 0 48 40" aria-hidden="true"><path class="s1" d="M2 30H15V40H2Z"/><path class="s2" d="M17.500 21H30.500V40H17.500Z"/><path class="s3" d="M33 12H46V40H33Z"/><circle class="ball" cx="39.500" cy="6" r="5"/></svg>`;
