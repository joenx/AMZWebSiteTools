document.documentElement.dataset.appLoaded = "true";

function parseValidationData() {
  const node = document.getElementById("browser-validation-data");
  if (!node) return null;
  try {
    return JSON.parse(node.textContent || "{}");
  } catch {
    return null;
  }
}

function validateBrowserTitleInputs() {
  const data = parseValidationData();
  if (!data || !data.rows) return;

  data.rows.forEach((row) => {
    const input = document.querySelector(`input[name="item_name__${row.link_index}"]`);
    const message = document.getElementById(`validation-message-item_name-${row.link_index}`);
    if (!input || !message) return;

    const value = input.value || "";
    if (!value.trim()) {
      message.textContent = "标题不能为空";
      message.style.color = "#b91c1c";
      return;
    }

    if (row.role === "child") {
      if (!row.color || !row.size) {
        message.textContent = "子体缺少颜色或尺码，无法生成标题";
        message.style.color = "#b91c1c";
        return;
      }

      const finalTitle = `${value}(${row.color},${row.size})`;
      if (finalTitle.length > data.child_title_max) {
        message.textContent = `子体标题超长：${finalTitle.length}/${data.child_title_max}`;
        message.style.color = "#b91c1c";
        return;
      }

      const matched = (data.prohibited_terms || []).filter((term) => finalTitle.toLowerCase().includes(term.toLowerCase()));
      if (matched.length) {
        message.textContent = `命中违规词：${matched.join("、")}`;
        message.style.color = "#b91c1c";
        return;
      }

      message.textContent = `子体标题长度正常：${finalTitle.length}/${data.child_title_max}`;
      message.style.color = "#166534";
      return;
    }

    if (value.length > data.parent_title_max) {
      message.textContent = `父体标题超长：${value.length}/${data.parent_title_max}`;
      message.style.color = "#b91c1c";
      return;
    }

    const matched = (data.prohibited_terms || []).filter((term) => value.toLowerCase().includes(term.toLowerCase()));
    if (matched.length) {
      message.textContent = `命中违规词：${matched.join("、")}`;
      message.style.color = "#b91c1c";
      return;
    }

    message.textContent = `父体标题长度正常：${value.length}/${data.parent_title_max}`;
    message.style.color = "#166534";
  });
}

document.addEventListener("input", (event) => {
  if (event.target.matches('input[name^="item_name__"]')) {
    validateBrowserTitleInputs();
  }
});

document.addEventListener("click", (event) => {
  const trigger = event.target.closest("[data-apply-bulk]");
  if (!trigger) {
    const keywordTrigger = event.target.closest("[data-keyword-action]");
    if (!keywordTrigger) {
      return;
    }

    const action = keywordTrigger.getAttribute("data-keyword-action");
    const form = document.getElementById("keyword-cleaner-form");
    if (!form) {
      return;
    }

    const siteCode = form.querySelector('input[name="site_code"]')?.value || "";
    const keywords = form.querySelector('textarea[name="keywords"]')?.value || "";
    const matchedTermsBox = document.getElementById("matched-terms");
    const remainingBox = document.getElementById("remaining-keywords");

    if (action === "deduplicate") {
      const body = new URLSearchParams({ keywords });
      fetch("/keyword-cleaner/deduplicate", {
        method: "POST",
        headers: { "Content-Type": "application/x-www-form-urlencoded" },
        body,
      })
        .then((response) => response.json())
        .then((data) => {
          const text = (data.lines || []).join("\n");
          form.querySelector('textarea[name="keywords"]').value = text;
          if (remainingBox) remainingBox.value = text || "暂无结果";
          if (matchedTermsBox) matchedTermsBox.textContent = "已完成去重";
        });
      return;
    }

    if (action === "detect") {
      const body = new URLSearchParams({ site_code: siteCode, keywords });
      fetch("/keyword-cleaner/detect", {
        method: "POST",
        headers: { "Content-Type": "application/x-www-form-urlencoded" },
        body,
      })
        .then((response) => response.json())
        .then((data) => {
          const matchedTerms = data.matched_terms || [];
          const matchedRows = data.matched_rows || [];
          form.dataset.matchedKeywords = JSON.stringify(matchedRows.map((row) => row.keyword));
          if (matchedTermsBox) {
            matchedTermsBox.textContent = matchedTerms.length ? `命中违规词：${matchedTerms.join("、")}` : "未命中违规词";
          }
          if (remainingBox) remainingBox.value = matchedRows.length ? matchedRows.map((row) => row.keyword).join("\n") : "暂无结果";
        });
      return;
    }

    if (action === "remove") {
      const matchedKeywords = JSON.parse(form.dataset.matchedKeywords || "[]");
      const body = new URLSearchParams({ keywords });
      matchedKeywords.forEach((keyword) => body.append("matched_keywords", keyword));
      fetch("/keyword-cleaner/remove", {
        method: "POST",
        headers: { "Content-Type": "application/x-www-form-urlencoded" },
        body,
      })
        .then((response) => response.json())
        .then((data) => {
          const text = (data.lines || []).join("\n");
          form.querySelector('textarea[name="keywords"]').value = text;
          if (remainingBox) remainingBox.value = text || "暂无结果";
          if (matchedTermsBox) matchedTermsBox.textContent = "已删除命中行";
        });
      return;
    }

    return;
  }

  const fieldName = trigger.getAttribute("data-apply-bulk");
  const bulkInput = document.querySelector(`[data-bulk-field="${fieldName}"]`);
  if (!bulkInput) {
    return;
  }

  const lines = bulkInput.value.split(/\r?\n/);
  lines.forEach((line, index) => {
    const input = document.querySelector(`input[name="${fieldName}__${index + 1}"]`);
    if (input) {
      input.value = line;
    }
  });

  validateBrowserTitleInputs();
});

