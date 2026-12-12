"use strict";

const el = id => document.getElementById(id);
const data = JSON.parse(el("data").textContent);
const zh = data.locale === "zh";
const tr = (english, chinese) => zh ? chinese : english;
const locale = zh ? "zh-CN" : "en";
const number = new Intl.NumberFormat(locale);
const size = bytes => bytes > 0 && bytes < 10000 ? "<0.01MB" : (bytes / 1e6).toFixed(2) + "MB";
document.documentElement.lang = locale;

function node(tag, style, value) {
  const element = document.createElement(tag);
  if (style) element.className = style;
  if (value !== undefined) element.textContent = value;
  return element;
}

const extensionOf = asset => asset.path.match(/\.[^./]+$/)?.[0].toLowerCase() ?? "";
const extensionLabels = new Map([
  [".shadergraph", "Shader Graph"],
  [".shadersubgraph", "Shader Sub Graph"],
  [".prefab", tr("Prefab", "预制体")]
]);
const typeLabels = new Map([
  ["Material", tr("Material", "材质")],
  ["CommonMaterialLibrary", tr("Material Library", "材质库")],
  ["VisualEffectAsset", "VFX Graph"],
  ["ComputeShader", "Compute Shader"],
  ["SceneAsset", tr("Scene", "场景")],
  ["Texture2D", tr("Texture", "纹理")],
  ["Sprite", tr("Sprite", "精灵")],
  ["AudioClip", tr("Audio Clip", "音频")],
  ["AnimationClip", tr("Animation Clip", "动画片段")],
  ["AnimatorController", tr("Animator Controller", "动画控制器")],
  ["Font", tr("Font", "字体")],
  ["FontAsset", tr("Font Asset", "字体资源")],
  ["TMP_FontAsset", tr("TMP Font", "TMP 字体")],
  ["Mesh", tr("Mesh", "网格")]
]);

function assetTypeLabel(asset) {
  return extensionLabels.get(extensionOf(asset)) ?? typeLabels.get(asset.type) ?? asset.type;
}

const reasons = {
  scene: tr("Enabled player scene or its runtime dependency", "启用的构建场景及其运行时依赖"),
  resources: tr("Resources or its runtime dependency", "Resources 及其运行时依赖"),
  "player-settings": tr("Player or graphics settings", "Player 或图形设置"),
  "streaming-assets": "StreamingAssets",
  "local-addressables": data.addressablesEvidence === "packing-plan"
    ? tr("Local Addressables in Unity's packing plan", "Unity 打包清单中的本地 Addressables")
    : tr("Local Addressables content staged by Unity", "Unity 构建并随包的本地 Addressables")
};
const assets = [...data.assets].sort((a, b) =>
  Number(Boolean(b.preview)) - Number(Boolean(a.preview)) || b.bytes - a.bytes || a.path.localeCompare(b.path));
const hasNativeSceneUsage = Array.isArray(data.addressableScenes);
const legacySingleScene = !hasNativeSceneUsage && data.scenes.length === 1
  && !assets.some(asset => asset.includedBy.includes("local-addressables")
    && asset.path !== data.scenes[0] && asset.path.toLowerCase().endsWith(".unity"));
