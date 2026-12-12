"""The repository snapshot in each lane's `diag-selftest-*` artifact leaves out scratch environments at every depth.

The step "Build public diagnostics tree" of `batch-check.yml` copies the post-test working tree into `public/repo`, which
`actions/upload-artifact` uploads as `diag-selftest-<lane>-<run>-<attempt>` and the `publish_diag` job downloads again with every
other artifact of the run. Its exclusion list (`.git`, `site`, `dist`, `build`, `.venv`, `.uv_env`, `~uv_bin`, `Miniconda3`,
`~embed_python*`, `*.zip`, `*.exe`) was applied to the entries of the repository root only, but the scenario folders sit one level
down, in `tests/~selftest_*` and `tests/~env*`, and each one holds its own `.uv_env`, `~uv_bin` (the uv download), `dist` and
`build`. Run `48799966570` measured the result: 1.8 GB of the 1.84 GB under `tests/` in the contract-uv artifact (1.09 GB
compressed, 3.95 GB for the real lane) were folders and files the list was written to leave out; what a reader of the
diagnostics wants from those folders (`~setup.log`, `~run.out.txt`, the copy of `run_setup.bat`) is about 150 MB.

The behavior test runs the step's own copy block through a real `pwsh` the way the runner does (`$ErrorActionPreference = 'stop'`)
on a synthetic tree that holds every excluded name at the top and two levels down, and compares the files that arrive in the
snapshot with the files that must. Synthetic cases prove each rule can fail: the block as it was before this change (the top level
only) keeps the nested folders, and each name or pattern removed from the real block, one at a time, brings its folder back.
"""
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from judge_support import PWSH, mutate  # noqa: E402

REPO = Path(__file__).resolve().parent.parent
WORKFLOW = REPO / ".github" / "workflows" / "batch-check.yml"
STEP_NAME = "Build public diagnostics tree"
START_MARK = "$diagExcludeExact = "
END_MARK = "# derived requirement: run 19211170783-1"
HARD_TIMEOUT = 120  # seconds, for pwsh start-up on a busy runner
EXACT = ("site", "dist", "build", ".venv", ".uv_env", "~uv_bin", "Miniconda3", ".git")
PATTERN_FILES = {"~embed_python*": "~embed_python/python.dll", "*.zip": "payload.zip", "*.exe": "app.exe"}

# The files a reader of the diagnostics wants, relative to the snapshot folder. None of them has an excluded name: a name
# that only starts or ends like one (`dist_notes`, `build.txt`, `zipped.txt`) must survive, so a pattern cannot grow too wide.
KEPT = (
    "README.md",
    "run_setup.bat",
    "tests/fixtures/examples/pkg/app.py",
    "tests/~selftest_a/~setup.log",
    "tests/~selftest_a/run_setup.bat",
    "tests/~selftest_a/.hidden.txt",
    "tests/~selftest_a/build.txt",
    "tests/~selftest_a/dist_notes/note.txt",
    "tests/~selftest_a/zipped.txt",
    "tests/~selftest_a/sub/deep/keep.txt",
    "tests/~selftest_a/[odd] dir/~run.out.txt",
    "tests/~selftest_b/~setup.log",
)


def plain(text):
    """PowerShell's error text without colour codes or line breaks, for matching."""
    return " ".join(re.sub(r"\x1b\[[0-9;]*m", "", text).split())


def step_block(text, name=STEP_NAME):
    """The text of the step called `name` (a step is a `      - name:` line up to the next one), or None."""
    lines = text.splitlines()
    starts = [i for i, ln in enumerate(lines) if re.match(r"^      - name:", ln)]
    for n, start in enumerate(starts):
        end = starts[n + 1] if n + 1 < len(starts) else len(lines)
        if lines[start].strip() == "- name: " + name:
            return "\n".join(lines[start:end])
    return None


