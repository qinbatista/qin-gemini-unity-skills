"use strict";
const el = (id) => document.getElementById(id);
const data = JSON.parse(el("data").textContent);
const view = JSON.parse(el("view").textContent);
const catalog = view.gameAssets;
const zh = data.locale === "zh";
const tr = (english, chinese) => (zh ? chinese : english);
document.documentElement.lang = zh ? "zh-CN" : "en";

const cat = {
  images: tr("Images & sprites", "图片与精灵"),
  sceneArt: tr("Scene artwork", "场景图片"),
  animation: tr("Animation & frames", "动画与帧图"),
  audio: tr("Music & audio", "音乐与音效"),
  video: tr("Video", "视频"),
  scenes: tr("Scenes", "场景"),
  fonts: tr("Fonts", "字体"),
  materials: tr("Materials & effects", "材质与特效"),
  models: tr("Meshes & models", "网格与模型"),
  data: tr("Scripts & data", "脚本与数据"),
  components: tr("Engine objects", "引擎对象"),
  files: tr("Other shipped files", "其他随包文件"),
  members: tr("Package files", "包内文件"),
  savings: tr("Smaller lossless candidates", "可无损缩小的纹理"),
};
const technical = new Set(["data", "components", "files"]);
const node = (tag, cls, value) => {
  const item = document.createElement(tag);
  if (cls) item.className = cls;
  if (value != null) item.textContent = value;
  return item;
};
const numberFormat = new Intl.NumberFormat(zh ? "zh-CN" : "en-US", { maximumFractionDigits: 2 });
const fmt = (n) => numberFormat.format(n);
const megabytes = new Intl.NumberFormat(zh ? "zh-CN" : "en-US", {
  useGrouping: false, minimumFractionDigits: 2, maximumFractionDigits: 2,
});
function size(n) {
  if (n == null) return "—";
  if (n > 0 && n < 10_000) return "<0.01MB";
  return megabytes.format(n / 1_000_000) + "MB";
}
const base = (p) => p.slice(p.lastIndexOf("/") + 1);
const memberOf = (r) => data.members[r.member];
const nameOf = (r) => r.name || base(r.source || "") || r.type;
const notItemized = tr("Not itemized", "未单列");
const packedLabel = tr("Serialized and streamed bytes in the package", "包内 Unity 对象与流数据");
const archiveLabel = tr("Itemized compressed size in the final package", "可归属的包内压缩大小");
const fileOnly = catalog.items.length === 0 && data.members.length > 0;
let sizeMode = "archiveBytes";
function amount(row) {
  if (row.onlyMember) return row.zipBytes;
  if (row.recordIds) return row[sizeMode];
  return sizeMode === "packedBytes" ? view.packedBytes[row.id] : row.zipBytes;
}
function costLabel(row) {
  const bytes = amount(row);
  if (bytes == null && sizeMode === "archiveBytes") {
    return row.sharedArchive ? tr("Shared file", "共享包") : notItemized;
  }
  return size(bytes);
}
const reviewedTexture = (r) =>
  r.optimization || (r.textureId != null ? data.assets[r.textureId]?.optimization : null);
const isChecked = (r) => r.recordIds ? r.checked : reviewedTexture(r)?.checked;
const proof = tr("Smallest lossless format in the tested policy", "已达本次无损格式测试的最小值");
function bySize(a, b) {
  return (amount(b) ?? -1) - (amount(a) ?? -1) || (a.id ?? a.member ?? 0) - (b.id ?? b.member ?? 0);
}

