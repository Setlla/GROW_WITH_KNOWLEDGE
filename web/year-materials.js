// Visual teaching tools for the complete first-year course sequence.
import { wordPicture } from './word-pictures.js';
const clean = (value) =>
  String(value ?? "").replace(
    /[&<>"']/g,
    (c) =>
      ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[
        c
      ],
  );
const shapeNames = {
  triangle: "三角形",
  square: "正方形",
  rectangle: "长方形",
  circle: "圆",
  parallelogram: "平行四边形",
  cube: "正方体",
  cuboid: "长方体",
  sphere: "球",
  cylinder: "圆柱",
};
const shapes = {
  triangle:
    '<path d="M80 20L135 110H25Z" fill="#d9b374" stroke="#af8953" stroke-width="3"/>',
  square:
    '<rect x="38" y="25" width="85" height="85" fill="#8eae9a" stroke="#648976" stroke-width="3"/>',
  rectangle:
    '<rect x="20" y="36" width="120" height="65" fill="#9bbbc3" stroke="#789aa6" stroke-width="3"/>',
  circle:
    '<circle cx="80" cy="69" r="45" fill="#d5aa9b" stroke="#ac8170" stroke-width="3"/>',
  parallelogram:
    '<path d="M51 30H140L110 108H21Z" fill="#b9b894" stroke="#929673" stroke-width="3"/>',
  cube: '<path d="M80 17L130 45L80 74L30 45Z" fill="#c0d5b5"/><path d="M30 45L80 74V128L30 100Z" fill="#7e9d74"/><path d="M80 74L130 45V100L80 128Z" fill="#9db58f"/><path d="M80 17L130 45V100L80 128L30 100V45Z M30 45L80 74L130 45 M80 74V128" fill="none" stroke="#678460" stroke-width="2"/>',
  cuboid:
    '<path d="M48 23L143 49L110 75L15 49Z" fill="#e2c49b"/><path d="M15 49L110 75V117L15 91Z" fill="#c29b67"/><path d="M110 75L143 49V91L110 117Z" fill="#d5b27e"/><path d="M48 23L143 49V91L110 117L15 91V49Z M15 49L110 75L143 49 M110 75V117" stroke="#a58559" fill="none" stroke-width="2"/>',
  sphere:
    '<ellipse cx="80" cy="121" rx="43" ry="7" fill="#dbe0d3"/><circle cx="80" cy="66" r="47" fill="#99b5bd"/><path d="M108 30Q143 87 86 111Q129 109 128 66Q127 45 108 30Z" fill="#7f9ca8"/><ellipse cx="62" cy="43" rx="16" ry="11" fill="#c2d5d7"/><path d="M37 61Q79 83 123 61" stroke="#89a7af" fill="none" stroke-width="2"/>',
  cylinder:
    '<path d="M35 33V104Q80 134 125 104V33" fill="#d6b88c" stroke="#b2956c" stroke-width="2"/><ellipse cx="80" cy="33" rx="45" ry="17" fill="#ecdbb8" stroke="#b2956c" stroke-width="2"/><path d="M45 51V98" stroke="#e7cd9f" stroke-width="7" stroke-linecap="round"/>',
};
export const extraMaterialTypes = new Set([
  "numberBlocks",
  "clock",
  "shapes",
  "coins",
  "pattern",
  "vocabulary",
]);

export function renderYearMaterial(material, speak) {
  const element = document.createElement("div");
  element.className = "learning-material year-material";
  if (material.type === "numberBlocks") {
    const tens = Math.max(0, Math.min(10, Number(material.tens) || 0)),
      ones = Math.max(0, Math.min(9, Number(material.ones) || 0));
    element.innerHTML = `<div class="base-ten-board"><section><h3>十</h3><div class="ten-rods">${Array.from({ length: tens }, () => '<div class="ten-rod" aria-label="一捆十个">' + Array.from({ length: 10 }, () => "<span></span>").join("") + "</div>").join("")}</div></section><section><h3>一</h3><div class="one-blocks">${Array.from({ length: ones }, () => '<span aria-label="一个"></span>').join("")}</div></section></div><p class="material-feedback">${tens}个十和${ones}个一，合起来是 ${tens * 10 + ones}。</p>`;
    return element;
  }
  if (material.type === "clock") {
    const hour = (Number(material.hour) || 0) % 12,
      minute = Math.max(0, Math.min(59, Number(material.minute) || 0));
    const point = (angle, length) => [
      110 + Math.sin((angle * Math.PI) / 180) * length,
      110 - Math.cos((angle * Math.PI) / 180) * length,
    ];
    const [hx, hy] = point(hour * 30 + minute * 0.5, 49),
      [mx, my] = point(minute * 6, 72);
    element.innerHTML = `<svg class="learning-clock" viewBox="0 0 220 220" role="img" aria-label="${hour || 12}时${minute}分"><circle cx="110" cy="110" r="103" fill="#fffdf5" stroke="#c0a46f" stroke-width="7"/>${Array.from(
      { length: 12 },
      (_, i) => {
        const [x, y] = point(i * 30, 81);
        return `<text x="${x}" y="${y + 6}" text-anchor="middle" font-size="18" fill="#526b4f">${i || 12}</text>`;
      },
    ).join(
      "",
    )}<path d="M110 110L${hx} ${hy}" stroke="#536f51" stroke-width="8" stroke-linecap="round"/><path d="M110 110L${mx} ${my}" stroke="#b48f52" stroke-width="5" stroke-linecap="round"/><circle cx="110" cy="110" r="7" fill="#476346"/></svg><p class="material-feedback">短短的是时针，长长的是分针。</p><button class="button ghost clock-read">听听现在的时间</button>`;
    element.querySelector("button").onclick = () =>
      speak(`${hour || 12}时${minute ? minute + "分" : "整"}`, "zh-CN");
    return element;
  }
  if (material.type === "shapes") {
    const items = (material.items || []).filter((shape) => shapes[shape]);
    element.innerHTML =
      '<div class="shape-cards">' +
      items
        .map(
          (shape) =>
            `<button class="shape-card" data-shape="${shape}" aria-label="${shapeNames[shape]}"><svg viewBox="0 0 160 145" role="img" aria-label="${shapeNames[shape]}">${shapes[shape]}</svg><strong>${shapeNames[shape]}</strong></button>`,
        )
        .join("") +
      "</div>";
    element
      .querySelectorAll("button")
      .forEach(
        (button) =>
          (button.onclick = () =>
            speak(shapeNames[button.dataset.shape], "zh-CN")),
      );
    return element;
  }
  if (material.type === "coins") {
    const groups = [
      ["元", Math.max(0, Math.min(100, Number(material.yuan) || 0))],
      ["角", Math.max(0, Math.min(10, Number(material.jiao) || 0))],
      ["分", Math.max(0, Math.min(10, Number(material.fen) || 0))],
    ].filter(([, count]) => count);
    element.innerHTML =
      '<div class="money-board">' +
      groups
        .map(
          ([unit, count]) =>
            `<div class="money-group"><div class="money-token">1<span>${unit}</span></div><span class="money-times">× ${count}</span></div>`,
        )
        .join("") +
      '</div><p class="material-feedback">1元＝10角，1角＝10分。</p>';
    return element;
  }
  if (material.type === "pattern") {
    const items = material.items || [];
    element.innerHTML =
      '<div class="pattern-row">' +
      items
        .map(
          (item, index) =>
            `<div class="pattern-cell">${shapes[item] ? `<svg viewBox="0 0 160 145" aria-label="${shapeNames[item]}">${shapes[item]}</svg>` : `<span>${clean(item)}</span>`}<small>${index + 1}</small></div>`,
        )
        .join("") +
      '</div><p class="material-feedback">仔细观察，哪一组在重复？</p>';
    return element;
  }
  if (material.type === "vocabulary") {
    const items = material.items || [];
    const pictured=items.filter(item=>wordPicture(item.word));
    function cards() {
      element.innerHTML = (pictured.length>=3?'<button class="button secondary" id="audio-practice">听词找图 →</button>':'')+
      '<div class="vocabulary-cards">' +
      items
        .map(
          (item, index) =>
            `<button class="vocabulary-card" data-index="${index}">${wordPicture(item.word)}<strong>${clean(item.word)}</strong><span>${clean(item.meaning)}</span></button>`,
        )
        .join("") +
      '</div><p class="material-feedback">点一张卡片，听清楚再读一读。</p>';
    element
      .querySelectorAll(".vocabulary-card")
      .forEach(
        (button) =>
          (button.onclick = () =>
            speak(items[Number(button.dataset.index)].word, "en-US")),
      );
      element.querySelector('#audio-practice')?.addEventListener('click',round);
    }
    function round() {
      // Fisher-Yates: target and location vary independently. This is teaching
      // practice only; its feedback is not submitted as assessment evidence.
      const shuffled=pictured.slice();
      for(let i=shuffled.length-1;i>0;i--){const j=Math.floor(Math.random()*(i+1));[shuffled[i],shuffled[j]]=[shuffled[j],shuffled[i]];}
      const candidates=shuffled.slice(0,3);
      const target=candidates[Math.floor(Math.random()*candidates.length)];
      element.innerHTML='<p>先听一听，再找出它。可以再听一次。</p><div class="reader-bar"><button class="button" id="play-word">♫ 播放英语</button><button class="button ghost" id="show-cards">回到字卡</button></div><div class="vocabulary-cards audio-choices">'+candidates.map((item,index)=>`<button class="vocabulary-card audio-choice" data-index="${index}" aria-label="${clean(item.meaning)}">${wordPicture(item.word)}</button>`).join('')+'</div><p class="material-feedback" role="status" aria-live="polite">点“播放英语”，听清楚再选。</p><button class="button secondary" id="another-word">换一题</button>';
      const feedback=element.querySelector('.material-feedback');
      let heard=false;
      element.querySelector('#play-word').onclick=()=>{heard=true;speak(target.word,'en-US');feedback.textContent='找到你听到的那一个。';};
      element.querySelectorAll('.audio-choice').forEach(button=>button.onclick=()=>{
        if(!heard){feedback.textContent='先点播放，听一听。';return;}
        if(candidates[Number(button.dataset.index)].word===target.word){
          feedback.textContent=`找到了，${target.word}。${target.meaning}！再换一题试试。`;
          button.classList.add('matched');
          element.querySelectorAll('.audio-choice').forEach(choice=>choice.disabled=true);
        }else{
          feedback.textContent='再听一次，慢慢找。需要的话，可以回到字卡学一学。';
        }
      });
      element.querySelector('#show-cards').onclick=cards;
      element.querySelector('#another-word').onclick=round;
    }
    cards();
    return element;
  }
  return element;
}
