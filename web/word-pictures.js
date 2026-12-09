// Original vector pictures for learning cards. These are practice supports;
// their labels and feedback are never treated as independent listening evidence.
const colours={red:'#ca7065',yellow:'#e6bf57',blue:'#78a9bd',green:'#82a77a',black:'#394740'};
const wrap=body=>`<svg viewBox="0 0 160 130" aria-hidden="true" focusable="false"><g stroke="#526454" stroke-width="3" stroke-linecap="round" stroke-linejoin="round">${body}</g></svg>`;
const dot=(x,y,r,fill)=>`<circle cx="${x}" cy="${y}" r="${r}" fill="${fill}"/>`;
const eyes=`${dot(64,57,3,'#394740')}${dot(96,57,3,'#394740')}`;
const drawings={
 apple:'<path d="M80 41C35 20 23 65 44 98C57 120 70 108 80 108C96 119 116 107 124 82C140 40 106 24 80 41Z" fill="#ce8173"/><path d="M80 43L84 19"/><path d="M86 28Q105 8 120 25Q103 40 86 28Z" fill="#91ad7f"/>',
 pear:'<path d="M79 32C60 30 66 60 48 78C20 117 137 127 114 80C99 60 97 32 79 32Z" fill="#c4c77d"/><path d="M80 34L89 13"/>',
 banana:'<path d="M31 36Q65 112 129 47Q115 120 62 112Q28 104 24 45Z" fill="#eaca70"/><path d="M32 43Q64 98 118 62" fill="none"/>',
 orange:`${dot(80,76,39,'#e4ac64')}<path d="M80 38V23M81 28Q102 8 120 27Q104 40 81 28Z" fill="#98b87f"/>`,
 desk:'<path d="M20 46H140V61H20Z" fill="#d8b482"/><path d="M33 62V115M126 62V115M42 63V91H118V63" fill="none" stroke-width="8"/>',
 chair:'<rect x="43" y="18" width="73" height="48" rx="5" fill="#a0b68b"/><path d="M43 58V114M116 58V114M41 78H119" fill="none" stroke-width="8"/>',
 blackboard:'<rect x="12" y="20" width="136" height="86" rx="5" fill="#537d6b"/><path d="M28 48H74M28 65H109M28 82H89" stroke="#f2ead2"/><path d="M30 109V121M130 109V121"/>',
 light:'<path d="M53 20H107L131 73H29Z" fill="#ead59c"/><path d="M80 75V110M53 114H107" fill="none" stroke-width="7"/>',
 bed:'<path d="M22 55V111M138 43V111" stroke-width="8"/><path d="M23 57H137V91H23Z" fill="#96b6bb"/><rect x="30" y="48" width="40" height="20" rx="8" fill="#faf5e3"/>',
 door:'<rect x="40" y="13" width="80" height="112" fill="#d4b284"/><rect x="50" y="24" width="60" height="92" fill="#e6c99d"/><circle cx="99" cy="76" r="4" fill="#526454"/>',
 box:'<path d="M28 47L80 23L135 47V102L80 124L28 101Z" fill="#d9bb91"/><path d="M28 47L80 72L135 47M80 72V123M55 36L108 60" fill="none"/>',
 ball:`${dot(80,68,48,'#9db9c4')}<path d="M34 59Q80 80 126 59M80 20Q49 67 80 116M80 20Q111 67 80 116" fill="none"/>`,
 car:'<path d="M20 66L41 58L55 36H104L122 58L142 65V96H20Z" fill="#b5c398"/><path d="M62 41H98L109 60H49Z" fill="#f6efdb"/><circle cx="48" cy="96" r="14" fill="#526454"/><circle cx="118" cy="96" r="14" fill="#526454"/>',
 train:'<path d="M19 52H71V96H19Z M78 38H135V96H78Z" fill="#96b5aa"/><path d="M29 31H47V52H29Z M84 46H126V67H84Z" fill="#e7cc8b"/><path d="M11 111H149M72 86H78"/><circle cx="34" cy="98" r="11" fill="#526454"/><circle cx="58" cy="98" r="11" fill="#526454"/><circle cx="93" cy="98" r="11" fill="#526454"/><circle cx="121" cy="98" r="11" fill="#526454"/>',
 plane:'<path d="M15 62L65 53L67 16H83L99 52L143 59Q157 66 141 72L100 76L83 113H67L65 79L15 77L26 69Z" fill="#afc6c7"/>',
 doll:`${dot(80,37,23,'#e7c7ab')}<path d="M61 62H99L114 105H46Z" fill="#cf9f97"/><path d="M62 69L32 85M98 69L128 85M64 106V121M97 106V121" fill="none" stroke-width="9"/><path d="M60 31Q80 1 101 31" fill="#927b64"/>${dot(72,38,2,'#394740')}${dot(88,38,2,'#394740')}`,
 bird:'<path d="M40 79Q17 43 48 42Q55 17 78 37Q117 27 126 67L148 75L127 83Q119 112 78 110Q45 110 40 79Z" fill="#d1bb7f"/><path d="M60 68Q86 42 101 73Q85 98 60 68Z" fill="#a8ba8d"/><circle cx="114" cy="56" r="4" fill="#394740"/><path d="M75 110V122M99 110V122"/>',
 fish:'<path d="M38 66Q83 18 126 67Q83 113 38 66L15 38V94Z" fill="#8eb3bd"/><circle cx="108" cy="62" r="4" fill="#394740"/><path d="M78 41Q61 66 78 91M83 40L90 23L108 42" fill="none"/>',
 eggs:'<path d="M67 84C62 28 33 27 27 77C17 119 73 125 67 84Z" fill="#faf0d8"/><path d="M132 82C127 26 98 25 92 75C82 117 138 123 132 82Z" fill="#e8cfaa"/>',
 rice:'<ellipse cx="80" cy="60" rx="58" ry="26" fill="#faf5e5"/><path d="M23 65Q29 117 80 119Q131 117 137 65Z" fill="#9bb5ad"/><path d="M43 48L49 42M61 54L67 48M82 44L88 38M100 54L106 48M75 64L81 58" stroke="#c5bc9c"/>',
 noodles:'<ellipse cx="80" cy="59" rx="58" ry="26" fill="#f8eac5"/><path d="M23 65Q29 117 80 119Q131 117 137 65Z" fill="#d4b888"/><path d="M40 56Q49 42 60 54T83 54T105 54T125 56M38 66Q50 53 63 65T88 65T119 65M83 53L123 12M93 57L135 17" stroke="#aa8d56" fill="none"/>',
 vegetables:'<ellipse cx="80" cy="103" rx="64" ry="18" fill="#e6d3a8"/><path d="M49 99Q15 91 25 63Q35 41 55 64Q60 31 82 45Q101 21 117 48Q146 58 126 85Q141 111 107 104Z" fill="#91b17b"/><path d="M77 100L79 62M79 84L53 72M79 84L106 63" fill="none"/>',
 chicken:'<ellipse cx="80" cy="106" rx="66" ry="15" fill="#ece2c7"/><ellipse cx="76" cy="75" rx="46" ry="30" fill="#c9a06f"/><path d="M98 87Q117 103 127 82L142 70" fill="#d4b17d" stroke-width="13"/><path d="M142 70L146 58M142 70L153 68" stroke="#eee6d4" stroke-width="8"/><path d="M42 73Q64 44 79 71Q64 90 42 73Z" fill="#b89161"/>',
 water:'<path d="M43 27H117L108 116H52Z" fill="#f3f6ed"/><path d="M48 61H112L106 111H54Z" fill="#94bdc8"/><path d="M56 74V98" stroke="#dcebf0" stroke-width="6"/>',
 juice:'<path d="M43 27H117L108 116H52Z" fill="#faf0dc"/><path d="M48 53H113L106 111H54Z" fill="#e8b76a"/><path d="M86 80L95 13L114 8" fill="none" stroke-width="5"/><circle cx="47" cy="54" r="16" fill="#dfa35b"/>',
 milk:'<path d="M55 14H102V33L114 47V120H43V47L55 33Z" fill="#fbf8e9"/><path d="M55 14H102V31H55Z M43 62H114V96H43Z" fill="#92b3be"/><path d="M62 76Q79 57 97 76Q79 94 62 76Z" fill="#fbf8e9"/>',
 tea:'<path d="M31 55H119V77Q117 115 76 115Q34 115 31 77Z" fill="#d4c597"/><path d="M120 60Q157 57 147 84Q142 95 118 94" fill="none" stroke-width="7"/><ellipse cx="75" cy="55" rx="43" ry="10" fill="#b5bd7e"/><path d="M55 39Q43 28 55 15M85 38Q75 24 85 12" fill="none" stroke="#99aaa0"/>',
 shirt:'<path d="M52 21L66 15L80 28L94 15L108 21L137 44L120 63L108 54V117H52V54L40 63L23 44Z" fill="#93b3bc"/><path d="M80 29V116M65 16L61 36L80 29L99 36L94 16" fill="none"/><circle cx="88" cy="54" r="2"/><circle cx="88" cy="75" r="2"/><circle cx="88" cy="96" r="2"/>',
 'T-shirt':'<path d="M52 22L64 16Q80 38 96 16L108 22L139 44L121 65L108 54V117H52V54L39 65L21 44Z" fill="#9ab98c"/>',
 skirt:'<path d="M53 23H107L135 115H25Z" fill="#d8b078"/><path d="M53 36H107M64 40L54 114M96 40L106 114" fill="none"/>',
 dress:'<path d="M61 15Q80 33 99 15L112 40L100 65L135 119H25L60 65L48 40Z" fill="#ce9e97"/><path d="M60 65H100" fill="none"/>',
 socks:'<path d="M35 18H68V82L82 101Q84 122 62 123L26 97Q18 88 35 70Z M92 18H125V77L140 97Q145 117 124 119L85 92Q77 82 92 65Z" fill="#9cb8c3"/><path d="M35 35H68M92 35H125"/>',
 shorts:'<path d="M43 24H117L131 109H88L80 69L72 109H29Z" fill="#c2bc85"/><path d="M42 39H119M80 41V69M49 40L46 61M111 40L114 61" fill="none"/>',
};