const groups = new Map();
for (const row of [...catalog.items, ...data.assets.filter((r) => technical.has(r.category))]) {
  if (!groups.has(row.category)) groups.set(row.category, []);
  groups.get(row.category).push(row);
}
function rowsFor(key) {
  if (groups.has(key)) return groups.get(key);
  let rows;
  switch (key) {
    case "members":
      rows = data.members.map((m) => ({
        member: m.id,
        onlyMember: true,
        name: base(m.path),
        type: m.container || "File",
        zipBytes: m.zipBytes,
      }));
      break;
    case "savings":
      rows = catalog.items.flatMap((group) => group.recordIds.map((id) => data.assets[id]))
        .filter((r) => r.optimization?.candidate);
      break;
    default:
      return [];
  }
  rows.sort(bySize);
  groups.set(key, rows);
  return rows;
}
function fileIcon(row, label = row.type || cat[row.category]) {
  const glyph = { audio: "♪", video: "▶", animation: "▷", fonts: "Aa", models: "◇", materials: "◈" };
  const icon = node("span", "file-icon", glyph[row.category] || "▤");
  icon.title = label;
  icon.setAttribute("aria-label", label);
  return icon;
}
function previewImage(row, thumbnail) {
  const img = node("img", thumbnail ? "" : "detail-image");
  img.alt = thumbnail ? "" : nameOf(row);
  img.decoding = "async";
  if (thumbnail) img.loading = "lazy";
  img.onerror = () => {
    const retry = new URL(row.preview, document.baseURI);
    retry.searchParams.set("retry", "1");
    img.onerror = () => img.replaceWith(fileIcon(row, tr("Preview unavailable", "预览不可用")));
    img.src = retry.href;
  };
  img.src = row.preview;
  return img;
}
function card(r) {
  const btn = node("button", "card");
  btn.type = "button";
  if (r.id != null) btn.dataset.assetId = r.id;
  const art = node("span", "art");
  if (r.preview) {
    art.append(previewImage(r, true));
  } else {
    art.append(fileIcon(r));
  }
  const checked = isChecked(r);
  if (checked) {
    const tick = node("span", "check", "✓");
    tick.title = proof;
    tick.setAttribute("aria-label", proof);
    art.append(tick);
  }
  const cost = node("span", "cost", costLabel(r));
  if (cost.textContent.length > 10) cost.classList.add("long-cost");
  cost.title = (r.onlyMember || sizeMode === "archiveBytes" ? archiveLabel : packedLabel) + " · " + cost.textContent;
  const dimensions = r.width && r.height ? r.width + "×" + r.height : "";
  btn.append(cost, art);
  if (dimensions) btn.append(node("span", "geometry", dimensions));
  const label = [nameOf(r), cost.textContent, dimensions];
  if (checked) label.push(proof);
  btn.setAttribute("aria-label", label.filter(Boolean).join(" · "));
  btn.setAttribute("aria-haspopup", "dialog");
  btn.onclick = () => r.recordIds ? groupDetails(r) : details(r);
  return btn;
}
function measurementFields(field, row, group) {
  const files = group?.sourceFiles || (data.sourceFileBytes?.[row?.source] != null ? [row.source] : []);
  if (files.length) {
    const bytes = files.reduce((total, path) => total + data.sourceFileBytes[path], 0);
    field(files.length === 1 ? tr("Project file", "工程原文件大小")
      : tr("Identified project files", "已定位的工程文件") + " (" + fmt(files.length) + ")", size(bytes));
  }
  const packed = group ? group.packedBytes : view.packedBytes[row.id];
  const compressed = group ? group.archiveBytes : row.zipBytes;
  field(packedLabel, size(packed));
  field(archiveLabel, compressed != null ? size(compressed) :
    group?.sharedArchive ? tr("Shared file · not itemized", "共享包，单项未单列") : notItemized);
  if (compressed == null) {
    const ids = group ? group.archiveMemberIds : [row.member];
    const members = ids.map((id) => data.members[id]);
    if (members.length) {
      field(tr("Containing files, compressed", "所在包文件（压缩后）"),
        size(members.reduce((sum, member) => sum + member.zipBytes, 0)));
      if (members.length > 1) field(tr("Containing files", "所在包文件"), members.map((m) => m.path).join("\n"));
    }
  }
}
function groupDetails(group) {
  if (group.recordIds.length === 1 && !group.referenceIds && !group.frameCount && group.kind !== "photoshop") {
    return details(data.assets[group.recordIds[0]], null, group);
  }
  const box = el("detail-body");
  box.replaceChildren();
  el("detail-name").textContent = group.name;
  if (group.preview) box.append(previewImage(group, false));
  const fields = node("dl");
  function field(label, value) {
    if (value) fields.append(node("dt", "", label), node("dd", "", value));
  }
  measurementFields(field, null, group);
  field(tr("Distinct frames", "独立帧数"), group.frameCount);
  field(group.sourceSha256 ? tr("Layer manifest", "图层清单") : tr("Source", "来源"), group.source);
  const representative = data.assets[group.representativeId];
  if (representative.source !== group.source) field(tr("Preview source", "预览素材路径"), representative.source);
  field(tr("Preview package file", "预览所在包内文件"), memberOf(representative)?.path);
  field(tr("Preview resolution", "预览素材尺寸"), group.width && group.height && group.width + " × " + group.height);
  box.append(fields);
  function records(label, ids) {
    if (!ids?.length) return;
    const list = node("details");
    list.append(node("summary", "", label + " · " + fmt(ids.length)));
    list.addEventListener("toggle", () => {
      if (!list.open || list.childElementCount > 1) return;
      for (const id of ids) {
        const row = data.assets[id];
        const link = node("button", "relation", nameOf(row) + " · " + row.type);
        link.type = "button";
        link.onclick = () => details(row, group);
        list.append(link);
      }
    });
    box.append(list);
  }
  records(tr("Packed records", "包内组成"), group.recordIds);
  records(tr("Shared references, counted elsewhere", "已在其他素材计入的引用"), group.referenceIds);
  if (!el("details").open) el("details").showModal();
}
function details(r, parentGroup, wholeGroup) {
  const box = el("detail-body");
  box.replaceChildren();
  if (parentGroup) {
    const back = node("button", "relation", "‹ " + parentGroup.name);
    back.onclick = () => groupDetails(parentGroup);
    box.append(back);
  }
  el("detail-name").textContent = nameOf(r);
  if (r.preview) box.append(previewImage(r, false));
  if (r.audio) {
    const a = node("audio");
    a.controls = true;
    a.src = r.audio;
    a.preload = "none";
    box.append(a);
  }
  const dl = node("dl");
  box.append(dl);
  const field = (key, value) => {
    if (value != null && value !== "") dl.append(node("dt", "", key), node("dd", "", value));
  };
  const m = memberOf(r);
  field(tr("Type", "类型"), r.type);
  if (!r.onlyMember) measurementFields(field, r, wholeGroup);
  if (r.onlyMember) field(tr("Inventory record", "清单位置"), "members[" + r.member + "]");
  if (r.id != null) field(tr("Inventory record", "清单位置"), "assets[" + r.id + "]");
  field(tr("Source path", "工程路径"), r.source || r.playerPath);
  field(tr("Path evidence", "路径依据"), r.sourceEvidence);
  field(tr("Lookup hints", "待核实路径"), r.sourceHints?.join("\n"));
  field(tr("Package path", "包内路径"), m?.path);
  field(tr("Object", "对象位置"), [r.file, r.pathId].filter(Boolean).join(" · "));
  field(tr("Container keys", "容器键"), r.keys?.join("\n"));
  if (r.serializedBytes != null) field(tr("Serialized", "序列化大小"), size(r.serializedBytes));
  if (r.streamBytes) field(tr("Stream data", "流数据大小"), size(r.streamBytes));
  if (r.onlyMember && m) field(archiveLabel, size(m.zipBytes));
  if (r.zipBytes != null && m) field(tr("Expanded file", "文件展开大小"), size(m.fileBytes));
  if (r.width) field(tr("Packed resolution", "包内分辨率"), r.width + " × " + r.height);
  field(tr("Native format", "原生格式"), r.format);
  if (r.seconds)
    field(tr("Audio", "音频"), r.seconds + " s · " + fmt(r.frequency) + " Hz · " + r.channels + " ch");
  if (r.frameAssetIds) field(tr("Referenced sprites", "引用的精灵"), fmt(r.frameAssetIds.length));
  if (r.textureId != null) {
    const tex = data.assets[r.textureId];
    const jump = node("button", "relation", tr("Open packed texture", "查看引用纹理") + " · " + nameOf(tex));
    jump.onclick = () => details(tex, parentGroup);
    box.append(jump);
  }
  if (r.frameAssetIds?.length) {
    const first = data.assets[r.frameAssetIds[0]];
    const jump = node(
      "button",
      "relation",
      tr("Open first referenced sprite", "查看首张引用帧") + " · " + nameOf(first)
    );
    jump.onclick = () => details(first, parentGroup);
    box.append(jump);
  }
  if (reviewedTexture(r)) {
    const o = reviewedTexture(r);
    field(
      r.textureId != null ? tr("Referenced texture", "引用纹理验证") : tr("Lossless review", "无损验证"),
      o.checked ? "✓ " + proof : tr("Smaller lossless candidate", "可进一步无损压缩")
    );
    field(
      tr("Test scope", "测试范围"),
      tr(
        "Single mip, same dimensions and decoded RGBA8 pixels. RGB24, RGBA32, RGB565 and RGBA4444.",
        "单层纹理，分辨率及 RGBA8 像素相同。比较 RGB24、RGBA32、RGB565、RGBA4444。"
      )
    );
    field(
      tr("Texel payload", "纹理数据"),
      o.current + " · " + size(o.texelBytes) + " → " + o.smallestFormat + " · " + size(o.smallestBytes)
    );
  }
  if (r.optimization?.candidate) {
    const link = node("a", "", tr("Download verified texel candidate", "下载已验证的纹理数据"));
    link.href = r.optimization.candidate;
    link.download = "";
    box.append(link, node("br"));
  }
  if (r.previewStatus) field(tr("Preview", "预览"), tr(r.previewStatus, "此构建中的对象没有图像数据"));
  if (r.detailIssue) field(tr("Unavailable detail", "未解出的详情"), r.detailIssue);
  if (!el("details").open) el("details").showModal();
}
function bindStream(grid, edge) {
  const scrollArea = grid.parentElement;
  const batchSize = 72;
  let rows = [];
  let loaded = 0;
  const observer = new IntersectionObserver((entries) => {
    if (entries.some((entry) => entry.isIntersecting)) appendBatch();
  }, { root: scrollArea, rootMargin: "0px 0px 220px 0px" });

  function appendBatch() {
    observer.unobserve(edge);
    const next = rows.slice(loaded, loaded + batchSize);
    grid.append(...next.map(card));
    loaded += next.length;
    edge.hidden = loaded >= rows.length;
    if (!edge.hidden) observer.observe(edge);
  }
  return (items) => {
    observer.disconnect();
    rows = items;
    loaded = 0;
    grid.replaceChildren();
    scrollArea.scrollTop = 0;
    appendBatch();
  };
}
const showMedia = bindStream(el("asset-grid"), el("media-edge"));
const showResults = bindStream(el("grid"), el("results-edge"));
let categories = [];
const trigger = el("category");
const menu = el("category-list");
const pickerLabel = tr("Asset category", "素材分类");
menu.setAttribute("aria-label", pickerLabel);
let currentCategory = 0;
function categoryCells(category) {
  const total = category.total;
  const measured = total[sizeMode === "archiveBytes" ? "archiveCount" : "packedCount"];
  const partial = measured < total.count;
  const value = total[sizeMode];
  const amount = node("span", "menu-size", value == null ? notItemized :
    (partial ? tr("Measured ", "已测 ") : "") + size(value));
  amount.title = (fileOnly ? tr("Compressed package members", "包内文件压缩大小")
    : sizeMode === "archiveBytes" ? archiveLabel : packedLabel) +
    " · " + measured + "/" + total.count;
  const countCell = node("span", "menu-count", fmt(total.count));
  countCell.append(node("span", "count-unit", tr(" items", " 项")));
  countCell.title = amount.title;
  return [node("span", "menu-name", category.label), amount, countCell];
}
function closeMenu(returnFocus = false) {
  menu.hidden = true;
  trigger.setAttribute("aria-expanded", "false");
  if (returnFocus) trigger.focus({ preventScroll: true });
}
function openMenu() {
  menu.hidden = false;
  trigger.setAttribute("aria-expanded", "true");
  menu.children[currentCategory].focus();
}
function showCategory(index) {
  currentCategory = index;
  const category = categories[index];
  const cells = categoryCells(category);
  trigger.replaceChildren(...cells);
  trigger.setAttribute("aria-label", [pickerLabel, ...cells.map((cell) => cell.textContent)].join(" · "));
  for (let i = 0; i < menu.children.length; i++) {
    menu.children[i].setAttribute("aria-selected", String(i === index));
  }
  showMedia(category.rows);
  el("no-assets").hidden = category.rows.length > 0;
}
function refreshCategories(key = "all") {
  for (const rows of groups.values()) rows.sort(bySize);
  const media = Object.entries(catalog.categories).map(([key, total]) => ({
    key, label: cat[key] || key, rows: groups.get(key) || [], total,
  })).sort((a, b) => (b.total[sizeMode] ?? -1) - (a.total[sizeMode] ?? -1)
    || b.total.count - a.total.count);
  const all = fileOnly ? {
    key: "all", label: cat.members, rows: rowsFor("members"), total: {
      archiveBytes: data.package.zipMemberBytes, archiveCount: data.members.length, count: data.members.length,
    },
  } : {
    key: "all", label: tr("Identified game assets", "已识别素材"),
    rows: [...catalog.items].sort(bySize), total: catalog.totals,
  };
  categories = fileOnly ? [all] : [all, ...media];
  menu.replaceChildren();
  categories.forEach((category, index) => {
    const option = node("button", "category-option");
    option.type = "button";
    option.tabIndex = -1;
    option.setAttribute("role", "option");
    option.append(...categoryCells(category));
    option.onclick = () => { closeMenu(true); showCategory(index); };
    menu.append(option);
  });
  showCategory(categories.findIndex((c) => c.key === key));
}
const measure = el("size-mode");
measure.setAttribute("aria-label", tr("Asset size measurement", "素材大小口径"));
for (const [key, label] of [["archiveBytes", tr("Compressed", "压缩实占")],
  ["packedBytes", tr("Unity payload", "包内对象")]]) {
  measure.add(new Option(label, key));
}
measure.hidden = fileOnly;
measure.onchange = () => {
  sizeMode = measure.value;
  refreshCategories(categories[currentCategory].key);
};
trigger.onclick = () => menu.hidden ? openMenu() : closeMenu();
trigger.onkeydown = (event) => {
  if (event.key === "ArrowDown" || event.key === "ArrowUp") {
    event.preventDefault();
    openMenu();
  }
};
menu.onkeydown = (event) => {
  if (event.key === "Tab") return closeMenu(true);
  const last = categories.length - 1;
  const index = Array.prototype.indexOf.call(menu.children, document.activeElement);
  let next;
  switch (event.key) {
    case "Escape": event.preventDefault(); closeMenu(true); return;
    case "Home": next = 0; break;
    case "End": next = last; break;
    case "ArrowDown": next = Math.min(last, index + 1); break;
    case "ArrowUp": next = Math.max(0, index - 1); break;
    default: return;
  }
  event.preventDefault();
  menu.children[next].focus();
};
document.addEventListener("pointerdown", (event) => {
  if (!menu.hidden && !trigger.parentElement.contains(event.target)) closeMenu();
});
trigger.parentElement.addEventListener("focusout", (event) => {
  if (!menu.hidden && !trigger.parentElement.contains(event.relatedTarget)) closeMenu();
});
el("no-assets").textContent = tr("No assets in this selection.", "此分类没有素材。");

