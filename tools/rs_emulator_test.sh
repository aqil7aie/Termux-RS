#!/bin/bash
set -x
ls apks
adb install apks/termux-app_rs1_x86_64.apk || exit 1
adb shell pm list packages | grep net.termux
adb shell am start -n net.termux/com.termux.app.TermuxActivity
for i in $(seq 1 36); do
  if adb shell run-as net.termux ls files/usr/bin/bash >/dev/null 2>&1; then echo BOOTSTRAP-READY; break; fi
  sleep 5
done
adb shell run-as net.termux ls files/usr/bin/bash || { adb logcat -d | tail -100; exit 1; }
adb shell "run-as net.termux sh -c 'export HOME=/data/data/net.termux/files/home; export PREFIX=/data/data/net.termux/files/usr; export PATH=\$PREFIX/bin:\$PATH; export LD_LIBRARY_PATH=\$PREFIX/lib; cd \$HOME; \$PREFIX/bin/bash -c \"echo RS-SHELL-OK; echo PREFIX=\$PREFIX; pwd\"'"
adb shell "run-as net.termux sh -c 'export HOME=/data/data/net.termux/files/home; export PREFIX=/data/data/net.termux/files/usr; export PATH=\$PREFIX/bin:\$PATH; export LD_LIBRARY_PATH=\$PREFIX/lib; cd \$HOME; echo PATH=\$PATH; which gpgv; \$PREFIX/bin/gpgv --version | head -1; timeout 120 \$PREFIX/bin/apt -o Dir::Bin::gpgv=\$PREFIX/bin/gpgv update 2>&1 | tail -20; echo APT-UPDATE-DONE'" || true
adb shell "run-as net.termux sh -c 'export HOME=/data/data/net.termux/files/home; export PREFIX=/data/data/net.termux/files/usr; export PATH=\$PREFIX/bin:\$PATH; export LD_LIBRARY_PATH=\$PREFIX/lib; cd \$HOME; timeout 180 \$PREFIX/bin/apt -o Dir::Bin::gpgv=\$PREFIX/bin/gpgv install -y hello 2>&1 | tail -30; echo APT-INSTALL-DONE; ls -l \$PREFIX/bin/hello; \$PREFIX/bin/hello'" || true
