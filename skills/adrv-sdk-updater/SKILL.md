---
name: adrv-sdk-updater
description: Update the adrv9002 or adrv9104 IIO driver when a new SDK is available. Follow the exact steps defined in this document.
---

# ADRV SDK Updater

Given a device and a path for the new API SDK, you must follow all the steps defined in here in order to update the code.
By the end of the process the driver needs to be compilable without any warning.

## Supported devices

The process is the same for all devices. Everything that differs lives in the table below and the steps refer to it as
`<field>` (e.g. `<driver-path>`). Paths in the table are relative to linux-path or sdk-path as noted.

| Field | adrv9002 | adrv9104 |
|-------|----------|----------|
| `<driver-path>` (linux-path) | `drivers/iio/adc/navassa` | `drivers/iio/trx-rf/adrv9104` |
| `<fw-path>` (linux-path) | `firmware/adrv9002` | `firmware/adrv9104` |
| SDK default location | `~/work/adrv9001-sdk.<version>` | `~/work/adrv910x-sdk` |
| `<pkg>` (sdk-path) | `adrv9001-sdk/pkg` | `pkg` |
| `<api-paths>` (`<driver-path>`) | `common/`, `devices/`, `third_party/` | `common/`, `devices/` |
| `<version-header>` (`<driver-path>`) | `devices/adrv9001/public/include/adi_adrv9001_version.h` | `devices/adrv910x/public/include/adi_adrv910x_version.h` |
| `<gain-tables>` (`<pkg>`) | `prototype/resources/Adi.Adrv9001.GainTables/public` | `prototype/resources/Adi.Adrv910x.GainTables/public` |
| Device specific steps (4, 6) | none | [adrv9104 specific steps](#adrv9104-specific-steps) |
| `<log>` (linux-path) | `adrv9002-sdk-update.log` | `adrv9104-sdk-update.log` |

If the device is not clear from the request, ask the user. Do **NOT** guess.

## Prerequisites

- You MUST be under a linux kernel repository. Remember the path to it. From now on, I'll refer to it as linux-path
- The driver linux-path/`<driver-path>` MUST exist
- Run `git status -- <driver-path> <fw-path>` from linux-path. Both paths MUST be in a clean git state (no uncommitted
  changes, no untracked files). If there is ANY dirty state (modified files, staged changes), you MUST abort immediately
  and ask the user to resolve first. Do NOT proceed under any circumstance — no exceptions, no judgment calls.
- You are given a path for the new API SDK. From now on I'll refer to it as sdk-path.
  * adrv9002: if only a version is given, use ~/work/adrv9001-sdk.<version>. If neither path nor version is given, look
    for directories matching ~/work/adrv9001-sdk-* and use the one with the highest version. The version can be inferred
    from the directory name.
  * adrv9104: if no path is given, use ~/work/adrv910x-sdk.
- adrv9104 only: the user MUST give the device profile JSON generated for the new SDK. It is used by the KUnit test in
  step 6. If not given, ask for it before starting. Do **NOT** use the profile in `<fw-path>` instead.

## Steps to Update

1. Copy the API code
 * cd sdk-path/`<pkg>`/production/c_src
 * Read the API version from sdk-path/`<pkg>`/production/CHANGELOG.md and remember the version. You'll need it for the
   commit message!
 * find . -type f -exec dos2unix {} +
 * adrv9002:
   * cp third_party/adi_pmag_macros/adi_pmag_macros.h linux-path/drivers/iio/adc/navassa/third_party/adi_pmag_macros.h
   * cp third_party/jsmn/jsmn.* linux-path/drivers/iio/adc/navassa/third_party/jsmn/
   * cp common/* linux-path/drivers/iio/adc/navassa/common/
   * cp -rf devices/adrv9001/private/* linux-path/drivers/iio/adc/navassa/devices/adrv9001/private/
   * cp -rf devices/adrv9001/public/* linux-path/drivers/iio/adc/navassa/devices/adrv9001/public/
 * adrv9104:
   * cp common/* linux-path/drivers/iio/trx-rf/adrv9104/common/
   * cp -rf devices/adrv910x/private/* linux-path/drivers/iio/trx-rf/adrv9104/devices/adrv910x/private/
   * cp -rf devices/adrv910x/public/* linux-path/drivers/iio/trx-rf/adrv9104/devices/adrv910x/public/
   * Nothing else from c_src is used: **not** `platforms/`, `third_party/`, `devices/fpga910x`, `devices/adm1293`.
 * Run `git status -- <driver-path>` from linux-path to check if new untracked source files were added. If so, add them
   to linux-path/`<driver-path>`/Makefile
2. Re-apply overwritten local fixes

 After copying the API files, check for local commits that fixed API files since the last SDK update.
 These fixes get overwritten by the copy in step 1 and must be re-applied.

 ### Permanent kernel patches

 The following fixes target third-party code bundled by the SDK that will never be fixed upstream.
 Apply them **unconditionally** after every copy. Include them in the API update commit — do **not**
 create separate commits and do **not** list them as squashed:

 - adrv9002, `third_party/jsmn/jsmn.h`: Replace `#include <stddef.h>` with:
   ```c
   #ifdef __KERNEL__
   #include <linux/types.h>
   #else
   #include <stddef.h>
   #endif
   ```
 - adrv9104: none.

 ### Squashable fixes

 * Find the last API update commit:
   `LAST_API_UPDATE=$(git log -1 --format='%H' -- <driver-path>/<version-header>)`

 * **Recent fixes**: List commits since then that touched API files (`<api-paths>` under `<driver-path>`):
   ```
   git log --oneline "$LAST_API_UPDATE"..HEAD -- <driver-path>/<api-path> ...
   ```

 * **Previously squashed fixes**: Read the commit message of `$LAST_API_UPDATE`
   (`git log -1 --format='%B' "$LAST_API_UPDATE"`) and look for commits listed as squashed
   in previous updates. Extract their hashes and inspect their diffs too.

 * For each commit found (recent or previously squashed), inspect its diff
   (`git show <hash> -- <api paths>`) and check whether the new SDK reverted the change.
   If so, re-apply it and resolve conflicts if the surrounding code changed.
   `git show <hash> -- <api paths> | git apply -R --check` succeeding means the change is still present;
   `git show <hash> -- <api paths> | git apply --check` succeeding means it can be re-applied as is.

 * Collect all re-applied commits — they go into the squashed commits list for the API update
   commit message.

 If no commits are found, skip this step.

3. Copy Firmware files
 * cd sdk-path/`<pkg>`/prototype/resources
 * adrv9002:
   * cp Adi.Adrv9001.Firmware/Navassa_EvaluationFw* linux-path/firmware/adrv9002/Navassa_EvaluationFw.bin
   * cp Adi.Adrv9001.GainTables/public/RxGainTable_GainCompensated_*.csv linux-path/firmware/adrv9002/RxGainTable_GainCompensated.csv
   * cp Adi.Adrv9001.GainTables/public/RxGainTable_[0-9]*.csv linux-path/firmware/adrv9002/RxGainTable.csv
   * cp Adi.Adrv9001.GainTables/public/TxAttenTable_*.csv linux-path/firmware/adrv9002/TxAttenTable.csv
   * cp Adi.Adrv9001.GainTables/public/ORxGainTable_*.csv linux-path/firmware/adrv9002/ORxGainTable.csv
   * Run dos2unix on the copied firmware CSV files:
     `dos2unix linux-path/firmware/adrv9002/*.csv`
 * adrv9104:
   * cp Adi.Adrv910x.Firmware/Adrv910xFirmware_C0_*.bin linux-path/firmware/adrv9104/adrv9104_arm_fw.bin
   * Only `Adi.Adrv910x.Firmware`. Do **NOT** use `Adi.Adrv910x.PS2.Firmware` nor `Adi.Adrv910x.Firmware_DEBUG`.
   * The stream image and the default profile in `<fw-path>` are maintained by the user. Do **NOT** touch them.
 * From the step above, infer the firmware version from the original file name and remember it for the commit message!
 * No other file in `<fw-path>` is copied from the SDK.

4. Device specific updates. See the table in [Supported devices](#supported-devices). Skip if none.

5. Compile the Code for ARM and ARM64
 * cd linux-path
 * cross_cc_arm (shell alias that sets up ARM cross-compilation. If unavailable, use `export ARCH=arm CROSS_COMPILE=arm-linux-gnueabihf-`)
 * make zynq_xcomm_adv7511_defconfig && make -j$(nproc)
 * make mrproper
 * cross_cc_arm64 (shell alias that sets up ARM64 cross-compilation. If unavailable, use `export ARCH=arm64 CROSS_COMPILE=aarch64-linux-gnu-`)
 * make adi_zynqmp_defconfig && make -j$(nproc)
 * adrv9104 only: confirm the driver was really built (`ls <driver-path>/adrv9104_drv.o`). If not, it's a process
   failure: ask the user.

6. Device specific checks. See the table in [Supported devices](#supported-devices). Skip if none.
   If a check needs code changes, rebuild as in step 5 afterwards.

## adrv9104 specific steps

The helper scripts live in the `scripts/` directory next to this file. Run them with their full path.

### Gain tables (step 4)

The adrv9104 driver does not load the gain tables as firmware. They are C tables in `<driver-path>/adrv9104-rx-gain-table.h`
and `<driver-path>/adrv9104-tx-atten-table.h`, generated from the SDK CSVs. `ORxGainTable_*.csv` is not used: the driver
has no ORx support.

1. Check the headers against the CSVs:
   `scripts/adrv9104-check-tables.py linux-path/<driver-path> sdk-path/<pkg>/<gain-tables>`
   If it prints `RESULT: headers match the SDK tables` and exits 0, the tables did not change: nothing else to do.
2. Otherwise (`RESULT: MISMATCH`), regenerate the headers (keeps the license/copyright block, regenerates everything
   else):
   `scripts/adrv9104-gen-tables.py linux-path/<driver-path> sdk-path/<pkg>/<gain-tables>`
3. Run the check from 1. again. It MUST now pass, and `git status -- <driver-path>/adrv9104-*-table.h` MUST show a
   change. Anything else means the scripts disagree with each other: it's a process failure, ask the user.
4. The scripts print the CSV file names. Remember the table versions (e.g. `RxGainTable_0.4.0.csv`) for the commit
   message.
5. If a script aborts because a CSV is missing, there is more than one match, or a column is unknown, do **NOT** adapt
   the scripts on your own. Ask the user.

### Profile parser KUnit test (step 6)

The driver parses the device profile JSON with its own schema (`<driver-path>/adrv9104-profile.c`), which follows the
SDK profile types (`devices/adrv910x/public/include/device_profile_*_t.h`). A new SDK might add, rename or remove
fields. The KUnit test loads the profile given by the user, serialises it back and compares it with the source.

Run it once step 5 builds cleanly, and again after every change to the parser:

`scripts/adrv9104-kunit.sh linux-path <profile.json>`

The script runs the test under UML in a temporary git worktree with the current uncommitted driver changes, so it does
not need (nor touch) the build in linux-path. It ends with `Testing complete. Ran 1 tests: passed: 1` on success.

* `unknown key '<X>'` → the SDK added/renamed a field. Compare with the `device_profile_*_t.h` headers and add/rename the
  schema entry in `adrv9104-profile.c`.
* Round-trip mismatch → a field is mishandled, removed or changed type. Fix the schema accordingly.
* Build errors under UML only (and not in step 5) → report to the user; do **NOT** change the API to please UML.

Parser changes are driver adaptations: they go into the "Adapt the driver to the new API" commit.

## Error handling

* For the steps under 1., 2., 3., 4. and 6. if some files do not exist, it means it's a process failure. Ask the user for
  next steps and detail what you've done so far.
  You **MUST** not assume that a new file is needed or was renamed. Always ask for guidance in this case.
* For step 5, things you **MUST** check:
  1. Identify if the error is coming from an API file. Those live under `<api-paths>` in `<driver-path>`.
  2. If the error IS in an API file:
    * Since local fixes were already re-applied in step 2, this is a new issue not seen before.
      Read the API code and understand how similar issues were fixed before (look at the commits found in step 2).
      One pattern to grep is "ifdef __KERNEL__".
  3. If the error is NOT in an API file:
    * The main driver needs to adapt to the breaking change! Identify what changed and adapt the code. You
      **MUST** be sure about what you're doing. Don't assume anything! If unsure, ask the user.
  4. You **MUST** treat warnings as errors!
* If you need to abort at any point, do **NOT** rollback any changes. Leave the tree as-is and save the progress log
  as described in the [Output](#output) section before stopping.

## Commit the changes

After making sure everything builds, **without warnings** (and, for adrv9104, the gain tables match and the KUnit test
passes), read the prompt git-commit.md and follow it to commit the changes!
Look for it in the following paths (first match wins):
 * `.pi/agent/prompts/git-commit.md` (pi, project-level)
 * `~/.pi/agent/prompts/git-commit.md` (pi, user-level)
 * `.claude/commands/git-commit.md` (Claude Code, project-level)
 * `~/.claude/commands/git-commit.md` (Claude Code, user-level)

If not found in any of the above paths, ask the user for guidance.
When following git-commit.md, make sure to include the SDK version, API version, firmware version and (adrv9104) gain
table versions as part of the context you provide to the prompt.

### Commit ordering

The changes **MUST** be split into separate, logical commits in the following order. Every commit must build.

1. **API update** — Only the API files copied from the SDK (everything under `<driver-path>`
   that came from step 1, plus Makefile entries for new files), **including** permanent kernel patches and squashed
   commits (see below). Mention squashed commits in the commit message.
2. **Firmware update** — Only the firmware files copied in step 3 (`<fw-path>`).
3. **Gain tables update** (adrv9104 only, if changed) — Only `adrv9104-rx-gain-table.h` and `adrv9104-tx-atten-table.h`.
4. **Fix API compile-time errors/warnings** — **New** fixes applied to API files to make them build
   in-kernel (e.g., `#ifdef __KERNEL__` guards, `static` annotations) that are not already covered by
   permanent kernel patches or squashed commits. Split into logical commits as appropriate.
5. **Adapt the driver to the new API** — Changes to the main driver files (e.g. `adrv9002.c`, `adrv9002_debugfs.c`,
   `adrv9104.c`, `adrv9104-profile.c`) to adapt to breaking API changes.

### Squashed commits

**IMPORTANT** - If, while dealing with step 2 or [Error Handling](#error-handling), you got issues already fixed by
previous commits, you **MUST** make that information part of the API update commit message. Append the following section
to the commit message body:

```
Changes that are yet not in the upstream API and were squashed in the update:
commit <12-char-hash> ("<original commit subject>")
```

List every such commit on its own line.

## Output

Save a progress log to linux-path/`<log>`. You **MUST** not skip this step in case you need to abort the process!
The log must include:
 * Device, SDK version and path used
 * API and firmware versions (as read from CHANGELOG.md and firmware filename)
 * adrv9104: gain table versions, the check script result, the profile used and the KUnit result
 * Last API update commit hash used as baseline
 * Local fixes re-applied from step 2 (list of commit hashes and subjects, both recent and previously squashed)
 * Commands that failed (with their error output)
 * Changes made (files copied, Makefile edits, compile fixes, parser fixes)
 * Current status (completed, aborted at step X, etc.)

## Usage

1. Update navassa SDK to the version 0.29.5
2. Update adrv9002 BU API (no version given, discovers latest SDK from ~/work)
3. Update adrv9104 to the new SDK, profile in ~/Downloads/adrv9104_profile.json