def run_text(block):
    """The body of the step's `run: |` scalar as the runner writes it to a script file (10 spaces of indent removed)."""
    lines = block.splitlines()
    head = next(i for i, ln in enumerate(lines) if re.match(r"^        run: \|\s*$", ln))
    body = []
    for ln in lines[head + 1:]:
        if not ln.strip():
            body.append("")
        elif ln.startswith(" " * 10):
            body.append(ln[10:])
        else:
            break
    return "\n".join(body).rstrip("\n") + "\n"


def copy_block(run):
    """The part of the step that copies the repository: from the exclusion list up to the iterate comment that follows it."""
    lines = run.splitlines()
    starts = [i for i, ln in enumerate(lines) if ln.lstrip().startswith(START_MARK)]
    ends = [i for i, ln in enumerate(lines) if ln.lstrip().startswith(END_MARK)]
    assert len(starts) == 1, "the exclusion list line must occur once, found %d" % len(starts)
    assert len(ends) == 1, "the comment after the copy must occur once, found %d" % len(ends)
    assert starts[0] < ends[0]
    return "\n".join(lines[starts[0]:ends[0]]) + "\n"


def real_block():
    step = step_block(WORKFLOW.read_text(encoding="utf-8"))
    assert step is not None, "no step is named %r" % STEP_NAME
    return copy_block(run_text(step))


# The shape of the copy until this change: the exclusion list reaches only the entries of the repository root.
OLD_BLOCK = """\
$diagExcludeExact = @('.', '..', '.git', 'site', 'dist', 'build', '.venv', '.uv_env', '~uv_bin', 'Miniconda3')
$diagExcludePatterns = @('~embed_python*', '*.zip', '*.exe')
Get-ChildItem -LiteralPath . -Force | Where-Object {
  $name = $_.Name
  if ($diagExcludeExact -contains $name) { return $false }
  foreach ($pat in $diagExcludePatterns) { if ($name -like $pat) { return $false } }
  return $true
} | ForEach-Object {
  Copy-Item -Path $_.FullName -Destination (Join-Path $repoDir $_.Name) -Recurse -Force -ErrorAction SilentlyContinue
}
"""


def put(root, rel, text="x\n"):
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def build_tree(root):
    """The synthetic working tree: kept files, plus every excluded name at the top and under tests/ one and two levels down."""
    for rel in KEPT:
        put(root, rel)
    excluded = ["%s/payload.txt" % name for name in EXACT] + [rel for rel in PATTERN_FILES.values()]
    for prefix in ("", "tests/~selftest_a/", "tests/~selftest_b/sub/", "tests/~selftest_b/dist/inner/"):
        for rel in excluded:
            put(root, prefix + rel)
    return root


def run_block(block):
    """Run `block` in a scratch tree under `$ErrorActionPreference = 'stop'`; return (process, relative files that arrived)."""
    with tempfile.TemporaryDirectory() as tmp:
        d = Path(tmp)
        work = build_tree(d / "work")
        repo = d / "public" / "repo"
        repo.mkdir(parents=True)
        script = d / "step.ps1"
        quoted = str(repo).replace("'", "''")
        script.write_text("$ErrorActionPreference = 'stop'\n$repoDir = '%s'\n" % quoted + block, encoding="utf-8")
        proc = subprocess.run([PWSH, "-NoProfile", "-NonInteractive", "-Command",
                               ". '%s'" % str(script).replace("'", "''")],
                              cwd=str(work), stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=HARD_TIMEOUT)
        arrived = sorted(p.relative_to(repo).as_posix() for p in repo.rglob("*") if p.is_file())
        return proc, arrived


def snapshot_problems(arrived):
    """What is wrong with the files that reached the snapshot; empty means exactly the wanted files, nothing more."""
    problems = []
    for rel in sorted(set(KEPT) - set(arrived)):
        problems.append("wanted file missing from the snapshot: " + rel)
    leaked = sorted(set(arrived) - set(KEPT))
    names = sorted({p for rel in leaked for p in rel.split("/")[:-1] if p in EXACT or p.startswith("~embed_python")})
    for name in names:
        problems.append("folder %s was copied (%d files)" % (name, sum(1 for rel in leaked if name in rel.split("/")[:-1])))
    for rel in leaked:
        if rel.endswith((".zip", ".exe")):
            problems.append("file with an excluded extension was copied: " + rel)
    return problems