const hasSceneUsage = hasNativeSceneUsage || legacySingleScene;
const sceneIndices = asset => hasNativeSceneUsage ? asset.sceneIndices : (legacySingleScene && asset.includedBy.includes("scene") ? [0] : []);
const scenePaths = [...data.scenes, ...(data.addressableScenes ?? [])];
const sceneNames = scenePaths.map(path => path.split("/").at(-1).replace(/\.unity$/i, ""));
const nameCounts = new Map();
for (const name of sceneNames) nameCounts.set(name, (nameCounts.get(name) ?? 0) + 1);
const sceneFilters = scenePaths.map((scenePath, index) => ({
  name: nameCounts.get(sceneNames[index]) > 1 ? scenePath : sceneNames[index],
  scenePath, guid: data.sceneGuids?.[index], items: [], bytes: 0
}));
const unassigned = {bytes: 0, count: 0};
const singleScene = {bytes: 0, count: 0};
const shared = {bytes: 0, count: 0};
for (const asset of assets) {
  const indices = sceneIndices(asset);
  let scope = shared;
  if (indices.length === 0) scope = unassigned;
  else if (indices.length === 1) scope = singleScene;
  scope.bytes += asset.bytes;
  scope.count++;
  for (const index of indices) {
    const scene = sceneFilters[index];
    scene.items.push(asset);
    scene.bytes += asset.bytes;
  }
}
const projectBytes = unassigned.bytes + singleScene.bytes + shared.bytes;
const choices = hasSceneUsage ? [...sceneFilters].sort((a, b) => b.bytes - a.bytes) : [];
if (data.standalone) {
  const scopes = [{name: tr("All files", "全部文件"), items: assets, bytes: projectBytes}];
  if (data.content) {
    const items = assets.filter(asset => asset.textureBytes > 0).sort((a, b) => b.textureBytes - a.textureBytes);
    scopes.push({name: tr("Textures before compression", "压缩前纹理"), textures: true, items,
      bytes: items.reduce((sum, asset) => sum + asset.textureBytes, 0)});
  }
  if (shared.count) scopes.push({name: tr("Shared", "跨场景共享"), bytes: shared.bytes,
    items: assets.filter(asset => sceneIndices(asset).length > 1)});
  if (hasSceneUsage && unassigned.count) scopes.push({name: tr("No scene linked", "未确认场景"), bytes: unassigned.bytes,
    items: assets.filter(asset => !sceneIndices(asset).length)});
  choices.push(...scopes);
}
const kindRules = [
  ["images", tr("Images", "图片"), /Texture|Sprite|Cubemap/],
  ["audio", tr("Audio", "音频"), /Audio/],
  ["animation", tr("Animation", "动画"), /Animation|Animator/],
  ["models", tr("Prefabs and models", "预制体与模型"), /Mesh|GameObject/],
  ["materials", tr("Materials and effects", "材质与特效"), /Material|Shader|VisualEffect/],
  ["fonts", tr("Fonts", "字体"), /Font/],
  ["scenes", tr("Scenes", "场景"), /SceneAsset/],
  ["other", tr("Other", "其他"), /.*/]
];
const kindOf = asset => asset.group ?? (asset.preview ? "images" : kindRules.find(([, , type]) => type.test(asset.type))[0]);
const iconByExtension = new Map([
  [".vfx", "vfx"], [".vfxblock", "vfx"], [".vfxoperator", "vfx"],
  [".anim", "animation"], [".controller", "animation"], [".overridecontroller", "animation"],
  [".shader", "shader"], [".shadergraph", "shader"], [".shadersubgraph", "shader"], [".compute", "shader"],
  [".mat", "materials"], [".prefab", "models"], [".unity", "scenes"]
]);
const svgNamespace = "http://www.w3.org/2000/svg";
const details = el("details");
const assetGroups = el("asset-groups");
const scroller = assetGroups.closest("main");
const tooltip = el("asset-tooltip");
const cardAssets = new WeakMap();
const pendingPreviews = new Set();
const loadingPreviews = new Set();
const edge = el("media-edge");
const list = el("category-list");
const category = el("category");
let activeScene;
let groups = [], nextGroup = 0;
let tooltipCard, showDelay, hideDelay;

const fileName = asset => asset.path.split("/").at(-1);
const exactSize = asset => size(asset.bytes) + " (" + number.format(asset.bytes) + " B)";
const cardBytes = asset => activeScene?.textures ? asset.textureBytes : asset.bytes;
const scopeSize = scope => exactSize(scope) + " · " + number.format(scope.count) + tr(" files", " 个文件");

function fullTypeLabel(asset) {
  const type = assetTypeLabel(asset);
  return type === asset.type ? type : type + " (" + asset.type + ")";
}

function addField(fields, label, value) {
  fields.append(node("dt", "", label), node("dd", "", value));
}

function openDetails(asset) {
  const fields = node("dl");
  el("detail-name").textContent = fileName(asset);
  addField(fields, tr("Asset type", "素材类型"), fullTypeLabel(asset));
  if (asset.group) {
    addField(fields, tr("Compressed", "压缩大小"), exactSize(asset));
    addField(fields, tr("Expanded", "解压大小"), exactSize({bytes:asset.expanded}));
    addField(fields, tr("Archive path", "包内路径"), asset.path);
  } else {
    addField(fields, tr("Unity project file size", "Unity 工程文件大小"), exactSize(asset));
    addField(fields, tr("Project path", "工程路径"), asset.path);
  }
  if (hasSceneUsage && !asset.folder && !asset.group) {
    const scenes = sceneIndices(asset).map(index => scenePaths[index]).join("\n");
    addField(fields, tr("Referenced by scenes", "引用场景"), scenes || tr("No scene reference found", "未查到场景引用"));
  }
  if (!asset.folder && !asset.group) addField(fields, tr("Included through", "构建收录依据"),
    asset.includedBy.map(reason => reasons[reason] ?? reason).join(" · "));
  el("detail-body").replaceChildren(fields);
  if (data.standalone) projectView.detail(asset, fields);
  details.showModal();
}