validateBrowserTitleInputs();

function updateAbaSelectionStatus(kind) {
  const boxes = document.querySelectorAll(`input[data-aba-checkbox="${kind}"]:checked`);
  const target = document.getElementById(`aba-selection-status-${kind}`);
  if (!target) return;
  if (!boxes.length) {
    target.textContent = "当前未选择关键词";
    return;
  }
  const keywords = Array.from(boxes).map((box) => box.value);
  target.textContent = `当前已选择 ${boxes.length} 个关键词：${keywords.join("、")}`;
}

document.addEventListener("change", (event) => {
  const box = event.target.closest("input[data-aba-checkbox]");
  if (!box) return;
  updateAbaSelectionStatus(box.getAttribute("data-aba-checkbox"));
});

function renumberTitleModules() {
  const container = document.getElementById("title-modules");
  if (!container) return;
  const rows = Array.from(container.querySelectorAll("[data-title-module-row]"));
  rows.forEach((row, index) => {
    const orderInput = row.querySelector('input[name^="module_order_"]');
    if (orderInput) {
      orderInput.value = String(index + 1);
    }
    const label = row.querySelector(".module-label");
    if (label) {
      label.textContent = `模块 ${index + 1} 名称`;
    }
  });
}

document.addEventListener("click", async (event) => {
  const addTitleModule = event.target.closest("[data-add-title-module]");
  if (addTitleModule) {
    const container = document.getElementById("title-modules");
    const template = document.getElementById("title-module-template");
    if (!container || !template) return;
    const existingIndexes = Array.from(container.querySelectorAll('input[name^="module_name_"]'))
      .map((input) => Number((input.getAttribute("name") || "").split("_").pop()))
      .filter((value) => Number.isFinite(value));
    const nextIndex = existingIndexes.length ? Math.max(...existingIndexes) + 1 : 1;
    const html = template.innerHTML.replaceAll("__INDEX__", String(nextIndex));
    const wrapper = document.createElement("div");
    wrapper.innerHTML = html.trim();
    container.appendChild(wrapper.firstElementChild);
    renumberTitleModules();
    return;
  }

  const removeTitleModule = event.target.closest("[data-remove-title-module]");
  if (removeTitleModule) {
    const row = removeTitleModule.closest("[data-title-module-row]");
    const container = document.getElementById("title-modules");
    if (!row || !container) return;
    if (container.querySelectorAll("[data-title-module-row]").length > 1) {
      row.remove();
      renumberTitleModules();
    }
    return;
  }

  const moveTitleModule = event.target.closest("[data-move-title-module]");
  if (moveTitleModule) {
    const row = moveTitleModule.closest("[data-title-module-row]");
    const container = document.getElementById("title-modules");
    if (!row || !container) return;
    const direction = moveTitleModule.getAttribute("data-move-title-module");
    if (direction === "up" && row.previousElementSibling) {
      container.insertBefore(row, row.previousElementSibling);
      renumberTitleModules();
    }
    if (direction === "down" && row.nextElementSibling) {
      container.insertBefore(row.nextElementSibling, row);
      renumberTitleModules();
    }
    return;
  }

  const selectAllPage = event.target.closest("[data-aba-select-all-page]");
  if (selectAllPage) {
    const kind = selectAllPage.getAttribute("data-aba-select-all-page");
    document.querySelectorAll(`input[data-aba-checkbox="${kind}"]`).forEach((box) => {
      box.checked = true;
    });
    updateAbaSelectionStatus(kind);
    return;
  }

  const selectAllFiltered = event.target.closest("[data-aba-select-all-filtered]");
  if (selectAllFiltered) {
    const kind = selectAllFiltered.getAttribute("data-aba-select-all-filtered");
    document.querySelectorAll(`input[data-aba-checkbox="${kind}"]`).forEach((box) => {
      box.checked = true;
    });
    updateAbaSelectionStatus(kind);
    return;
  }

  const clearSelection = event.target.closest("[data-aba-clear-selection]");
  if (clearSelection) {
    const kind = clearSelection.getAttribute("data-aba-clear-selection");
    document.querySelectorAll(`input[data-aba-checkbox="${kind}"]`).forEach((box) => {
      box.checked = false;
    });
    updateAbaSelectionStatus(kind);
    return;
  }

  const copySelected = event.target.closest("[data-aba-copy-selected]");
  if (copySelected) {
    const kind = copySelected.getAttribute("data-aba-copy-selected");
    const keywords = Array.from(document.querySelectorAll(`input[data-aba-checkbox="${kind}"]:checked`)).map((box) => box.value);
    if (navigator.clipboard && keywords.length) {
      await navigator.clipboard.writeText(keywords.join("\n"));
      updateAbaSelectionStatus(kind);
    }
  }
});