class StaticShape(unittest.TestCase):
    def test_the_step_is_the_diagnostics_tree_step_and_still_runs_unless_cancelled(self):
        text = WORKFLOW.read_text(encoding="utf-8")
        self.assertEqual(text.count("- name: " + STEP_NAME), 1)
        step = step_block(text)
        self.assertIn("id: build_public", step)
        self.assertRegex(step, r"(?m)^        if: \$\{\{ !cancelled\(\) \}\}$")
        self.assertIn("shell: pwsh", step)

    def test_the_markers_the_harness_cuts_at_exist_once_in_order(self):
        self.assertTrue(real_block().startswith(START_MARK))

    def test_the_copy_cannot_stop_the_step(self):
        # pwsh stops a step at the first error, and the lines after the copy build index.md and the folder the artifact
        # uploads; a failing recursion must be reported and survived, never end the step (the Pages publish promises to
        # survive any red lane, CLAUDE.md Item 35).
        block = real_block()
        self.assertRegex(block, r"(?s)try\s*\{\s*Copy-DiagTree[^}]*\}\s*catch\s*\{")


@unittest.skipUnless(PWSH, "pwsh not available")
class Behavior(unittest.TestCase):
    def test_the_real_copy_keeps_exactly_the_wanted_files_at_every_depth(self):
        proc, arrived = run_block(real_block())
        self.assertEqual(proc.returncode, 0, plain(proc.stderr or proc.stdout)[:400])
        self.assertEqual(snapshot_problems(arrived), [])
        self.assertEqual(sorted(KEPT), arrived)

    def test_the_harness_sees_the_old_block_copy_the_nested_scratch_folders(self):
        proc, arrived = run_block(OLD_BLOCK)
        self.assertEqual(proc.returncode, 0, plain(proc.stderr or proc.stdout)[:400])
        problems = snapshot_problems(arrived)
        self.assertTrue(problems, "the old block no longer leaks; the harness does not reproduce the bloated artifact")
        for name in (".uv_env", "dist", "build", "~uv_bin"):
            self.assertTrue(any(p.startswith("folder %s was copied" % name) for p in problems), (name, problems))
        self.assertTrue(any("excluded extension" in p for p in problems), problems)

    def test_each_name_dropped_from_the_real_list_brings_its_folder_back(self):
        block = real_block()
        for name in EXACT:
            with self.subTest(name=name):
                mutated = mutate(block, "'%s'" % name, "'zz-no-such-name'")
                proc, arrived = run_block(mutated)
                self.assertEqual(proc.returncode, 0, plain(proc.stderr or proc.stdout)[:400])
                problems = snapshot_problems(arrived)
                self.assertTrue(any(p.startswith("folder %s was copied" % name) for p in problems), (name, problems))

    def test_each_pattern_dropped_from_the_real_list_lets_its_files_through(self):
        block = real_block()
        for pattern, rel in PATTERN_FILES.items():
            with self.subTest(pattern=pattern):
                mutated = mutate(block, "'%s'" % pattern, "'zz-no-such-name'")
                proc, arrived = run_block(mutated)
                self.assertEqual(proc.returncode, 0, plain(proc.stderr or proc.stdout)[:400])
                leaked = [a for a in arrived if a.endswith(rel)]
                self.assertTrue(leaked, "dropping %s changed nothing, so the case proves nothing: %s" % (pattern, arrived))

    def test_the_top_level_entries_are_still_left_out(self):
        proc, arrived = run_block(real_block())
        self.assertEqual(proc.returncode, 0, plain(proc.stderr or proc.stdout)[:400])
        self.assertEqual([a for a in arrived if a.split("/")[0] in EXACT], [])
        self.assertEqual([a for a in arrived if "/" not in a and a.endswith((".zip", ".exe"))], [])


if __name__ == "__main__":
    unittest.main()