function animal(word) {
  if (!['cat','dog','tiger','monkey','bear'].includes(word)) return '';
  const fill={cat:'#d6b995',dog:'#b9a084',tiger:'#dfb26c',monkey:'#baa081',bear:'#c7ae8a'}[word];
  let ears='';
  if(word==='cat'||word==='tiger') ears='<path d="M39 47L37 15L64 32M97 32L123 15L121 48" fill="'+fill+'"/>';
  else if(word==='dog') ears='<ellipse cx="36" cy="55" rx="16" ry="32" fill="'+fill+'"/><ellipse cx="124" cy="55" rx="16" ry="32" fill="'+fill+'"/>';
  else ears=dot(42,34,18,fill)+dot(118,34,18,fill);
  const stripes=word==='tiger'?'<path d="M65 23L71 39M95 23L89 39M36 63L53 67M124 63L107 67M37 80L53 78M123 80L107 78" fill="none" stroke-width="5"/>':'';
  return ears+`<ellipse cx="80" cy="67" rx="47" ry="45" fill="${fill}"/>`+(word==='monkey'?'<ellipse cx="80" cy="72" rx="35" ry="31" fill="#e7d2ad"/>':'')+eyes+stripes+'<ellipse cx="80" cy="82" rx="20" ry="15" fill="#f0dfc3"/><path d="M74 77H86L80 84Z" fill="#526454"/><path d="M80 84V91M73 93Q80 98 87 93" fill="none"/>';
}

