import { renderMaterial } from "./materials.js";
const root = document.querySelector("#app");
const names = { chinese: "语文", math: "数学", english: "英语" };
const icons = { chinese: "文", math: "∑", english: "Aa" };
let catalog = [],
  subjects = [],
  sourceBooks = [],
  coverageData = [],
  saved = { progress: {}, observations: {}, attempts: [] };
let resourceGrade = 1,
  resourceSubject = "all",
  resourceJobs = [],
  resourceTimer = null;
let draftWrites = Promise.resolve(),
  bookmarkWrites = Promise.resolve(),
  draftSerial = 0;
let narration = false,
  lastNarrated = "";
let selectedObservation = null;
let filter = "all",
  activeLesson = null,
  stage = "teach",
  step = 0,
  answers = [],
  hints = 0,
  mode = "check",
  result = null,
  assessment = null;
const esc = (value) =>
  String(value ?? "").replace(
    /[&<>"']/g,
    (c) =>
      ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[
        c
      ],
  );
const allLessons = () =>
  subjects.flatMap((s) =>
    s.units.flatMap((u) =>
      u.lessons.map((l) => ({ ...l, subject: s.subject, unit: u })),
    ),
  );
const lessonById = (id) => allLessons().find((l) => l.id === id);
const bookById = (id) => catalog.find((b) => b.id === id);
const lessonSource = (l) =>
  l.source || {
    bookId: l.unit.bookId,
    pdfPage: Number.parseInt(l.unit.textbookPages, 10) + 5,
    printedPage: l.unit.textbookPages,
  };
function recommendations() {
  const lessons = allLessons();
  return Object.keys(names)
    .map((subject) =>
      lessons.find(
        (l) => l.subject === subject && !saved.progress[l.id]?.independent,
      ),
    )
    .filter(Boolean)
    .sort((a, b) => {
      const last = (subject) =>
        Math.max(
          0,
          ...lessons
            .filter((l) => l.subject === subject)
            .map((l) => Date.parse(saved.progress[l.id]?.lastAt) || 0),
        );
      return last(a.subject) - last(b.subject);
    });
}
function persistDraft() {
  if (!activeLesson || !["teach", "quiz",'task'].includes(stage)) return draftWrites;
  const draft = {
    lessonId: activeLesson.id,
    revision: activeLesson.revision,
    stage,
    step,
    answers: [...answers],
    hints,
    mode,
    assessmentId: assessment?.id,
  };
  const serial = ++draftSerial;
  saved.drafts ||= {};
  saved.drafts[draft.lessonId] = draft;
  const status = root.querySelector("#draft-status");
  if (status) status.textContent = "正在保存学习位置…";
  draftWrites = draftWrites
    .catch(() => {})
    .then(() => api("/api/drafts", draft))
    .then(() => {
      const current = root.querySelector("#draft-status");
      if (current && activeLesson?.id === draft.lessonId && serial===draftSerial)
        current.textContent = "学习位置已保存，可稍后继续";
    })
    .catch((error) => {
      const current = root.querySelector("#draft-status");
      if (current && serial===draftSerial)
        current.textContent = "学习位置尚未保存，请保持页面打开并重试";
      throw error;
    });
  draftWrites.catch(() => {});
  return draftWrites;
}
function toast(message) {
  const el = document.querySelector("#toast");
  el.textContent = message;
  el.classList.add("visible");
  setTimeout(() => el.classList.remove("visible"), 3500);
}
async function api(path, body) {
  const res = await fetch(
    path,
    body
      ? {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(body),
        }
      : {},
  );
  const data = await res.json();
  if (!res.ok)
    throw new Error(
      res.status === 404 && path.startsWith("/api/")
        ? "平台服务正在更新，请重启平台后刷新页面"
        : data.error || "暂时无法连接，请重试",
    );
  return data;
}
function route() {
  return location.hash.slice(1) || "home";
}
function link(path, text, cls = "button") {
  return `<a href="#${esc(path)}" class="${cls}">${text}</a>`;
}
function shell(body, current = "home") {
  const parentMode = [
    "parent",
    "books",
    "resources",
    "coverage",
    "guide",
  ].includes(current);
  const nav = parentMode
    ? [
        ["parent", "◉", "家长中心"],
        ["books", "▧", "教材资源"],
        ["resources", "↓", "添加教材"],
        ["coverage", "▤", "内容覆盖"],
      ]
    : [
        ["home", "⌂", "今天学习"],
        ["courses", "▤", "我的课程"],
        ["reviews", "◷", "复习一下"],
      ];
  root.innerHTML = `<div class="layout"><aside class="sidebar"><a class="brand" href="#home"><span class="brand-icon">芽</span><span>知芽<small>GROW WITH KNOWLEDGE</small></span></a><nav class="nav" aria-label="主导航">${nav.map(([id, i, t]) => link(id, `<span class="nav-icon">${i}</span>${t}`, current === id ? "active" : "")).join("")}</nav><div class="sidebar-foot">以教材为起点<br>让每一次前进，都有依据<div class="profile"><span class="avatar">芽</span><span>家庭学习档案<br><small>本地试用 · 能力进阶</small></span></div></div></aside><main class="main"><header class="topbar"><span class="breadcrumb">学习空间 / ${nav.find((x) => x[0] === current)?.[2] || "我的课堂"}</span><span class="tag">一年级教材 · 不以年龄设限</span></header>${body}<footer class="footer"><span>知芽 ZHIYA · 一步一步，学会更多</span><span>本地家庭试用版 · 教材课程持续建设中</span></footer></main></div>`;
  const switcher = root.querySelector(".topbar .tag");
  switcher.outerHTML = link(
    parentMode ? "home" : "parent",
    parentMode ? "← 回到孩子学习" : "家长入口",
    "tag parent-switch",
  );
}
function heading(kicker, title, sub, extra = "") {
  return `<div class="heading"><div><p class="eyebrow">${kicker}</p><h1>${title}</h1><p class="subtitle">${sub}</p></div>${extra}</div>`;
}
const art = `<svg viewBox="0 0 360 240" aria-hidden="true"><ellipse cx="184" cy="206" rx="135" ry="12" fill="#d9e2cd"/><path d="M92 164L189 139L280 166L184 193Z" fill="#b9c9a0"/><path d="M92 164V184L184 213V193Z" fill="#f9fbf2"/><path d="M184 193L280 166V186L184 213Z" fill="#d6dfc9"/><path d="M101 160L188 137L274 163L184 189Z" fill="#698962"/><path d="M111 132L204 110L269 135L177 160Z" fill="#efdcae"/><path d="M111 132V150L177 176V160Z" fill="#fff9e8"/><path d="M177 160L269 135V151L177 176Z" fill="#e1d0a6"/><path d="M121 126L202 106L264 129L177 153Z" fill="#c79e60"/><path d="M161 100Q127 61 106 77Q97 110 161 121Z" fill="#70956b"/><path d="M167 101Q171 48 207 48Q223 85 167 115Z" fill="#8dad79"/><path d="M164 134Q159 104 171 78" fill="none" stroke="#476b49" stroke-width="4"/><path d="M145 115H190L183 143H153Z" fill="#e2b78c"/><circle cx="261" cy="72" r="21" fill="#f0dda5"/><path d="M250 73L258 81L273 65" fill="none" stroke="#b18d45" stroke-width="3"/><path d="M81 99V114M74 106H88M226 28V40M220 34H232" stroke="#b2c09e" stroke-width="2"/><circle cx="305" cy="118" r="4" fill="#b2c09e"/></svg>`;
function home() {
  const lessons = allLessons();
  const started = Object.keys(saved.progress).length;
  const recommended = recommendations();
  const next = recommended[0] || lessons[0];
  const due = lessons.filter(
    (l) =>
      saved.progress[l.id]?.dueAt &&
      new Date(saved.progress[l.id].dueAt) <= new Date(),
  );
  shell(
    `${heading("A LITTLE EVERY DAY", "今天，学会一点新知识", "从清楚的讲解开始，在独立尝试中慢慢前进。", `<span class="tag">${new Date().toLocaleDateString("zh-CN", { month: "long", day: "numeric", weekday: "long" })}</span>`)}<section class="hero"><div class="hero-copy"><p class="eyebrow">LEARN · THINK · GROW</p><h2>扎实学会，<br>再向前一步。</h2><p>沿着教材建立知识，用自己的理解完成练习。每个孩子，都可以有自己的进度。</p>${next ? link("lesson/" + next.id, "开始今天的学习 <span>↗</span>") : link("books", "先看看教材")}</div><div class="hero-art">${art}</div></section><div class="section-head"><h2>三门主线，一起成长</h2>${link("courses", "查看全部课程 →", "small-link")}</div><section class="grid3">${Object.keys(
      names,
    )
      .map((id) => {
        const ls = lessons.filter((l) => l.subject === id);
        return `<a class="card subject-card ${id}" href="#courses/${id}"><span class="arrow">↗</span><div class="subject-icon">${icons[id]}</div><h3>${names[id]}</h3><p>${{ chinese: "听得懂，认得出，说得清。", math: "从数量出发，理解每一步。", english: "跟着教材，听懂也会表达。" }[id]}</p><span class="meta">${ls.length} 节样例短课 · ${ls.filter((l) => saved.progress[l.id]?.independent).length} 节独立完成</span></a>`;
      })
      .join(
        "",
      )}</section><div class="lower"><section><div class="section-head"><h2>接下来学什么</h2><small>教材主线 · 按能力前进</small></div><div class="card">${
      recommended.map(lessonRow).join("") ||
      '<div class="empty">样例课已完成，可以进行跨日复测或阅读教材。</div>'
    }</div></section><section><div class="section-head"><h2>学习的小脚印</h2><small>看见真实进步</small></div><div class="card"><div class="row-between"><h3>${started} 节课已有学习记录</h3><span class="subject-icon" style="background:#edf2e7;color:#63825c;font-size:20px;margin:0">✓</span></div><p>不只记录“做过”，也区分提示、独立完成和隔天是否还会。</p>${due.length ? due.map((l) => link("review/" + l.id, `复习：${esc(l.title)}`, "button ghost")).join(" ") : '<div class="notice">暂时没有到期复习。完成独立验证后，隔天再来看看是否仍然记得。</div>'}</div></section></div>`,
    "home",
  );
}
function lessonRow(l) {
  const status = saved.progress[l.id]?.status || "还未开始";
  return `<div class="lesson-row"><span class="lesson-num">${icons[l.subject]}</span><div class="lesson-info"><h3>${esc(l.title)}</h3><p>${names[l.subject]} · 约${l.duration}分钟 · ${esc(status)}</p></div>${link("lesson/" + l.id, "学习 →", "small-link")}</div>`;
}
function courses(subject = "all", term = "a") {
  if (!["a", "b"].includes(term)) term = "a";
  const selected = (
    subject === "all" ? subjects : subjects.filter((s) => s.subject === subject)
  ).map((s) => ({
    ...s,
    units: s.units.filter((unit) => unit.bookId.endsWith(term)),
  }));
  const lessonCount = selected.reduce(
    (sum, s) =>
      sum + s.units.reduce((subtotal, u) => subtotal + u.lessons.length, 0),
    0,
  );
  shell(
    `${heading("YOUR LEARNING PATH", "我的课程", "认真听一小段，再自己试一试。")}<div class="course-toolbar"><div class="filters">${["all", ...Object.keys(names)].map((s) => link("courses/" + s + "/" + term, s === "all" ? "全部科目" : names[s], `filter ${s === subject ? "active" : ""}`)).join("")}</div><div class="filters term-filters" aria-label="选择上下册">${[
      ["a", "一年级上册"],
      ["b", "一年级下册"],
    ]
      .map(([value, label]) =>
        link(
          "courses/" + subject + "/" + value,
          label,
          `filter ${value === term ? "active" : ""}`,
        ),
      )
      .join(
        "",
      )}</div></div><p class="subtitle course-count">${term === "a" ? "上册" : "下册"} · ${lessonCount}节配套短课</p>${selected.map((s) => s.units.map((unit) => `<section class="course-unit" data-book="${unit.bookId}"><div class="unit-top"><div><h2>${names[s.subject]} · ${esc(unit.title.replace(/（[^）]*(样例|原创配套)[^）]*）/g, ""))}</h2><p>${unit.lessons.length}节短课 · 按自己的节奏前进</p></div></div><div class="card">${unit.lessons.map((l) => lessonRow({ ...l, subject: s.subject })).join("")}</div></section>`).join("")).join("")}<div class="notice">需要帮助时可以求助，学清楚后就继续向前。</div>`,
    "courses",
  );
}
function books() {
  const shown =
    filter === "all" ? catalog : catalog.filter((b) => b.subject === filter);
  shell(
    `${heading("A SHELF OF POSSIBILITIES", "教材书架", "完整教材留在本地，随时阅读，也可以下载保存。", `<span class="tag">${catalog.length} 本已校验教材</span>`)}<div class="filters">${["all", ...Object.keys(names)].map((s) => `<button class="filter ${s === filter ? "active" : ""}" data-filter="${s}">${s === "all" ? "全部教材" : names[s]}</button>`).join("")}</div><section class="book-grid">${shown.map((b) => `<article class="card book"><a class="book-cover" href="#reader/${b.id}"><img src="${esc(b.cover)}" alt="${esc(b.title)}封面" loading="lazy"></a><h3>${esc(b.title)}</h3><p>${esc(b.edition)}</p><div class="meta">${b.pages} 页 · ${(b.bytes / 1048576).toFixed(1)} MB · PDF已校验</div><div class="book-actions">${link("reader/" + b.id, "打开教材")}<a class="button secondary" href="${b.file}" download="${esc(b.title)}.pdf">下载 PDF ↓</a></div><p class="meta">${esc(b.versionNote)}</p><details><summary class="small-link">来源与校验</summary><p class="meta">SHA256：${b.sha256}<br><a href="${esc(b.sourceUrl)}" target="_blank" rel="noopener">仓库原始文件 ↗</a></p></details></article>`).join("")}</section><div class="notice">本地家庭学习参考。教材版权归原权利人，当前下载不代表已取得对外再发布权限。仓库版本需与当前学校用书另行核对。</div>`,
    "books",
  );
  root.querySelectorAll("[data-filter]").forEach(
    (b) =>
      (b.onclick = () => {
        filter = b.dataset.filter;
        books();
      }),
  );
  const tools = document.createElement("div");
  tools.className = "reader-bar";
  tools.innerHTML =
    link(
      "resources",
      `按需添加教材 · ${sourceBooks.length} 本资源`,
      "button secondary",
    ) + link("coverage", "查看教材内容覆盖", "button ghost");
  root.querySelector(".filters").before(tools);
  root.querySelectorAll(".book").forEach((card, index) => {
    const book = shown[index],
      reading = saved.reading?.[book.id];
    if (reading) {
      const button = card.querySelector(".book-actions a");
      button.textContent = `继续第${reading.page}页`;
      button.href = `#reader/${book.id}/${reading.page}`;
    }
  });
}
function reader(id, pageNumber) {
  const b = bookById(id);
  if (!b) return notFound();
  const page = Math.min(
    b.pages,
    Math.max(
      1,
      Math.trunc(Number(pageNumber) || saved.reading?.[id]?.page || 1),
    ),
  );
  shell(
    `${heading("TEXTBOOK READER", esc(b.title), `${esc(b.edition)} · ${b.pages}个PDF页面`)}<div class="reader-bar">${link("books", "← 返回书架", "button secondary")}<a class="button secondary" href="${b.file}#page=${page}" target="_blank" rel="noopener">原始PDF ↗</a><a class="button secondary" href="${b.file}" download="${esc(b.title)}.pdf">下载教材 ↓</a></div><form class="reader-bar" id="page-form"><button class="button secondary" type="button" id="prev-page" ${page === 1 ? "disabled" : ""}>← 上一页</button><label>PDF第 <input id="page-number" type="number" min="1" max="${b.pages}" value="${page}" aria-label="PDF页码" style="width:65px;padding:9px;border:1px solid #dce3d5;border-radius:6px"> / ${b.pages} 页</label><button class="button secondary" type="submit">跳转</button><button class="button" type="button" id="next-page" ${page === b.pages ? "disabled" : ""}>下一页 →</button></form><p class="subtitle" style="margin-bottom:15px">PDF页码包含封面，可能与教材纸面页码不同。支持平板双指缩放页面。</p><div class="page-view"><img id="textbook-page" src="/api/pages/${b.id}/${page}" alt="${esc(b.title)} PDF第${page}页"><p id="page-error" hidden>本页加载失败，请刷新或打开原始PDF。</p></div>`,
    "books",
  );
  const go = (n) => {
    location.hash = `reader/${id}/${n}`;
  };
  root.querySelector("#prev-page").onclick = () => go(page - 1);
  root.querySelector("#next-page").onclick = () => go(page + 1);
  root.querySelector("#page-form").onsubmit = (e) => {
    e.preventDefault();
    const n = Number(root.querySelector("#page-number").value);
    if (Number.isInteger(n) && n >= 1 && n <= b.pages) go(n);
  };
  root.querySelector("#textbook-page").onerror = () =>
    (root.querySelector("#page-error").hidden = false);
  const image = root.querySelector("#textbook-page");
  const savePosition = () => {
    if (!image.isConnected) return;
    saved.reading ||= {};
    saved.reading[id] = { book_id: id, page };
    bookmarkWrites = bookmarkWrites
      .catch(() => {})
      .then(() => api("/api/bookmarks", { bookId: id, page }));
    bookmarkWrites.catch(() => toast("阅读位置尚未同步，教材仍可继续阅读"));
  };
  image.onload = savePosition;
  if (image.complete && image.naturalWidth) savePosition();
}
async function startLesson(id, review = false) {
  const lesson = lessonById(id);
  if (!lesson) return notFound();
  const currentRoute = route();
  const draft = saved.drafts?.[id];
  const nextMode = review ? 'review' : 'check';
  const canResume = draft && draft.revision===lesson.revision && draft.mode===nextMode;
  shell('<div class="loading">正在准备这次的小任务…</div>');
  let session;
  try {
    session = await api('/api/assessments',{lessonId:id,revision:lesson.revision,mode:nextMode,resumeId:canResume?draft.assessmentId:null});
  } catch(error) {
    if (route()===currentRoute) shell(`<div class="card error">${esc(error.message)}<p>${link('home','返回首页')}</p><button class="button" onclick="location.reload()">重新加载</button></div>`);
    return;
  }
  if (route()!==currentRoute) return;
  assessment = session;
  activeLesson = {...lesson,questions:session.questions};
  stage = review ? "quiz" : "teach";
  step = 0;
  answers = new Array(activeLesson.questions.length).fill(null);
  hints = 0;
  mode = nextMode;
  result = null;
  if (
    canResume && (draft.assessmentId===session.id || (!draft.assessmentId && session.formId==='core')) && draft.answers.length===session.questions.length
  ) {
    stage = draft.stage;
    step = draft.step;
    answers = [...draft.answers];
    hints = draft.hints;
  }
  classroom();
  persistDraft();
}
function classroom() {
  const l = activeLesson;
  if (!l) return;
  const st = stage === "teach" ? l.steps[step] : null;
  const q = stage === "quiz" ? l.questions[step] : null;
  const task=stage==='task'?l.manualTasks[step]:null;
  const currentSpoken=st?(st.childText||st.text):task?(task.childPrompt||task.prompt):q?(q.spoken||q.childPrompt||q.prompt):'';
  const currentLanguage=q?.spoken?'en-US':'zh-CN';
  const glyphQuestion =
    !!q &&
    l.subject === "chinese" &&
    q.options.every((option) => /^[\u3400-\u9fff]{1,2}$/.test(option));
  const total = stage === "teach" ? l.steps.length : stage==='task'?l.manualTasks.length:l.questions.length;
  let body = "";
  if (stage === "teach")
    body = `<p class="eyebrow">学一点 · ${step + 1} / ${total}</p><h2>${esc(st.childTitle || st.title)}</h2><p>${esc(st.childText || st.text)}</p><div id="lesson-material"></div><button class="button ghost" id="speak">♫ 听一听</button>`;
  if (stage === "quiz")
    body = `<p class="eyebrow">${mode === "review" ? "复习一下" : "自己试试"} · ${step + 1} / ${total}</p><h2>${esc(glyphQuestion ? "听一听，找到这个字。" : q.childPrompt || q.prompt)}</h2><button class="button ghost" id="speak">${q.spoken ? "♫ 听英语" : "♫ 听题目"}</button><div class="options ${glyphQuestion ? "glyph-options" : ""}">${q.options.map((o, i) => `<button class="option ${answers[step] === i ? "selected" : ""}" data-answer="${i}"><span>${String.fromCharCode(65 + i)}.</span> ${esc(o)}</button>`).join("")}</div><button class="button ghost" style="margin-top:18px" id="hint">需要帮助</button><div id="hint-panel"></div>`;
  if(task)body=`<p class="eyebrow">动手做 · ${step+1} / ${total}</p><h2>${esc(task.title)}</h2><p>${esc(task.childPrompt||task.prompt)}</p><div class="hands-on-invitation"><span>想一想 · 做一做 · 说一说</span></div><button class="button ghost" id="speak">♫ 听一听任务</button>`;
  if (stage === "result")
    body = `<p class="eyebrow">今天又前进了一点</p><h2>${answers.includes(-1) ? "有些留到下次再学" : result.score === result.total && hints === 0 ? "这次独立完成了" : "再练一点，就会更熟悉"}</h2><p>答对 ${result.score} 题${answers.includes(-1) ? `，${answers.filter((a) => a === -1).length} 题留到下次` : ""}。现在一起看看吧。</p>${l.questions.map((q, i) => `<div class="feedback"><strong>${answers[i] === -1 ? "下次再试" : answers[i] === q.answer ? "✓" : "再想想"} ${esc(q.childPrompt || q.prompt)}</strong><br>${answers[i] === -1 ? "先学清楚，再来试。" : esc(q.explanation.split("。")[0] + "。")}</div>`).join("")}<div class="notice">休息一下。过一天，再换个例子试一试。</div>`;
  shell(
    `<section class="classroom"><div class="class-head"><div><p class="eyebrow">${names[l.subject]} · 教材短课样例</p><h2>${esc(l.title)}</h2></div>${link("courses/" + l.subject, "退出课堂", "button secondary")}</div><p class="subtitle">目标：${esc(l.goal)}</p><div class="steps">${Array.from({ length: stage === "result" ? 1 : total }, (_, i) => `<span class="step-dot ${stage === "result" || i <= step ? "current" : ""}"></span>`).join("")}</div><article class="card teaching">${body}</article><div class="class-footer">${stage === "result" ? link("parent", "记录生活观察", "button secondary") : stage === "teach" ? `<button class="button secondary" id="back" ${step === 0 ? "disabled" : ""}>上一步</button><button class="button" id="next">${step === total - 1 ? "开始独立验证" : "下一步 →"}</button>` : `<button class="button secondary" id="back" ${step === 0 ? "disabled" : ""}>上一题</button><button class="button" id="next" ${answers[step] === null ? "disabled" : ""}>${step === total - 1 ? "提交本次验证" : "下一题 →"}</button>`}${stage === "result" ? link("courses/" + l.subject, "返回课程 →") : ""}</div></section>`,
    "courses",
  );
  root.querySelector(".class-head .eyebrow").textContent =
    names[l.subject] + " · 一步一步学";
  root.querySelector(".classroom > .subtitle").textContent =
    l.childIntro || l.goal;
  if (stage !== "result") {
    const status = document.createElement("p");
    status.id = "draft-status";
    status.className = "speech-note";
    status.textContent = saved.drafts?.[l.id]
      ? "接着上次继续"
      : "学完一步，就会记住你的位置";
    root.querySelector(".class-head").after(status);
    const restart = document.createElement("button");
    restart.className = "button ghost";
    restart.textContent = "从头学习";
    restart.onclick = () => {
      stage = mode === "review" ? "quiz" : "teach";
      step = 0;
      answers = new Array(l.questions.length).fill(null);
      hints = 0;
      classroom();
      persistDraft();
    };
    root.querySelector(".class-footer").prepend(restart);
  }
  if (stage === "teach") {
    const material =
      st.material ||
      (l.subject === "chinese" && l.glyphs?.length
        ? { type: "glyphs", items: l.glyphs }
        : null);
    if (material)
      root
        .querySelector("#lesson-material")
        .append(renderMaterial(material, speak));
  }
  root.querySelector('#speak')?.addEventListener('click',()=>speak(currentSpoken,currentLanguage));
  if(stage==='teach'&&step===total-1&&l.manualTasks?.length)root.querySelector('#next').textContent='动手试一试 →';
  if(task){const next=root.querySelector('#next');next.disabled=false;next.textContent=step===total-1?'开始独立验证':'下一项 →'}
  if (stage !== "result") {
    const voice = document.createElement("button");
    voice.className = "button ghost";
    voice.id = "read-aloud";
    voice.textContent = narration ? "关闭语音伴读" : "开启语音伴读";
    voice.setAttribute("aria-pressed", String(narration));
    voice.onclick = () => {
      narration = !narration;
      lastNarrated = "";
      classroom();
    };
    root.querySelector(".class-footer").prepend(voice);
    const key = [l.id,assessment?.id,stage,step].join(':');
    if (narration && lastNarrated !== key) {
      lastNarrated = key;
      speak(currentSpoken,currentLanguage);
    }
  }
  root.querySelector("#back")?.addEventListener("click", () => {
    if (step > 0) {
      step--;
      classroom();
      persistDraft();
    }
  });
  root.querySelectorAll("[data-answer]").forEach(
    (btn) =>
      (btn.onclick = () => {
        answers[step] = Number(btn.dataset.answer);
        classroom();
        persistDraft();
      }),
  );
  if (stage === "quiz") {
    const skip = document.createElement("button");
    skip.className = "button secondary";
    skip.textContent =
      answers[step] === -1 ? "已标记本题未测" : "还没学过 / 暂不测";
    skip.style.margin = "18px 0 0 10px";
    skip.onclick = () => {
      answers[step] = -1;
      classroom();
      persistDraft();
    };
    root.querySelector("#hint").after(skip);
  }
  root.querySelector("#hint")?.addEventListener("click", () => {
    hints++;
    persistDraft();
    document.querySelector("#hint-panel").innerHTML =
      '<div class="feedback">可以请身边的大人解释一下，也可以回到课程再学一遍。</div>';
    toast("可以找大人一起想一想");
  });
  root.querySelector("#next")?.addEventListener("click", async (event) => {
    if (stage === "teach") {
      if (step < l.steps.length - 1) step++;
      else {
        stage = l.manualTasks?.length?'task':"quiz";
        step = 0;
      }
      classroom();
      persistDraft();
      return;
    }
    if(stage==='task'){
      if(step<l.manualTasks.length-1)step++;else{stage='quiz';step=0}
      classroom();persistDraft();return;
    }
    if (answers[step] === null) return;
    if (step < l.questions.length - 1) {
      step++;
      classroom();
      persistDraft();
      return;
    }
    const submittedAnswers=answers.slice(), submittedHints=hints, submittedMode=mode;
    const submittedAssessmentId=assessment?.id, submittedRoute=route();
    root.querySelectorAll('.classroom button').forEach(button=>button.disabled=true);
    try {
      await persistDraft();
      const response = await api("/api/attempts", {
        lessonId: l.id,
        answers:submittedAnswers,
        hints:submittedHints,
        mode:submittedMode,
        assessmentId:submittedAssessmentId,
      });
      saved = response.state;
      if(route()===submittedRoute && assessment?.id===submittedAssessmentId){
        result=response;
        answers=submittedAnswers;
        hints=submittedHints;
        stage = "result";
        classroom();
      }
    } catch (e) {
      toast(e.message + "，答案仍保留，请重试");
      if(route()===submittedRoute && assessment?.id===submittedAssessmentId)classroom();
    }
  });
}
function speak(text, lang) {
  if (!("speechSynthesis" in window)) {
    toast("此浏览器不支持播报，请家长朗读");
    return;
  }
  speechSynthesis.cancel();
  const speech = new SpeechSynthesisUtterance(text);
  speech.lang = lang;
  speech.rate = 0.82;
  speech.onerror = (event) => {
    if (!["interrupted", "canceled"].includes(event.error))
      toast("语音暂不可用，可以请身边的大人读一读");
  };
  speechSynthesis.speak(speech);
}
function parent() {
  const lessons = allLessons();
  const visibleIds = new Set([
    ...Object.keys(saved.progress),
    ...Object.keys(saved.observations),
    ...Object.keys(saved.manual || {}),
    ...recommendations().map((l) => l.id),
    ...(selectedObservation ? [selectedObservation] : []),
  ]);
  const observedLessons = lessons.filter((l) => visibleIds.has(l.id));
  const independent = Object.values(saved.progress).filter(
    (p) => p.independent,
  ).length;
  const retained = Object.values(saved.progress).filter(
    (p) => p.retained,
  ).length;
  shell(
    `${heading("PROGRESS WITH EVIDENCE", "家长中心", "教材进度与真实能力分别看，让下一步有依据。", `<a class="button secondary" href="/api/export" download="学习记录.json">导出记录 ↓</a>`)}<div class="stats"><div class="card stat"><small>已有学习记录</small><strong>${Object.keys(saved.progress).length}</strong><small>样例短课</small></div><div class="card stat"><small>独立完成本组题</small><strong>${independent}</strong><small>仍需迁移与延迟验证</small></div><div class="card stat"><small>跨日复测通过</small><strong>${retained}</strong><small>不等于整项能力已稳定掌握</small></div></div><div class="notice">当前为单家庭本地档案，无独立账号。只有访问同一台电脑的同一服务地址，才能共享记录；本版未实现云同步。请仅在可信家庭网络使用。</div><div class="section-head"><h2>教材覆盖与课程制作</h2><small>PDF到位 ≠ 整册课程完成</small></div><div class="card">${Object.keys(
      names,
    )
      .map(
        (s) =>
          `<div class="lesson-row"><span class="lesson-num">${icons[s]}</span><div class="lesson-info"><h3>${names[s]} · ${catalog.filter((b) => b.subject === s).length} 本完整PDF</h3><p>${lessons.filter((l) => l.subject === s).length} 节样例课已编写，整册目标清单仍待教研</p></div>${link("courses/" + s, "查看", "small-link")}</div>`,
      )
      .join(
        "",
      )}</div><div class="section-head"><h2>具体观察与下一步</h2><small>家长可以补充真实生活证据</small></div><div class="observation-picker"><label for="observation-lesson">添加一节课的观察</label><select id="observation-lesson"><option value="">选择课程</option>${lessons.map((l) => `<option value="${l.id}" ${l.id === selectedObservation ? "selected" : ""}>${names[l.subject]} · ${l.source?.bookId.endsWith("b") ? "下册" : "上册"} · ${esc(l.title)}</option>`).join("")}</select></div>${observedLessons
      .map((l) => {
        const p = saved.progress[l.id],
          o = saved.observations[l.id] || {};
        return `<section class="card" style="margin-bottom:14px"><div class="row-between"><h3>${names[l.subject]} · ${esc(l.title)}</h3><span class="tag">${esc(p?.status || "还未开始")}</span></div><p>${esc(l.transfer)}</p>${p ? `<p>最近表现：${p.lastScore}/${p.total} · ${p.attempts} 次记录 ${p.dueAt ? "· 建议复习 " + new Date(p.dueAt).toLocaleDateString("zh-CN") : ""}</p>` : ""}<form class="observation" data-lesson="${esc(l.id)}"><textarea name="note" aria-label="${esc(l.title)}生活观察" maxlength="2000" placeholder="例如：换了一本书仍听懂指令；需要一次手势提醒。">${esc(o.note || "")}</textarea><label><input type="checkbox" name="transfer" ${o.transfer ? "checked" : ""}>家长已观察到新情境下独立完成（仅记录观察，不自动认定掌握）</label><div class="row-between"><button class="button secondary" type="submit">保存观察</button>${link("review/" + l.id, "做一次复测 →", "small-link")}</div></form></section>`;
      })
      .join("")}`,
    "parent",
  );
  root.querySelector("#observation-lesson").onchange = (event) => {
    selectedObservation = event.target.value || null;
    parent();
    if (selectedObservation)
      root
        .querySelector(`form[data-lesson="${selectedObservation}"]`)
        ?.scrollIntoView({ block: "center" });
  };
  root.querySelectorAll("form.observation").forEach(
    (form) =>
      (form.onsubmit = async (e) => {
        e.preventDefault();
        const btn = form.querySelector("button");
        btn.disabled = true;
        try {
          await api("/api/observations", {
            lessonId: form.dataset.lesson,
            note: form.elements.note.value,
            transfer: form.elements.transfer.checked,
          });
          saved = await api("/api/state");
          toast("观察已保存到本机服务端");
        } catch (error) {
          toast(error.message);
        } finally {
          btn.disabled = false;
        }
      }),
  );
  root.querySelectorAll("form[data-lesson]").forEach((form) => {
    const guideLink = document.createElement("a");
    guideLink.className = "small-link";
    guideLink.href = "#guide/" + form.dataset.lesson;
    guideLink.textContent = "课程目标、教材出处与家长指导 →";
    form.before(guideLink);
    const lesson = lessonById(form.dataset.lesson);
    const progress = saved.progress[form.dataset.lesson];
    if (progress) {
      const evidence = document.createElement('p');
      evidence.className = 'meta';
      evidence.textContent = `最近题组：${progress.lastTaskEvidence}；首次呈现题组独立通过 ${progress.newTaskPasses || 0} 次。首次呈现按本平台的打开记录判断，不等于在现实中从未见过，也不自动证明迁移。`;
      form.before(evidence);
    }
    if (lesson?.manualTasks?.length) {
      const tasks = document.createElement('a');
      tasks.className = 'button secondary';
      tasks.href = '#guide/' + lesson.id;
      const records = saved.manual?.[lesson.id] || {};
      tasks.textContent = `记录动手、表达与书写任务（${Object.keys(records).length}/${lesson.manualTasks.length}） →`;
      form.after(tasks);
    }
  });
  const tools = document.createElement("div");
  tools.className = "reader-bar";
  tools.innerHTML =
    link("coverage", "查看逐项教材覆盖", "button secondary") +
    link("resources", "添加后续教材", "button ghost");
  root.querySelector(".stats").after(tools);
  const weekly=document.createElement('section');
  weekly.className='card weekly-report';
  const cutoff=Date.now()-7*24*60*60*1000;
  weekly.innerHTML='<h2>近7天的学习证据</h2><p>按科目看具体记录。选择题、动手与表达分别记录，不合成为能力分。</p>'+Object.keys(names).map(subject=>{
    const subjectLessons=lessons.filter(l=>l.subject===subject);
    const ids=new Set(subjectLessons.map(l=>l.id));
    const recent=(saved.attempts||[]).filter(a=>ids.has(a.lesson_id)&&Date.parse(a.created_at)>=cutoff&&a.revision===lessonById(a.lesson_id)?.revision);
    const passed=recent.filter(a=>a.mode!=='practice'&&a.score===a.total&&a.hints===0);
    const manual=subjectLessons.flatMap(l=>Object.values(saved.manual?.[l.id]||{})).filter(record=>!record.stale&&Date.parse(record.updated_at)>=cutoff);
    const needingHelp=recent.filter(a=>a.hints>0).length;
    const next=subjectLessons.find(l=>saved.progress[l.id]&&!saved.progress[l.id].independent)||recommendations().find(l=>l.subject===subject);
    return `<article class="weekly-subject"><h3>${names[subject]}</h3><p>${new Set(recent.map(a=>a.lesson_id)).size}课有当前版本记录；本组题独立通过${passed.length}次，其中首次呈现题组${passed.filter(a=>a.first_seen).length}次；使用帮助${needingHelp}次。</p><p>本周最近保存的人工任务：独立${manual.filter(r=>r.status==='independent').length}项、提示后完成${manual.filter(r=>r.status==='supported').length}项、待复测${manual.filter(r=>r.status==='review-needed').length}项。</p>${next?`<p>下一步建议：${link('guide/'+next.id,esc(next.title),'small-link')}，先看具体目标与未观察任务。</p>`:'<p>可挑一项已学目标，换实物、隔天再观察。</p>'}</article>`;
  }).join('')+'<p class="meta">“首次呈现”仅按平台打开记录判断；旧版答题记录仍保存在导出中。人工任务数按最近一次状态统计，同一任务反复保存不会增加项数。</p>';
  tools.after(weekly);
}
function reviews() {
  const lessons = allLessons().filter((l) => saved.progress[l.id]);
  const due = lessons.filter(
    (l) =>
      saved.progress[l.id].dueAt &&
      new Date(saved.progress[l.id].dueAt) <= new Date(),
  );
  shell(
    `${heading("A LITTLE REVIEW", "复习一下", "学过的，再换个时间试一试。")}<div class="card">${due.length ? due.map((l) => `<div class="lesson-row"><span class="lesson-num">${icons[l.subject]}</span><div class="lesson-info"><h3>${esc(l.title)}</h3><p>${names[l.subject]} · 约${l.duration}分钟</p></div>${link("review/" + l.id, "自己试试 →", "small-link")}</div>`).join("") : '<div class="empty">现在没有到期的复习。可以先学一点新的，之后再回来。</div>'}</div>${lessons.length ? '<div class="section-head"><h2>已经学过</h2></div><div class="card">' + lessons.map(lessonRow).join("") + "</div>" : ""}`,
    "reviews",
  );
}
function guide(id) {
  const l = lessonById(id);
  if (!l) return notFound();
  const source = lessonSource(l);
  shell(
    `${heading("TEACHING GUIDE", esc(l.title), "家长与教研说明；以下内容不呈现在儿童课堂。")}<div class="reader-bar">${link("parent", "← 返回家长中心", "button secondary")}${link("lesson/" + l.id, "进入孩子课堂")}${link("reader/" + source.bookId + "/" + source.pdfPage, "查看教材原页", "button ghost")}</div><section class="card"><h2>学习目标</h2><p>${esc(l.goal)}</p><p>教材：${esc(bookById(source.bookId)?.title)} · 纸面第${esc(source.printedPage)}页 / PDF第${source.pdfPage}页</p><h3>前置能力</h3><ul>${l.prerequisites.map((p) => `<li>${esc(p)}</li>`).join("")}</ul><h3>家长怎样帮助</h3>${l.steps.map((s, i) => `<details class="guide-step"><summary>${i + 1}. ${esc(s.title)}</summary><p>${esc(s.text)}</p></details>`).join("")}<h3 style="margin-top:20px">离开屏幕，验证迁移</h3><p>${esc(l.transfer)}</p><h3>后续复测</h3><p>${esc(l.reviewPrompt)}</p><div class="notice">设备合成语音不是教材原录音。当前选择题只提供本组任务证据，不能替代口语、书写和真实操作观察。</div></section>`,
    "guide",
  );
  if (l.manualTasks?.length) {
    const section = document.createElement('section');
    section.className = 'card manual-observations';
    section.innerHTML = `<h2>逐项任务观察</h2><p>先让孩子独立尝试，再提供帮助。勾选亲眼观察到的标准；只有全部符合，才能记为独立完成。这里的记录与选择题分开。</p>${l.manualTasks.map(task => {
      let record = saved.manual?.[id]?.[task.id] || {};
      const stale=record.stale;
      if(stale)record={...record,checked:[],status:'not-observed'};
      return `<form class="manual-observation" data-task="${esc(task.id)}"><h3>${esc(task.title)}</h3><p>${esc(task.prompt)}</p>${stale?'<p class="notice">观察标准已更新，旧说明保留供参考。请重新观察并勾选当前标准。</p>':''}<fieldset><legend>本次观察标准</legend>${task.criteria.map((criterion,index)=>`<label class="criterion"><input type="checkbox" name="criterion" value="${index}" ${record.checked?.[index]?'checked':''}>${esc(criterion)}</label>`).join('')}</fieldset><label>观察结果 <select name="status" aria-label="${esc(task.title)}观察结果">${[['not-observed','尚未观察'],['supported','提示或示范后完成'],['independent','独立完成'],['review-needed','需要再学或复测']].map(([value,label])=>`<option value="${value}" ${record.status===value?'selected':''}>${label}</option>`).join('')}</select></label><label>具体证据与帮助方式<textarea name="note" maxlength="2000" aria-label="${esc(task.title)}观察说明" placeholder="记录孩子原话、实际操作、是否示范或翻译；不要只写“会了”。">${esc(record.note || '')}</textarea></label>${record.updated_at?`<p class="meta">上次保存：${esc(new Date(record.updated_at).toLocaleString('zh-CN'))}</p>`:''}<button class="button secondary" type="submit">保存本项观察</button><p class="manual-status" role="status" aria-live="polite"></p></form>`;
    }).join('')}`;
    root.querySelector('.footer').before(section);
    section.querySelectorAll('form').forEach(form=>form.onsubmit=async event=>{
      event.preventDefault();
      const status = form.querySelector('.manual-status');
      const checked = [...form.querySelectorAll('[name="criterion"]')].map(input=>input.checked);
      if (form.elements.status.value==='independent' && !checked.every(Boolean)) {
        status.textContent='请逐项确认全部标准；若需要帮助，可选“提示或示范后完成”。';
        return;
      }
      const button=form.querySelector('button');
      button.disabled=true;
      try {
                const task=l.manualTasks.find(task=>task.id===form.dataset.task);
                await api('/api/manual-records',{lessonId:id,taskId:form.dataset.task,taskRevision:task.revision,status:form.elements.status.value,checked,note:form.elements.note.value});
        saved=await api('/api/state');
        status.textContent='本项观察已保存，刷新后仍可查看。';
      } catch(error) {
        status.textContent=error.message;
      } finally { button.disabled=false; }
    });
  }
  const evidence = document.createElement('section');
  evidence.className = 'card';
  evidence.style.marginTop = '20px';
  evidence.innerHTML = `<h2>复测题组范围</h2><p>${l.reviewForms?.length ? `本课有${l.reviewForms.length}组额外情境题。复测优先使用较少呈现的题组；已打开过的题组会按已见记录。` : '本课目前使用原题组复测；重复答对只提供已见任务的保持证据。换情境表现请另做上述人工观察。'}</p><p>只有题目、材料和帮助条件都有记录，才便于解释表现；改选项顺序不算新情境。</p>`;
  root.querySelector('.footer').before(evidence);
}
function coverageView(subject = "all") {
  const groups =
    subject === "all"
      ? coverageData
      : coverageData.filter((g) => g.subject === subject);
  shell(
    `${heading("TEXTBOOK TO LESSON", "教材内容覆盖", "教材拆成学习目标，再做成儿童短课。这里逐项列出目前的配套与缺口。")}<div class="filters">${["all", ...Object.keys(names)].map((s) => link("coverage" + (s === "all" ? "" : "/" + s), s === "all" ? "全部科目" : names[s], `filter ${s === subject ? "active" : ""}`)).join("")}</div>${groups
      .map(
        (group) =>
          `<section class="coverage-group"><div class="section-head"><div><h2>${esc(bookById(group.bookId)?.title || names[group.subject])}</h2><p class="subtitle">已核查 ${group.reviewedPdfPages.length} 个PDF页面 · 仅下列范围，未声称整册完成</p></div></div>${group.items
            .map(
              (item) =>
                `<article class="card coverage-item"><div class="row-between"><h3>${esc(item.title)}</h3><span class="tag">${["sample-ready", "companion-ready"].includes(item.status) ? "已有配套课" : "待制作"}</span></div><p class="meta">${esc(item.kind)} · 纸面 ${esc(item.printedPages)} 页</p><ul>${item.targets.map((target) => `<li>${esc(target)}</li>`).join("")}</ul><div class="coverage-lessons">${item.lessonIds
                  .map((id) => {
                    const l = lessonById(id);
                    return l
                      ? link("guide/" + id, esc(l.title), "button ghost")
                      : "";
                  })
                  .join(
                    "",
                  )}</div><p class="coverage-gap"><strong>仍需完成：</strong>${esc(item.note)}</p>${link("reader/" + group.bookId + "/" + item.pdfPage, "教研对照原页 ↗", "small-link")}</article>`,
            )
            .join("")}</section>`,
      )
      .join(
        "",
      )}<div class="notice">“已有配套样例”仅表示该目标有可用短课，不代表原书全部内容、动作、书写或音频已制作完成。儿童端只显示改编后的课程，不显示完整教材页面。</div>`,
    "coverage",
  );
}
function resourceStatus(book) {
  const job = resourceJobs.find((j) => j.bookId === book.id),
    local = bookById(book.id);
  if (job && job.phase === "failed")
    return `<div class="download-error">${esc(job.error)}</div><button class="button secondary" data-download="${book.id}">重新下载</button>`;
  if (job && ["queued", "downloading", "validating"].includes(job.phase)) {
    const percent = job.total
      ? Math.min(100, Math.round((job.received / job.total) * 100))
      : 0;
    return `<p class="meta">${{ queued: "排队中", downloading: "下载到本机", validating: "校验PDF" }[job.phase]} ${job.total ? percent + "%" : ""}</p><progress max="100" value="${percent}" aria-label="${esc(book.title)}下载进度"></progress>`;
  }
  return local
    ? `${link("reader/" + book.id, "打开本地教材", "button secondary")}<span class="meta"> ${local.pages}页 · 已校验</span>`
    : `<button class="button" data-download="${book.id}">下载到平台 ↓</button>`;
}
function resourcesView() {
  const shown = sourceBooks.filter(
    (book) =>
      book.grade === resourceGrade &&
      (resourceSubject === "all" || book.subject === resourceSubject),
  );
  shell(
    `${heading("RESOURCE LIBRARY", "添加后续教材", "按需下载到运行平台的电脑，再供同一家庭网络中的设备使用。", `<span class="tag">${sourceBooks.length} 本已登记 · ${catalog.length} 本在本地</span>`)}<div class="resource-filters"><label>年级 <select id="resource-grade">${[1, 2, 3, 4, 5, 6].map((grade) => `<option value="${grade}" ${grade === resourceGrade ? "selected" : ""}>${grade}年级</option>`).join("")}</select></label><div class="filters">${["all", ...Object.keys(names)].map((s) => `<button class="filter ${s === resourceSubject ? "active" : ""}" data-resource-subject="${s}">${s === "all" ? "全部科目" : names[s]}</button>`).join("")}</div></div><div class="resource-grid">${shown.map((book) => `<article class="card resource-book" data-resource="${book.id}"><div class="subject-icon ${book.subject}">${icons[book.subject]}</div><h3>${esc(book.title)}</h3><p>${esc(book.edition)}</p><div class="resource-status">${resourceStatus(book)}</div><p class="meta">来源：ChinaTextbook · 版次与适用性待逐本核对</p></article>`).join("")}</div><div class="notice">这里是家长资源管理。下载PDF只是准备素材；孩子学习的是按教材内容制作的讲解、图音和任务。新年级教材下载后不会自动生成未经审核的课程。</div>`,
    "resources",
  );
  root.querySelector("#resource-grade").onchange = (e) => {
    resourceGrade = Number(e.target.value);
    resourcesView();
  };
  root.querySelectorAll("[data-resource-subject]").forEach(
    (button) =>
      (button.onclick = () => {
        resourceSubject = button.dataset.resourceSubject;
        resourcesView();
      }),
  );
  bindDownloadButtons();
}
function bindDownloadButtons() {
  root.querySelectorAll("[data-download]").forEach(
    (button) =>
      (button.onclick = async () => {
        button.disabled = true;
        try {
          const job = await api("/api/downloads", {
            bookId: button.dataset.download,
          });
          resourceJobs = resourceJobs
            .filter((j) => j.bookId !== job.bookId)
            .concat(job);
          resourcesView();
          pollResources();
        } catch (error) {
          toast(error.message);
          button.disabled = false;
        }
      }),
  );
}
async function pollResources() {
  clearTimeout(resourceTimer);
  if (route().split("/")[0] !== "resources") return;
  try {
    const [jobs, books] = await Promise.all([
      api("/api/downloads"),
      api("/api/catalog"),
    ]);
    resourceJobs = jobs.jobs;
    catalog = books.books;
    if (route().split("/")[0] !== "resources") return;
    root.querySelectorAll("[data-resource]").forEach((card) => {
      const book = sourceBooks.find((b) => b.id === card.dataset.resource);
      card.querySelector(".resource-status").innerHTML = resourceStatus(book);
    });
    bindDownloadButtons();
    if (
      resourceJobs.some((j) =>
        ["queued", "downloading", "validating"].includes(j.phase),
      )
    )
      resourceTimer = setTimeout(pollResources, 1200);
  } catch (error) {
    toast("下载状态暂时无法更新，可稍后重新进入查看");
  }
}
function notFound() {
  shell(
    `${heading("NOT FOUND", "这个内容还没准备好", "请返回课程或教材书架。")}${link("home", "返回首页")}`,
  );
}
function render() {
  clearTimeout(resourceTimer);
  if ("speechSynthesis" in window) speechSynthesis.cancel();
  const [page, id, n] = route().split("/");
  if (page === "home") home();
  else if (page === "courses") courses(id || "all", n || "a");
  else if (page === "books") books();
  else if (page === "reader") reader(id, n);
  else if (page === "parent") parent();
  else if (page === "guide") guide(id);
  else if (page === "reviews") reviews();
  else if (page === "coverage") coverageView(id || "all");
  else if (page === "resources") {
    resourcesView();
    pollResources();
  } else if (page === "lesson" || page === "review")
    startLesson(id, page === "review");
  else notFound();
  window.scrollTo(0, 0);
}
window.addEventListener("hashchange", render);
root.innerHTML = '<div class="loading">正在整理你的学习空间…</div>';
try {
  const health = await api("/api/health");
  const serviceVersion = String(health.version || "0.0.0")
    .split(".")
    .map(Number);
  if (
    health.app !== "zhiya" ||
    (serviceVersion[0] === 0 && (serviceVersion[1] || 0) < 2)
  )
    throw new Error("平台服务还是旧版本，请重启平台后刷新页面");
  const [booksData, curriculumData, stateData, sourceData, coverageResult] =
    await Promise.all([
      api("/api/catalog"),
      api("/api/curriculum"),
      api("/api/state"),
      api("/api/sources"),
      api("/api/coverage"),
    ]);
  catalog = booksData.books;
  subjects = curriculumData;
  saved = stateData;
  sourceBooks = sourceData.books;
  coverageData = coverageResult.flatMap((group) =>
    group.books
      ? group.books.map((book) => ({ ...book, subject: group.subject }))
      : group,
  );
  render();
} catch (error) {
  root.innerHTML = `<div class="loading error">学习空间暂时无法加载：${esc(error.message)}<br><button class="button" onclick="location.reload()">重新加载</button></div>`;
}
