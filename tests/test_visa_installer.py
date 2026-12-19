"""REQ-008: the NI-VISA installer that run_setup.bat downloads, and what it does with the installer's exit code.

Why this file exists (maintainer field report, 2026-12-18): the NI-VISA driver stopped installing. On a clean Windows machine,
run as administrator, the log showed the installer start, three registry polls and "[VISA] install_failed (post_check_timeout)".
CI shows the same thing on every real install: installer exit code -125202 (NI: an unknown error) or -125083 (an error installing
a package). Since PR #236 (May 2026) the block downloads NI's 21.5 *online* bootstrapper, which has to reach NI's package feeds
while it runs. The copy of the bootstrapper that last installed the driver (July 2025) downloaded NI's full *offline* installer
for NI-VISA 23.5 (NIVISA2350full.exe) and ran it with the same arguments. The first version in this repo (September 2025) also
used an offline installer.

That full installer is no longer on NI's site: on CI (run 50222651046, conda-full lane) the download of NIVISA2350full.exe and of
the 24.0 runtime installer each failed within two seconds, while the 21.5 online bootstrapper still downloads from the same
runner. NI now publishes each NI-VISA release as an online bootstrapper only (an offline copy is an .iso image). The winget
package NI.NI-VISA ships the current one, ni-visa_26.5_online.exe, with the switches "--quiet --accept-eulas --prevent-reboot"
as NI's declared silent install. The 21.5 bootstrapper carries a five-year-old NI Package Manager, and it ends its unattended
install within seconds with -125202. So the block now downloads the 26.5 online bootstrapper (curl first, PowerShell second,
same file) and never the 21.5 one or the removed full installer.

NI documents three exit codes for an unattended install (ni.com, "Automating an installer"):
  0        success;
  -125071  success, but Windows has to restart before the software can be used;
  -126300  only NI Package Manager was installed: restart Windows and run the installer again to install the rest.
Before this change both non-zero success codes ended as "install_failed (post_check_timeout)", which tells the user the wrong
thing: after -125071 the driver may well be there after a restart, and after -126300 a restart and a second run finish it.

What is pinned here:
  * static: curl and the PowerShell second method both download NI's 26.5 online bootstrapper, never the 21.5 one and never
    the removed full installer, and both allow at least 1800 s (generous for a small file; it costs nothing when the file
    arrives in seconds and keeps a slow line from cutting it off);
  * static: the block names both restart outcomes in its log;
  * runtime (Windows only, through cmd): the real block cut out of run_setup.bat, with stubs for the registry, the downloads,
    the installer and ping, run once for each installer exit code. The ledger must show the outcome NI documents for that code.
    tests/selfapps_visa_present.ps1 runs the same block with an installer that always returns 0; this file adds the other codes.

ASCII only.
"""
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from judge_support import cut_block, live_bat  # noqa: E402

REPO = Path(__file__).resolve().parent.parent
BATCH = REPO / "run_setup.bat"
CURRENT_URL = "https://download.ni.com/support/nipkg/products/ni-v/ni-visa/26.5/online/ni-visa_26.5_online.exe"
GONE_URLS = (
    "https://download.ni.com/support/softlib/visa/NI-VISA/23.5/23.5.0/NIVISA2350full.exe",
    "https://download.ni.com/support/nipkg/products/ni-v/ni-visa/24.0/runtime/ni-visa-runtime_24.0.0_windows.exe",
)
OLD_BOOTSTRAPPER = "ni-visa/21.5/online/ni-visa_21.5_online.exe"
MIN_DOWNLOAD_SECS = 1800


def _block():
    text = BATCH.read_text(encoding="ascii", errors="replace")
    block = cut_block(text, ":visa_wanted", ":visa_done")
    if block is None:
        raise AssertionError("the label :visa_wanted (up to :visa_done) is not in run_setup.bat")
    return block


def _curl_lines(block):
    return [ln for ln in live_bat(block) if re.match(r"\s*curl\s", ln)]


def _psdl_lines(block):
    return [ln for ln in live_bat(block) if re.match(r"\s*powershell\s", ln) and "Invoke-WebRequest" in ln]


