#!/bin/bash
# SPDX-License-Identifier: GPL-2.0
#
# Run the adrv9104 profile parser KUnit test (UML) against a given profile.
#
# Usage: adrv9104-kunit.sh <linux-path> <profile.json>
#
# kunit.py refuses to run on a source tree with in-tree build artifacts, so the
# test runs in a temporary worktree at HEAD. The uncommitted state of the driver
# (tracked changes and untracked files) is copied into it. The main tree, its
# index and its build are not touched. The worktree is removed on exit.

set -euo pipefail

linux=$(realpath "$1")
profile=$(realpath "$2")
drv=drivers/iio/trx-rf/adrv9104
wt=$(mktemp -d /tmp/adrv9104-kunit-wt.XXXXXX)
fw=$(mktemp -d /tmp/adrv9104-kunit-fw.XXXXXX)

cleanup() {
	git -C "$linux" worktree remove --force "$wt" 2>/dev/null || true
	git -C "$linux" worktree prune
	rm -rf "$wt" "$fw"
}
trap cleanup EXIT

rmdir "$wt"
git -C "$linux" worktree add --detach "$wt" HEAD >/dev/null

patch=$(git -C "$linux" diff --binary HEAD -- "$drv")
if [ -n "$patch" ]; then
	printf '%s\n' "$patch" | git -C "$wt" apply --binary
fi
git -C "$linux" ls-files --others --exclude-standard -z -- "$drv" |
	while IFS= read -r -d '' f; do
		mkdir -p "$wt/$(dirname "$f")"
		cp "$linux/$f" "$wt/$f"
	done

mkdir -p "$fw/adrv9104"
cp "$profile" "$fw/adrv9104/adrv9104_profile.json"

cat > "$wt/.kunitconfig" <<EOF
CONFIG_KUNIT=y
CONFIG_SPI=y
CONFIG_IIO=y
CONFIG_IIO_BUFFER=y
CONFIG_ADRV9104=y
CONFIG_ADRV9104_KUNIT_TEST=y
CONFIG_EXTRA_FIRMWARE="adrv9104/adrv9104_profile.json"
CONFIG_EXTRA_FIRMWARE_DIR="$fw"
EOF

cd "$wt"
./tools/testing/kunit/kunit.py run --kunitconfig=.kunitconfig --jobs="$(nproc)" 'adrv9104_profile*'
