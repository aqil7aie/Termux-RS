import zipfile, sys, hashlib
src, dst = sys.argv[1], sys.argv[2]
old, new = b"com.termux", b"net.termux"
assert len(old) == len(new)
zin = zipfile.ZipFile(src)
zout = zipfile.ZipFile(dst, "w", zipfile.ZIP_DEFLATED)
patched_files = patched_hits = 0
for item in zin.infolist():
    data = zin.read(item.filename)
    hits = data.count(old)
    if hits:
        data = data.replace(old, new)
        patched_files += 1; patched_hits += hits
    # preserve metadata (external_attr carries unix perms)
    zi = zipfile.ZipInfo(item.filename, item.date_time)
    zi.external_attr = item.external_attr
    zi.compress_type = zipfile.ZIP_DEFLATED
    zi.create_system = item.create_system
    zout.writestr(zi, data)
zout.close()
# Inject dpkg wrapper: official repo .deb files contain data/data/com.termux
# paths; rewrite each .deb (paths + same-length content patch) before dpkg
# sees it, so pkg/apt installs land under net.termux prefix.
WRAPPER = rb"""#!/data/data/net.termux/files/usr/bin/bash
# Termux RS: rewrite com.termux .deb payloads to net.termux, then real dpkg.
PREFIX=/data/data/net.termux/files/usr
args=()
for a in "$@"; do
  if [[ "$a" == *.deb && -f "$a" ]]; then
    tmp=$(mktemp -d "$PREFIX/tmp/rs-deb.XXXXXX" 2>/dev/null || mktemp -d)
    if "$PREFIX/bin/dpkg-deb" --raw-extract "$a" "$tmp/root" 2>/dev/null; then
      if [ -d "$tmp/root/data/data/com.termux" ]; then
        mv "$tmp/root/data/data/com.termux" "$tmp/root/data/data/net.termux"
      fi
      find "$tmp/root" -type f -print0 | while IFS= read -r -d '' f; do
        if grep -q 'com\.termux' "$f" 2>/dev/null; then
          sed -i 's/com\.termux/net.termux/g' "$f" 2>/dev/null || true
        fi
      done
      find "$tmp/root" -type l -print0 | while IFS= read -r -d '' l; do
        target=$(readlink "$l")
        case "$target" in
          *com.termux*) ln -sf "${target//com.termux/net.termux}" "$l" ;;
        esac
      done
      if "$PREFIX/bin/dpkg-deb" --build "$tmp/root" "$tmp/patched.deb" >/dev/null 2>&1; then
        a="$tmp/patched.deb"
      fi
    fi
  fi
  args+=("$a")
done
exec "$PREFIX/bin/dpkg.real" "${args[@]}"
"""
entries = []
zin2 = zipfile.ZipFile(dst)
for item in zin2.infolist():
    entries.append((item, zin2.read(item.filename)))
zin2.close()
zout = zipfile.ZipFile(dst, "w", zipfile.ZIP_DEFLATED)
for item, data in entries:
    name = "bin/dpkg.real" if item.filename == "bin/dpkg" else item.filename
    zi = zipfile.ZipInfo(name, item.date_time)
    zi.external_attr = item.external_attr
    zi.compress_type = zipfile.ZIP_DEFLATED
    zi.create_system = item.create_system
    zout.writestr(zi, data)
zi = zipfile.ZipInfo("bin/dpkg")
zi.external_attr = 0o755 << 16
zi.compress_type = zipfile.ZIP_DEFLATED
zi.create_system = 3
zout.writestr(zi, WRAPPER)
zout.close(); zin.close()
print(f"patched_files={patched_files} hits={patched_hits}")
print("sha256=" + hashlib.sha256(open(dst,'rb').read()).hexdigest())

# --- dpkg wrapper injection (appended): rewrite official .deb paths on the fly