class InstallerDownload(unittest.TestCase):
    """REQ-008.2: the driver is installed from NI's current online bootstrapper, downloaded with time to finish."""

    def setUp(self):
        self.block = _block()

    def test_curl_downloads_the_current_bootstrapper(self):
        curl = _curl_lines(self.block)
        self.assertEqual(len(curl), 1, curl)
        self.assertIn('"' + CURRENT_URL + '"', curl[0])

    def test_powershell_downloads_the_same_bootstrapper(self):
        ps = _psdl_lines(self.block)
        self.assertEqual(len(ps), 1, ps)
        self.assertIn("'" + CURRENT_URL + "'", ps[0])

    def test_no_download_is_the_old_or_a_removed_installer(self):
        for ln in _curl_lines(self.block) + _psdl_lines(self.block):
            self.assertNotIn(OLD_BOOTSTRAPPER, ln)
            for gone in GONE_URLS:
                self.assertNotIn(gone, ln)

    def test_curl_allows_the_full_installer_time_to_arrive(self):
        curl = _curl_lines(self.block)
        m = re.search(r"--max-time\s+(\d+)", curl[0])
        self.assertIsNotNone(m, curl[0])
        self.assertGreaterEqual(int(m.group(1)), MIN_DOWNLOAD_SECS)

    def test_powershell_download_allows_the_full_installer_time_to_arrive(self):
        ps = _psdl_lines(self.block)
        self.assertEqual(len(ps), 1, ps)
        m = re.search(r"-TimeoutSec\s+(\d+)", ps[0])
        self.assertIsNotNone(m, ps[0])
        self.assertGreaterEqual(int(m.group(1)), MIN_DOWNLOAD_SECS)


class RestartOutcomesNamed(unittest.TestCase):
    """REQ-008.2: the block names NI's two restart outcomes instead of folding them into post_check_timeout."""

    def setUp(self):
        self.live = "\n".join(live_bat(_block()))

    def test_restart_pending_outcome_is_logged(self):
        self.assertIn('call :log "[VISA] install_pending_restart installer_rc=%HP_VISA_INSTALLER_RC%"', self.live)

    def test_restart_then_rerun_outcome_is_logged(self):
        self.assertIn('call :log "[VISA] install_failed (restart_then_rerun) installer_rc=%HP_VISA_INSTALLER_RC%"', self.live)


# ---------------------------------------------------------------------------------------------------------------------
# runtime: the real block under cmd, with stubs
# ---------------------------------------------------------------------------------------------------------------------
def _convert(block):
    """reg query, curl, the PowerShell download and ping become stub calls; everything else is the real block."""
    out, counts = [], {"reg": 0, "curl": 0, "psdl": 0, "ping": 0}
    for ln in block:
        if re.match(r"^\s*reg\s+query\s", ln):
            counts["reg"] += 1
            out.append("call :stub_reg_query")
        elif re.match(r"^curl\s", ln):
            counts["curl"] += 1
            out.append(re.sub(r"^curl\s+", "call :stub_curl ", ln))
        elif re.match(r"^\s*powershell\s.*Invoke-WebRequest", ln):
            counts["psdl"] += 1
            out.append("call :stub_ps_download")
        elif re.match(r"^\s*ping\s", ln):
            counts["ping"] += 1
            out.append(re.match(r"^(\s*)", ln).group(1) + "call :stub_ping")
        else:
            out.append(ln)
    return out, counts


def _driver(tmp, block, install_rc, reg_mode):
    head = [
        "@echo off", "setlocal",
        'set "LEDGER=%s"' % os.path.join(tmp, "~ledger.txt"),
        'set "LOG=%s"' % os.path.join(tmp, "~driver.log"),
        'set "FLAG_REG=%s"' % os.path.join(tmp, "~reg_seen.flag"),
        'set "REG_MODE=%s"' % reg_mode,
        'set "INSTALL_RC=%s"' % install_rc,
        'set "NEED_VISA=1"',
        'set "HP_SKIP_NIVISA="', 'set "HP_NIVISA_WAIT_SECS="', 'set "NIVISA_INSTALLER="', 'set "HP_VISA_DLVIA="',
        'set "HP_VISA_DLSIZE="', 'set "HP_VISA_PE="', 'set "HP_VISA_INSTALLER_RC="', 'set "HP_VISA_PINGN="',
        'set "HP_VISA_MAXRETRY="', 'set "HP_VISA_RETRY="',
        '>"%LEDGER%" echo START',
        "goto :visa_wanted",
    ]
    tail = [
        ":visa_done",
        '>>"%LEDGER%" echo END',
        "exit /b 0",
        ":log",
        "setlocal",
        'set "MSG=%~1"',
        '>>"%LEDGER%" echo LOG %MSG%',
        "endlocal",
        "exit /b 0",
        # reg modes: absent (never there), present_after (absent at the first look, there at the next)
        ":stub_reg_query",
        '>>"%LEDGER%" echo REG',
        'if "%REG_MODE%"=="absent" exit /b 1',
        'if exist "%FLAG_REG%" exit /b 0',
        '>"%FLAG_REG%" echo seen',
        "exit /b 1",
        ":stub_curl",
        '>>"%LEDGER%" echo CURL',
        '>"%NIVISA_INSTALLER%" echo MZ',
        "exit /b 0",
        ":stub_ps_download",
        '>>"%LEDGER%" echo PSDL',
        "exit /b 1",
        ":stub_ping",
        '>>"%LEDGER%" echo PING',
        "exit /b 0",
        ":run_installer_timeout",
        '>>"%LEDGER%" echo INSTALL',
        "exit /b %INSTALL_RC%",
        ":visa_subfolder_gate",
        '>>"%LEDGER%" echo GATE',
        "exit /b 0",
    ]
    return "\r\n".join(head + block + tail) + "\r\n"