let selected;
const queryCache = new WeakMap();
function searchText(row) {
  if (!queryCache.has(row)) {
    queryCache.set(
      row,
      [
        row.name,
        row.type,
        row.source,
        row.file,
        row.pathId,
        row.playerPath,
        ...(row.keys || []),
        ...(row.sourceHints || []),
        ...(row.recordIds || []).map((id) => searchText(data.assets[id])),
        memberOf(row)?.path,
      ]
        .filter((v) => v != null)
        .join(" ")
        .toLowerCase()
    );
  }
  return queryCache.get(row);
}
function drawResults() {
  const query = el("query").value.trim().toLowerCase();
  const reviewedOnly = el("reviewed").checked;
  const rows = rowsFor(selected).filter(
    (r) => (!query || searchText(r).includes(query)) && (!reviewedOnly || isChecked(r))
  );
  showResults(rows);
  el("empty").hidden = !!rows.length;
}
function openBrowser(key) {
  selected = key;
  el("query").value = "";
  el("reviewed").checked = false;
  el("review-filter").hidden = !["sceneArt", "images", "animation"].includes(key);
  el("browser-title").textContent = cat[key] || key;
  drawResults();
  if (!el("browser-dialog").open) el("browser-dialog").showModal();
}
function openPackage() {
  const panel = el("package-body");
  panel.replaceChildren();
  panel.append(node("p", "", data.package.name));
  panel.append(node("p", "", fmt(data.package.bytes) + tr(" bytes on disk", " 字节")));
  function row(label, amount, key) {
    const item = node(key ? "button" : "div", "package-row");
    if (key) {
      item.type = "button";
      item.onclick = () => openBrowser(key);
    }
    item.append(node("span", "", label), node("span", "", amount + (key ? " ›" : "")));
    panel.append(item);
  }
  const byContainer = new Map();
  for (const member of data.members) {
    const kind = member.container || "other";
    byContainer.set(kind, (byContainer.get(kind) || 0) + member.zipBytes);
  }
  const containerNames = {
    addressables: tr("Local Addressables", "本地 Addressables"),
    "player/bundle": tr("Unity player data", "Unity Player 数据"),
    other: tr("Other package files", "其他包文件"),
  };
  for (const [key, bytes] of [...byContainer].sort((a, b) => b[1] - a[1])) {
    row(containerNames[key] || key, size(bytes));
  }
  row(tr("ZIP structure", "ZIP 结构"), size(data.package.zipStructureBytes));
  const links = node("div", "package-links");
  for (const key of ["members", "savings", ...technical]) {
    if (!rowsFor(key).length) continue;
    const btn = node("button", "", cat[key] + " (" + fmt(rowsFor(key).length) + ")");
    btn.type = "button";
    btn.onclick = () => openBrowser(key);
    links.append(btn);
  }
  if (data.packageComparison?.file) {
    const link = node(
      "a",
      "",
      tr("Optimized AAB · save ", "优化包 · 节省 ") + size(data.packageComparison.savedBytes) + " ↓"
    );
    link.href = encodeURIComponent(data.packageComparison.file);
    link.download = data.packageComparison.file;
    links.append(link);
  }
  panel.append(links);
  el("package-dialog").showModal();
}