function hideTooltip() {
  clearTimeout(showDelay);
  clearTimeout(hideDelay);
  tooltipCard?.removeAttribute("aria-describedby");
  tooltipCard = null;
  tooltip.hidden = true;
}

function showTooltip(button) {
  hideTooltip();
  const asset = cardAssets.get(button);
  tooltip.replaceChildren(
    node("strong", "asset-tooltip-name", fileName(asset)),
    node("span", "asset-tooltip-meta", fullTypeLabel(asset) + " · " + exactSize({bytes:cardBytes(asset)})),
    node("span", "asset-tooltip-path", asset.path)
  );
  const indices = sceneIndices(asset);
  if (hasSceneUsage && indices.length) {
    const scenes = indices.slice(0, 3).map(index => sceneFilters[index].name);
    const remaining = indices.length - scenes.length;
    if (remaining) scenes.push(tr("+" + number.format(remaining) + " more", "另 " + number.format(remaining) + " 个场景"));
    tooltip.append(node("span", "asset-tooltip-meta", scenes.join(" · ")));
  }
  tooltip.hidden = false;
  const anchor = button.getBoundingClientRect();
  const {width, height} = tooltip.getBoundingClientRect();
  const gutter = 8;
  const bottom = anchor.bottom + gutter;
  const availableTop = innerHeight - height - gutter;
  const top = bottom <= availableTop ? bottom : Math.max(gutter, anchor.top - height - gutter);
  tooltip.style.top = top + "px";
  tooltip.style.left = Math.max(gutter, Math.min(anchor.left, innerWidth - width - gutter)) + "px";
  tooltipCard = button;
  tooltipCard.setAttribute("aria-describedby", tooltip.id);
}

function hideAfterPointerLeaves() {
  clearTimeout(hideDelay);
  hideDelay = setTimeout(() => {
    if (!tooltipCard?.matches(":hover, :focus-visible") && !tooltip.matches(":hover")) hideTooltip();
  }, 140);
}

assetGroups.addEventListener("pointerover", event => {
  const button = event.target.closest(".card");
  if (event.pointerType === "touch" || !button || button.contains(event.relatedTarget)) return;
  clearTimeout(hideDelay);
  if (button === tooltipCard) return;
  hideTooltip();
  showDelay = setTimeout(() => showTooltip(button), 150);
});
assetGroups.addEventListener("pointerout", event => {
  const button = event.target.closest(".card");
  if (!button || button.contains(event.relatedTarget)) return;
  clearTimeout(showDelay);
  if (button === tooltipCard) hideAfterPointerLeaves();
});
tooltip.addEventListener("pointerenter", () => clearTimeout(hideDelay));
tooltip.addEventListener("pointerleave", hideAfterPointerLeaves);
assetGroups.addEventListener("focusin", event => {
  if (cardAssets.has(event.target) && event.target.matches(":focus-visible")) showTooltip(event.target);
});
assetGroups.addEventListener("focusout", event => {
  if (event.target === tooltipCard) hideTooltip();
});
assetGroups.addEventListener("click", event => {
  const asset = cardAssets.get(event.target.closest(".card"));
  if (!asset) return;
  hideTooltip();
  openDetails(asset);
});
document.addEventListener("keydown", event => {
  if (event.key === "Escape") hideTooltip();
});
scroller.addEventListener("scroll", hideTooltip, {passive:true});
window.addEventListener("resize", hideTooltip);

function typeIcon(asset) {
  const extension = extensionOf(asset);
  const format = /^\.(ttf|otf|ttc|woff2?)$/.exec(extension)?.[1];
  let icon = iconByExtension.get(extension);
  if (!icon) {
    if (format) icon = "fonts";
    else if (/VisualEffect|VFX/.test(asset.type)) icon = "vfx";
    else if (/Shader/.test(asset.type)) icon = "shader";
    else icon = asset.group ? "other" : kindOf(asset);
  }
  const placeholder = node("span", "asset-type-icon");
  placeholder.dataset.icon = icon;
  const image = document.createElementNS(svgNamespace, "svg");
  image.setAttribute("viewBox", "0 0 24 24");
  image.setAttribute("focusable", "false");
  const symbol = document.createElementNS(svgNamespace, "use");
  symbol.setAttribute("href", "#asset-icon-" + icon);
  image.append(symbol);
  placeholder.append(image);
  if (format) placeholder.append(node("span", "asset-icon-format", format.toUpperCase()));
  return placeholder;
}

