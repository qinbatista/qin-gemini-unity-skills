/* The standalone toolbar follows the YoFaAssets host. Cards, sections and dialogs use the shared viewer. */
function createProjectBrowser() {
  const total = el("package-info");
  const actions = document.querySelector(".summary-actions");
  const picker = category.parentElement;
  const scenes = node("select");
  const copy = node("button");
  const status = el("coverage");
  let local, term = "", feedback;
  document.documentElement.dataset.workspaceAppearance = "dark";
  document.title = data.title + tr(" · Unity assets", " · Unity 素材");
  el("title").title = data.title;
  document.body.prepend(node("div", "aurora"));
  scenes.id = "asset-categories";
  scenes.setAttribute("aria-label", tr("Filter by scene", "按场景查看素材"));
  for (const [index, scene] of choices.entries()) {
    const option = new Option(scene.name + " · " + size(scene.bytes), index);
    if (scene.guid) option.dataset.sceneGuid = scene.guid;
    scenes.add(option);
  }
  scenes.onchange = () => showScene(scenes.selectedIndex);
  picker.replaceChildren(node("span", "scene-caption", tr("Scene", "场景")), scenes);
  copy.id = "scene-id";
  actions.append(copy);

  function select(index) {
    clearTimeout(feedback);
    scenes.selectedIndex = index;
    const {guid} = choices[index];
    term = "";
    copy.hidden = !guid;
    if (!guid) return;
    const identity = data.projectId ? data.projectId + ":" + guid : guid;
    copy.title = identity;
    copy.dataset.sceneId = identity;
    copy.setAttribute("aria-label", tr("Copy scene ID ", "复制场景 ID ") + identity);
    const label = node("span", "", "ID");
    copy.replaceChildren(label, node("span", "guid", guid.slice(0, 8)));
    copy.onclick = async () => {
      try {
        await navigator.clipboard.writeText(identity);
        label.textContent = "✓";
        clearTimeout(feedback);
        feedback = setTimeout(() => { label.textContent = "ID"; }, 1400);
      } catch {
        el("detail-name").textContent = tr("Scene ID", "场景 ID");
        el("detail-body").textContent = identity;
        details.showModal();
      }
    };
  }

  function button(label, handler) {
    const control = node("button", "", label);
    control.type = "button";
    control.onclick = handler;
    return control;
  }
  const folder = node("input");
  folder.type = "file";
  folder.setAttribute("webkitdirectory", "");
  folder.multiple = true;
  folder.hidden = true;
  const archive = node("input");
  archive.type = "file";
  archive.accept = ".apk,.aab,.ipa";
  archive.hidden = true;
  function localOptions(message) {
    el("detail-name").textContent = tr("Open a project or package", "打开工程或安装包");
    const body = el("detail-body");
    body.replaceChildren(node("p", "hint", tr(
      "Select a Unity project or its Assets folder. Files stay in this browser. Folder view includes unused files and excludes metadata and hidden files. Use a Unity scan to see build inputs and scenes.",
      "选择 Unity 工程或 Assets 文件夹。文件仅在本机浏览。目录视图包含未使用的文件，忽略元数据和隐藏文件。构建收录和场景引用需通过 Unity 扫描确认。")),
      button(tr("Choose folder", "选择文件夹"), () => folder.click()),
      node("p", "hint", tr("Open an APK, AAB or IPA to measure the archive and inspect compressed files. Unity bundles may contain many assets.",
        "选择 APK、AAB 或 IPA，查看包体大小和每个压缩文件。一个 Unity 资源包可能包含多个素材。")),
      button(tr("Choose package", "选择安装包"), () => archive.click()));
    if (!data.empty || local) {
      const form = node("form", "find-file");
      const input = node("input");
      input.type = "search";
      input.value = term;
      input.placeholder = tr("Search this view by file or path", "在当前范围内搜索文件或路径");
      input.setAttribute("aria-label", input.placeholder);
      const go = node("button", "", tr("Find", "查找"));
      form.append(input, go);
      form.onsubmit = event => {
        event.preventDefault();
        term = input.value.trim().toLowerCase();
        details.close();
        showAssets();
      };
      body.prepend(form);
    }
    if (message) body.prepend(node("p", "failure", message));
    if (!details.open) details.showModal();
  }
  const choose = button("", () => localOptions());
  choose.id = "open-project";
  choose.title = tr("Open project or package · Find file", "打开工程或安装包 · 查找文件");
  choose.setAttribute("aria-label", choose.title);
  choose.append(node("span", "", tr("Open", "打开")));
  const back = button("←", () => {
    if (term) {
      term = "";
      showAssets();
    } else if (local) location.reload();
    else localOptions();
  });
  back.id = "back";
  back.title = tr("Back to project selection", "返回工程选择");
  back.setAttribute("aria-label", back.title);
  actions.append(choose, back, folder, archive);
  archive.onchange = async () => {
    const file = archive.files[0];
    if (!file) return;
    archive.value = "";
    el("detail-body").textContent = tr("Reading package…", "正在读取安装包…");
    try {
      const ledger = await packageMembers(file);
      if (details.open) openLocal(file.name, ledger.items, ledger);
    } catch (error) {
      if (details.open) localOptions(error.message);
    }
  };
  folder.onchange = () => {
    const files = Array.from(folder.files);
    if (!files.length) return;
    const root = files[0].webkitRelativePath.split("/")[0];
    const prefix = root === "Assets" ? "" : root + "/";
    const rows = [];
    for (const file of files) {
      const path = file.webkitRelativePath.slice(prefix.length);
      if (!path.startsWith("Assets/") || path.endsWith(".meta") || path.split("/").some(part => part.startsWith("."))) continue;
      const ext = path.split(".").pop().toLowerCase();
      const type = {__proto__:null, unity:"SceneAsset", prefab:"GameObject", fbx:"Mesh", obj:"Mesh", mat:"Material",
        anim:"AnimationClip", controller:"AnimatorController", vfx:"VisualEffectAsset", shader:"Shader", shadergraph:"Shader",
        ttf:"Font", otf:"Font", psd:"Texture2D", tga:"Texture2D", tif:"Texture2D", exr:"Texture2D"}[ext];
      const row = {folder:true, path, bytes:file.size, sceneIndices:[], includedBy:[],
        type: type || (file.type.startsWith("audio/") ? "AudioClip" : ext.toUpperCase())};
      if (/^(bmp|gif|jpe?g|png|webp)$/.test(ext)) row.preview = URL.createObjectURL(file);
      rows.push(row);
    }
    folder.value = "";
    if (!rows.length) {
      localOptions(tr(
        "No Assets files found. Choose a Unity project or its Assets folder.",
        "没有找到素材。请选择 Unity 工程或 Assets 文件夹。"));
      return;
    }
    openLocal(root, rows);
  };

  function openLocal(root, rows, ledger) {
    details.close();
    for (const row of local?.items ?? []) if (row.preview?.startsWith("blob:")) URL.revokeObjectURL(row.preview);
    local = {items: rows.sort((a,b) => b.bytes - a.bytes || a.path.localeCompare(b.path)),
      bytes: ledger?.bytes ?? rows.reduce((n,row) => n + row.bytes, 0), ledger};
    term = "";
    el("title").textContent = el("title").title = root;
    document.title = root + tr(" · Unity assets", " · Unity 素材");
    el("build").textContent = ledger ? tr("Archive", "安装包") : tr("Folder view", "目录视图");
    el("package-label").textContent = ledger ? tr("Package size", "安装包大小") : tr("All Assets files", "Assets 目录文件");
    el("package-size").textContent = size(local.bytes);
    total.hidden = false;
    total.title = number.format(local.bytes) + " B";
    total.onclick = () => {
      el("package-heading").textContent = root;
      const fields = node("dl");
      addField(fields, el("package-label").textContent, exactSize(local));
      if (ledger) {
        addField(fields, tr("Compressed files", "压缩文件"), exactSize({bytes:ledger.compressed}));
        addField(fields, tr("Archive structure", "包结构"), exactSize({bytes:ledger.structure}));
        addField(fields, tr("Measurement", "统计方式"), tr("Cards show complete ZIP entries. One bundle can contain many assets.",
          "卡片列出完整的包内文件。一个资源包可能包含多个素材。"));
      } else {
        addField(fields, tr("Measurement", "统计方式"), tr("All visible Assets files except metadata, including unused files.",
          "统计 Assets 目录下所有可见文件，含未使用的文件，不含元数据。"));
      }
      el("package-body").replaceChildren(fields);
      el("package-dialog").showModal();
    };
    picker.hidden = copy.hidden = true;
    activeScene = local;
    showAssets();
  }

  kindRules.push(["unity", tr("Unity data", "Unity 数据")], ["code", tr("Libraries and DEX", "程序库与 DEX")],
    ["signatures", tr("Signature files", "签名文件")]);
  if (data.empty) {
    total.hidden = picker.hidden = true;
    localOptions();
  }
  function visible(scope) {
    status.hidden = !term && !scope.textures;
    status.replaceChildren();
    if (scope.textures) status.append(tr(
      "Texture bytes before archive compression · Only textures traced to one source file are shown.",
      "压缩前纹理数据 · 仅显示可明确归属到单个源文件的纹理，不代表安装包大小。"));
    if (!term) return scope.items;
    const rows = scope.items.filter(row => row.path.toLowerCase().includes(term) || row.type.toLowerCase().includes(term));
    status.append(button("×  " + term + " · " + number.format(rows.length) + " · " +
      size(rows.reduce((sum,row) => sum + cardBytes(row), 0)), () => { term = ""; showAssets(); }));
    return rows;
  }
  // Keep thumbnails in the scrolling grid, so a long visit does not pin hundreds of decoded originals.
  function shrinkPreview(asset, image) {
    if (asset.dimensions) return;
    const {naturalWidth:w, naturalHeight:h} = image;
    asset.dimensions = [w, h];
    const scale = Math.min(240 / w, 180 / h);
    if (!w || !h || scale >= 1) return;
    const canvas = node("canvas");
    canvas.width = Math.max(1, Math.round(w * scale));
    canvas.height = Math.max(1, Math.round(h * scale));
    const context = canvas.getContext("2d");
    if (!context) return;
    context.drawImage(image, 0, 0, canvas.width, canvas.height);
    const original = asset.preview;
    asset.preview = image.src = canvas.toDataURL("image/webp", .82);
    URL.revokeObjectURL(original);
  }
  function detail(asset, fields) {
    if (asset.preview) {
      const image = node("img", "detail-image");
      image.src = asset.preview;
      image.alt = fileName(asset);
      image.onerror = () => image.remove();
      fields.before(image);
    }
    if (asset.dimensions) addField(fields, tr("Source dimensions", "源图尺寸"), asset.dimensions.join(" × ") + " px");
    if (asset.textureBytes) {
      addField(fields, tr("Texture before archive compression", "归属此文件的压缩前纹理数据"),
        exactSize({bytes:asset.textureBytes}));
    }
    const bytes = local?.bytes ?? projectBytes;
    addField(fields, asset.group ? tr("Share of package", "占包体") : tr("Share of source total", "占源文件总量"),
      (bytes ? 100 * asset.bytes / bytes : 0).toFixed(2) + "%");
  }
  function summary(fields) {
    const ipa = data.ipa;
    if (ipa) {
      addField(fields, tr("Recorded iOS package", "已记录的 iOS 安装包"), "IPA · " + exactSize(ipa));
      addField(fields, tr("TestFlight build", "TestFlight 构建"), ipa.version + " (" + ipa.build + ") · " + ipa.date);
      addField(fields, tr("Evidence", "记录来源"), tr("The upload receipt measures an earlier IPA. The grid uses a separate Unity scan.",
        "上传记录显示此前的完整 IPA 大小。下方素材来自另一次 Unity 扫描。"));
      addField(fields, "SHA-256", ipa.sha256);
    }
    if (data.content) {
      const content = data.content;
      if (content.archiveBytes) addField(fields, data.target + tr(" content archives", " 内容归档文件"),
        exactSize({bytes:content.archiveBytes}));
      addField(fields, tr("Texture data before compression", "压缩前纹理数据"), exactSize({bytes:content.textureBytes}));
      if (content.unassignedBytes) addField(fields, tr("Without one source", "其中无法唯一归属"),
        exactSize({bytes:content.unassignedBytes}));
      addField(fields, tr("How to read this", "查看方式"), tr(
        "These measurements cover the local Addressables content directory only. Select Textures before compression in the scene menu to inspect individual files. Source sizes follow.",
        "以上数据仅统计本地 Addressables 内容目录。可在场景菜单选「压缩前纹理」逐项查看。下方按源文件统计。"));
    }
    addField(fields, tr("Scan date", "扫描日期"), new Date(data.capturedAt).toLocaleString(locale));
    const buckets = new Map();
    for (const asset of assets) {
      const id = kindOf(asset);
      buckets.set(id, (buckets.get(id) ?? 0) + asset.bytes);
    }
    for (const [id, bytes] of [...buckets].sort((a,b) => b[1] - a[1])) {
      addField(fields, kindRules.find(rule => rule[0] === id)[1],
        size(bytes) + " · " + (projectBytes ? 100 * bytes / projectBytes : 0).toFixed(1) + "%");
    }
  }
  return {select, visible, shrinkPreview, detail, summary};
}