function face(word) {
  if(!['face','ear','eye','nose','mouth'].includes(word))return '';
  const highlight='#ca7769';
  return `<ellipse cx="80" cy="66" rx="44" ry="49" fill="#ead5b5"/><ellipse cx="32" cy="66" rx="10" ry="17" fill="${word==='ear'?highlight:'#ead5b5'}"/><ellipse cx="128" cy="66" rx="10" ry="17" fill="${word==='ear'?highlight:'#ead5b5'}"/>`+eyes+`<path d="M80 62L72 79H85" fill="none" stroke="${word==='nose'?highlight:'#526454'}" stroke-width="${word==='nose'?7:3}"/><path d="M65 92Q80 104 95 92" fill="none" stroke="${word==='mouth'?highlight:'#526454'}" stroke-width="${word==='mouth'?7:3}"/>`+(word==='eye'?'<ellipse cx="64" cy="57" rx="13" ry="9" fill="none" stroke="#ca7769" stroke-width="5"/>':'')+(word==='face'?'<ellipse cx="80" cy="66" rx="51" ry="57" fill="none" stroke="#ca7769" stroke-dasharray="5 6"/>':'');
}

function position(word) {
  if(!['on','in','under','near','behind'].includes(word))return '';
  const box='<rect x="50" y="54" width="67" height="49" rx="2" fill="#d5ba92"/>';
  const locations={on:[81,41],in:[83,77],under:[81,117],near:[25,88],behind:[106,47]};
  const [x,y]=locations[word];
  const ball=dot(x,y,word==='under'?11:13,'#8daab7');
  return (word==='behind'?ball+box:box+ball)+(word==='in'?'<path d="M51 67H116" stroke-dasharray="4 4"/>':'');
}

export function wordPicture(word) {
  if (colours[word]) return wrap(dot(80,67,44,colours[word]));
  const numbers=['one','two','three','four','five','six','seven','eight','nine','ten'];
  if(numbers.includes(word))return wrap(Array.from({length:numbers.indexOf(word)+1},(_,i)=>dot(26+(i%5)*27,46+Math.floor(i/5)*39,9,'#8fa982')).join(''));
  const body=drawings[word]||animal(word)||face(word)||position(word);
  return body?wrap(body):'';
}
