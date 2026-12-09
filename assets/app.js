/* Tashan Agent4S Cookbook — Editorial Router, Live Scientific Signal Stage, Syntax Highlight & KaTeX */
(() => {
  const BUILD_VER = "2ac164ad38";

  const state = {
    manifest: null,
    searchIndex: [],
    authors: [],
    authorMap: new Map(),
    githubData: null,
    chapterCache: new Map(),
    activeChapterId: null,
    lastViewedPage: null,
    recordedViewPage: null,
    apiAvailable: null,
    session: { user: null, csrf: "", loginEnabled: false },
    loginNotice: "",
    stats: null,
    comments: { chapter: null, items: [], total: 0, next: null, loading: false, replyTo: null, error: "" },
    activeStageIdx: 0,
    observer: null,
    revealObserver: null,
    signalAnimId: null,
    currentSignalPts: null,
    currentPin: 25,
    scrubbing: false,
    cycleProgress: 0,
    cycleLastTs: 0,
    cyclePausedByUser: false,
    cycleHoverPaused: false,
    cycleRafId: null,
  };

  const CYCLE_MS = 5200;
  const prefersReducedMotion =
    typeof window !== "undefined" &&
    window.matchMedia &&
    window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  const $ = (sel, root = document) => root.querySelector(sel);
  const $$ = (sel, root = document) => Array.from(root.querySelectorAll(sel));

  const els = {
    homeView: $("#homeView"),
    contentsView: $("#contentsView"),
    contributeView: $("#contributeView"),
    readerView: $("#readerView"),
    stagePlate: $("#stagePlate"),
    stagePlateLink: $("#stagePlateLink"),
    stageCapLeft: $("#stageCapLeft"),
    stageCapRight: $("#stageCapRight"),
    stageProgressBar: $("#stageProgressBar"),
    mastheadRight: $("#mastheadRight"),
    heroLedger: $("#heroLedger"),
    ledgerRail: $("#ledgerRail"),
    signalBox: $("#signalBox"),
    signalSvg: $("#signalSvg"),
    signalNum: $("#signalNum"),
    signalTitle: $("#signalTitle"),
    signalReadout: $("#signalReadout"),
    signalMetric: $("#signalMetric"),
    signalPath: $("#signalPath"),
    signalArea: $("#signalArea"),
    signalDrop: $("#signalDrop"),
    signalPin: $("#signalPin"),
    signalPing: $("#signalPing"),
    sigTickL: $("#sigTickL"),
    sigTickM: $("#sigTickM"),
    sigTickR: $("#sigTickR"),
    cycleToggleBtn: $("#cycleToggleBtn"),
    homeChapterGrid: $("#homeChapterGrid"),
    homeAuthorsList: $("#homeAuthorsList"),
    catalogList: $("#catalogList"),
    catalogFilterInput: $("#catalogFilterInput"),
    authorsWall: $("#authorsWall"),
    authorCountLabel: $("#authorCountLabel"),
    githubWall: $("#githubWall"),
    chapterTree: $("#chapterTree"),
    chapterHero: $("#chapterHero"),
    articleBody: $("#articleBody"),
    chapterComments: $("#comments"),
    chapterPager: $("#chapterPager"),
    localTocList: $("#localTocList"),
    toolbarCrumb: $("#toolbarCrumb"),
    progressBar: $("#progressBar"),
    readPct: $("#readPct"),
    focusToggleBtn: $("#focusToggleBtn"),
    mobileMenuBtn: $("#mobileMenuBtn"),
    bookSidebar: $("#bookSidebar"),
    closeSidebarBtn: $("#closeSidebarBtn"),
    drawerBackdrop: $("#drawerBackdrop"),
    searchTrigger: $("#searchTrigger"),
    searchModal: $("#searchModal"),
    globalSearchInput: $("#globalSearchInput"),
    searchResults: $("#searchResults"),
    closeSearchBtn: $("#closeSearchBtn"),
    lightbox: $("#lightbox"),
    lightboxImg: $("#lightboxImg"),
    lightboxCaption: $("#lightboxCaption"),
    lightboxClose: $("#lightboxClose"),
    backTopBtn: $("#backTopBtn"),
  };

  function esc(str) {
    return String(str ?? "")
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;");
  }

  function noBreakHyphenHtml(s) {
    return esc(s).replace(/([A-Za-z]+-[A-Za-z]+)/g, '<span class="nowrap">$1</span>');
  }

  const GROUP_ORDER = ["模型", "评测", "训练"];
  const CN_NUMS = ["一", "二", "三", "四", "五", "六", "七", "八", "九", "十"];

  function groupChapters(chapters) {
    const map = new Map();
    GROUP_ORDER.forEach((g) => map.set(g, []));
    chapters.forEach((ch) => {
      const g = ch.group || "其他";
      if (!map.has(g)) map.set(g, []);
      map.get(g).push(ch);
    });
    const groups = [];
    for (const [name, items] of map.entries()) {
      if (items.length) groups.push({ name, items });
    }
    return groups;
  }

  function withVer(url) {
    if (!url || /^https?:\/\//i.test(url)) return url;
    const sep = url.includes("?") ? "&" : "?";
    return `${url}${sep}v=${BUILD_VER}`;
  }

  async function fetchFresh(url) {
    return fetch(withVer(url), { cache: "no-store" });
  }

  /* ========================================================================
     SIGNATURE SCIENTIFIC CURVES (48 sampled normalized points per chapter)
     01: NASA TESS exoplanet transit light curve dip
     02: Descartes 42° primary & 51° secondary rainbow caustic intensity
     03: 20-step PPO drug optimization reward ascent curve
     ======================================================================== */
  const N_PTS = 48;
  function buildSignalCurves() {
    const ch1 = [];
    const ch2 = [];
    const ch3 = [];
    for (let i = 0; i < N_PTS; i++) {
      const u = i / (N_PTS - 1); // 0..1
      // 01: TESS flux baseline near y=22, crisp U-shaped exoplanet transit dip around u=0.52 -> y=74
      const dip = Math.exp(-Math.pow((u - 0.52) / 0.085, 4));
      const microNoise = Math.sin(u * 38) * 1.4 + Math.cos(u * 61) * 0.9;
      ch1.push(24 + dip * 50 + microNoise);

      // 02: Rainbow angular intensity (30°..60°): bright inner band, sharp 42° peak (u=0.41), Alexander dark band (0.55), secondary 51° peak (u=0.71)
      const innerBright = u < 0.39 ? 14 * Math.exp(-Math.pow((0.39 - u) / 0.25, 1.4)) : 0;
      const primaryPeak = 56 * Math.exp(-Math.pow((u - 0.41) / 0.045, 2));
      const secondaryPeak = 25 * Math.exp(-Math.pow((u - 0.71) / 0.055, 2));
      const outerTail = u > 0.74 ? 8 * Math.exp(-Math.pow((u - 0.74) / 0.2, 1.3)) : 0;
      ch2.push(82 - Math.min(66, innerBright + primaryPeak + secondaryPeak + outerTail));

      // 03: PPO 20-step reward trajectory: steep climb then steady saturation with natural policy variance
      const climb = 1 - Math.exp(-u * 4.2);
      const ripple = Math.sin(u * 23) * 2.2 * (1 - u * 0.55);
      ch3.push(80 - climb * 58 + ripple);
    }
    return [
      {
        pts: ch1,
        pinIdx: 25,
        ticks: ["Phase −0.15", "0.00", "+0.15"],
        formatReadout(u, y) {
          const phase = ((u - 0.52) * 0.30).toFixed(2);
          const sign = Number(phase) > 0 ? "+" : "";
          const flux = (1.0 - Math.max(0, (y - 24) / 50) * 0.011).toFixed(4);
          return `Phase ${sign}${phase} · Flux ${flux}`;
        },
      },
      {
        pts: ch2,
        pinIdx: 19,
        ticks: ["30°", "42° 主虹 · 51° 副虹", "60°"],
        formatReadout(u, y) {
          const deg = (30 + u * 30).toFixed(1);
          const inten = Math.max(0.02, (82 - y) / 66).toFixed(2);
          return `θ = ${deg}° · I = ${inten}`;
        },
      },
      {
        pts: ch3,
        pinIdx: 43,
        ticks: ["Step 0", "Step 10", "Step 20"],
        formatReadout(u, y) {
          const step = Math.round(u * 20);
          const reward = Math.max(0.0, Math.min(1.0, (80 - y) / 60)).toFixed(2);
          return `Step ${step} · R = ${reward}`;
        },
      },
    ];
  }
  const SIGNALS = buildSignalCurves();

  function sampleCurveY(ys, floatIdx) {
    const clamped = Math.max(0, Math.min(ys.length - 1, floatIdx));
    const lo = Math.floor(clamped);
    const hi = Math.min(ys.length - 1, lo + 1);
    const frac = clamped - lo;
    return ys[lo] + (ys[hi] - ys[lo]) * frac;
  }

  function pointsToPath(ys) {
    const W = 460;
    const step = W / (ys.length - 1);
    let d = "";
    for (let i = 0; i < ys.length; i++) {
      const x = (i * step).toFixed(1);
      const y = ys[i].toFixed(1);
      d += i === 0 ? `M ${x} ${y}` : ` L ${x} ${y}`;
    }
    return d;
  }

  function renderSignalFrame(ys, pinIdx) {
    const W = 460;
    const step = W / (ys.length - 1);
    const lineD = pointsToPath(ys);
    els.signalPath.setAttribute("d", lineD);
    els.signalArea.setAttribute("d", `${lineD} L 460 88 L 0 88 Z`);
    const px = (pinIdx * step).toFixed(1);
    const py = sampleCurveY(ys, pinIdx).toFixed(1);
    els.signalPin.setAttribute("cx", px);
    els.signalPin.setAttribute("cy", py);
    if (els.signalPing) {
      els.signalPing.setAttribute("cx", px);
      els.signalPing.setAttribute("cy", py);
    }
    els.signalDrop.setAttribute("x1", px);
    els.signalDrop.setAttribute("x2", px);
    els.signalDrop.setAttribute("y1", py);
  }

  function updateSignalReadout(idx, floatPinIdx, ys) {
    const sig = SIGNALS[idx % SIGNALS.length];
    if (!sig || !els.signalReadout) return;
    const u = Math.max(0, Math.min(1, floatPinIdx / (N_PTS - 1)));
    const y = sampleCurveY(ys || sig.pts, floatPinIdx);
    els.signalReadout.textContent = sig.formatReadout(u, y);
  }

  function pulseTextSwap(el) {
    if (!el) return;
    el.classList.remove("is-swapping");
    void el.offsetWidth;
    el.classList.add("is-swapping");
  }

  function morphSignalTo(idx) {
    const target = SIGNALS[idx % SIGNALS.length];
    if (els.sigTickL && target.ticks) {
      els.sigTickL.textContent = target.ticks[0];
      els.sigTickM.textContent = target.ticks[1];
      els.sigTickR.textContent = target.ticks[2];
    }
    updateSignalReadout(idx, target.pinIdx, target.pts);

    if (!state.currentSignalPts) {
      state.currentSignalPts = target.pts.slice();
      state.currentPin = target.pinIdx;
      renderSignalFrame(state.currentSignalPts, state.currentPin);
      return;
    }
    if (state.signalAnimId) cancelAnimationFrame(state.signalAnimId);
    const startPts = state.currentSignalPts.slice();
    const startPin = state.currentPin;
    const t0 = performance.now();
    const dur = 460;

    function tick(now) {
      const rawT = Math.min(1, (now - t0) / dur);
      const ease = 1 - Math.pow(1 - rawT, 3);
      const cur = new Array(N_PTS);
      for (let i = 0; i < N_PTS; i++) {
        cur[i] = startPts[i] + (target.pts[i] - startPts[i]) * ease;
      }
      const pin = state.scrubbing ? state.currentPin : startPin + (target.pinIdx - startPin) * ease;
      state.currentSignalPts = cur;
      state.currentPin = pin;
      renderSignalFrame(cur, pin);
      if (state.scrubbing) {
        updateSignalReadout(idx, pin, cur);
      }
      if (rawT < 1) {
        state.signalAnimId = requestAnimationFrame(tick);
      } else {
        state.signalAnimId = null;
      }
    }
    state.signalAnimId = requestAnimationFrame(tick);
  }

  function setCycleProgress(p) {
    state.cycleProgress = Math.max(0, Math.min(1, p));
    if (els.stageProgressBar) {
      els.stageProgressBar.style.transform = `scaleX(${state.cycleProgress.toFixed(4)})`;
    }
  }

  function updateCycleToggleUi() {
    if (!els.cycleToggleBtn) return;
    els.cycleToggleBtn.textContent = state.cyclePausedByUser ? "继续" : "暂停";
    els.cycleToggleBtn.classList.toggle("is-paused", state.cyclePausedByUser);
  }

  function startAutoCycle() {
    if (prefersReducedMotion || state.cycleRafId) return;
    state.cycleLastTs = performance.now();
    function step(now) {
      const dt = Math.min(120, Math.max(0, now - state.cycleLastTs));
      state.cycleLastTs = now;

      const active =
        document.body.dataset.page === "home" &&
        !document.hidden &&
        !state.cyclePausedByUser &&
        !state.cycleHoverPaused &&
        window.scrollY < 480 &&
        state.manifest?.chapters?.length > 1;

      if (active) {
        const nextP = state.cycleProgress + dt / CYCLE_MS;
        if (nextP >= 1) {
          setCycleProgress(0);
          const nextIdx = (state.activeStageIdx + 1) % state.manifest.chapters.length;
          activateStage(nextIdx, true);
        } else {
          setCycleProgress(nextP);
        }
      }
      state.cycleRafId = requestAnimationFrame(step);
    }
    state.cycleRafId = requestAnimationFrame(step);
  }

  async function init() {
    restorePrefs();
    bindGlobalEvents();
    const [manifestRes, searchRes, authorsRes, ghRes] = await Promise.all([
      fetchFresh("content/manifest.json"),
      fetchFresh("content/search-index.json"),
      fetchFresh("contributors/authors.json"),
      fetchFresh("contributors/github.json"),
    ]);
    state.manifest = await manifestRes.json();
    state.searchIndex = await searchRes.json();
    state.authors = await authorsRes.json();
    state.githubData = await ghRes.json();
    state.authors.forEach((a) => state.authorMap.set(a.id, a));

    renderHome();
    renderCatalog("");
    renderContribute();
    renderSidebar();
    setupScrollReveal();

    checkLoginQueryNotice();
    void hydrateCommunityBackend();

    window.addEventListener("hashchange", handleRoute);
    await handleRoute();
    setTimeout(() => document.body.classList.add("has-entered"), 750);
  }

  function setupScrollReveal() {
    const targets = $$(".scroll-reveal");
    if (!("IntersectionObserver" in window)) {
      targets.forEach((el) => el.classList.add("is-visible"));
      return;
    }
    state.revealObserver = new IntersectionObserver(
      (entries) => {
        entries.forEach((e) => {
          if (e.isIntersecting) {
            e.target.classList.add("is-visible");
            state.revealObserver.unobserve(e.target);
          }
        });
      },
      { threshold: 0.08 }
    );
    targets.forEach((el) => state.revealObserver.observe(el));
  }

  function restorePrefs() {
    const savedFont = readPreference("tashan_book_font");
    if (savedFont && ["sm", "md", "lg"].includes(savedFont)) {
      setFontSize(savedFont, false);
    }
  }

  function setFontSize(size, persist = true) {
    document.body.dataset.font = size;
    $$("[data-font-btn]").forEach((btn) => {
      btn.classList.toggle("active", btn.dataset.fontBtn === size);
    });
    if (persist) savePreference("tashan_book_font", size);
  }

  function readPreference(key) {
    try {
      return localStorage.getItem(key);
    } catch {
      return null;
    }
  }

  function savePreference(key, value) {
    try {
      localStorage.setItem(key, value);
    } catch {
      // Embedded readers can still use their in-page settings when storage is unavailable.
    }
  }

  function bindGlobalEvents() {
    $$("[data-font-btn]").forEach((btn) => {
      btn.addEventListener("click", () => setFontSize(btn.dataset.fontBtn));
    });

    els.focusToggleBtn.addEventListener("click", () => {
      const on = document.body.classList.toggle("focus-mode");
      els.focusToggleBtn.classList.toggle("active", on);
      els.focusToggleBtn.textContent = on ? "退出" : "专注";
    });

    const toggleDrawer = (open) => {
      els.bookSidebar.classList.toggle("open", open);
      els.drawerBackdrop.hidden = !open;
    };
    els.mobileMenuBtn.addEventListener("click", () => toggleDrawer(true));
    els.closeSidebarBtn.addEventListener("click", () => toggleDrawer(false));
    els.drawerBackdrop.addEventListener("click", () => toggleDrawer(false));

    $$("[data-copy-text]").forEach((btn) => {
      btn.addEventListener("click", async () => {
        const text = btn.dataset.copyText || "";
        try {
          await navigator.clipboard.writeText(text);
          const prev = btn.textContent;
          btn.textContent = "已复制";
          setTimeout(() => (btn.textContent = prev), 1600);
        } catch {
          btn.textContent = "请手动复制";
        }
      });
    });

    els.backTopBtn.addEventListener("click", () => window.scrollTo({ top: 0, behavior: "smooth" }));
    els.catalogFilterInput.addEventListener("input", (e) => renderCatalog(e.target.value));

    const openSearch = () => {
      els.searchModal.hidden = false;
      els.globalSearchInput.value = "";
      renderSearchResults("");
      setTimeout(() => els.globalSearchInput.focus(), 30);
    };
    const closeSearch = () => {
      els.searchModal.hidden = true;
    };
    els.searchTrigger.addEventListener("click", openSearch);
    els.closeSearchBtn.addEventListener("click", closeSearch);
    els.searchModal.addEventListener("click", (e) => {
      if (e.target === els.searchModal) closeSearch();
    });
    els.globalSearchInput.addEventListener("input", (e) => renderSearchResults(e.target.value));

    const closeLightbox = () => {
      els.lightbox.hidden = true;
      els.lightboxImg.src = "";
    };
    els.lightboxClose.addEventListener("click", closeLightbox);
    els.lightbox.addEventListener("click", (e) => {
      if (e.target === els.lightbox) closeLightbox();
    });

    document.addEventListener("keydown", (e) => {
      if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === "k") {
        e.preventDefault();
        openSearch();
      } else if (e.key === "Escape") {
        if (!els.lightbox.hidden) closeLightbox();
        else if (!els.searchModal.hidden) closeSearch();
      }
    });

    document.addEventListener("click", (e) => {
      const link = e.target.closest && e.target.closest('a[href^="#"]');
      if (!link) return;
      const href = link.getAttribute("href");
      if (!href || href !== location.hash) return;
      const anchor = href.slice(1).split("/")[1];
      if (!anchor) return;
      const target = document.getElementById(anchor);
      if (target) {
        e.preventDefault();
        target.scrollIntoView({ behavior: "smooth", block: "start" });
      }
    });

    window.addEventListener("scroll", () => {
      document.body.classList.toggle("is-scrolled", window.scrollY > 12);
      updateReadingProgress();
    }, { passive: true });
    window.addEventListener("resize", () => syncLedgerRail(state.activeStageIdx));
  }

  function updateReadingProgress() {
    if (document.body.dataset.page !== "reader") {
      els.progressBar.style.width = "0%";
      return;
    }
    const max = Math.max(1, document.documentElement.scrollHeight - window.innerHeight);
    const pct = Math.min(100, Math.max(0, Math.round((window.scrollY / max) * 100)));
    els.progressBar.style.width = `${pct}%`;
    els.readPct.textContent = `${pct}%`;
  }

  function formatAuthorLine(ch) {
    return ch.affiliation ? `${ch.author} · ${ch.affiliation}` : ch.author;
  }

  function renderAuthorInlineHtml(ch) {
    const profile = state.authorMap.get(ch.authorId);
    const avatarHtml = profile?.avatar
      ? `<img src="${esc(withVer(profile.avatar))}" alt="${esc(ch.author)}" />`
      : "";
    const affCls = ch.externalContributor ? "aff-ext" : "";
    const affHtml = ch.affiliation ? `<span class="${affCls}">· ${esc(ch.affiliation)}</span>` : "";
    return `${avatarHtml}<strong>${esc(ch.author)}</strong>${affHtml}`;
  }

  function syncLedgerRail(idx) {
    const rows = $$(".ledger-row[data-stage-idx]", els.heroLedger);
    const activeRow = rows[idx];
    if (!activeRow || !els.ledgerRail) return;
    els.ledgerRail.style.transform = `translateY(${activeRow.offsetTop}px)`;
    els.ledgerRail.style.height = `${activeRow.offsetHeight}px`;
  }

  function activateStage(idx, animateText = false) {
    const chs = state.manifest.chapters;
    const ch = chs[idx];
    if (!ch) return;
    const changed = state.activeStageIdx !== idx;
    state.activeStageIdx = idx;

    // Cross-fade plate images
    $$(".stage-plate-img", els.stagePlate).forEach((img, i) => {
      img.classList.toggle("is-active", i === idx);
    });
    els.stagePlateLink.href = `#${ch.id}`;
    els.stageCapLeft.textContent = `${ch.part} · ${ch.author}`;
    els.stageCapRight.textContent = `约 ${ch.readMinutes} 分钟 →`;

    // Highlight active ledger row + glide vertical rail
    $$(".ledger-row[data-stage-idx]", els.heroLedger).forEach((row, i) => {
      row.classList.toggle("is-active", i === idx);
    });
    syncLedgerRail(idx);

    // Morph live scientific waveform & labels
    els.signalNum.textContent = ch.num;
    els.signalTitle.textContent = ch.signalLabel || ch.shortTitle;
    els.signalMetric.textContent = ch.signalMetric || ch.part;
    if (animateText && changed) {
      pulseTextSwap(els.stageCapLeft);
      pulseTextSwap(els.signalTitle);
      pulseTextSwap(els.signalMetric);
    }
    morphSignalTo(idx);
  }

  function renderHome() {
    const chs = state.manifest.chapters;

    // Preload all 3 plates inside the interactive stage for silky zero-flicker cross-fade
    els.stagePlate.innerHTML = chs
      .map(
        (ch, idx) =>
          `<img src="${esc(withVer(ch.cover))}" alt="${esc(ch.shortTitle)}" class="stage-plate-img ${idx === 0 ? "is-active" : ""}" decoding="async" />`
      )
      .join("");

    // Bare typographic index ledger (01 / 02 / 03 / ···)
    els.heroLedger.innerHTML =
      chs
        .map(
          (ch, idx) => `
        <a href="#${esc(ch.id)}" class="ledger-row ${idx === 0 ? "is-active" : ""}" data-stage-idx="${idx}">
          <span class="ledger-num">${esc(ch.num)}</span>
          <span class="ledger-main">
            <span class="ledger-title">${noBreakHyphenHtml(ch.shortTitle)}</span>
            <span class="ledger-meta">${esc(formatAuthorLine(ch))}</span>
          </span>
          <span class="ledger-arrow" aria-hidden="true">→</span>
        </a>
      `
        )
        .join("") +
      `
        <a href="#contribute" class="ledger-row ledger-row-more">
          <span class="ledger-num">···</span>
          <span class="ledger-main">
            <span class="ledger-title">投稿新章节</span>
            <span class="ledger-meta">用 Agent Skill 自动整理或手动提 PR</span>
          </span>
          <span class="ledger-arrow" aria-hidden="true">→</span>
        </a>
      `;

    // Bind interactive waveform scrubbing, click-to-advance, pause/play toggle & smart hover pause
    const sigBox = els.signalBox;
    if (sigBox && !sigBox.dataset.bound) {
      sigBox.dataset.bound = "1";

      const pauseZones = [els.mastheadRight, sigBox].filter(Boolean);
      pauseZones.forEach((zone) => {
        zone.addEventListener("mouseenter", () => { state.cycleHoverPaused = true; });
        zone.addEventListener("mouseleave", () => { state.cycleHoverPaused = false; });
        zone.addEventListener("focusin", () => { state.cycleHoverPaused = true; });
        zone.addEventListener("focusout", () => { state.cycleHoverPaused = false; });
      });

      if (els.cycleToggleBtn) {
        els.cycleToggleBtn.addEventListener("click", (e) => {
          e.stopPropagation();
          state.cyclePausedByUser = !state.cyclePausedByUser;
          updateCycleToggleUi();
        });
      }

      const svgWrap = $(".signal-svg-wrap", sigBox);
      if (svgWrap) {
        svgWrap.addEventListener("mousemove", (e) => {
          if (!state.currentSignalPts) return;
          const rect = els.signalSvg.getBoundingClientRect();
          if (!rect.width) return;
          const u = Math.max(0, Math.min(1, (e.clientX - rect.left) / rect.width));
          const floatPin = u * (N_PTS - 1);
          state.scrubbing = true;
          sigBox.classList.add("is-scrubbing");
          state.currentPin = floatPin;
          renderSignalFrame(state.currentSignalPts, floatPin);
          updateSignalReadout(state.activeStageIdx, floatPin, state.currentSignalPts);
        });

        svgWrap.addEventListener("mouseleave", () => {
          if (!state.scrubbing) return;
          state.scrubbing = false;
          sigBox.classList.remove("is-scrubbing");
          const target = SIGNALS[state.activeStageIdx % SIGNALS.length];
          if (target) {
            state.currentPin = target.pinIdx;
            renderSignalFrame(state.currentSignalPts || target.pts, target.pinIdx);
            updateSignalReadout(state.activeStageIdx, target.pinIdx, state.currentSignalPts || target.pts);
          }
        });

        svgWrap.addEventListener("click", () => {
          setCycleProgress(0);
          const next = (state.activeStageIdx + 1) % state.manifest.chapters.length;
          activateStage(next, true);
        });
      }
    }

    $$(".ledger-row[data-stage-idx]", els.heroLedger).forEach((row) => {
      const idx = Number(row.dataset.stageIdx);
      const selectRow = () => {
        if (state.activeStageIdx !== idx) {
          setCycleProgress(0);
          activateStage(idx, true);
        }
      };
      row.addEventListener("mouseenter", selectRow);
      row.addEventListener("focus", selectRow);
    });

    activateStage(0, false);
    updateCycleToggleUi();
    startAutoCycle();
    requestAnimationFrame(() => syncLedgerRail(0));

    // Section 2: Hairline Monograph Spread
    els.homeChapterGrid.innerHTML = chs
      .map(
        (ch) => `
        <article class="monograph-col">
          <div class="mono-head">
            <span class="mono-num">${esc(ch.num)}</span>
            <span class="mono-kicker">${esc(ch.part)} · 约 ${ch.readMinutes} 分钟</span>
          </div>
          <a href="#${esc(ch.id)}" class="mono-plate">
            <img src="${esc(withVer(ch.cover))}" alt="${esc(ch.shortTitle)}" decoding="async" />
          </a>
          <h3 class="mono-title"><a href="#${esc(ch.id)}">${noBreakHyphenHtml(ch.cardTitle || ch.title)}</a></h3>
          <div class="mono-author">${renderAuthorInlineHtml(ch)}</div>
          <p class="mono-summary">${esc(ch.cardSummary || ch.subtitle)}</p>
          <div class="mono-stats" data-stat-card="${esc(ch.id)}" hidden></div>
          <div class="mono-actions">
            <a href="#${esc(ch.id)}" class="mono-read">阅读本章 →</a>
            <a href="${esc(ch.galleryUrl)}" target="_blank" rel="noopener noreferrer" class="btn-hairline">魔搭灵感流 ↗</a>
          </div>
        </article>
      `
      )
      .join("");

    // Section 3: Clean Editorial Authors Roster
    const chById = new Map(chs.map((c) => [c.id, c]));
    els.homeAuthorsList.innerHTML = state.authors
      .map((a) => {
        const isExt = a.affiliation && a.affiliation !== "他山科学智能社区";
        const linksHtml = (a.links || [])
          .map((l) => `<a href="${esc(l.url)}" target="_blank" rel="noopener noreferrer">${esc(l.label)} ↗</a>`)
          .join("");
        const chHtml = (a.chapters || [])
          .map((cid) => chById.get(cid))
          .filter(Boolean)
          .map((c) => `<a href="#${esc(c.id)}" class="roster-ch-link">${noBreakHyphenHtml(c.cardTitle || c.title)}</a>`)
          .join(" · ");
        const subHtml = a.bio ? `<p class="roster-bio">${esc(a.bio)}</p>` : chHtml ? `<p class="roster-bio">${chHtml}</p>` : "";
        return `
          <div class="roster-row">
            <img src="${esc(withVer(a.avatar))}" alt="${esc(a.name)}" class="roster-avatar" />
            <div>
              <div class="roster-name-line">
                <strong>${esc(a.name)}</strong>
                <span class="roster-role ${isExt ? "ext" : ""}">${esc(a.role)} · ${esc(a.affiliation)}</span>
              </div>
              ${subHtml}
            </div>
            <div class="roster-links">${linksHtml}</div>
          </div>
        `;
      })
      .join("");
  }

  function stripSectionPrefix(title) {
    return String(title || "")
      .replace(/^\s*(?:[0-9]{1,2}(?:\.[0-9]+)?[\s、.．:：-]+|[一二三四五六七八九十]+[\s、.．:：]+)/, "")
      .trim();
  }

  function renderCatalog(query) {
    const q = query.trim().toLowerCase();
    const groups = groupChapters(state.manifest.chapters);
    const html = groups
      .map((grp, gIdx) => {
        const rowsHtml = grp.items
          .map((ch) => {
            const topHeadings = ch.headings.filter((h) => h.level === 2);
            const fallbackHeadings = topHeadings.length ? topHeadings : ch.headings;
            const chMatches =
              !q ||
              (ch.group || "").toLowerCase().includes(q) ||
              ch.part.toLowerCase().includes(q) ||
              ch.title.toLowerCase().includes(q) ||
              ch.subtitle.toLowerCase().includes(q) ||
              ch.author.toLowerCase().includes(q) ||
              ch.affiliation.toLowerCase().includes(q) ||
              ch.tags.some((t) => t.toLowerCase().includes(q));
            const matchedHeadings = q
              ? ch.headings.filter((h) => h.title.toLowerCase().includes(q))
              : fallbackHeadings;
            if (!chMatches && matchedHeadings.length === 0) return "";
            const showHeadings = !q ? fallbackHeadings : matchedHeadings.length ? matchedHeadings : fallbackHeadings;
            let h2Idx = 0;
            return `
              <article class="catalog-chapter">
                <div class="catalog-ch-head">
                  <div class="catalog-ch-left">
                    <span class="catalog-num">${esc(ch.num)}</span>
                    <a href="#${esc(ch.id)}" class="catalog-thumb">
                      <img src="${esc(withVer(ch.cover))}" alt="${esc(ch.shortTitle)}" />
                    </a>
                    <div>
                      <h3><a href="#${esc(ch.id)}" style="color:inherit">${noBreakHyphenHtml(ch.title)}</a></h3>
                      <div class="mono-author" style="margin-bottom:0">
                        ${renderAuthorInlineHtml(ch)}
                        <span class="mono-kicker">· 约 ${ch.readMinutes} 分钟</span>
                        <span class="mono-kicker catalog-stat-inline" data-stat-cat="${esc(ch.id)}" hidden></span>
                      </div>
                    </div>
                  </div>
                  <div class="catalog-actions">
                    <a href="#${esc(ch.id)}" class="btn-ink btn-ink-sm">阅读本章</a>
                    <a href="${esc(ch.galleryUrl)}" target="_blank" rel="noopener noreferrer" class="btn-hairline">魔搭灵感流 ↗</a>
                  </div>
                </div>
                <ul class="catalog-sections">
                  ${showHeadings
                    .map((h) => {
                      if (h.level === 2) {
                        h2Idx += 1;
                        const num = String(h2Idx).padStart(2, "0");
                        const clean = stripSectionPrefix(h.title) || h.title;
                        return `
                    <li class="lvl-2">
                      <a href="#${esc(ch.id)}/${esc(h.id)}"><span class="sec-idx">${num}</span><span class="sec-label">${esc(clean)}</span></a>
                    </li>
                  `;
                      }
                      return `
                    <li class="lvl-${h.level}">
                      <a href="#${esc(ch.id)}/${esc(h.id)}"><span class="sec-idx">·</span><span class="sec-label">${esc(h.title)}</span></a>
                    </li>
                  `;
                    })
                    .join("")}
                </ul>
              </article>
            `;
          })
          .filter(Boolean)
          .join("");
        if (!rowsHtml) return "";
        const cn = CN_NUMS[gIdx] || String(gIdx + 1);
        return `
          <section class="catalog-group">
            <header class="catalog-group-head">
              <span class="catalog-group-idx">第${cn}篇</span>
              <h2 class="catalog-group-title">${esc(grp.name)}</h2>
              <span class="catalog-group-count">${grp.items.length} 章</span>
            </header>
            ${rowsHtml}
          </section>
        `;
      })
      .filter(Boolean)
      .join("");

    els.catalogList.innerHTML =
      html || `<div class="search-empty">没有找到与「${esc(query)}」匹配的章节或小节</div>`;
    syncStatsDom();
  }

  function renderContribute() {
    const chMap = new Map(state.manifest.chapters.map((c) => [c.id, c]));
    els.authorCountLabel.textContent = `当前 ${state.authors.length} 位作者`;

    els.authorsWall.innerHTML = state.authors
      .map((a) => {
        const isExt = a.affiliation && a.affiliation !== "他山科学智能社区";
        const chLinks = (a.chapters || [])
          .map((cid) => chMap.get(cid))
          .filter(Boolean)
          .map((c) => `<a href="#${esc(c.id)}" class="author-ch-link">第 ${esc(c.num)} 章 · ${esc(c.shortTitle)} →</a>`)
          .join("");
        const extLinks = (a.links || [])
          .map((l) => `<a href="${esc(l.url)}" target="_blank" rel="noopener noreferrer">${esc(l.label)} ↗</a>`)
          .join("");
        return `
          <article class="author-profile-card">
            <div class="author-profile-top">
              <img src="${esc(withVer(a.avatar))}" alt="${esc(a.name)}" class="author-profile-avatar" />
              <div>
                <h3 class="author-profile-name">${esc(a.name)}</h3>
                <span class="author-profile-aff ${isExt ? "ext" : ""}">${esc(a.affiliation)}</span>
              </div>
            </div>
            <div class="author-profile-role">${esc(a.role)}</div>
            ${a.bio ? `<p class="author-profile-bio">${esc(a.bio)}</p>` : ""}
            ${chLinks ? `<div class="author-profile-chapters">${chLinks}</div>` : ""}
            ${extLinks ? `<div class="author-profile-links">${extLinks}</div>` : ""}
          </article>
        `;
      })
      .join("");

    const ghList = state.githubData?.contributors || [];
    els.githubWall.innerHTML =
      ghList
        .map(
          (g) => `
        <a href="${esc(g.html_url)}" target="_blank" rel="noopener noreferrer" class="gh-contrib-card">
          <img src="${esc(withVer(g.avatar))}" alt="${esc(g.login)}" />
          <div>
            <strong>${esc(g.name || g.login)}</strong>
            <small>@${esc(g.login)} · ${esc(g.role || "Contributor")}</small>
          </div>
        </a>
      `
        )
        .join("") +
      `
        <a href="${esc(state.manifest.book.repoUrl)}/blob/main/.agents/skills/tashan-cookbook-contribute/SKILL.md" target="_blank" rel="noopener noreferrer" class="gh-contrib-card">
          <span class="gh-plus" aria-hidden="true">+</span>
          <div>
            <strong>投稿新章节或勘误</strong>
            <small>查看投稿 Skill ↗</small>
          </div>
        </a>
      `;
  }

  function renderSidebar() {
    const groups = groupChapters(state.manifest.chapters);
    els.chapterTree.innerHTML = groups
      .map((grp, gIdx) => {
        const cn = CN_NUMS[gIdx] || String(gIdx + 1);
        const itemsHtml = grp.items
          .map(
            (ch) => `
          <div class="tree-ch" data-tree-ch="${esc(ch.id)}">
            <a href="#${esc(ch.id)}" class="tree-ch-link">
              <span class="tree-ch-num">${esc(ch.num)}</span>
              <span class="tree-ch-title">${noBreakHyphenHtml(ch.shortTitle)}</span>
              <span class="tree-ch-author">${esc(formatAuthorLine(ch))}</span>
            </a>
          </div>
        `
          )
          .join("");
        return `
          <details class="tree-group" data-tree-group="${esc(grp.name)}" open>
            <summary class="tree-group-head">
              <span class="tree-group-label"><span class="tree-group-idx">${cn}、</span>${esc(grp.name)}</span>
              <span class="tree-group-chevron" aria-hidden="true">▾</span>
            </summary>
            <div class="tree-group-items">${itemsHtml}</div>
          </details>
        `;
      })
      .join("");
  }

  function renderSearchResults(query) {
    const q = query.trim().toLowerCase();
    const matches = q
      ? state.searchIndex
          .filter(
            (it) =>
              it.heading.toLowerCase().includes(q) ||
              it.snippet.toLowerCase().includes(q) ||
              it.chapterTitle.toLowerCase().includes(q) ||
              it.author.toLowerCase().includes(q)
          )
          .slice(0, 18)
      : state.searchIndex.filter((it) => !it.anchor);

    if (!matches.length) {
      els.searchResults.innerHTML = `<div class="search-empty">没有找到包含「${esc(query)}」的内容</div>`;
      return;
    }

    els.searchResults.innerHTML = matches
      .map((it) => {
        const href = it.anchor ? `#${it.chapterId}/${it.anchor}` : `#${it.chapterId}`;
        return `
          <a href="${esc(href)}" class="search-item" data-search-jump>
            <div class="search-item-meta">第 ${esc(it.chapterNum)} 章 · ${esc(it.author)}</div>
            <div class="search-item-title">${esc(it.heading)}</div>
            <div class="search-item-snip">${esc(it.snippet)}</div>
          </a>
        `;
      })
      .join("");

    $$("[data-search-jump]", els.searchResults).forEach((a) => {
      a.addEventListener("click", () => {
        els.searchModal.hidden = true;
      });
    });
  }

  async function handleRoute() {
    const raw = (location.hash || "#home").slice(1);
    const [page, anchor] = raw.split("/");

    els.bookSidebar.classList.remove("open");
    els.drawerBackdrop.hidden = true;

    const ch = state.manifest.chapters.find((c) => c.id === page);
    if (ch) {
      await showChapter(ch, anchor || "");
      return;
    }

    const view = page === "contents" ? "contents" : page === "contribute" ? "contribute" : "home";
    document.body.dataset.page = view;
    els.homeView.hidden = view !== "home";
    els.contentsView.hidden = view !== "contents";
    els.contributeView.hidden = view !== "contribute";
    els.readerView.hidden = true;
    els.mobileMenuBtn.hidden = true;
    updateNavActive(view);

    const titles = {
      home: "他山绿皮书 · 科学智能实战手册（Tashan Agent4S Cookbook）",
      contents: "目录 · 他山绿皮书",
      contribute: "作者与投稿 · 他山绿皮书",
    };
    document.title = titles[view];
    window.scrollTo({ top: 0, behavior: "instant" });
    if (view === "home") {
      requestAnimationFrame(() => syncLedgerRail(state.activeStageIdx));
    }
    if (state.lastViewedPage !== view) {
      state.lastViewedPage = view;
      state.recordedViewPage = null;
      void recordPageView(view);
    }
    updateReadingProgress();
  }

  function updateNavActive(active) {
    $$("[data-nav]").forEach((a) => {
      a.classList.toggle("active", a.dataset.nav === active);
    });
  }

  async function showChapter(ch, anchor) {
    document.body.dataset.page = "reader";
    els.homeView.hidden = true;
    els.contentsView.hidden = true;
    els.contributeView.hidden = true;
    els.readerView.hidden = false;
    els.mobileMenuBtn.hidden = false;
    updateNavActive("");

    if (state.activeChapterId !== ch.id) {
      state.activeChapterId = ch.id;

      $$("[data-tree-ch]").forEach((el) => {
        const isCur = el.dataset.treeCh === ch.id;
        el.classList.toggle("active", isCur);
        if (isCur) {
          const parentGrp = el.closest("details.tree-group");
          if (parentGrp) parentGrp.open = true;
        }
      });

      els.toolbarCrumb.textContent = `${ch.group ? `${ch.group} / ` : ""}第 ${ch.num} 章 · ${ch.shortTitle}`;
      document.title = `第 ${ch.num} 章 ${ch.shortTitle} · 他山绿皮书`;

      const authorRec = state.authorMap.get(ch.authorId);
      const authorBio = authorRec && authorRec.bio ? authorRec.bio : "";
      els.chapterHero.innerHTML = `
        <div class="ch-kicker-row">
          <span class="ch-hero-num">${esc(ch.num)}</span>
          <span class="ch-part-text">${esc(ch.part)}</span>
        </div>
        <h1>${noBreakHyphenHtml(ch.title)}</h1>
        <p class="ch-subtitle">${esc(ch.subtitle)}</p>
        <div class="ch-meta-bar">
          <div class="ch-meta-top">
            <span class="mono-author" style="margin:0">${renderAuthorInlineHtml(ch)}</span>
            <span>约 ${ch.readMinutes} 分钟</span>
            <span class="ch-stat-group" data-stat-reader="${esc(ch.id)}" hidden></span>
            <span class="ch-gh-inline">
              ${ch.galleryUrl ? `<a href="${esc(ch.galleryUrl)}" target="_blank" rel="noopener noreferrer" class="ch-gallery-link">魔搭灵感流 ↗</a>` : ""}
              <a href="${esc(ch.githubSourceUrl)}" target="_blank" rel="noopener noreferrer">GitHub 原文 ↗</a>
              <a href="${esc(ch.githubEditUrl)}" target="_blank" rel="noopener noreferrer">提 PR 改进 ↗</a>
            </span>
          </div>
          ${authorBio ? `<p class="ch-author-bio">${esc(authorBio)}</p>` : ""}
        </div>
      `;

      if (!state.chapterCache.has(ch.id)) {
        try {
          const res = await fetchFresh(ch.file);
          if (!res.ok) throw new Error(`HTTP ${res.status}`);
          state.chapterCache.set(ch.id, await res.text());
        } catch (err) {
          state.activeChapterId = null;
          els.articleBody.innerHTML = `<div class="callout"><p>正文加载失败（${esc(err.message)}），请刷新页面或检查网络连接。</p></div>`;
          return;
        }
      }

      els.articleBody.innerHTML = state.chapterCache.get(ch.id);
      highlightCodeBlocks(els.articleBody);
      renderMath(els.articleBody);
      bindArticleInteractions();
      renderLocalToc(ch);
      renderPager(ch);
      syncStatsDom();
    }

    if (state.lastViewedPage !== ch.id) {
      state.lastViewedPage = ch.id;
      state.recordedViewPage = null;
      void recordPageView(ch.id);
      void loadChapterComments(ch.id);
    }

    if (anchor) {
      const target = document.getElementById(anchor);
      if (target) {
        setTimeout(() => target.scrollIntoView({ behavior: "smooth", block: "start" }), 40);
      }
    } else {
      window.scrollTo({ top: 0, behavior: "instant" });
    }
    updateReadingProgress();
  }

  /* Lightweight, zero-dependency syntax highlighter for Python & Bash */
  const PY_TOKEN_RE =
    /(#[^\n]*)|("""[\s\S]*?"""|'''[\s\S]*?'''|"(?:\\.|[^"\\\n])*"|'(?:\\.|[^'\\\n])*')|(@[A-Za-z_][A-Za-z0-9_\.]*)|\b(False|None|True|and|as|assert|async|await|break|class|continue|def|del|elif|else|except|finally|for|from|global|if|import|in|is|lambda|nonlocal|not|or|pass|raise|return|try|while|with|yield)\b|\b([A-Za-z_][A-Za-z0-9_]*)(?=\s*\()|\b(\d+(?:\.\d+)?(?:[eE][+-]?\d+)?)\b/g;

  const SH_TOKEN_RE =
    /(#[^\n]*)|("(?:\\.|[^"\\\n])*"|'[^'\n]*')|\b(cd|pip|python|python3|git|modelscope|export|bash|sh|pytest|mkdir|ls|cat|echo|curl|uv|docker)\b|(--?[A-Za-z0-9_-]+)/g;

  function highlightPython(src) {
    let out = "";
    let last = 0;
    PY_TOKEN_RE.lastIndex = 0;
    let m;
    while ((m = PY_TOKEN_RE.exec(src)) !== null) {
      if (m.index > last) out += esc(src.slice(last, m.index));
      const full = m[0];
      let cls = "";
      if (m[1]) cls = "tok-com";
      else if (m[2]) cls = "tok-str";
      else if (m[3]) cls = "tok-dec";
      else if (m[4]) cls = "tok-kw";
      else if (m[5]) cls = "tok-fn";
      else if (m[6]) cls = "tok-num";
      out += cls ? `<span class="${cls}">${esc(full)}</span>` : esc(full);
      last = m.index + full.length;
    }
    if (last < src.length) out += esc(src.slice(last));
    return out;
  }

  function highlightBash(src) {
    let out = "";
    let last = 0;
    SH_TOKEN_RE.lastIndex = 0;
    let m;
    while ((m = SH_TOKEN_RE.exec(src)) !== null) {
      if (m.index > last) out += esc(src.slice(last, m.index));
      const full = m[0];
      let cls = "";
      if (m[1]) cls = "tok-com";
      else if (m[2]) cls = "tok-str";
      else if (m[3]) cls = "tok-kw";
      else if (m[4]) cls = "tok-fn";
      out += cls ? `<span class="${cls}">${esc(full)}</span>` : esc(full);
      last = m.index + full.length;
    }
    if (last < src.length) out += esc(src.slice(last));
    return out;
  }

  function highlightCodeBlocks(container) {
    $$(".code-card", container).forEach((card) => {
      const langLabel = ($(".code-lang", card)?.textContent || "").trim();
      const codeEl = $("pre code", card);
      if (!codeEl) return;
      const raw = codeEl.textContent || "";
      if (/^PYTHON$/i.test(langLabel) || /^In \[\d+\]/.test(langLabel)) {
        codeEl.innerHTML = highlightPython(raw);
      } else if (/^(BASH|SH|SHELL)$/i.test(langLabel)) {
        codeEl.innerHTML = highlightBash(raw);
      }
    });
  }

  function renderMath(container) {
    if (typeof window.renderMathInElement !== "function") return;
    window.renderMathInElement(container, {
      delimiters: [
        { left: "$$", right: "$$", display: true },
        { left: "$", right: "$", display: false },
      ],
      throwOnError: false,
      strict: false,
    });
  }

  function bindArticleInteractions() {
    $$("[data-copy]", els.articleBody).forEach((btn) => {
      btn.addEventListener("click", async () => {
        const card = btn.closest(".code-card");
        const codeEl = card && card.querySelector("pre code");
        if (!codeEl) return;
        try {
          await navigator.clipboard.writeText(codeEl.textContent);
          btn.textContent = "已复制";
          setTimeout(() => (btn.textContent = "复制代码"), 1600);
        } catch {
          btn.textContent = "请手动复制";
        }
      });
    });

    $$("img[data-zoom]", els.articleBody).forEach((img) => {
      img.addEventListener("click", () => {
        const fig = img.closest("figure");
        const cap = fig && fig.querySelector("figcaption");
        els.lightboxImg.src = img.src;
        els.lightboxImg.alt = img.alt || "";
        els.lightboxCaption.textContent = cap ? cap.textContent : img.alt || "";
        els.lightbox.hidden = false;
      });
    });
  }

  function renderLocalToc(ch) {
    els.localTocList.innerHTML =
      ch.headings
        .map(
          (h) => `
      <li class="lvl-${h.level}">
        <a href="#${esc(ch.id)}/${esc(h.id)}" data-toc-id="${esc(h.id)}">${esc(h.title)}</a>
      </li>
    `
        )
        .join("") +
      `
      <li class="lvl-2 toc-comments-item">
        <a href="#${esc(ch.id)}/comments" data-toc-id="comments">课程评论</a>
      </li>
    `;

    if (state.observer) state.observer.disconnect();
    const headingEls = ch.headings
      .map((h) => document.getElementById(h.id))
      .filter(Boolean);
    if (els.chapterComments) headingEls.push(els.chapterComments);
    if (!headingEls.length) return;

    state.observer = new IntersectionObserver(
      (entries) => {
        const visible = entries.find((e) => e.isIntersecting);
        if (!visible) return;
        const id = visible.target.id;
        $$("[data-toc-id]", els.localTocList).forEach((a) => {
          a.classList.toggle("active", a.dataset.tocId === id);
        });
      },
      { rootMargin: "-100px 0px -70% 0px", threshold: 0 }
    );
    headingEls.forEach((el) => state.observer.observe(el));
  }

  function renderPager(ch) {
    const list = state.manifest.chapters;
    const idx = list.findIndex((c) => c.id === ch.id);
    const prev = idx > 0 ? list[idx - 1] : null;
    const next = idx < list.length - 1 ? list[idx + 1] : null;
    els.chapterPager.innerHTML = `
      <div>
        ${
          prev
            ? `<a href="#${esc(prev.id)}" class="pager-card prev"><span class="pager-dir">← 上一章</span><span class="pager-title">${esc(prev.num)} · ${esc(prev.shortTitle)}</span></a>`
            : `<a href="#home" class="pager-card prev"><span class="pager-dir">← 返回首页</span><span class="pager-title">他山绿皮书</span></a>`
        }
      </div>
      <div>
        ${
          next
            ? `<a href="#${esc(next.id)}" class="pager-card next"><span class="pager-dir">下一章 →</span><span class="pager-title">${esc(next.num)} · ${esc(next.shortTitle)}</span></a>`
            : `<a href="#contribute" class="pager-card next"><span class="pager-dir">投稿新章节 →</span><span class="pager-title">查看投稿 Skill 与作者名录</span></a>`
        }
      </div>
    `;
  }

  /* ========================================================================
     CHAPTER VIEWS & MODELSCOPE OAUTH COMMENTS (Graceful Static Fallback)
     ======================================================================== */
  const EYE_SVG =
    '<svg viewBox="0 0 24 24" width="13" height="13" fill="none" stroke="currentColor" stroke-width="1.8" aria-hidden="true"><path d="M2 12s3.6-7 10-7 10 7 10 7-3.6 7-10 7-10-7-10-7Z"/><circle cx="12" cy="12" r="3"/></svg>';
  const MSG_SVG =
    '<svg viewBox="0 0 24 24" width="13" height="13" fill="none" stroke="currentColor" stroke-width="1.8" aria-hidden="true"><path d="M21 12a8 8 0 0 1-8 8H6l-3 2 1-4a8 8 0 1 1 17-6Z"/></svg>';

  let memVisitorId = "";
  function getVisitorId() {
    const saved = readPreference("tashan_greenbook_vid");
    if (saved && /^[A-Za-z0-9_-]{16,128}$/.test(saved)) return saved;
    if (!memVisitorId) {
      const bytes = new Uint8Array(16);
      if (window.crypto && window.crypto.getRandomValues) {
        window.crypto.getRandomValues(bytes);
      } else {
        for (let i = 0; i < bytes.length; i++) bytes[i] = Math.floor(Math.random() * 256);
      }
      memVisitorId = Array.from(bytes, (b) => b.toString(16).padStart(2, "0")).join("");
      savePreference("tashan_greenbook_vid", memVisitorId);
    }
    return memVisitorId;
  }

  function isInIframe() {
    try {
      return window.self !== window.top;
    } catch {
      return true;
    }
  }

  function formatCount(n) {
    const num = Number(n) || 0;
    if (num >= 10000) return `${(num / 10000).toFixed(1)}w`;
    return num.toLocaleString("zh-CN");
  }

  function formatRelativeTime(unixSec) {
    const ts = Number(unixSec) * 1000;
    if (!Number.isFinite(ts) || ts <= 0) return "";
    const diff = Math.max(0, Math.floor((Date.now() - ts) / 1000));
    if (diff < 60) return "刚刚";
    if (diff < 3600) return `${Math.floor(diff / 60)} 分钟前`;
    if (diff < 86400) return `${Math.floor(diff / 3600)} 小时前`;
    const d = new Date(ts);
    const pad = (v) => String(v).padStart(2, "0");
    return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())} ${pad(d.getHours())}:${pad(d.getMinutes())}`;
  }

  function checkLoginQueryNotice() {
    try {
      const params = new URLSearchParams(window.location.search);
      if (params.get("login") === "failed") {
        state.loginNotice = "魔搭登录未完成或授权已取消，可点击重试。";
        params.delete("login");
        const cleanQuery = params.toString();
        const nextUrl = `${window.location.pathname}${cleanQuery ? `?${cleanQuery}` : ""}${window.location.hash}`;
        window.history.replaceState(null, "", nextUrl);
      }
    } catch {
      /* ignore */
    }
  }

  async function hydrateCommunityBackend() {
    try {
      const [sessRes, statsRes] = await Promise.all([
        fetch("/api/session", { credentials: "same-origin", cache: "no-store" }),
        fetch("/api/stats", { credentials: "same-origin", cache: "no-store" }),
      ]);
      if (!sessRes.ok || !statsRes.ok) {
        state.apiAvailable = false;
        renderCommentsSection();
        return;
      }
      state.session = await sessRes.json();
      const freshStats = await statsRes.json();
      if (state.stats && state.stats.chapters && freshStats.chapters) {
        Object.keys(freshStats.chapters).forEach((cid) => {
          const prev = state.stats.chapters[cid];
          if (prev) {
            freshStats.chapters[cid].views = Math.max(freshStats.chapters[cid].views || 0, prev.views || 0);
            freshStats.chapters[cid].uv = Math.max(freshStats.chapters[cid].uv || 0, prev.uv || 0);
          }
        });
      }
      state.stats = freshStats;
      state.apiAvailable = true;
      syncStatsDom();
      if (state.lastViewedPage && state.recordedViewPage !== state.lastViewedPage) {
        void recordPageView(state.lastViewedPage);
      }
      if (state.activeChapterId && state.comments.chapter !== state.activeChapterId && !state.comments.loading) {
        void loadChapterComments(state.activeChapterId);
      } else {
        renderCommentsSection();
      }
    } catch {
      state.apiAvailable = false;
      renderCommentsSection();
    }
  }

  async function recordPageView(page) {
    if (!page || state.apiAvailable === false || state.recordedViewPage === page) return;
    state.recordedViewPage = page;
    try {
      const res = await fetch("/api/views", {
        method: "POST",
        credentials: "same-origin",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ page, visitor: getVisitorId() }),
      });
      if (!res.ok) {
        state.recordedViewPage = null;
        return;
      }
      const data = await res.json();
      if (!state.stats) state.stats = { site: {}, chapters: {} };
      if (!state.stats.chapters) state.stats.chapters = {};
      if (page.startsWith("chapter-")) {
        const prev = state.stats.chapters[page] || { views: 0, uv: 0, comments: 0 };
        state.stats.chapters[page] = { ...prev, views: data.views, uv: data.uv };
        syncStatsDom();
      }
    } catch {
      /* ignore */
    }
  }

  function syncStatsDom() {
    if (!state.apiAvailable || !state.stats || !state.stats.chapters) return;
    const chStats = state.stats.chapters;

    $$("[data-stat-card]").forEach((el) => {
      const cid = el.dataset.statCard;
      const st = chStats[cid];
      if (!st) return;
      el.hidden = false;
      el.innerHTML = `
        <span class="stat-chip" title="累计阅读 ${st.views} 次（${st.uv} 位读者）">${EYE_SVG}<span>${formatCount(st.views)} 阅读</span></span>
        <a href="#${esc(cid)}/comments" class="stat-chip stat-chip-link">${MSG_SVG}<span>${formatCount(st.comments)} 评论</span></a>
      `;
    });

    $$("[data-stat-cat]").forEach((el) => {
      const cid = el.dataset.statCat;
      const st = chStats[cid];
      if (!st) return;
      el.hidden = false;
      el.textContent = `· ${formatCount(st.views)} 阅读 · ${formatCount(st.comments)} 评论`;
    });

    $$("[data-stat-reader]").forEach((el) => {
      const cid = el.dataset.statReader;
      const st = chStats[cid];
      if (!st) return;
      el.hidden = false;
      el.innerHTML = `
        <span class="ch-stat-item" title="累计阅读 ${st.views} 次（${st.uv} 位读者）">${EYE_SVG}<span>${formatCount(st.views)} 阅读</span></span>
        <a href="#${esc(cid)}/comments" class="ch-stat-item ch-stat-link">${MSG_SVG}<span>${formatCount(st.comments)} 评论</span></a>
      `;
    });
  }

  async function loadChapterComments(chapterId, append = false) {
    if (!chapterId) return;
    if (state.apiAvailable === false) {
      renderCommentsSection();
      return;
    }
    const cs = state.comments;
    if (cs.loading) return;
    if (!append) {
      cs.chapter = chapterId;
      cs.items = [];
      cs.next = null;
      cs.replyTo = null;
      cs.error = "";
    }
    cs.loading = true;
    renderCommentsSection();

    try {
      const qs = append && cs.next ? `?before=${encodeURIComponent(cs.next)}` : "";
      const res = await fetch(`/api/chapters/${encodeURIComponent(chapterId)}/comments${qs}`, {
        credentials: "same-origin",
        cache: "no-store",
      });
      if (!res.ok) {
        if (res.status === 404 && state.apiAvailable === null) {
          state.apiAvailable = false;
        } else {
          cs.error = "评论暂时无法加载，请稍后重试。";
        }
        cs.loading = false;
        renderCommentsSection();
        return;
      }
      const data = await res.json();
      state.apiAvailable = true;
      if (cs.chapter !== chapterId) return;
      cs.items = append ? cs.items.concat(data.items || []) : data.items || [];
      cs.total = Number(data.total) || cs.items.length;
      cs.next = data.next ?? null;
      if (state.stats && state.stats.chapters && state.stats.chapters[chapterId]) {
        state.stats.chapters[chapterId].comments = cs.total;
        syncStatsDom();
      }
    } catch {
      if (state.apiAvailable === null) state.apiAvailable = false;
      else cs.error = "网络异常，评论加载失败。";
    } finally {
      cs.loading = false;
      renderCommentsSection();
    }
  }

  function buildLoginHref(chapterId) {
    const target = chapterId ? `#${chapterId}/comments` : location.hash || "#home";
    return `/auth/login?return_to=${encodeURIComponent(target)}`;
  }

  function renderCommentsSection() {
    const root = els.chapterComments;
    if (!root) return;
    const chId = state.activeChapterId;
    if (!chId) {
      root.innerHTML = "";
      return;
    }

    const cs = state.comments;
    root.textContent = "";

    const header = document.createElement("div");
    header.className = "comments-head";

    const titleWrap = document.createElement("div");
    titleWrap.className = "comments-title-wrap";
    const h2 = document.createElement("h2");
    h2.textContent = "课程评论";
    titleWrap.appendChild(h2);
    if (state.apiAvailable) {
      const badge = document.createElement("span");
      badge.className = "comments-count-pill";
      badge.textContent = String(cs.total || 0);
      titleWrap.appendChild(badge);
    }
    header.appendChild(titleWrap);

    const authBox = document.createElement("div");
    authBox.className = "comments-auth";

    if (state.apiAvailable === false) {
      const note = document.createElement("span");
      note.className = "comments-status-note";
      note.textContent = "当前为本地静态预览，线上魔搭创空间支持浏览量统计与魔搭账号评论";
      authBox.appendChild(note);
    } else if (state.apiAvailable === null) {
      const note = document.createElement("span");
      note.className = "comments-status-note";
      note.textContent = "正在连接评论服务…";
      authBox.appendChild(note);
    } else if (state.session.user) {
      const user = state.session.user;
      const chip = document.createElement("span");
      chip.className = "comment-user-chip";
      const av = document.createElement("span");
      av.className = "comment-mini-avatar";
      av.textContent = (user.name || "读").slice(0, 1).toUpperCase();
      chip.appendChild(av);

      if (user.profileUrl) {
        const a = document.createElement("a");
        a.href = user.profileUrl;
        a.target = "_blank";
        a.rel = "noopener noreferrer";
        a.textContent = user.name;
        chip.appendChild(a);
      } else {
        const sp = document.createElement("strong");
        sp.textContent = user.name;
        chip.appendChild(sp);
      }
      authBox.appendChild(chip);

      const logoutBtn = document.createElement("button");
      logoutBtn.type = "button";
      logoutBtn.className = "comment-text-btn";
      logoutBtn.textContent = "退出登录";
      logoutBtn.addEventListener("click", handleLogout);
      authBox.appendChild(logoutBtn);
    } else if (state.session.loginEnabled) {
      /* Single login CTA lives in the login card directly below header */
    } else {
      const note = document.createElement("span");
      note.className = "comments-status-note";
      note.textContent = "魔搭登录待开启（当前可查看公开评论）";
      authBox.appendChild(note);
    }

    header.appendChild(authBox);
    root.appendChild(header);

    if (state.loginNotice) {
      const notice = document.createElement("div");
      notice.className = "comments-notice";
      const span = document.createElement("span");
      span.textContent = state.loginNotice;
      const closeBtn = document.createElement("button");
      closeBtn.type = "button";
      closeBtn.className = "comment-text-btn";
      closeBtn.textContent = "知道了";
      closeBtn.addEventListener("click", () => {
        state.loginNotice = "";
        renderCommentsSection();
      });
      notice.appendChild(span);
      notice.appendChild(closeBtn);
      root.appendChild(notice);
    }

    if (state.apiAvailable !== true) return;

    // Composer or login prompt card
    if (state.session.user) {
      const form = document.createElement("form");
      form.className = "comment-composer";

      if (cs.replyTo) {
        const replyBar = document.createElement("div");
        replyBar.className = "composer-reply-bar";
        const replyText = document.createElement("span");
        const excerpt = cs.replyTo.text.length > 48 ? `${cs.replyTo.text.slice(0, 48)}…` : cs.replyTo.text;
        replyText.textContent = `回复 ${cs.replyTo.name}：「${excerpt}」`;
        const cancelBtn = document.createElement("button");
        cancelBtn.type = "button";
        cancelBtn.className = "comment-text-btn";
        cancelBtn.textContent = "取消";
        cancelBtn.addEventListener("click", () => {
          cs.replyTo = null;
          renderCommentsSection();
        });
        replyBar.appendChild(replyText);
        replyBar.appendChild(cancelBtn);
        form.appendChild(replyBar);
      }

      const textarea = document.createElement("textarea");
      textarea.className = "comment-textarea";
      textarea.rows = 3;
      textarea.maxLength = 2000;
      textarea.placeholder = cs.replyTo
        ? `回复 ${cs.replyTo.name}……`
        : "写下你的复现体验、疑问或补充建议……";
      form.appendChild(textarea);

      const foot = document.createElement("div");
      foot.className = "composer-foot";
      const counter = document.createElement("span");
      counter.className = "composer-hint";
      counter.textContent = "0 / 2000 · Ctrl+Enter 发送";
      const submitBtn = document.createElement("button");
      submitBtn.type = "submit";
      submitBtn.className = "btn-ink btn-ink-sm";
      submitBtn.textContent = cs.replyTo ? "发表回复" : "发表评论";

      textarea.addEventListener("input", () => {
        counter.textContent = `${textarea.value.length} / 2000 · Ctrl+Enter 发送`;
      });
      textarea.addEventListener("keydown", (e) => {
        if ((e.ctrlKey || e.metaKey) && e.key === "Enter") {
          e.preventDefault();
          form.requestSubmit();
        }
      });

      foot.appendChild(counter);
      foot.appendChild(submitBtn);
      form.appendChild(foot);

      if (cs.error) {
        const errEl = document.createElement("div");
        errEl.className = "comment-error";
        errEl.textContent = cs.error;
        form.appendChild(errEl);
      }

      form.addEventListener("submit", async (e) => {
        e.preventDefault();
        const text = textarea.value.trim();
        if (!text) {
          cs.error = "请先输入评论内容。";
          renderCommentsSection();
          return;
        }
        submitBtn.disabled = true;
        submitBtn.textContent = "发送中…";
        cs.error = "";
        try {
          const res = await fetch(`/api/chapters/${encodeURIComponent(chId)}/comments`, {
            method: "POST",
            credentials: "same-origin",
            headers: {
              "Content-Type": "application/json",
              "X-CSRF-Token": state.session.csrf || "",
            },
            body: JSON.stringify({ text, parentId: cs.replyTo ? cs.replyTo.id : null }),
          });
          if (!res.ok) {
            const payload = await res.json().catch(() => ({}));
            cs.error = payload.detail || "发表失败，请刷新页面后重试。";
            renderCommentsSection();
            return;
          }
          const data = await res.json();
          if (data.item) {
            cs.items = [data.item, ...cs.items];
            cs.total = (cs.total || 0) + 1;
            cs.replyTo = null;
            if (state.stats && state.stats.chapters && state.stats.chapters[chId]) {
              state.stats.chapters[chId].comments = cs.total;
              syncStatsDom();
            }
          }
          renderCommentsSection();
        } catch {
          cs.error = "网络异常，发表失败。";
          renderCommentsSection();
        }
      });

      root.appendChild(form);
    } else if (state.session.loginEnabled) {
      const prompt = document.createElement("div");
      prompt.className = "comment-login-card";
      const p = document.createElement("p");
      p.textContent = isInIframe()
        ? "登录魔搭账号即可发表评论或回复讨论（将在新窗口完成授权，避免嵌入页 Cookie 限制）。"
        : "登录魔搭账号即可发表评论、分享复现结果或参与讨论。";
      const btn = document.createElement("a");
      btn.href = buildLoginHref(chId);
      btn.className = "btn-ink btn-ink-sm";
      btn.textContent = "使用魔搭账号登录";
      if (isInIframe()) {
        btn.target = "_blank";
        btn.rel = "noopener noreferrer";
      }
      prompt.appendChild(p);
      prompt.appendChild(btn);
      root.appendChild(prompt);
    }

    // Comment list
    const list = document.createElement("div");
    list.className = "comments-list";

    if (cs.loading && cs.items.length === 0) {
      const empty = document.createElement("div");
      empty.className = "comments-empty";
      empty.textContent = "正在加载评论…";
      list.appendChild(empty);
    } else if (cs.items.length === 0) {
      const empty = document.createElement("div");
      empty.className = "comments-empty";
      empty.textContent = "还没有评论，欢迎留下你的实操记录或问题。";
      list.appendChild(empty);
    } else {
      cs.items.forEach((item) => {
        const card = document.createElement("article");
        card.className = "comment-item";

        const avatar = document.createElement("div");
        avatar.className = "comment-avatar";
        avatar.textContent = (item.name || "读").slice(0, 1).toUpperCase();
        card.appendChild(avatar);

        const bodyWrap = document.createElement("div");
        bodyWrap.className = "comment-main";

        const meta = document.createElement("div");
        meta.className = "comment-meta";

        const authorSide = document.createElement("div");
        authorSide.className = "comment-meta-left";
        if (item.profileUrl) {
          const link = document.createElement("a");
          link.href = item.profileUrl;
          link.target = "_blank";
          link.rel = "noopener noreferrer";
          link.className = "comment-author";
          link.textContent = item.name;
          authorSide.appendChild(link);
        } else {
          const strong = document.createElement("strong");
          strong.className = "comment-author";
          strong.textContent = item.name;
          authorSide.appendChild(strong);
        }

        if (item.mine) {
          const mineTag = document.createElement("span");
          mineTag.className = "comment-mine-tag";
          mineTag.textContent = "我";
          authorSide.appendChild(mineTag);
        }

        const timeEl = document.createElement("span");
        timeEl.className = "comment-time";
        timeEl.textContent = formatRelativeTime(item.created);
        authorSide.appendChild(timeEl);
        meta.appendChild(authorSide);

        const actionSide = document.createElement("div");
        actionSide.className = "comment-meta-actions";

        if (state.session.user) {
          const replyBtn = document.createElement("button");
          replyBtn.type = "button";
          replyBtn.className = "comment-text-btn";
          replyBtn.textContent = "回复";
          replyBtn.addEventListener("click", () => {
            cs.replyTo = { id: item.id, name: item.name, text: item.text };
            cs.error = "";
            renderCommentsSection();
            const ta = $(".comment-textarea", root);
            if (ta) {
              ta.focus();
              ta.scrollIntoView({ behavior: "smooth", block: "center" });
            }
          });
          actionSide.appendChild(replyBtn);
        }

        if (item.canDelete) {
          const delBtn = document.createElement("button");
          delBtn.type = "button";
          delBtn.className = "comment-text-btn comment-del-btn";
          delBtn.textContent = "删除";
          delBtn.addEventListener("click", async () => {
            if (delBtn.dataset.confirm !== "1") {
              delBtn.dataset.confirm = "1";
              delBtn.textContent = "确认删除？";
              setTimeout(() => {
                if (delBtn.isConnected && delBtn.dataset.confirm === "1") {
                  delBtn.dataset.confirm = "";
                  delBtn.textContent = "删除";
                }
              }, 3500);
              return;
            }
            delBtn.disabled = true;
            await handleDeleteComment(chId, item.id);
          });
          actionSide.appendChild(delBtn);
        }

        meta.appendChild(actionSide);
        bodyWrap.appendChild(meta);

        if (item.replyTo) {
          const quoteBox = document.createElement("div");
          quoteBox.className = "comment-quote";
          if (item.replyTo.deleted) {
            quoteBox.classList.add("is-deleted");
            quoteBox.textContent = item.replyTo.name
              ? `回复 ${item.replyTo.name}（原评论已删除）`
              : "原评论已删除";
          } else {
            const qName = document.createElement("strong");
            qName.textContent = `回复 ${item.replyTo.name}：`;
            const qText = document.createElement("span");
            qText.textContent =
              item.replyTo.text.length > 90 ? `${item.replyTo.text.slice(0, 90)}…` : item.replyTo.text;
            quoteBox.appendChild(qName);
            quoteBox.appendChild(qText);
          }
          bodyWrap.appendChild(quoteBox);
        }

        const textEl = document.createElement("p");
        textEl.className = "comment-body";
        textEl.textContent = item.text;
        bodyWrap.appendChild(textEl);

        card.appendChild(bodyWrap);
        list.appendChild(card);
      });
    }

    root.appendChild(list);

    if (cs.next) {
      const moreWrap = document.createElement("div");
      moreWrap.className = "comments-more-wrap";
      const moreBtn = document.createElement("button");
      moreBtn.type = "button";
      moreBtn.className = "btn-hairline";
      moreBtn.disabled = cs.loading;
      moreBtn.textContent = cs.loading ? "加载中…" : "加载更多评论";
      moreBtn.addEventListener("click", () => void loadChapterComments(chId, true));
      moreWrap.appendChild(moreBtn);
      root.appendChild(moreWrap);
    }
  }

  async function handleDeleteComment(chId, commentId) {
    try {
      const res = await fetch(`/api/comments/${encodeURIComponent(commentId)}`, {
        method: "DELETE",
        credentials: "same-origin",
        headers: { "X-CSRF-Token": state.session.csrf || "" },
      });
      if (!res.ok) {
        const payload = await res.json().catch(() => ({}));
        state.comments.error = payload.detail || "删除失败，请刷新后重试。";
        renderCommentsSection();
        return;
      }
      state.comments.items = state.comments.items
        .filter((it) => it.id !== commentId)
        .map((it) =>
          it.replyTo && it.replyTo.id === commentId
            ? { ...it, replyTo: { ...it.replyTo, id: null, text: "", deleted: true } }
            : it
        );
      state.comments.total = Math.max(0, (state.comments.total || 1) - 1);
      if (state.stats && state.stats.chapters && state.stats.chapters[chId]) {
        state.stats.chapters[chId].comments = state.comments.total;
        syncStatsDom();
      }
      renderCommentsSection();
    } catch {
      state.comments.error = "网络异常，删除失败。";
      renderCommentsSection();
    }
  }

  async function handleLogout() {
    try {
      await fetch("/api/logout", {
        method: "POST",
        credentials: "same-origin",
        headers: { "X-CSRF-Token": state.session.csrf || "" },
      });
    } catch {
      /* ignore */
    }
    state.session.user = null;
    state.comments.replyTo = null;
    try {
      const res = await fetch("/api/session", { credentials: "same-origin", cache: "no-store" });
      if (res.ok) state.session = await res.json();
    } catch {
      /* ignore */
    }
    if (state.activeChapterId) {
      await loadChapterComments(state.activeChapterId);
    } else {
      renderCommentsSection();
    }
  }

  init().catch((err) => {
    console.error("Cookbook init failed:", err);
    document.body.innerHTML = `<div style="padding:40px;font-family:sans-serif">加载手册失败：${esc(err.message)}</div>`;
  });
})();
