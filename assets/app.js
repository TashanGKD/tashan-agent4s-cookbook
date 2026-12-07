/* Tashan AI4S Cookbook SPA — Zero-dependency Router, Reader, Search & KaTeX */
(() => {
  const state = {
    manifest: null,
    searchIndex: [],
    chapterCache: new Map(),
    activeChapterId: null,
    observer: null,
  };

  const $ = (sel, root = document) => root.querySelector(sel);
  const $$ = (sel, root = document) => Array.from(root.querySelectorAll(sel));

  const els = {
    homeView: $("#homeView"),
    contentsView: $("#contentsView"),
    pathsView: $("#pathsView"),
    readerView: $("#readerView"),
    factsStrip: $("#factsStrip"),
    homeChapterGrid: $("#homeChapterGrid"),
    homePathsGrid: $("#homePathsGrid"),
    catalogList: $("#catalogList"),
    catalogFilterInput: $("#catalogFilterInput"),
    pathsDetail: $("#pathsDetail"),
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

  async function init() {
    restorePrefs();
    bindGlobalEvents();
    const [manifestRes, searchRes] = await Promise.all([
      fetch("content/manifest.json"),
      fetch("content/search-index.json"),
    ]);
    state.manifest = await manifestRes.json();
    state.searchIndex = await searchRes.json();

    renderHome();
    renderCatalog("");
    renderPaths();
    renderSidebar();

    window.addEventListener("hashchange", handleRoute);
    await handleRoute();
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
      els.focusToggleBtn.textContent = on ? "退出专注" : "专注阅读";
    });

    const toggleDrawer = (open) => {
      els.bookSidebar.classList.toggle("open", open);
      els.drawerBackdrop.hidden = !open;
    };
    els.mobileMenuBtn.addEventListener("click", () => toggleDrawer(true));
    els.closeSidebarBtn.addEventListener("click", () => toggleDrawer(false));
    els.drawerBackdrop.addEventListener("click", () => toggleDrawer(false));

    els.backTopBtn.addEventListener("click", () => window.scrollTo({ top: 0, behavior: "smooth" }));

    els.catalogFilterInput.addEventListener("input", (e) => renderCatalog(e.target.value));

    // Search Modal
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

    // Lightbox
    const closeLightbox = () => {
      els.lightbox.hidden = true;
      els.lightboxImg.src = "";
    };
    els.lightboxClose.addEventListener("click", closeLightbox);
    els.lightbox.addEventListener("click", (e) => {
      if (e.target === els.lightbox) closeLightbox();
    });

    // Keyboard shortcuts
    document.addEventListener("keydown", (e) => {
      if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === "k") {
        e.preventDefault();
        openSearch();
      } else if (e.key === "Escape") {
        if (!els.lightbox.hidden) closeLightbox();
        else if (!els.searchModal.hidden) closeSearch();
      }
    });

    // Scroll progress in reader mode
    window.addEventListener("scroll", updateReadingProgress, { passive: true });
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

  function renderHome() {
    const chs = state.manifest.chapters;
    const totalWords = chs.reduce((acc, c) => acc + (c.words || 0), 0);
    const totalSections = chs.reduce((acc, c) => acc + c.headings.length, 0);

    els.factsStrip.innerHTML = [
      { val: `${chs.length} 篇`, label: "完整开源实战章节" },
      { val: `${(totalWords / 1000).toFixed(1)}k`, label: "正文与代码总字数" },
      { val: "33 张", label: "原版科学图表 + 3D 交互" },
      { val: `${totalSections} 节`, label: "零 GPU 即可本地复现" },
    ]
      .map((f) => `<div class="fact-box"><div class="fact-val">${esc(f.val)}</div><div class="fact-label">${esc(f.label)}</div></div>`)
      .join("");

    els.homeChapterGrid.innerHTML = chs
      .map((ch) => {
        const isSvg = ch.cover.endsWith(".svg");
        const isExtAuthor = Boolean(ch.attributionNote);
        const primaryExt = ch.links[0];
        return `
          <article class="chapter-card">
            <a href="#${esc(ch.id)}" class="card-cover ${isSvg ? "cover-svg" : ""}">
              <img src="${esc(ch.cover)}" alt="${esc(ch.shortTitle)}" loading="lazy" />
              <span class="card-num-badge">第 ${esc(ch.num)} 章</span>
            </a>
            <div class="card-body">
              <div class="card-part">${esc(ch.part)}</div>
              <h3 class="card-title"><a href="#${esc(ch.id)}" style="color:inherit">${esc(ch.title)}</a></h3>
              <div class="card-author-row">
                <span class="author-pill ${isExtAuthor ? "external-author" : ""}">作者：${esc(ch.author)}（${esc(ch.affiliation)}）</span>
                <span class="meta-dot">约 ${ch.readMinutes} 分钟</span>
              </div>
              <ul class="card-highlights">
                ${ch.highlights.map((h) => `<li>${esc(h)}</li>`).join("")}
              </ul>
              <div class="card-footer">
                <a href="#${esc(ch.id)}" class="btn btn-primary btn-sm">阅读本章</a>
                ${primaryExt ? `<a href="${esc(primaryExt.url)}" target="_blank" rel="noopener noreferrer" class="btn btn-ghost btn-sm">${esc(primaryExt.label.replace(/（.*?）/, ""))} ↗</a>` : ""}
              </div>
            </div>
          </article>
        `;
      })
      .join("");

    els.homePathsGrid.innerHTML = renderPathCardsHtml();
  }

  function renderPathCardsHtml() {
    const byId = Object.fromEntries(state.manifest.chapters.map((c) => [c.id, c]));
    return state.manifest.paths
      .map(
        (p) => `
      <div class="path-card">
        <h3>${esc(p.name)}</h3>
        <p>${esc(p.desc)}</p>
        <ol class="path-steps">
          ${p.steps
            .map((st, idx) => {
              const ch = byId[st.chapterId];
              return `
                <li>
                  <a href="#${esc(st.chapterId)}" class="path-step" style="text-decoration:none">
                    <span class="path-step-num">${idx + 1}</span>
                    <span>
                      <span class="path-step-title">第 ${esc(ch.num)} 章 · ${esc(ch.shortTitle)}</span>
                      <span class="path-step-goal">${esc(st.goal)}</span>
                    </span>
                  </a>
                </li>
              `;
            })
            .join("")}
        </ol>
      </div>
    `
      )
      .join("");
  }

  function renderPaths() {
    els.pathsDetail.innerHTML = renderPathCardsHtml();
  }

  function renderCatalog(query) {
    const q = query.trim().toLowerCase();
    const html = state.manifest.chapters
      .map((ch) => {
        const chMatches =
          !q ||
          ch.title.toLowerCase().includes(q) ||
          ch.subtitle.toLowerCase().includes(q) ||
          ch.author.toLowerCase().includes(q) ||
          ch.affiliation.toLowerCase().includes(q) ||
          ch.tags.some((t) => t.toLowerCase().includes(q));
        const matchedHeadings = q
          ? ch.headings.filter((h) => h.title.toLowerCase().includes(q))
          : ch.headings;
        if (!chMatches && matchedHeadings.length === 0) return "";
        const showHeadings = chMatches ? ch.headings : matchedHeadings;
        return `
          <section class="catalog-chapter">
            <div class="catalog-ch-head">
              <div>
                <span class="section-kicker">${esc(ch.part)}</span>
                <h2><a href="#${esc(ch.id)}" style="color:inherit">第 ${esc(ch.num)} 章 · ${esc(ch.title)}</a></h2>
                <div class="card-author-row" style="margin-bottom:0">
                  <span class="author-pill ${ch.attributionNote ? "external-author" : ""}">作者：${esc(ch.author)}（${esc(ch.affiliation)}）</span>
                  <span class="meta-dot">${ch.words.toLocaleString()} 字 · 约 ${ch.readMinutes} 分钟</span>
                </div>
              </div>
              <a href="#${esc(ch.id)}" class="btn btn-primary btn-sm">进入阅读 →</a>
            </div>
            <ul class="catalog-sections">
              ${showHeadings
                .map(
                  (h) => `
                <li class="lvl-${h.level}">
                  <a href="#${esc(ch.id)}/${esc(h.id)}">${esc(h.title)}</a>
                </li>
              `
                )
                .join("")}
            </ul>
          </section>
        `;
      })
      .filter(Boolean)
      .join("");

    els.catalogList.innerHTML =
      html || `<div class="search-empty">未找到与「${esc(query)}」匹配的章节或小节</div>`;
  }

  function renderSidebar() {
    els.chapterTree.innerHTML = state.manifest.chapters
      .map(
        (ch) => `
      <div class="tree-ch" data-tree-ch="${esc(ch.id)}">
        <a href="#${esc(ch.id)}" class="tree-ch-link">
          <span class="tree-ch-num">CHAPTER ${esc(ch.num)}</span>
          <span class="tree-ch-title">${esc(ch.shortTitle)}</span>
          <span class="tree-ch-author">${esc(ch.author)} · ${esc(ch.affiliation)}</span>
        </a>
      </div>
    `
      )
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

    // Close mobile sidebar drawer on navigation
    els.bookSidebar.classList.remove("open");
    els.drawerBackdrop.hidden = true;

    const ch = state.manifest.chapters.find((c) => c.id === page);
    if (ch) {
      await showChapter(ch, anchor || "");
      return;
    }

    const view = page === "contents" || page === "paths" ? page : "home";
    document.body.dataset.page = view;
    els.homeView.hidden = view !== "home";
    els.contentsView.hidden = view !== "contents";
    els.pathsView.hidden = view !== "paths";
    els.readerView.hidden = true;
    els.mobileMenuBtn.hidden = true;
    updateNavActive(view);
    document.title =
      view === "contents"
        ? "全书目录 · 他山科学智能实战手册"
        : view === "paths"
        ? "阅读路径 · 他山科学智能实战手册"
        : "他山科学智能实战手册 · Tashan AI4S Cookbook";
    window.scrollTo({ top: 0, behavior: "instant" });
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
    els.pathsView.hidden = true;
    els.readerView.hidden = false;
    els.mobileMenuBtn.hidden = false;
    updateNavActive("");

    if (state.activeChapterId !== ch.id) {
      state.activeChapterId = ch.id;
      if (!state.chapterCache.has(ch.id)) {
        const res = await fetch(ch.file);
        state.chapterCache.set(ch.id, await res.text());
      }

      // Highlight left sidebar
      $$("[data-tree-ch]").forEach((el) => {
        el.classList.toggle("active", el.dataset.treeCh === ch.id);
      });

      els.toolbarCrumb.textContent = `第 ${ch.num} 章 · ${ch.shortTitle}`;
      document.title = `第 ${ch.num} 章 ${ch.shortTitle} · 他山科学智能实战手册`;

      // Render Hero
      const isExt = Boolean(ch.attributionNote);
      els.chapterHero.innerHTML = `
        <span class="ch-part-tag">${esc(ch.part)}</span>
        <h1>${esc(ch.title)}</h1>
        <p class="ch-subtitle">${esc(ch.subtitle)}</p>
        <div class="ch-meta-bar">
          <span class="author-pill ${isExt ? "external-author" : ""}">作者：${esc(ch.author)}（${esc(ch.affiliation)}）</span>
          <span>约 ${ch.words.toLocaleString()} 字</span>
          <span>预计阅读 ${ch.readMinutes} 分钟</span>
          <span>标签：${ch.tags.map(esc).join(" / ")}</span>
        </div>
        <div class="ch-links">
          ${ch.links
            .map(
              (l) => `
            <a href="${esc(l.url)}" target="_blank" rel="noopener noreferrer" class="btn ${l.primary ? "btn-primary" : "btn-ghost"} btn-sm">
              ${esc(l.label)} ↗
            </a>
          `
            )
            .join("")}
        </div>
      `;

      // Inject chapter HTML
      els.articleBody.innerHTML = state.chapterCache.get(ch.id);

      // Render KaTeX math
      renderMath(els.articleBody);

      // Bind copy buttons & image zoom
      bindArticleInteractions();

      // Build Right TOC
      renderLocalToc(ch);

      // Build Prev / Next pager
      renderPager(ch);
    }

    // Scroll to anchor or top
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
          btn.textContent = "已复制 ✓";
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
            ? `<a href="#${esc(prev.id)}" class="pager-card prev"><span class="pager-dir">← 上一章</span><span class="pager-title">第 ${esc(prev.num)} 章 · ${esc(prev.shortTitle)}</span></a>`
            : `<a href="#home" class="pager-card prev"><span class="pager-dir">← 返回首页</span><span class="pager-title">他山科学智能实战手册</span></a>`
        }
      </div>
      <div>
        ${
          next
            ? `<a href="#${esc(next.id)}" class="pager-card next"><span class="pager-dir">下一章 →</span><span class="pager-title">第 ${esc(next.num)} 章 · ${esc(next.shortTitle)}</span></a>`
            : `<a href="#contents" class="pager-card next"><span class="pager-dir">完结 · 浏览全书 →</span><span class="pager-title">查看完整目录与实操入口</span></a>`
        }
      </div>
    `;
  }

  init().catch((err) => {
    console.error("Cookbook init failed:", err);
    document.body.innerHTML = `<div style="padding:40px;font-family:sans-serif">加载手册资源失败：${esc(err.message)}</div>`;
  });
})();
