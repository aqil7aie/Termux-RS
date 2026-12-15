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
zout.close(); zin.close()
print(f"patched_files={patched_files} hits={patched_hits}")
print("sha256=" + hashlib.sha256(open(dst,'rb').read()).hexdigest())
