// Original vector learning materials. No screenshots or textbook pages are used here.
import { extraMaterialTypes, renderYearMaterial } from "./year-materials.js";
const labels = {
  book: "书",
  ruler: "尺子",
  pencil: "铅笔",
  schoolbag: "书包",
  teacher: "老师",
};
const drawings = {
  book: '<path d="M20 30Q48 18 77 30V99Q48 85 20 96Z" fill="#8cb6a0"/><path d="M77 30Q106 18 135 30V96Q106 85 77 99Z" fill="#e6c689"/><path d="M26 35Q48 26 72 35V89Q48 78 26 87Z" fill="#fffdf5"/><path d="M82 35Q106 26 129 35V87Q106 78 82 89Z" fill="#fff9e9"/><path d="M77 31V98M34 44Q49 39 65 44M34 55Q49 50 65 55M91 44Q107 39 121 44M91 55Q107 50 121 55" stroke="#b6bca5" fill="none" stroke-width="2"/>',
  pencil:
    '<g transform="rotate(-35 80 60)"><rect x="22" y="45" width="103" height="24" rx="3" fill="#e9bd67"/><path d="M25 53H120M25 62H120" stroke="#ce9848" stroke-width="2"/><path d="M125 45L148 57L125 69Z" fill="#e3c6a6"/><path d="M140 53L148 57L140 61Z" fill="#4a584c"/><rect x="15" y="45" width="14" height="24" rx="4" fill="#d68f82"/><path d="M29 45V69" stroke="#b8bfba" stroke-width="5"/></g>',
  ruler:
    '<g transform="rotate(-14 80 60)"><rect x="13" y="35" width="132" height="47" rx="7" fill="#dfb777"/><rect x="17" y="39" width="124" height="38" rx="4" fill="#edcc91"/><path d="M28 40V59M40 40V51M52 40V59M64 40V51M76 40V59M88 40V51M100 40V59M112 40V51M124 40V59" stroke="#a77e45" stroke-width="2"/><circle cx="25" cy="69" r="3" fill="#fff5df"/></g>',
  schoolbag:
    '<path d="M60 27V19Q80 7 100 19V27" fill="none" stroke="#6b8e83" stroke-width="8"/><rect x="37" y="25" width="86" height="83" rx="23" fill="#719d8c"/><path d="M42 62H118V92Q118 102 105 102H55Q42 102 42 92Z" fill="#e1b57b"/><rect x="48" y="68" width="64" height="27" rx="8" fill="#edcc9b"/><path d="M46 53H114" stroke="#e6ede0" stroke-width="3"/><path d="M80 51V61" stroke="#ddc495" stroke-width="5"/><rect x="26" y="55" width="12" height="35" rx="5" fill="#567b6c"/><rect x="122" y="55" width="12" height="35" rx="5" fill="#567b6c"/>',
  teacher:
    '<rect x="15" y="19" width="130" height="76" rx="7" fill="#d6e5d3"/><rect x="21" y="25" width="118" height="61" rx="3" fill="#608373"/><path d="M96 39H122M96 51H118" stroke="#e5eddd" stroke-width="3"/><path d="M62 73Q33 75 28 110H100Q94 76 62 73Z" fill="#e0b17d"/><circle cx="62" cy="52" r="22" fill="#efd1b2"/><path d="M39 51Q35 23 63 26Q88 25 85 51Q67 50 55 36Q48 46 39 51Z" fill="#54644e"/><circle cx="55" cy="53" r="2" fill="#445445"/><circle cx="70" cy="53" r="2" fill="#445445"/><path d="M57 63Q62 67 68 62" fill="none" stroke="#af7960" stroke-width="2"/><path d="M85 84L111 65" stroke="#e5c2a0" stroke-width="9" stroke-linecap="round"/>',
  sun: '<circle cx="80" cy="59" r="27" fill="#e7bb62"/><path d="M80 17V9M80 100V109M39 59H29M121 59H132M49 28L42 21M111 89L118 96M49 89L42 96M111 28L118 21" stroke="#deb15e" stroke-width="4" stroke-linecap="round"/>',
  moon: '<path d="M106 15Q63 16 57 55Q54 90 88 108Q36 104 36 59Q37 18 77 11Q93 10 106 15Z" fill="#d9bf75"/><path d="M114 40V54M107 47H121M126 72V83M120 78H132" stroke="#b2c2a7" stroke-width="3"/>',
  water:
    '<path d="M80 12Q54 45 46 65Q32 102 79 108Q127 103 113 65Q106 45 80 12Z" fill="#91b9c5"/><path d="M56 74Q51 91 68 96" stroke="#d4e7e8" stroke-width="5" fill="none" stroke-linecap="round"/>',
  tree: '<path d="M79 54V109" stroke="#ae875b" stroke-width="10"/><ellipse cx="58" cy="51" rx="27" ry="29" fill="#93b18a"/><ellipse cx="95" cy="52" rx="29" ry="31" fill="#799c72"/><ellipse cx="79" cy="30" rx="26" ry="25" fill="#a7bf90"/>',
  leaf: '<path d="M43 94Q20 22 123 18Q135 95 43 94Z" fill="#91ac7a"/><path d="M37 104L109 34M56 86L55 60M73 68L98 68" stroke="#68885f" stroke-width="3" fill="none"/>',
  fire: '<path d="M79 9Q93 39 93 49Q107 41 111 37Q129 69 115 93Q96 121 63 108Q26 95 40 65Q53 37 57 35Q58 61 69 64Q83 44 79 9Z" fill="#dca56c"/><path d="M79 62Q89 81 91 90Q98 88 102 83Q108 105 85 110Q59 111 61 92Q62 79 79 62Z" fill="#f1d28e"/>',
};
export function illustration(name) {
  return `<svg viewBox="0 0 160 120" role="img" aria-label="${labels[name] || "教学插图"}">${drawings[name] || drawings.book}</svg>`;
}
const clean = (value) =>
  String(value ?? "").replace(
    /[&<>"']/g,
    (c) =>
      ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[
        c
      ],
  );

export function renderMaterial(material, speak) {
  if (extraMaterialTypes.has(material?.type))
    return renderYearMaterial(material, speak);
  const el = document.createElement("div");
  el.className = "learning-material";
  const type = material?.type;
  if (type === "glyphs") {
    el.classList.add("glyph-board");
    el.innerHTML = (material.items || [])
      .map(
        (g) =>
          `<button class="glyph ${String(g).length > 2 ? "glyph-wide" : ""}" aria-label="听${clean(g)}的读音">${clean(g)}</button>`,
      )
      .join("");
    el.querySelectorAll("button").forEach(
      (b) => (b.onclick = () => speak(b.textContent, "zh-CN")),
    );
    return el;
  }
  if (type === "counters") {
    const count = Math.max(0, Math.min(10, material.count));
    el.innerHTML = `<div class="counter-tray ${material.spread ? "spread" : ""}">${Array.from({ length: count }, (_, i) => `<button class="counter" aria-label="第${i + 1}个圆片" aria-pressed="false"><span></span></button>`).join("")}</div><p class="material-feedback" aria-live="polite">点一个，数一个。</p>`;
    const counted = new Set();
    el.querySelectorAll("button").forEach(
      (button, index) =>
        (button.onclick = () => {
          if (counted.has(index)) return;
          counted.add(index);
          button.classList.add("counted");
          button.setAttribute("aria-pressed", "true");
          button.innerHTML = `<span>${counted.size}</span>`;
          el.querySelector(".material-feedback").textContent =
            counted.size === count
              ? `最后数到${count}，一共有${count}个。`
              : `已经数了${counted.size}个。`;
        }),
    );
    return el;
  }
  if (type === "compare") {
    el.innerHTML = `<div class="compare-tray"><div class="compare-row ${material.differentSize ? "big" : ""}">${Array.from({ length: material.left }, () => '<span class="static-counter"></span>').join("")}</div><div class="compare-row ${material.spread ? "spread" : ""}">${Array.from({ length: material.right }, () => '<span class="static-counter"></span>').join("")}</div></div><p class="material-feedback">每个只数一次，也可以一个配一个。</p>`;
    return el;
  }
  if (type === "pairs") {
    el.innerHTML = `<div class="pair-tray">${Array.from({ length: material.people }, (_, i) => `<div class="pair-slot"><svg viewBox="0 0 80 80" aria-label="第${i + 1}个小朋友"><circle cx="40" cy="24" r="16" fill="#e6c5a0"/><path d="M16 70Q16 43 40 43Q64 43 64 70" fill="${["#92af8c", "#d8b181", "#9cb8bb", "#c4a694"][i % 4]}"/><circle cx="35" cy="23" r="1.6" fill="#56644d"/><circle cx="45" cy="23" r="1.6" fill="#56644d"/></svg><button class="pair-place" aria-label="给第${i + 1}个小朋友放杯子">＋</button></div>`).join("")}</div><p class="material-feedback" aria-live="polite">有${material.objects}个杯子，点下面的位置来配对。</p>`;
    let left = material.objects;
    el.querySelectorAll("button").forEach(
      (b) =>
        (b.onclick = () => {
          if (b.dataset.filled) return;
          if (left === 0) {
            el.querySelector(".material-feedback").textContent =
              "杯子已经分完了，还有小朋友没有杯子。";
            return;
          }
          left--;
          b.dataset.filled = "1";
          b.innerHTML =
            '<svg viewBox="0 0 60 50" aria-label="一个杯子"><path d="M12 8H40L37 41H16Z" fill="#e0ba7d"/><path d="M40 13Q55 13 52 27Q50 34 38 32" fill="none" stroke="#be995e" stroke-width="4"/></svg>';
          el.querySelector(".material-feedback").textContent = left
            ? `还剩${left}个杯子。`
            : material.people === material.objects
              ? "每人一个，没有剩余，同样多。"
              : "杯子分完了，看看有没有人还没配到。";
        }),
    );
    return el;
  }
  if (type === "objects" || type === "listenObjects") {
    const items = (material.items || []).filter((word) => drawings[word]);
    let target = items[0],
      round = 0;
    el.innerHTML = `${type === "listenObjects" ? '<button class="button listen-target">♫ 听一听，要找什么</button>' : ""}<div class="object-grid">${items.map((word) => `<button class="object-card" data-word="${word}" aria-label="${labels[word]}">${illustration(word)}${type === "objects" ? `<strong>${word}</strong><small>${labels[word]}</small>` : ""}</button>`).join("")}</div><p class="material-feedback" aria-live="polite">${type === "listenObjects" ? "先点听音按钮，再选择物品。" : "点一件物品，听听它的英文。"}</p>`;
    let heard = false;
    const instruction = () =>
      material.command ? material.command.replace("{word}", target) : target;
    el.querySelector(".listen-target")?.addEventListener("click", () => {
      heard = true;
      speak(instruction(), "en-US");
    });
    el.querySelectorAll(".object-card").forEach(
      (button) =>
        (button.onclick = () => {
          const word = button.dataset.word;
          if (type === "objects") {
            speak(word, "en-US");
            return;
          }
          const feedback = el.querySelector(".material-feedback");
          if (!heard) {
            feedback.textContent = "先听清楚，再来找一找。";
            return;
          }
          if (word !== target) {
            feedback.textContent = "再听一遍，想想是哪一件。";
            return;
          }
          feedback.textContent = `找到了，${target}。这是练习，可以继续听下一件。`;
          button.classList.add("found");
          setTimeout(() => button.classList.remove("found"), 700);
          round++;
          target = items[round % items.length];
          heard = false;
        }),
    );
    return el;
  }
  if (type === "position") {
    const positions = {
      above: [80, 17],
      below: [80, 103],
      left: [20, 61],
      right: [140, 61],
    };
    const [x, y] = positions[material.position] || positions.above;
    el.innerHTML = `<svg class="position-scene" viewBox="0 0 160 130" aria-label="红球在盒子的${{ above: "上面", below: "下面", left: "左边", right: "右边" }[material.position]}"><path d="M52 44L80 34L108 44V81L80 91L52 81Z" fill="#d9b889"/><path d="M52 44L80 55L108 44M80 55V91" stroke="#ba9866" fill="none" stroke-width="2"/><circle cx="${x}" cy="${y}" r="13" fill="#c67f6e"/><circle cx="${x - 4}" cy="${y - 4}" r="3" fill="#e6b2a1"/></svg>`;
    return el;
  }
  if (type === "train") {
    el.innerHTML =
      '<div class="train-direction">都朝这个方向前进 →</div><div class="train-line">' +
      ["#8da982", "#8cabb8", "#cb8b78"]
        .map(
          (color) =>
            `<svg viewBox="0 0 150 90" aria-label="同向小车"><path d="M20 45L36 16H95L116 45H132V69H15V45Z" fill="${color}"/><path d="M42 23H66V43H32ZM73 23H91L105 43H73Z" fill="#e8eee2"/><circle cx="40" cy="70" r="12" fill="#596851"/><circle cx="109" cy="70" r="12" fill="#596851"/></svg>`,
        )
        .join("") +
      "</div>";
    return el;
  }
  if (type === "day") {
    el.innerHTML = `<div class="scene-sky ${material.period === "night" ? "night" : ""}">${illustration(material.period === "night" ? "moon" : "sun")}<span>${material.period === "night" ? "Good night." : material.period === "afternoon" ? "Good afternoon!" : "Good morning!"}</span></div>`;
    return el;
  }
  if (type === "greeting" || type === "name") {
    el.innerHTML = `<div class="greeting-scene">${illustration("teacher")}<div><span class="speech-bubble">${type === "name" ? "My name is Lily." : "Hello!"}</span><span class="speech-bubble soft">${type === "name" ? "What’s your name?" : "Goodbye!"}</span></div></div>`;
    return el;
  }
  if (type === "action") {
    if (material.action === "eyes") {
      el.innerHTML =
        '<svg class="action-scene" viewBox="0 0 240 140" aria-label="张开的眼睛与闭上的眼睛"><path d="M20 45Q60 5 100 45Q60 85 20 45Z" fill="#fffdf3" stroke="#759273" stroke-width="4"/><circle cx="60" cy="45" r="17" fill="#9cac7e"/><circle cx="60" cy="45" r="8" fill="#4e6650"/><path d="M140 45Q180 81 220 45M154 56L149 65M169 62L168 73M188 62L190 73M205 56L212 65" fill="none" stroke="#759273" stroke-width="4"/><text x="60" y="112" text-anchor="middle" fill="#5a7250" font-size="17">Open</text><text x="180" y="112" text-anchor="middle" fill="#5a7250" font-size="17">Close</text></svg>';
      return el;
    }
    const sit = material.action === "sit";
    el.innerHTML = `<svg class="action-scene" viewBox="0 0 200 160" aria-label="${sit ? "坐下" : "听指令做动作"}"><circle cx="100" cy="35" r="21" fill="#e9c9a4"/><path d="M81 60H119L124 104H76Z" fill="#8faa91"/><path d="M83 104L${sit ? "63 122L56 145" : "81 145"}M117 104L${sit ? "136 122L142 145" : "120 145"}" fill="none" stroke="#687d68" stroke-width="10" stroke-linecap="round"/><path d="M80 68L56 92M120 68L143 89" stroke="#dfbc98" stroke-width="9" stroke-linecap="round"/>${sit ? '<path d="M69 112H132M72 114V151M129 114V151" stroke="#b69d76" stroke-width="5"/>' : ""}</svg><p class="material-feedback">${material.action === "eyes" ? "听清“睁开”还是“闭上”，再做动作。" : sit ? "Sit down, please." : "Stand up."}</p>`;
    return el;
  }
  el.innerHTML = `<div class="story-scene">${illustration("tree")}${illustration("leaf")}${illustration("sun")}</div>`;
  return el;
}
