/* Tashan Agent4S Cookbook — Editorial Router, Live Scientific Signal Stage, Syntax Highlight & KaTeX */
(() => {
  const BUILD_VER = "1ced8f7eda";

  const state = {
    manifest: null,
    searchIndex: [],
    authors: [],
    authorMap: new Map(),
    githubData: null,
    chapterCache: new Map(),
    activeChapterId: null,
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
    const savedFont = localStorage.getItem("tashan_book_font");
    if (savedFont && ["sm", "md", "lg"].includes(savedFont)) {
      setFontSize(savedFont, false);
    }
  }

  function setFontSize(size, persist = true) {
    document.body.dataset.font = size;
    $$("[data-font-btn]").forEach((btn) => {
      btn.classList.toggle("active", btn.dataset.fontBtn === size);
    });
    if (persist) localStorage.setItem("tashan_book_font", size);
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
      home: "他山绿皮书 · 科学智能实战手册",
      contents: "目录 · 他山绿皮书",
      contribute: "作者与投稿 · 他山绿皮书",
    };
    document.title = titles[view];
    window.scrollTo({ top: 0, behavior: "instant" });
    if (view === "home") {
      requestAnimationFrame(() => syncLedgerRail(state.activeStageIdx));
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
    els.localTocList.innerHTML = ch.headings
      .map(
        (h) => `
      <li class="lvl-${h.level}">
        <a href="#${esc(ch.id)}/${esc(h.id)}" data-toc-id="${esc(h.id)}">${esc(h.title)}</a>
      </li>
    `
      )
      .join("");

    if (state.observer) state.observer.disconnect();
    const headingEls = ch.headings
      .map((h) => document.getElementById(h.id))
      .filter(Boolean);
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

  init().catch((err) => {
    console.error("Cookbook init failed:", err);
    document.body.innerHTML = `<div style="padding:40px;font-family:sans-serif">加载手册失败：${esc(err.message)}</div>`;
  });
})();