function loadPreviews() {
  if (document.hidden) return;
  for (const image of pendingPreviews) {
    if (loadingPreviews.size >= 4) break;
    pendingPreviews.delete(image);
    previewObserver.unobserve(image);
    const asset = cardAssets.get(image.closest(".card"));
    const finish = () => {
      image.onload = image.onerror = null;
      loadingPreviews.delete(image);
      loadPreviews();
    };
    image.onload = () => {
      if (data.standalone && asset.folder) projectView.shrinkPreview(asset, image);
      image.classList.add("preview-ready");
      finish();
    };
    image.onerror = () => {
      image.replaceWith(typeIcon(asset));
      finish();
    };
    loadingPreviews.add(image);
    image.src = asset.preview;
  }
}
const previewObserver = new IntersectionObserver(entries => {
  for (const {target, isIntersecting} of entries) {
    if (isIntersecting) pendingPreviews.add(target);
    else pendingPreviews.delete(target);
  }
  loadPreviews();
}, {root:scroller, rootMargin:"72px 0px"});
document.addEventListener("visibilitychange", loadPreviews);

function card(asset) {
  const shared = sceneIndices(asset).length > 1;
  const button = node("button", shared ? "card shared-asset" : "card");
  const name = fileName(asset);
  const cost = node("span", "cost", size(cardBytes(asset)));
  const art = node("span", "art");
  button.type = "button";
  const label = [name, assetTypeLabel(asset), cost.textContent];
  if (shared) label.push(tr("Shared asset", "共享素材"));
  button.setAttribute("aria-label", label.join(" · "));
  art.setAttribute("aria-hidden", "true");
  cardAssets.set(button, asset);
  button.append(cost, art, node("span", "geometry preview-name", name));
  if (asset.preview) {
    const image = node("img");
    image.alt = "";
    image.decoding = "async";
    image.loading = "lazy";
    art.append(image);
    previewObserver.observe(image);
  } else {
    art.append(typeIcon(asset));
  }
  return button;
}

const batchObserver = new IntersectionObserver(entries => {
  if (!edge.hidden && entries.some(entry => entry.isIntersecting)) appendBatch();
}, {root:scroller, rootMargin:"144px 0px"});

function appendBatch() {
  let remaining = 64;
  while (remaining && nextGroup < groups.length) {
    const group = groups[nextGroup];
    if (!group.grid) {
      const section = node("section", "asset-kind-section");
      const heading = node("h2", "asset-kind-heading", group.name);
      heading.id = "asset-kind-" + group.id;
      section.setAttribute("aria-labelledby", heading.id);
      group.grid = node("div", "grid player-asset-grid");
      section.append(heading, group.grid);
      assetGroups.append(section);
    }
    const batch = group.items.slice(group.rendered, group.rendered + remaining);
    group.grid.append(...batch.map(card));
    group.rendered += batch.length;
    remaining -= batch.length;
    if (group.rendered === group.items.length) nextGroup++;
  }
  batchObserver.unobserve(edge);
  edge.hidden = nextGroup === groups.length;
  if (!edge.hidden) batchObserver.observe(edge);
}

function sceneCells(scene) {
  return [node("span", "menu-name", scene.name), node("span", "menu-size", size(scene.bytes))];
}

function showAssets() {
  const byKind = new Map(kindRules.map(([id, name]) => [id, {id, name, items: [], rendered: 0}]));
  const rows = data.standalone ? projectView.visible(activeScene) : activeScene?.items ?? [];
  for (const asset of rows) byKind.get(kindOf(asset)).items.push(asset);
  groups = [...byKind.values()].filter(group => group.items.length);
  nextGroup = 0;
  hideTooltip();
  batchObserver.disconnect();
  batchObserver.takeRecords();
  previewObserver.disconnect();
  previewObserver.takeRecords();
  pendingPreviews.clear();
  for (const image of loadingPreviews) {
    image.onload = image.onerror = null;
    image.removeAttribute("src");
  }
  loadingPreviews.clear();
  assetGroups.replaceChildren();
  scroller.scrollTop = 0;
  appendBatch();
  el("no-assets").hidden = groups.length > 0;
  el("no-assets").textContent = activeScene
    ? tr("No assets to display.", "没有可显示的素材。")
    : tr("Scene references have not been recorded for this inventory.", "这份清单尚无场景引用记录。");
}

function showScene(index) {
  activeScene = choices[index];
  if (data.standalone) projectView.select(index);
  showAssets();
  const labels = sceneCells(activeScene);
  category.replaceChildren(...labels);
  category.setAttribute("aria-label", [tr("Filter by scene", "按场景查看素材"), ...labels.map(label => label.textContent)].join(" · "));
  list.hidden = true;
  category.setAttribute("aria-expanded", "false");
  Array.from(list.children).forEach((option, position) => option.setAttribute("aria-selected", String(position === index)));
}