@unittest.skipUnless(os.name == "nt" and shutil.which("cmd"), "runs the batch block through cmd.exe, Windows only")
class RestartOutcomesRun(unittest.TestCase):
    """REQ-008.2: each installer exit code NI documents ends in the matching outcome, and setup goes on."""

    @classmethod
    def setUpClass(cls):
        converted, counts = _convert(_block())
        if counts["reg"] != 2 or counts["curl"] != 1 or counts["psdl"] != 1 or counts["ping"] != 1:
            raise AssertionError("the block no longer holds 2 reg query, 1 curl, 1 PowerShell download and 1 ping line "
                                 "(found %r); the driver was not run because it would reach the real system" % counts)
        cls.block = converted

    def _run(self, install_rc, reg_mode):
        tmp = tempfile.mkdtemp(prefix="visa_rc_")
        try:
            bat = os.path.join(tmp, "~driver.bat")
            with open(bat, "w", encoding="ascii", newline="") as f:
                f.write(_driver(tmp, self.block, install_rc, reg_mode))
            subprocess.run(["cmd", "/c", "call", bat], cwd=tmp, stdin=subprocess.DEVNULL, capture_output=True, timeout=120)
            with open(os.path.join(tmp, "~ledger.txt"), encoding="ascii", errors="replace") as f:
                lines = [ln.strip() for ln in f.read().splitlines() if ln.strip()]
            installer_left = os.path.exists(os.path.join(tmp, "~ni-visa-runtime.exe"))
        finally:
            shutil.rmtree(tmp, ignore_errors=True)
        self.assertEqual(lines[0], "START", lines)
        self.assertEqual(lines[-1], "END", lines)
        self.assertFalse(installer_left, "the downloaded installer was left behind")
        return lines

    @staticmethod
    def _logs(lines):
        return [ln[4:] for ln in lines if ln.startswith("LOG ")]

    def test_rc_0_registry_appears_is_success_without_a_restart_notice(self):
        logs = self._logs(self._run("0", "present_after"))
        self.assertIn("[VISA] install_success", logs)
        self.assertFalse([l for l in logs if "restart" in l.lower()], logs)

    def test_rc_125071_registry_appears_is_success_with_a_restart_notice(self):
        logs = self._logs(self._run("-125071", "present_after"))
        self.assertIn("[VISA] install_success", logs)
        warns = [l for l in logs if l.startswith("[WARN]") and "restart" in l.lower()]
        self.assertEqual(len(warns), 1, logs)
        self.assertFalse([l for l in logs if "install_failed" in l], logs)

    def test_rc_125071_registry_absent_is_pending_restart_not_failed(self):
        logs = self._logs(self._run("-125071", "absent"))
        self.assertIn("[VISA] install_pending_restart installer_rc=-125071", logs)
        self.assertFalse([l for l in logs if "install_failed" in l], logs)
        warns = [l for l in logs if l.startswith("[WARN]") and "Restart Windows" in l]
        self.assertEqual(len(warns), 1, logs)

    def test_rc_126300_is_restart_then_rerun(self):
        logs = self._logs(self._run("-126300", "absent"))
        self.assertIn("[VISA] install_failed (restart_then_rerun) installer_rc=-126300", logs)
        self.assertFalse([l for l in logs if "post_check_timeout" in l], logs)
        warns = [l for l in logs if l.startswith("[WARN]")]
        self.assertEqual(len(warns), 1, logs)
        self.assertIn("Restart Windows", warns[0])
        self.assertIn("run_setup.bat again", warns[0])
        # selfapps_pyvisa.ps1 (pyvisa.nivisa.warn) reads these words in any failed install
        self.assertRegex(warns[0], r"NI-VISA driver failed to install[^\r\n]*pyvisa package is installed anyway[^\r\n]*Setup continues\.")

    def test_other_nonzero_rc_is_still_post_check_timeout(self):
        logs = self._logs(self._run("-125202", "absent"))
        self.assertIn("[VISA] install_failed (post_check_timeout) installer_rc=-125202", logs)
        self.assertFalse([l for l in logs if "restart" in l.lower()], logs)


if __name__ == "__main__":
    unittest.main()
