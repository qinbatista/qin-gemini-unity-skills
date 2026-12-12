/* Read the ZIP directory only. Unity object attribution requires the package reader. */
async function packageMembers(file) {
  const fail = () => { throw new Error(tr("Invalid mobile archive or unsupported ZIP format. Use the package reader for ZIP64.",
    "安装包无效或 ZIP 格式不支持。ZIP64 请使用安装包分析工具。")); };
  const tail = new DataView(await file.slice(-65557).arrayBuffer());
  let end = tail.byteLength - 22;
  while (end >= 0 && (tail.getUint32(end, true) !== 0x06054b50 ||
          end + 22 + tail.getUint16(end + 20, true) !== tail.byteLength)) end--;
  if (end < 0 || tail.getUint32(end + 4, true)) fail();
  const count = tail.getUint16(end + 10, true);
  const length = tail.getUint32(end + 12, true);
  const offset = tail.getUint32(end + 16, true);
  if (!count || count === 65535 || count !== tail.getUint16(end + 8, true) || length > 64 * 1024 * 1024 ||
      offset + length !== file.size - tail.byteLength + end) fail();

  const directory = new DataView(await file.slice(offset, offset + length).arrayBuffer());
  const decoder = new TextDecoder("utf-8", {fatal:true});
  const items = [], names = new Set();
  const format = file.name.split(".").pop().toLowerCase();
  let position = 0, compressed = 0;
  for (let i = 0; i < count; i++) {
    if (position + 46 > length || directory.getUint32(position, true) !== 0x02014b50) fail();
    const read = n => directory.getUint16(position + n, true);
    const bytes = directory.getUint32(position + 20, true);
    const expanded = directory.getUint32(position + 24, true);
    const nameLength = read(28);
    const next = position + 46 + nameLength + read(30) + read(32);
    if (next > length || !nameLength || read(34) || expanded === 0xffffffff ||
        directory.getUint32(position + 42, true) + 30 + nameLength + bytes > offset) fail();
    const path = decoder.decode(new Uint8Array(directory.buffer, position + 46, nameLength));
    names.add(path);
    if (!path.endsWith("/") || bytes) {
      const group = /(^|\/)assets\/bin\/Data\/|\.app\/Data\/|\.bundle$/i.test(path) ? "unity"
        : /\.so$|\.dex$|\.dylib$|\.framework\//i.test(path) ? "code"
        : /(^|\/)(META-INF|_CodeSignature)\//i.test(path) ? "signatures" : "other";
      items.push({path, bytes, expanded, group, type:tr("ZIP member", "压缩包条目"), sceneIndices:[], includedBy:[]});
    }
    compressed += bytes;
    position = next;
  }
  const manifest = (format === "apk" && names.has("AndroidManifest.xml"))
    || (format === "aab" && names.has("BundleConfig.pb") && names.has("base/manifest/AndroidManifest.xml"))
    || (format === "ipa" && items.some(item => /^Payload\/[^/]+\.app\/Info\.plist$/.test(item.path)));
  if (position !== length || compressed > offset || !manifest) fail();
  return {items, bytes:file.size, compressed, structure:file.size - compressed};
}