choices.forEach((choice, index) => {
  const button = node("button", "category-option");
  button.type = "button";
  if (choice.scenePath) button.title = choice.scenePath;
  if (choice.guid) button.dataset.sceneGuid = choice.guid;
  button.setAttribute("role", "option");
  button.append(...sceneCells(choice));
  button.onclick = () => { showScene(index); category.focus({preventScroll:true}); };
  list.append(button);
});
category.onclick = () => {
  list.hidden = !list.hidden;
  category.setAttribute("aria-expanded", String(!list.hidden));
  if (!list.hidden) list.querySelector('[aria-selected="true"]').focus();
};
list.addEventListener("keydown", event => {
  if (event.key === "Escape") {
    list.hidden = true;
    category.setAttribute("aria-expanded", "false");
    category.focus();
  }
});

el("title").textContent = data.title;
el("build").textContent = [data.target, data.profile].filter(Boolean).join(" · ");
el("package-label").textContent = tr("Build input files", "构建素材源文件");
el("package-size").textContent = size(projectBytes);
el("package-info").title = tr("View Unity build input file sizes", "查看构建素材源文件明细");
el("package-heading").textContent = tr("Build input file sizes", "构建素材源文件") + " · " + size(projectBytes);
el("package-info").onclick = () => {
  const fields = node("dl");
  if (data.standalone) projectView.summary(fields);
  addField(fields, tr("Unity version", "Unity 版本"), data.editorVersion);
  addField(fields, tr("Build target", "构建目标"), el("build").textContent);
  addField(fields, tr("Included source files", "收录的素材文件"), number.format(assets.length));
  addField(fields, tr("Project source bytes", "源文件大小"), number.format(projectBytes) + " B");
  addField(fields, tr("Measurement", "统计方式"),
    tr("Original source file bytes for the saved build inputs. Packed payload and download sizes use build evidence.",
      "这里统计当前构建输入的源文件字节。Unity 打包后和商店下载的大小需按实际构建计量。"));
  if (hasSceneUsage) {
    addField(fields, tr("Referenced by one scene", "归属一个场景"), scopeSize(singleScene));
    addField(fields, tr("Shared by multiple scenes", "跨场景共享"), scopeSize(shared));
    addField(fields, tr("Included, scene unassigned", "已收录、未确认场景"), scopeSize(unassigned));
    if (activeScene?.scenePath) {
      addField(fields, tr("Selected scene references", "当前场景引用"),
        activeScene.name + " · " + scopeSize({bytes: activeScene.bytes, count: activeScene.items.length}));
    }
    addField(fields, tr("Scene menu", "场景大小口径"),
      tr("Each referenced source file is counted once per scene. The project total counts shared files once.",
        "每个场景对引用的源文件去重。项目总量只计一次跨场景共享文件。"));
  }
  addField(fields, tr("Enabled scenes", "启用的构建场景"), data.scenes.join("\n") || "—");
  if (data.addressableScenes?.length) {
    addField(fields, tr("Staged Addressable scenes", "随包的 Addressables 场景"), data.addressableScenes.join("\n"));
  }
  if (!hasSceneUsage) {
    addField(fields, tr("Scene references", "场景归属"), tr("No scene references have been recorded.", "清单尚无场景引用记录。"));
  }
  el("package-body").replaceChildren(fields);
  el("package-dialog").showModal();
};
for (const button of document.querySelectorAll(".close")) {
  button.setAttribute("aria-label", tr("Close", "关闭"));
  button.onclick = () => button.closest("dialog").close();
}
const coverage = [];
if (data.issues.includes("addressables-incomplete")) {
  coverage.push(tr("Some Addressables could not be confirmed. This list contains assets with build evidence.", "部分 Addressables 尚未核实，清单只显示已有构建依据的素材。"));
}
if (data.issues.includes("content-directory-build-errors")) {
  coverage.push(tr("Unity reported errors while generating local content. The list includes files recorded in its successful output.", "Unity 生成本地内容时报告了错误。清单包含实际生成的内容中有记录的素材。"));
}
el("coverage").hidden = !coverage.length;
el("coverage").textContent = coverage.join(" ");
const projectView = data.standalone ? createProjectBrowser() : null;
if (choices.length) {
  const initialScene = sceneFilters.find(scene => scene.items.some(asset => asset.preview))
    ?? sceneFilters.find(scene => scene.items.length > 0)
    ?? choices[0];
  showScene(choices.indexOf(initialScene));
} else {
  category.closest(".category-picker").hidden = true;
  showAssets();
}