el("title").textContent = view.title;
document.title = view.title + " · " + tr("Game assets", "打包素材");
const filename = data.package.name;
const format = filename.split(".").pop().toUpperCase();
const platform = { APK: "Android", AAB: "Android", IPA: "iOS" }[format] || format;
const version = filename.match(
  /[-_]v?(\d+\.\d+(?:\.\d+)*)(?:[-_](\d+))?(?:[-_](?:release|debug|development))?\.(?:aab|apk|ipa)$/i
);
const buildLabel = version ? version[1] + (version[2] ? " (" + version[2] + ")" : "") : format;
el("build").append(node("span", "platform", platform + " · "), node("span", "", buildLabel));
el("title").title = view.title;
el("build").title = filename;
el("package-label").textContent = tr("Actual package", "实际包体");
el("package-size").textContent = size(data.package.bytes);
el("package-info").title = tr("Package breakdown", "查看包体明细") + " · " + size(data.package.bytes);
el("package-info").onclick = openPackage;
el("package-heading").textContent = tr("Package breakdown", "包体明细") + " · " + size(data.package.bytes);
el("query").placeholder = tr("Search by name, folder or bundle", "搜索名称、文件夹或资源包");
el("query").setAttribute("aria-label", el("query").placeholder);
el("reviewed-label").textContent = tr("Verified only", "仅看已验证");
el("empty").textContent = tr("No matching assets.", "没有匹配的素材。");
el("query").oninput = el("reviewed").onchange = drawResults;
for (const close of document.querySelectorAll(".close")) {
  close.setAttribute("aria-label", tr("Close", "关闭"));
  close.onclick = () => close.closest("dialog").close();
}
el("details").onclose = () => el("detail-body").querySelector("audio")?.pause();
if (data.issues.length) {
  el("coverage").hidden = false;
  el("coverage").textContent = fmt(data.issues.length) + tr(" extraction issues", " 处内容未完整读取");
} else if (fileOnly) {
  el("coverage").hidden = false;
  el("coverage").textContent = tr("Archive entries measured. No Unity object breakdown for this build.", "此构建已测量包内文件大小，暂无 Unity 对象明细。");
}
refreshCategories();
