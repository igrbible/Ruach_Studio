(function () {
  const PRESETS = [
    { label: "⚡ Hardtek / Free Party", val: "instrumental hardtek, rolling distorted kickbass, relentless fast rhythm, rave stabs" },
    { label: "🔥 Hard Techno", val: "instrumental hard techno, pounding industrial kick, rumbling bass, driving percussion" },
    { label: "🚀 Trance Festival", val: "instrumental uplifting trance, rolling bassline, euphoric melody, powerful kick" },
    { label: "🎉 EDM Festival", val: "instrumental festival EDM, massive drops, punchy kick, powerful bass, anthemic melody" },
    { label: "Hard Rock / Metal", val: "instrumental hard rock metal, distorted guitar riffs, powerful live drums, heavy bass" },
    { label: "🌿 Reggae", val: "instrumental roots reggae, offbeat guitar, deep bass, organic drum groove" },
    { label: "🔥 Techno / Trance Club", val: "instrumental techno trance, punchy club kick, driving bassline, arpeggiator" },
    { label: "🌍 Afro House / Tribal", val: "instrumental afro house, tribal percussion, congas, deep rolling bassline" },
    { label: "🎧 Deep / Tech House", val: "instrumental tech house, groovy bassline, crisp hi-hats, club percussion" },
    { label: "🌆 Années 80 / Synthwave", val: "instrumental 80s synthwave, retro analog synths, gated reverb drums, bassline" },
    { label: "🕺 Funk / Disco Club", val: "instrumental nu-disco funk, slapped bass, rhythmic clean guitar, groovy drums" },
    { label: "🌴 Zouk / Kompa / Soleil", val: "instrumental zouk kompa, syncopated Caribbean rhythm, warm bass, clean guitar" },
    { label: "💃 Reggaeton / Latino Club", val: "instrumental reggaeton dancehall, dembow rhythm, sub bass, Latin percussion" },
    { label: "🎤 Rap / Trap / Urban", val: "instrumental modern trap hip-hop, heavy 808 sub bass, crisp hi-hat rolls, punchy snare" },
    { label: "🎸 Rock / Electro-Rock", val: "instrumental electronic rock, electric guitar riff, punchy live drums, heavy bass" },
    { label: "📻 Pop / Variété Moderne", val: "instrumental modern pop, warm piano chords, clean guitar, tight drum groove" },
    { label: "🪵 Acoustique / Piano-Guitare", val: "instrumental acoustic unplugged, warm grand piano, fingerstyle acoustic guitar, light percussion" },
    { label: "🎻 Orchestral / Cinématique", val: "instrumental cinematic orchestral, lush strings, dramatic percussion, grand piano" }
  ];
  const INSTRUMENTS = [
    { label: "🎸 Guitare Électrique", val: "electric guitar", group: "guitar" },
    { label: "🔥 Guitare Saturée", val: "distorted electric guitar riff", group: "guitar" },
    { label: "🪵 Guitare Acoustique", val: "prominent acoustic guitar", group: "guitar" },
    { label: "🎹 Piano / Claviers", val: "prominent grand piano", group: "keys" },
    { label: "🎛️ Synthé / Arpège", val: "analog synth arpeggio", group: "pad" },
    { label: "🎻 Cordes / Violons", val: "orchestral strings", group: "pad" },
    { label: "🎷 Saxophone / Flûte / Cuivres", val: "prominent saxophone", group: "brass" },
    { label: "🥁 Batterie Punchy", val: "punchy drums", group: "drums" },
    { label: "🪘 Darbouka / Percus", val: "darbuka and percussion", group: "perc" },
    { label: "🔊 Basse Club / Sub", val: "deep sub bassline", group: "bass" }
  ];
  const INTENSITIES = {
    faithful: { tag: "faithful backing, balanced dynamics", intro: "gentle instrumental intro, light rhythm", verse: "subtle rhythmic chords, warm bassline, light drums", chorus: "faithful full arrangement, main melody and chords, steady drums", bridge: "warm harmonic breakdown, expressive solo", outro: "smooth instrumental fade out" },
    club: { tag: "energetic groove, dynamic arrangement, clean production", intro: "minimal atmospheric pulse, filtered bassline, sparse percussion", verse: "rhythmic chord progression, pulsing bassline, crisp club drums", chorus: "full club drop, punchy kick, driving bassline, main melody and chords", bridge: "atmospheric breakdown, expressive solo, sustained harmony, tension build-up", outro: "rhythmic club beat gradually stripping down to minimal bass" },
    peak: { tag: "high energy, powerful dynamics, intense performance", intro: "high tension club build-up, rising synth pulse, heavy kick", verse: "driving bassline, tight energetic drums, rhythmic chords", chorus: "massive peak-time drop, heavy kick, aggressive bassline, powerful main melody", bridge: "dramatic hands-up breakdown, soaring solo, snare roll build-up", outro: "energetic DJ outro beat, driving percussion" }
  };
  function cleanPrompt(text) {
    return text.replace(/\s+/g, " ").trim();
  }
  function enforceInstrumentRules() {
    const cbs = [...document.querySelectorAll("#ipInstChecks input")];
    const checked = cbs.filter(c => c.checked);
    const usedGroups = new Set(checked.map(c => c.dataset.group).filter(Boolean));
    const maxReached = checked.length >= 3;
    cbs.forEach(cb => {
      if (cb.checked) { cb.disabled = false; cb.parentElement.style.opacity = "1"; return; }
      const conflict = usedGroups.has(cb.dataset.group);
      const blocked = maxReached || conflict;
      cb.disabled = blocked;
      cb.parentElement.style.opacity = blocked ? "0.38" : "1";
      cb.parentElement.style.cursor = blocked ? "not-allowed" : "pointer";
    });
    const badge = document.getElementById("ipInstCount");
    if (badge) badge.textContent = `Instruments (${checked.length}/3 max) :`;
  }
  function updateCounter() {
    const st = document.getElementById("instruStyle"), badge = document.getElementById("ipLiveCounter");
    if (!st || !badge) return;
    const len = st.value.replace(/\s+/g, "").length;
    badge.textContent = len + " / 200 hors espaces";
    badge.style.color = len <= 200 ? "#4ade80" : len <= 400 ? "#fbbf24" : "#f87171";
  }
  function mountInstruPro() {
    const styleInput = document.getElementById("instruStyle");
    if (!styleInput || document.getElementById("instruProPanel")) return;
    const panel = document.createElement("details");
    panel.id = "instruProPanel";
    panel.open = true;
    panel.style.cssText = "margin:8px 0 10px;padding:10px 12px;border:1px solid rgba(255,255,255,0.14);border-radius:10px;background:rgba(255,255,255,0.03);";
    panel.innerHTML = `<summary style="cursor:pointer;font-weight:600;font-size:13px;user-select:none;display:flex;justify-content:space-between;align-items:center;"><span>🎛️ Studio DJ &amp; Styles Pro (V9.0)</span><span id="ipLiveCounter" style="font-size:12px;color:#4ade80;font-weight:700;">0 / 200 hors espaces</span></summary><div style="margin-top:10px;display:grid;gap:8px;"><div style="display:flex;gap:8px;flex-wrap:wrap;align-items:center;"><select id="ipPresetSel" style="flex:1.4;min-width:190px;padding:6px 8px;border-radius:7px;background:rgba(0,0,0,0.28);color:inherit;border:1px solid rgba(255,255,255,0.18);font-size:12.5px;"><option value="">-- Choisir un style DJ / Studio --</option>${PRESETS.map(p => `<option value="${p.val}">${p.label}</option>`).join("")}</select><select id="ipIntensitySel" style="flex:1;min-width:165px;padding:6px 8px;border-radius:7px;background:rgba(0,0,0,0.28);color:inherit;border:1px solid rgba(255,255,255,0.18);font-size:12.5px;"><option value="club" selected>🔥 Intensité : Dynamique</option><option value="faithful">🌿 Intensité : Fidèle / Doux</option><option value="peak">⚡ Intensité : Puissante</option></select></div><div id="ipInstCount" style="font-size:11.5px;opacity:0.8;">Instruments (0/3 max) :</div><div id="ipInstChecks" style="display:flex;flex-wrap:wrap;gap:6px;">${INSTRUMENTS.map(i => `<label style="display:inline-flex;align-items:center;gap:4px;padding:4px 8px;border-radius:6px;background:rgba(255,255,255,0.06);font-size:12px;cursor:pointer;"><input type="checkbox" value="${i.val}" data-group="${i.group}"><span>${i.label}</span></label>`).join("")}</div><div style="display:flex;gap:8px;flex-wrap:wrap;align-items:center;"><button type="button" id="ipApplyBtn" class="btn" style="padding:5px 10px;font-size:12px;">✨ Appliquer Style</button><button type="button" id="ipAutoArrBtn" class="btn" style="padding:5px 10px;font-size:12px;">⚡ Préparer l’instru</button><button type="button" id="ipComboBtn" class="btn" style="padding:5px 10px;font-size:12px;">🎲 Combo Pro</button><button type="button" id="ipResetBtn" class="btn" style="padding:5px 10px;font-size:12px;opacity:0.75;">↺ Vider</button></div></div>`;
    const guidance = document.createElement("div");
    guidance.style.cssText = "display:flex;gap:12px;flex-wrap:wrap;margin-top:12px;";
    guidance.innerHTML = `
      <label>Guidage musical
        <input id="ipCfgMusic" type="number" min="1" max="5"
          step="0.1" placeholder="Auto" style="width:75px;">
      </label>
      <label>Guidage arrangement
        <input id="ipCfgLyrics" type="number" min="1" max="5"
          step="0.1" placeholder="Auto" style="width:75px;">
      </label>
    `;
    const advanced=document.createElement('details');
    advanced.id='ipAdvanced77';
    advanced.style.cssText='margin-top:10px;font-size:13px';
    advanced.innerHTML='<summary style="cursor:pointer">Avancé · moteur, guidage et variations</summary>';
    advanced.appendChild(guidance);
    advanced.insertAdjacentHTML("beforeend", `
      <div style="display:grid;grid-template-columns:1fr 1fr;gap:8px;margin-top:12px;padding-top:10px;border-top:1px solid rgba(255,255,255,.15)">
        <label>
          <div style="font-size:12px;margin-bottom:5px">Moteur INSTRU</div>
          <select id="ipBackbone" style="width:100%;padding:7px">
            <option value="RS-FTW-4.6B-Q8_0" selected>RS-FTW 4.6B Q8</option>
            <option value="RS-FTW-4.6B-BF16">RS-FTW 4.6B BF16</option>
            <option value="BF16">YuE2 3B BF16</option>
            <option value="Q8_0">YuE2 3B Q8</option>
            <option value="RS-TW-2.0x0.75-BF16">RS-TW 3B BF16</option>
            <option value="RS-TW-2.0x0.75-Q8_0">RS-TW 3B Q8</option>
            <option value="RS-FW-2.4x0.75-BF16">RS-FW 2.4 BF16</option>
            <option value="RS-FW-4.0x0.7-BF16">RS-FW 4.0 BF16</option>
          </select>
        </label>
        <label>
          <div style="font-size:12px;margin-bottom:5px">Décodeur audio INSTRU</div>
          <select id="ipVae" style="width:100%;padding:7px">
            <option value="rs-x3-v3.2" selected>RS x3 v3.2</option>
            <option value="rs-x3-v3.1">RS x3 v3.1</option>
            <option value="rs-x3-v2">RS x3 v2</option>
            <option value="rs-x3-v1">RS x3 v1</option>
            <option value="standard">Standard</option>
            <option value="">Réglage Musicien</option>
          </select>
        </label>
      </div>
    `);
    panel.insertAdjacentHTML('beforeend','<label style="display:block;margin-top:10px;font-size:13px">Mélodie principale <select id="ipLead"><option value="">Auto · selon le style</option></select></label><label style="display:block;margin-top:10px;font-size:13px">Présence instrumentale · mélodie principale<select id="ipPresence" style="width:100%;padding:7px"><option value="light">Discret · interventions ponctuelles</option><option value="balanced" selected>Équilibré · accompagnement</option><option value="present">Présent · accompagnement régulier</option><option value="front">Dominant · premier plan instrumental</option></select></label><small>Préparer l’instru remplace les consignes par les sections ABC.</small><div style="display:flex;align-items:center;gap:10px;flex-wrap:wrap;margin:10px 0;font-size:13px"><label for="ipFreedom">Liberté <output id="ipPct">50 %</output></label><input id="ipFreedom" type="range" min="0" max="100" step="25" value="50"><button type="button" class="btn" id="ipVary">Nouvelle variation</button></div><label style="display:block;margin:8px 0;font-size:13px"><input type="checkbox" id="ipSpace" checked> Préserver la place du chant · activité Leap Xe si disponible</label><output id="ipReport" style="display:block;white-space:pre-wrap;max-height:160px;overflow:auto;font-size:12px">Analyse locale au clic sur Préparer l’instru</output>');
    const actions=panel.querySelector('#ipApplyBtn').parentElement;
    const presenceLabel=panel.querySelector('#ipPresence').parentElement;
    actions.before(presenceLabel);
    const notes=panel.querySelector('output#ipReport');
    const tools=panel.querySelector('#ipFreedom').parentElement;
    advanced.append(tools,panel.querySelector('#ipSpace').parentElement,panel.querySelector('#ipComboBtn'));
    panel.append(advanced);
    const analysis=document.createElement('details');
    analysis.innerHTML='<summary style="cursor:pointer;font-size:12px">Détail de l’analyse</summary>';
    analysis.append(notes);
    const summary=document.createElement('output');
    summary.id='ipSummary73';
    summary.style.cssText='display:block;font-size:12px;margin:6px 0';
    panel.insertBefore(summary,advanced);
    advanced.append(analysis);
    new MutationObserver(()=>{summary.textContent=notes.textContent.split('\n').slice(0,2).join(' · ')}).observe(notes,{childList:true,characterData:true,subtree:true});
    const seedField=document.getElementById('instruTestSeed');
    const tests=seedField?.closest('details');
    if(seedField&&!tests){
      const buttons=document.getElementById('instruTestNormal')?.parentElement;
      const label=seedField.closest('label')||document.querySelector('label[for="instruTestSeed"]');
      if(buttons?.querySelector('#instruTestArrangement')&&!buttons.querySelector('#instruGenerate,#instruStyle,#instruArrangement,#instruAudio,#instruTestSeed')&&buttons.querySelectorAll('button').length===2&&label){
        advanced.append(label,seedField,buttons);
        if(label.htmlFor!=='instruTestSeed')label.append(seedField);
      }
    }
    if(tests&&tests.contains(document.getElementById('instruTestNormal'))&&!tests.querySelector('#instruGenerate,#instruStyle,#instruAudio')){
      tests.open=false;
      if(!tests.contains(panel)&&!tests.querySelector('#instruArrangement'))advanced.append(tests);
    }
    const host=document.createElement('fieldset');
    host.id='djSounds';host.hidden=true;
    host.style.cssText='font-size:12px;border:1px solid #8886;margin:8px 0;padding:8px;border-radius:8px';
    host.innerHTML='<legend>Timbres · dictionnaire Ruach</legend><div>TW = nombre de morceaux du corpus Tsunami Wave. Catalogue = instrument Ruach. Après le relevé, appliquer le style puis relancer Préparer l’instru.</div>';
    panel.querySelector('#ipInstChecks').after(host);
    const slider=panel.querySelector('#ipFreedom');
    slider.oninput=()=>{
      panel.querySelector('#ipPct').textContent=slider.value+' %';
      panel.querySelector('#ipVary').disabled=Number(slider.value)===0;
    };
    styleInput.parentNode.insertBefore(panel, styleInput.nextSibling);
    styleInput.addEventListener("input", updateCounter);
    updateCounter();
  }
  const melodic=c=>!['bass','drums','perc'].includes(c.dataset.group);
  const titleOf=c=>INSTRUMENTS.find(i=>i.val===c.value)?.label||c.value;
  let order=[];
  function refreshLead(){
    const menu=byId('ipLead');
    const active=[...document.querySelectorAll('#ipInstChecks input:checked')].filter(melodic);
    order=[...order.filter(c=>active.includes(c)),...active.filter(c=>!order.includes(c))];
    const previous=menu.value;
    menu.replaceChildren(new Option(order.length?'Auto · '+titleOf(order[0]):'Auto · selon le style',''));
    for(const c of order)menu.add(new Option(titleOf(c),c.value));
    if(order.some(c=>c.value===previous))menu.value=previous;
  }
  const timbresDJ=[
  [
    [
      "electric guitar",
      2814
    ],
    [
      "bright guitars",
      6
    ],
    [
      "jangly electric guitars",
      6
    ],
    [
      "slide guitar",
      2
    ],
    [
      "steel guitar",
      9
    ],
    [
      "driving guitars",
      4
    ],
    [
      "distorted guitar riffs",
      4
    ]
  ],
  [
    [
      "distorted guitar riffs",
      4
    ],
    [
      "heavy distorted guitars",
      6
    ],
    [
      "heavy guitars",
      6
    ],
    [
      "driving guitars",
      4
    ],
    [
      "heavy guitar",
      5
    ]
  ],
  [
    [
      "acoustic guitar",
      1916
    ],
    [
      "classical guitar",
      509
    ],
    [
      "twelve-string guitar",
      0
    ],
    [
      "fingerstyle guitar",
      11
    ],
    [
      "soft nylon-string acoustic guitar",
      8
    ],
    [
      "spanish guitar",
      25
    ]
  ],
  [
    [
      "piano",
      6676
    ],
    [
      "grand piano",
      8
    ],
    [
      "grand piano, lid open",
      0
    ],
    [
      "grand piano, lid half open",
      0
    ],
    [
      "grand piano, lid closed",
      0
    ],
    [
      "upright piano",
      0
    ],
    [
      "rhodes electric piano",
      0
    ],
    [
      "wurlitzer electric piano",
      0
    ],
    [
      "honky tonk piano",
      0
    ],
    [
      "electric piano",
      730
    ]
  ],
  [
    [
      "synthesizer",
      4393
    ],
    [
      "analog synths",
      7
    ],
    [
      "arpeggiator synth",
      0
    ],
    [
      "saw lead synth",
      0
    ],
    [
      "ambient pad",
      0
    ],
    [
      "dark synth pad",
      4
    ],
    [
      "fm synth",
      0
    ],
    [
      "synth brass",
      0
    ],
    [
      "synthesizer pad",
      0
    ]
  ],
  [
    [
      "strings",
      990
    ],
    [
      "string quartet",
      2
    ],
    [
      "string section (massed violins)",
      2
    ],
    [
      "violin",
      1496
    ],
    [
      "cello",
      846
    ],
    [
      "viola",
      195
    ]
  ],
  [
    [
      "saxophone",
      461
    ],
    [
      "flute",
      564
    ],
    [
      "soprano saxophone",
      0
    ],
    [
      "jazz saxophone",
      3
    ],
    [
      "trumpet",
      279
    ],
    [
      "trombone",
      110
    ],
    [
      "flugelhorn",
      2
    ],
    [
      "french horn",
      0
    ]
  ],
  [
    [
      "drums",
      4673
    ],
    [
      "rock drum kit",
      0
    ],
    [
      "live drums",
      2
    ],
    [
      "heavy live drums",
      4
    ],
    [
      "groovy live drums",
      2
    ],
    [
      "electronic kick drum",
      0
    ],
    [
      "808 drum machine",
      0
    ],
    [
      "punchy kick and snare",
      6
    ],
    [
      "jazz brushes on snare",
      0
    ]
  ],
  [
    [
      "percussion",
      1267
    ],
    [
      "darbuka",
      6
    ],
    [
      "arabic darbuka",
      2
    ],
    [
      "solo darbuka",
      2
    ],
    [
      "congas",
      7
    ],
    [
      "bongos",
      5
    ],
    [
      "djembe",
      34
    ],
    [
      "cajon",
      35
    ],
    [
      "shaker",
      0
    ],
    [
      "tambourine",
      22
    ],
    [
      "tabla",
      56
    ],
    [
      "frame drum",
      0
    ]
  ],
  [
    [
      "bass",
      4827
    ],
    [
      "deep sub bass",
      6
    ],
    [
      "sub bass",
      2
    ],
    [
      "bass guitar",
      14
    ],
    [
      "electric bass",
      5
    ],
    [
      "slap bass",
      4
    ],
    [
      "double bass",
      351
    ],
    [
      "acoustic bass guitar",
      262
    ],
    [
      "sliding 808 bass",
      14
    ],
    [
      "deep bass",
      28
    ],
    [
      "warm bass",
      7
    ],
    [
      "aggressive bassline",
      6
    ]
  ]
];
  const timbreIds=new Map(INSTRUMENTS.map((c,i)=>[c.val,i]));
  function automatic(i) {
    // The mixed wind menu defaults to sax. Flute and brass remain manual choices.
    const options=i===6?timbresDJ[i].filter(([tag])=>tag.includes("saxophone")):timbresDJ[i];
    return options.reduce((best,item)=>item[1]>best[1]?item:best)[0];
  }
  function sound(c,p){
    const i=timbreIds.get(c.value);
    return i===undefined?c.value:byId('djVoice'+i)?.value||automatic(i,p);
  }
  function displaySounds(){
    const host=byId('djSounds');
    if(!host)return;
    const preset=byId('ipPresetSel').value;
    const active=new Set([...document.querySelectorAll('#ipInstChecks input:checked')].map(c=>c.value));
    host.hidden=!active.size;
    INSTRUMENTS.forEach((ins,i)=>{
      let sel=byId('djVoice'+i);
      if(!sel){
        const label=document.createElement('label');
        label.textContent=ins.label+' ';
        sel=document.createElement('select');sel.id='djVoice'+i;
        sel.style.cssText='max-width:100%;margin:4px;padding:4px';
        sel.add(new Option('Auto',''));
        for(const [tag,n] of timbresDJ[i])sel.add(new Option(tag+(n?' · TW '+n:' · catalogue'),tag));
        label.append(sel);host.append(label);
      }
      sel.options[0].text='Auto · '+automatic(i,preset);
      sel.parentElement.style.display=active.has(ins.val)?'block':'none';
    });
  }
  // Groove, instrumental articulation and hook accent in PRESETS order.
  const genreRoles=[
    ['techno, free party, rolling kickbass, distorted electronic kick, rave stabs','clipped offbeats','pulsing rave accents'],
    ['pounding industrial kick, rumbling bass, metallic percussion','short gated pulses','industrial stabs'],
    ['four on the floor, rolling bassline, euphoric synths','gated pulses','uplifting swells'],
    ['punchy electronic kick, sidechain bass, massive drops','sidechain pulses','anthemic drop accents'],
    ['live drums, heavy bass, power chords','muted eighth notes','open power chords'],
    ['one drop drums, deep bass, offbeat skank','short upbeats','dub echoes'],
    ['club kick, driving bassline, arpeggiator','offbeat pulses','gated swells'],
    ['tribal percussion, congas, rolling bassline','cross rhythms','interlocking accents'],
    ['shuffled hats, groovy bassline, club kick','swung offbeats','clipped stabs'],
    ['retro analog synths, gated drums, octave bass','octave pulses','retro swells'],
    ['slap bass, disco drums, sixteenth note groove','muted syncopation','disco accents'],
    ['syncopated Caribbean beat, warm bass','flowing offbeats','syncopated accents'],
    ['dembow rhythm, sub bass, Latin percussion','dembow syncopation','offbeat hits'],
    ['808 sub bass, half time snare, hi-hat rolls','sparse triplets','half time accents'],
    ['live backbeat, heavy bass, electronic textures','muted downbeats','ringing accents'],
    ['tight pop drums, warm chords, melodic bass','soft chord pulses','layered accents'],
    ['natural room, light percussion, intimate dynamics','gentle broken chords','warm sustained tones'],
    ['orchestral swells, dramatic percussion, layered harmony','soft ostinato','ensemble swells']
  ];
  const genreRole=p=>genreRoles[PRESETS.findIndex(x=>x.val===p)];
  const presence=()=>byId('ipPresence')?.value||'balanced';
  // Estimated usual families by preset. Counts only break close priority ties.
  const typical77=[
    'synth drums bass','synth drums bass','synth keys drums bass','synth drums bass',
    'guitar bass drums','guitar bass drums','synth drums bass','drums bass keys',
    'synth drums bass','synth keys drums bass','bass guitar brass drums keys','guitar bass keys drums',
    'drums bass synth','drums bass synth','guitar bass drums synth','keys guitar bass drums synth',
    'guitar keys strings','strings brass keys drums'
  ];
  function ranked77(cs,p,lead,mode){
    const typical=(typical77[PRESETS.findIndex(x=>x.val===p)]||'').split(' ');
    return cs.map(c=>{
      const i=timbreIds.get(c.value),tag=sound(c,p);
      const group=c.dataset.group;
      const family=group==='pad'?(i===5?'strings':'synth'):group;
      const count=timbresDJ[i]?.find(x=>x[0]===tag)?.[1];
      // Zero means catalogue only, not a measured zero probability.
      const rare=count>0?Math.max(0,3-Math.log10(count)):0;
      const atypical=!!p&&!typical.includes(family);
      const manual=!!byId('djVoice'+i)?.value;
      const priority=(atypical?6:0)+rare+(manual?2:0)+(group==='perc'?4:0)+
        (c===lead?({light:-12,balanced:1,present:4,front:20}[mode]??1):0)+
        (c===lead&&byId('ipLead')?.value===c.value&&mode!=='light'?3:0);
      return {c,tag,priority};
    }).sort((a,b)=>b.priority-a.priority);
  }
  globalThis.prepareBalance78=async function(file,abc,style){
    try{
      const map=globalThis.ruachVoiceDJ;
      if(!file||!byId('ipSpace')?.checked||presence()==='light'||map?.file!==file||
          map.abc!==abc||!Array.isArray(map.frames)||!map.frames.some(Boolean)||
          !map.frames.every(x=>x===0||x===1))return null;
      const chosen=[...document.querySelectorAll('#ipInstChecks input:checked')];
      const lead=principal(chosen);
      if(!lead)return null;
      const tone=sound(lead,byId('ipPresetSel').value);
      const instrument=lead.dataset.group==='guitar'?'guitar':
        lead.dataset.group==='keys'&&/piano/i.test(tone)?'piano':null;
      if(!instrument||!style.toLowerCase().includes(tone.toLowerCase()))return null;
      const score=globalThis.YueInstrumental.parse(abc);
      const data=await readMix(file);
      const offset=align(score,data);
      if(offset===null||offset>.3||Math.abs(map.frames.length-data.energy.length)>3)return null;
      return {instrument,voice:map.frames.join('')};
    }catch{return null}
  };

  // INSTRU 9.0.1. Project a published recipe onto the controls without firing
  // style builders, re-running score preparation or reusing a stale audio File.
  function snapshotInstru91(){
    const state={};
    for(const id of ['ipPresetSel','ipIntensitySel','ipPresence','ipFreedom'])
      state[id]=byId(id)?.value;
    state.ipSpace=byId('ipSpace')?.checked;
    state.groups={};
    for(const c of document.querySelectorAll('#ipInstChecks input:checked')){
      const i=timbreIds.get(c.value);
      state.groups[sound(c,state.ipPresetSel)]=i;
    }
    return state;
  }
  function restoreInstru91(recipe,take){
    const req=recipe.request, saved=recipe.panel91||{};
    const slots=recipe.slots||[];
    const checks=Array.from(document.querySelectorAll('#ipInstChecks input'));
    const style=String(req.style||'');
    const words=style.toLowerCase().replace(/[.,]+$/,'').split(',').map(x=>x.trim());
    const set=(id,v)=>{const el=byId(id);if(el)el.value=v??'';};
    const preset=genres.findIndex(g=>words.includes(g.toLowerCase()));
    const energy=words.includes('powerful')?'peak':words.includes('soft')?'faithful':'club';
    const presence=words.some(t=>t.startsWith('prominent '))?'front':
      words.some(t=>t.startsWith('steady rhythmic '))?'present':
      words.some(t=>t.startsWith('subtle '))?'light':'balanced';
    revision++;variation=0;order=[];autoStyle=null;
    set('ipPresetSel',saved.ipPresetSel??PRESETS[preset]?.val);
    set('ipIntensitySel',saved.ipIntensitySel??energy);
    set('ipPresence',saved.ipPresence??presence);
    set('ipFreedom',saved.ipFreedom??50);
    byId('ipFreedom').oninput?.();
    byId('ipSpace').checked=saved.ipSpace??true;
    set('ipBackbone',req.backbone);
    set('ipVae',recipe.rs256?'':req.vae);
    set('ipCfgMusic',req.cfg_scale);
    set('ipCfgLyrics',req.cfg_lyrics);
    for(const c of checks)c.checked=false;
    set('ipLead','');
    displaySounds();
    for(const sel of document.querySelectorAll('#djSounds select'))sel.value='';
    const used=new Set(),extra=[];
    let lead='';
    for(const slot of slots){
      const ids=timbresDJ.map((group,i)=>group.some(([t])=>t===slot.tag)?i:-1).filter(i=>i>=0);
      const preferred=saved.groups?.[slot.tag];
      const i=ids.includes(preferred)?preferred:ids[0],c=checks[i];
      if(!c||used.has(c.dataset.group)||used.size>=3){extra.push(slot.tag);continue;}
      used.add(c.dataset.group);
      c.checked=true;
      set('djVoice'+i,slot.tag);
      if(slot.lead&&melodic(c))lead=c.value;
    }
    refreshLead();set('ipLead',lead);enforceInstrumentRules();displaySounds();
    set('instruAudio','');
    set('instruAbc',recipe.source);
    set('instruArrangement',req.lyrics);
    set('instruStyle',style);
    const report=byId('ipReport');
    report.textContent='Reprise · '+take+' · '+(slots.map(x=>x.tag).join(', ')||'style manuel')+
      (extra.length?' · Hors sélecteurs : '+extra.join(', '):'');
    byId('instruStyle').dispatchEvent(new Event('input',{bubbles:true}));
    updateCounter();
  }
  globalThis.instruSync91={snapshot:snapshotInstru91,restore:restoreInstru91};

  globalThis.instruPalette80={
    options:()=>timbresDJ.map((group,i)=>({name:INSTRUMENTS[i].label,tags:group.map(x=>x[0])})),
    capture:()=>{
      const selected=[...document.querySelectorAll('#ipInstChecks input:checked')];
      const lead=principal(selected);
      return selected.map(c=>({tag:sound(c,byId('ipPresetSel').value),lead:c===lead}));
    }
  };

  const genres=['hardtek','techno','trance','EDM','hard rock','reggae','techno','afro house','tech house','synthwave','funk','zouk','reggaeton','Hip-Hop','rock','pop','acoustic','orchestral'];
  function djPrompt(p,cs,level,abc,analysis=null){
    const genre=genres[PRESETS.findIndex(x=>x.val===p)];
    const lead=principal(cs);
    const ordered=lead?[lead,...cs.filter(x=>x!==lead)]:cs;
    const prefix=({light:'subtle ',present:'steady rhythmic ',front:'prominent '})[presence()]||'';
    const names=ordered.slice(0,3).map(c=>(c===lead?prefix:'')+sound(c,p));
    const energy=({peak:'powerful',faithful:'soft',club:'energetic'})[level];
    const tags=['Instrumental',genre,...names,energy];
    if(analysis?.role==='rhythmic backing')tags.push('rhythmic backing');
    if(analysis?.color && (variation||Number(byId('ipFreedom')?.value)>=75))tags.push(analysis.color);
    return [...new Set(tags.filter(Boolean))].join(', ');
  }
  let autoStyle=null;
  function applyStyle() {
    refreshLead();
    enforceInstrumentRules();
    const st = document.getElementById("instruStyle");
    if (!st) return;
    displaySounds();
    st.value=autoStyle=djPrompt(byId('ipPresetSel').value,[...document.querySelectorAll('#ipInstChecks input:checked')],byId('ipIntensitySel').value,byId('instruAbc')?.value||'');
    st.dispatchEvent(new Event("input", { bubbles: true }));
    updateCounter();
  }
const cache=new WeakMap();
function analyse(buffer){
 const rate=buffer.sampleRate, channels=Array.from({length:buffer.numberOfChannels},(_,i)=>buffer.getChannelData(i));
 const energy=[],bass=[],a=1-Math.exp(-2*Math.PI*150/rate),b=1-Math.exp(-2*Math.PI*30/rate);
 let low=0,dc=0;
 for(let i=0;i<buffer.length;){
   const start=i,stop=Math.min(buffer.length,i+Math.round(rate/10));
   let e=0,l=0;
   for(;i<stop;i++){
     let x=0;for(let j=0;j<channels.length;j++)x+=channels[j][i]/channels.length;
     low+=a*(x-low);dc+=b*(x-dc);e+=x*x;l+=(low-dc)**2;
   }
   energy.push(Math.sqrt(e/(stop-start)));bass.push(l/(e+1e-12));
 }
 return {version:5,energy,bass};
}
async function readMix(file){
 if(cache.has(file))return cache.get(file);
 const ctx=new OfflineAudioContext(1,1,16000);
 const data=analyse(await ctx.decodeAudioData(await file.arrayBuffer()));
 cache.set(file,data);return data;
}
function djSoundEnd(score){
  let end=0;
  for(const voice of Object.values(score.voices))
    for(const [t,p,d] of voice.notes)end=Math.max(end,t+d);
  return end;
}
function align(score,data){
 const e=data.energy,scale=600/score.bpm;
 const length=Math.ceil(djSoundEnd(score)*scale);
 const peaks=new Set();
 for(const voice of Object.values(score.voices))for(const [t] of voice.notes)peaks.add(Math.round(t*scale));
 const max=Math.min(300,e.length-length+1);
 if(max<0||!peaks.size)return null;
 const gate=e.reduce((x,y)=>Math.max(x,y),0)*.04;
 const first=e.findIndex(x=>x>gate);
 if(first<0)return null;
 const anchor=Math.max(0,first-Math.min(...peaks));
 if(anchor>max+3)return null;
 let best=-Infinity,shift=0;
 for(let k=0;k<=max;k++){
   let total=0;
   for(const p of peaks)total+=Math.max(0,(e[p+k]||0)-(e[p+k-1]||0));
   const value=total/peaks.size-gate*.06*Math.abs(k-anchor);
   if(value>best){best=value;shift=k}
 }
 return shift/10;
}
const byId=id=>document.getElementById(id);
function plan(abc,profile,offset){
  const parsed=globalThis.YueInstrumental.parse(abc);
  const {Vocal,Ins}=parsed.voices;
  const bars=Vocal.bars, sections=[];
  let count=0,pending='';
  parsed.lines.forEach((line,i)=>{
    if(line.startsWith('% '))pending=line.slice(2);
    if(parsed.musicLines[i]!=='Vocal')return;
    if(pending){sections.push({name:pending,index:count});pending=''}
    for(const bar of line.slice(0,-1).split('|'))count+=Number(/^Z([2-4])$/.exec(bar.trim())?.[1]||1);
  });
  if(!sections.length||sections[0].index!==0||count!==bars.length||!(parsed.bpm>0))
    throw Error('Vérifier les sections % et les mesures de la partition hybride.');
  const endTime=bars.at(-1)[0]+4*bars.at(-1)[2][0]/bars.at(-1)[2][1];
  const frame=q=>Math.round((offset+q*60/parsed.bpm)*10);
  const ok=a=>Array.isArray(a)&&a.every(n=>Number.isFinite(n)&&n>=0);
  const audio=profile?.version===5&&ok(profile.energy)&&ok(profile.bass)&&profile.bass.length===profile.energy.length&&
    frame(0)>=0&&frame(djSoundEnd(parsed))<=profile.energy.length+1;
  const stem=audio&&ok(profile.voice)&&Math.abs(profile.voice.length-profile.energy.length)<=3;
  const avg=a=>a.reduce((x,y)=>x+y,0)/(a.length||1);
  const seen={};
  const missingVoice=!stem && !Vocal.notes.length;
  const result=sections.map((s,i)=>{
    const start=bars[s.index]?.[0],end=bars[sections[i+1]?.index]?.[0]??endTime;
    if(!(end>start))throw Error('Section vide ou mal alignée.');
    const coverage=notes=>notes.reduce((sum,[t,p,d])=>sum+Math.max(0,Math.min(t+d,end)-Math.max(t,start)),0)/(end-start);
    const chordNames=Vocal.chords.filter(([t])=>t<end);
    let last='',changes=0;
    for(const [t,ch] of chordNames){if(t>=start&&last&&ch!==last)changes++;last=ch}
    const sample=a=>avg(a.slice(frame(start),frame(end)));
    const kind=s.name.toLowerCase().replace(/[\d _-]/g,'');
    const mid=audio?Math.floor((frame(start)+Math.min(frame(end),profile.energy.length))/2):0;
    const first=audio?avg(profile.energy.slice(frame(start),mid)):0;
    const second=audio?avg(profile.energy.slice(mid,frame(end))):0;
    const vocalBars=bars.slice(s.index,sections[i+1]?.index??bars.length).map(([time,duration])=>
      (stem && frame(time+duration)>profile.voice.length) || (stem && profile.voice.slice(frame(time),frame(time+duration)).some(Boolean)) ||
      Vocal.notes.some(([t,p,d])=>t<time+duration && t+d>time));
    let gap=0,run=0;
    for(const sung of vocalBars){run=sung?0:run+1;gap=Math.max(gap,run)}
    const freeBars=[];
    if(stem)for(let k=0;k<vocalBars.length;){
      const first=k;
      while(k<vocalBars.length&&!vocalBars[k])k++;
      if(k-first>=2)freeBars.push([first+1,k]);
      k++;
    }
    return {...s,kind,gap,missingVoice,stem,freeBars,length:(sections[i+1]?.index??bars.length)-s.index,bpm:parsed.bpm,
      slope:(second-first)/Math.max(first,second,.00001),repeat:seen[kind]=(seen[kind]||0)+1,v:coverage(Vocal.notes),ins:coverage(Ins.notes),
      changes,energy:audio?sample(profile.energy):null,bass:audio?sample(profile.bass):0,
      singing:stem?sample(profile.voice):0};
  });
  const mean=avg(result.map(s=>s.energy));
  if(audio)result.forEach((s,i)=>{
    const next=result[i+1];
    if(!next)return;
    s.nextRise=next.energy>s.energy+mean*.25;
    s.nextFall=next.energy<s.energy-mean*.25;
  });
  return {result,mean,mode:stem?'ABC + mix + voix':audio?'ABC + mix':'ABC seul'};
}
function principal(selected){
  return selected.find(c=>melodic(c)&&c.value===byId('ipLead')?.value)||order.find(c=>selected.includes(c))||selected.find(melodic);
}
const palettes=[
 ['rolling hardtek kickbass','filtered rave stabs','offbeat kick echoes','syncopated rave hits'],
 ['industrial techno pulse','metallic ghost hits','short rumble tails','staggered hats'],
 ['uplifting trance pulse','gated chord swells','rising broken chords','wide sustained chords'],
 ['festival EDM pump','sidechain swells','short drop accents','syncopated chord hits'],
 ['heavy live rock pulse','muted eighth notes','open power chords','tom pickups'],
 ['reggae one drop','dry offbeat chops','dub delay tails','laid back upstrokes'],
 ['club trance drive','pulsing filter','sixteenth note gates','alternating offbeats'],
 ['afro house pulse','cross rhythm taps','interlocking percussion','three against four accents'],
 ['tech house swing','shuffled hats','clipped chord stabs','ghost claps'],
 ['retro synthwave beat','gated tails','octave pulses','slow filter sweeps'],
 ['disco funk pocket','muted chops','sixteenth syncopation','handclap accents'],
 ['swaying zouk groove','soft anticipations','flowing offbeats','light syncopated chords'],
 ['dembow rhythm','dry rim accents','staggered claps','late offbeat chops'],
 ['half time trap beat','sparse hat rolls','triplet pickups','short snare echoes'],
 ['electro rock backbeat','muted downstrokes','open chord hits','tight tom fills'],
 ['pop backbeat','soft chord pulses','syncopated claps','layered downbeats'],
 ['acoustic pulse','broken chords','light brush accents','warm sustained chords'],
 ['orchestral pulse','soft ostinato','legato swells','short ensemble accents']
];
let variation=0;
function globalHints(result,mean,selected,preset){
  const total=result.reduce((a,s)=>a+s.length,0);
  const average=fn=>result.reduce((a,s)=>a+s.length*fn(s),0)/total;
  const vocal=average(s=>s.stem?s.singing:s.v);
  const protect=byId('ipSpace')?.checked!==false;
  const backing=protect&&(vocal>.25||result.some(s=>s.missingVoice));
  const lead=principal(selected);
  const role=backing?'rhythmic backing':average(s=>s.ins)>.35?'melodic motif':'';
  const freedom=Number(byId('ipFreedom')?.value??50);
  const changes=average(s=>s.changes/s.length);
  const colors=palettes[PRESETS.findIndex(x=>x.val===preset)]?.slice(1)||['light accents','syncopation','chord pulses'];
  const index=(Math.round(changes*4+vocal*3)+variation)%colors.length;
  const color=!freedom?'':variation||freedom>=75?colors[index]:
    backing&&lead?.dataset.group==='guitar'?'muted chords':average(s=>s.bass||0)>.28?'tight low end':'';
  const dynamic=mean>0&&result.some(s=>s.energy>mean*1.2)&&result.some(s=>s.energy<mean*.7)?'dynamic contrast':'';
  return {role,color,dynamic};
}
let revision=0;
async function applyArrangement(){
  const rev=++revision,arr=byId('instruArrangement'),status=byId('ipReport');
      const before=arr.value;
    const startStyle=byId('instruStyle').value;
  try{
    const file=byId('instruAudio')?.files?.[0],abc=byId('instruAbc')?.value.trim();
    if(!abc)throw Error('Relève la partition dans Ruach avant de lancer l’arrangement.');
    const score=globalThis.YueInstrumental.parse(abc);
    let profile=null,offset=0;
    status.textContent='Analyse locale du morceau…';
    if(file)try{
      const data=await readMix(file);
      const shift=align(score,data);
      if(shift!==null){profile=data;offset=shift}
    }catch{}
    if(rev!==revision)return;
    if(byId("instruStyle").value!==startStyle||arr.value!==before||abc!==byId('instruAbc').value.trim()||file!==byId('instruAudio')?.files?.[0]){
      status.textContent='Source modifiée. Relance Préparer l’instru.';return;
    }
    const map=globalThis.ruachVoiceDJ;
    if(profile && file && byId('ipSpace')?.checked && map?.file===file && map.abc===abc &&
       Array.isArray(map.frames) && map.frames.some(Boolean) && map.frames.every(x=>x===0||x===1)
       && Math.abs(map.frames.length-profile.energy.length)<=3)
      profile={...profile,voice:map.frames};
    const {result,mean,mode}=plan(abc,profile,offset);
    const selected=[...document.querySelectorAll('#ipInstChecks input:checked')];
    const preset=byId('ipPresetSel').value,level=byId('ipIntensitySel').value;
    const next=globalThis.YueInstrumental.lyricTags(abc);
    const tags=next.trim().split(/\s*\n\s*/);
    if(tags.length!==result.length||tags.some(t=>!/^\[[^:\[\]\r\n]+\]$/.test(t)))
      throw Error('Vérifie les sections de la partition ABC.');
    const st=byId('instruStyle');
    const base=djPrompt(preset,selected,level,abc);
    const manual=st.value.trim()&&st.value!==autoStyle&&st.value!==base;
    const missing=manual?selected.map(c=>sound(c,preset)).filter(t=>!st.value.toLowerCase().includes(t.toLowerCase())):[];
    if(!manual){
      st.value=autoStyle=djPrompt(preset,selected,level,abc,globalHints(result,mean,selected,preset));
      st.dispatchEvent(new Event('input',{bubbles:true}));
      updateCounter();
    }
    arr.value=next;
    arr.dispatchEvent(new Event('input',{bubbles:true}));
    status.textContent=(missing.length?'Timbres absents du style manuel · '+missing.join(', ')+'. Appliquer Style pour les intégrer. ':'')+tags.length+' sections natives · '+(manual?'style manuel conservé':'style adapté')+' · Version '+(variation+1)+' · liberté '+(byId('ipFreedom')?.value??50)+' % · Présence · '+(principal(selected)?byId('ipPresence').selectedOptions[0].text.split(' · ')[0]:'auto')+' · Mélodie · '+(principal(selected)?titleOf(principal(selected)):'selon le style')+'\n'+mode+(mode==='ABC seul'?' • mix absent, illisible ou calage incertain':' • début estimé '+offset.toFixed(1)+' s'+(profile&&score.voices.Ins.bars.at(-1).slice(0,2).reduce((a,b)=>a+b)*60/score.bpm+offset>profile.energy.length/10+.2?' • fin silencieuse hors mix':''))+(result[0].stem?' • Activité estimée sur la piste Leap Xe':result[0].missingVoice?' • Piste Vocal vide. Chant non mesuré, accompagnement prudent.':' • Notes Vocal ABC : '+score.voices.Vocal.notes.length)+'\n'+result.map(s=>s.name+' · mesure '+(s.index+1)+' · '+s.length+' mes. · '+(s.slope>.18?'montée':s.slope<-.18?'baisse':s.energy===null?'ABC':'stable')+(s.stem?' · activité Leap Xe '+Math.round(s.singing*100)+' % · ':s.missingVoice?' · voix inconnue · ':' · notes Vocal '+(s.v>0&&s.v<.005?'<1':Math.round(s.v*100))+' % · ')+s.changes+' changements'+(s.energy===null?'':' · énergie RMS '+s.energy.toFixed(3))).join('\n');
  }catch(e){status.textContent='V9.0 • '+e.message}
}
  document.addEventListener("click", (e) => {
    if (e.target.closest("#ipApplyBtn")) applyStyle();
    if (e.target.closest("#ipAutoArrBtn")) { variation=0; applyArrangement(); }
    if (e.target.closest("#ipVary")) { variation++; applyArrangement(); }
    if (e.target.closest("#ipComboBtn")) {
      const ps = document.getElementById("ipPresetSel"), isel = document.getElementById("ipIntensitySel"), cbs = [...document.querySelectorAll("#ipInstChecks input")];
      if (ps) ps.selectedIndex = 1 + Math.floor(Math.random() * PRESETS.length);
      if (isel) isel.selectedIndex = Math.floor(Math.random() * 3);
      cbs.forEach(cb => { cb.checked = false; cb.disabled = false; });
      const first = cbs[Math.floor(Math.random() * cbs.length)];
      first.checked = true;
      const compatible = cbs.filter(c => c !== first && c.dataset.group !== first.dataset.group);
      if (compatible.length) compatible[Math.floor(Math.random() * compatible.length)].checked = true;
      document.querySelectorAll('#djSounds select').forEach(x=>x.value='');
      variation=0; order=[]; byId("ipLead").value=""; applyStyle(); applyArrangement();
    }
    if (e.target.closest("#ipResetBtn")) { document.querySelectorAll('#djSounds select').forEach(x=>x.value=''); revision++; variation=0; byId("ipPresence").value="balanced"; byId("ipFreedom").value=50; byId("ipFreedom").oninput(); byId("ipReport").textContent="";
      const ps = document.getElementById("ipPresetSel"); if (ps) ps.value = "";
      const isel = document.getElementById("ipIntensitySel"); if (isel) isel.value = "club";
      document.querySelectorAll("#ipInstChecks input").forEach(cb => { cb.checked = false; cb.disabled = false; });
      refreshLead(); enforceInstrumentRules(); displaySounds();
      const st = document.getElementById("instruStyle"); if (st) { st.value = ""; st.dispatchEvent(new Event("input", { bubbles: true })); }
      updateCounter();
    }
  });
  document.addEventListener("change", (e) => { if (e.target.id === "ipPresetSel" || e.target.id === "ipIntensitySel" || e.target.closest("#ipInstChecks") || e.target.closest("#djSounds") || e.target.id==="ipLead" || e.target.id==="ipPresence") applyStyle(); });
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", mountInstruPro); else mountInstruPro();
})();
