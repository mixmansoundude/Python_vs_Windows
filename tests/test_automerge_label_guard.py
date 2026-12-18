"""The `no-automerge` label wins even when it is added AFTER auto-merge was armed (PR Auto-merge workflow).

What happened (PR #560, 2026-12-18): the PR Auto-merge workflow armed GitHub's native auto-merge 20 seconds after the PR
opened (a check_suite run, which does not wait; run 50208371017 in the repository's Actions list), the maintainer's
Claude added the `no-automerge` label 26 minutes later, and GitHub merged the PR on its own when the checks went green.
The three enable steps of `.github/workflows/pr-automerge.yml` skip a PR that carries the label, but nothing ever
DISARMED one: the label only stops a future enable. Armed auto-merge also survives a push and a re-added label.

The rule these tests pin: every run of the workflow ends with a guard step that, for each PR the event names, calls
`disablePullRequestAutoMerge` when the PR is open, carries `no-automerge` (any letter case, like the enable steps) and is
armed, and does nothing else (a PR without the label that is armed must stay armed: that is the whole feature). The
guard fails its step when the PR is still armed afterwards, and it runs after the three enable steps (so a race between
an enable and a label is closed by the same run) and before the diagnostics step, even when an enable step failed.
Two more rules came from the review of PR #568. One PR that fails must not stop the others the same event names (a
`status` or `check_suite` event can name several): each PR is handled on its own, every failure is collected and the step
fails once at the end. And the guard uses the job's own token (`${{ github.token }}`, the workflow declares
`pull-requests: write`), never a secret: the enable steps recover from a PAT that fails authentication by falling back to the
legacy PAT, a guard that took the same preferred PAT would fail at its first read on exactly those runs.

The workflow is read as text (the pytest step installs no YAML library, same style as test_aggregate_gate.py). The guard's
`script:` body is run through real `node` against a fake `github`, `context` and `core` object, so the behavior is shown and
not only the text. `node` is on every GitHub-hosted runner; where it is missing outside CI the behavior cases are skipped, in
CI they fail. Synthetic mutations of the real file prove each rule can fail. ASCII only.
"""
import json
import os
import re
import shutil
import subprocess
import tempfile
import textwrap
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
WORKFLOW = REPO / ".github" / "workflows" / "pr-automerge.yml"

LABEL = "no-automerge"
MUTATION = "disablePullRequestAutoMerge"
GUARD_NAME = "Disarm auto-merge on a PR labeled no-automerge"
DIAG_NAME = "Auto-merge diagnostics (state + reason)"
ENABLE_PREFIX = "Enable Auto-merge via"
NODE = shutil.which("node")


def live(text):
    """Drop comment-only lines (YAML `#` and JavaScript `//`) so a rule cannot be satisfied (or tripped) by prose.

    The enable steps explain the PR #447 incident in `//` comments that name github.rest.pulls.merge(), so the
    direct-merge rule must not read those lines.
    """
    return "\n".join(ln for ln in text.splitlines() if not ln.strip().startswith(("#", "//")))


def read_workflow():
    return WORKFLOW.read_text(encoding="ascii").replace("\r\n", "\n")


def split_steps(text):
    """[(name, step text)] for each `      - name:` step of the file, in order."""
    out, cur_name, cur = [], None, []
    for line in text.split("\n"):
        m = re.match(r"^      - name: (.*)$", line)
        if m:
            if cur_name is not None:
                out.append((cur_name, "\n".join(cur)))
            cur_name, cur = m.group(1).strip(), [line]
        elif cur_name is not None:
            cur.append(line)
    if cur_name is not None:
        out.append((cur_name, "\n".join(cur)))
    return out


def script_of(step_text):
    """The de-indented body of a step's `script: |` block (github-script)."""
    lines = step_text.split("\n")
    for i, ln in enumerate(lines):
        if re.match(r"^\s+script: \|\s*$", ln):
            body = []
            for nxt in lines[i + 1:]:
                if nxt.strip() == "" or nxt.startswith("            "):
                    body.append(nxt)
                else:
                    break
            return textwrap.dedent("\n".join(body)).strip("\n")
    return None


def guard_steps(text):
    return [(n, s) for n, s in split_steps(text) if MUTATION in live(s)]


def structure_problems(text):
    """Every way the workflow can fail to hold the guard (empty list = it holds it)."""
    problems = []
    m = re.search(r"pull_request:\s*\n\s*types:\s*\[([^\]]*)\]", text)
    types = [t.strip() for t in m.group(1).split(",")] if m else []
    for needed in ("opened", "labeled", "synchronize"):
        if needed not in types:
            problems.append("pull_request types lack '%s' (the guard must run when the label is added)" % needed)
    steps = split_steps(text)
    names = [n for n, _ in steps]
    found = guard_steps(text)
    if len(found) != 1:
        problems.append("exactly one step must call %s, found %d" % (MUTATION, len(found)))
        return problems
    name, step = found[0]
    idx = names.index(name)
    enables = [i for i, n in enumerate(names) if n.startswith(ENABLE_PREFIX)]
    if len(enables) != 3:
        problems.append("expected the three 'Enable Auto-merge via ...' steps, found %d" % len(enables))
    elif idx < max(enables):
        problems.append("the guard step stands before an enable step; it must run after all three")
    if DIAG_NAME not in names:
        problems.append("the diagnostics step is gone")
    elif idx > names.index(DIAG_NAME):
        problems.append("the guard step stands after the diagnostics step; it must run before it")
    token = re.search(r"^\s+github-token: (.*)$", step, re.M)
    if not token or token.group(1).strip() != "${{ github.token }}":
        problems.append("the guard step must use `github-token: ${{ github.token }}` (a secret that failed authentication "
                        "would fail the guard on a run where the enable steps recovered)")
    cond = re.search(r"^\s+if: (.*)$", step, re.M)
    if not cond or "always()" not in cond.group(1):
        problems.append("the guard step has no `if: ... always() ...`: a failed enable step would skip it")
    body = script_of(step) or ""
    if "no-automerge" not in body or ".toLowerCase()" not in body:
        problems.append("the guard script does not read the label case-insensitively")
    if "core.setFailed" not in body:
        problems.append("the guard script never fails the step when the PR is still armed afterwards")
    for n, s in steps:
        if n.startswith(ENABLE_PREFIX):
            b = script_of(s) or ""
            if "labels.includes('no-automerge')" not in b:
                problems.append("enable step '%s' no longer skips a PR with the label" % n)
    lv = live(text)
    if "pulls.merge(" in lv or "mergePullRequest" in lv:
        problems.append("the workflow merges directly (PR #447); it may only enable or disable auto-merge")
    return problems


HARNESS = r"""
const fs = require('fs');
const AsyncFunction = Object.getPrototypeOf(async function () {}).constructor;
const body = fs.readFileSync(process.argv[2], 'utf8');
const scenario = JSON.parse(process.argv[3]);
const calls = [], logs = [], failed = [];
const prs = scenario.prs || [scenario.pr];
const byNumber = {}, disabled = {};
prs.forEach((p) => { byNumber[p.number] = p; });
const github = {
  rest: { pulls: { get: async (args) => {
    const n = args.pull_number;
    if (disabled[n] && (scenario.verifyThrows || []).includes(n)) { throw new Error('verify failed for ' + n); }
    return { data: JSON.parse(JSON.stringify(byNumber[n])) };
  } } },
  graphql: async (query, vars) => {
    calls.push({ query: String(query).replace(/\s+/g, ' ').trim(), vars: vars });
    if (/disablePullRequestAutoMerge/.test(query)) {
      const p = prs.find((x) => x.node_id === vars.id);
      if ((scenario.graphqlThrows || []).includes(p.number)) { throw new Error('graphql failed for ' + p.number); }
      disabled[p.number] = true;
      if (!scenario.stuck) { p.auto_merge = null; }
    }
    return {};
  },
};
const context = { repo: { owner: 'o', repo: 'r' }, eventName: 'pull_request', payload: {} };
const core = {
  info: (m) => logs.push(String(m)),
  warning: (m) => logs.push('WARN ' + String(m)),
  setFailed: (m) => failed.push(String(m)),
};
process.env.numbers = JSON.stringify(prs.map((p) => p.number));
const armedBy = () => { const o = {}; prs.forEach((p) => { o[p.number] = !!p.auto_merge; }); return o; };
const fn = new AsyncFunction('github', 'context', 'core', body);
fn(github, context, core).then(
  () => console.log(JSON.stringify({ calls: calls, logs: logs, failed: failed, armed: !!prs[0].auto_merge, armedBy: armedBy(), threw: null })),
  (e) => console.log(JSON.stringify({ calls: calls, logs: logs, failed: failed, armed: !!prs[0].auto_merge, armedBy: armedBy(), threw: String(e) })));
"""

ARMED = {"enabled_by": {"login": "owner"}, "merge_method": "squash"}


def pr_state(labels, armed, state="open", draft=False, number=7):
    return {"number": number, "node_id": "PR_node_%d" % number, "state": state, "draft": draft,
            "labels": [{"name": n} for n in labels], "auto_merge": dict(ARMED) if armed else None}


# (scenario name, PR, stuck, expected disable calls, expected armed afterwards, expected failures)
SCENARIOS = [
    ("armed_and_labeled", pr_state([LABEL], True), False, 1, False, 0),
    ("armed_and_labeled_other_case", pr_state(["No-Automerge"], True), False, 1, False, 0),
    ("labeled_not_armed", pr_state([LABEL], False), False, 0, False, 0),
    ("armed_without_label_stays_armed", pr_state([], True), False, 0, True, 0),
    ("armed_with_other_label_stays_armed", pr_state(["bug"], True), False, 0, True, 0),
    ("closed_pr_is_left_alone", pr_state([LABEL], True, state="closed"), False, 0, True, 0),
    ("disable_does_not_stick_fails_the_step", pr_state([LABEL], True), True, 1, True, 1),
]


def run_scenario(body, scenario):
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        (tmp / "body.js").write_text(body, encoding="ascii")
        (tmp / "harness.js").write_text(HARNESS, encoding="ascii")
        proc = subprocess.run([NODE, str(tmp / "harness.js"), str(tmp / "body.js"), json.dumps(scenario)],
                              capture_output=True, text=True, timeout=60, cwd=str(tmp))
    if proc.returncode != 0 or not proc.stdout.strip():
        return {"threw": "node exit %s: %s" % (proc.returncode, proc.stderr.strip()[:300])}
    return json.loads(proc.stdout.strip().splitlines()[-1])


def behaviour_problems(text):
    found = guard_steps(text)
    if len(found) != 1:
        return ["no single step calls %s, so there is nothing to run" % MUTATION]
    body = script_of(found[0][1])
    if not body:
        return ["the guard step has no script block"]
    problems = []
    for name, pr, stuck, calls_wanted, armed_wanted, failed_wanted in SCENARIOS:
        pr = json.loads(json.dumps(pr))
        res = run_scenario(body, {"pr": pr, "stuck": stuck})
        if res.get("threw"):
            problems.append("%s: the script threw: %s" % (name, res["threw"]))
            continue
        disables = [c for c in res["calls"] if MUTATION in c["query"]]
        others = [c for c in res["calls"] if MUTATION not in c["query"]]
        if len(disables) != calls_wanted:
            problems.append("%s: %d disable calls, wanted %d" % (name, len(disables), calls_wanted))
        elif disables and disables[0]["vars"].get("id") != "PR_node_7":
            problems.append("%s: the disable call did not name the PR's node id" % name)
        if others:
            problems.append("%s: the guard made another GraphQL call (it may only disable): %r" % (name, others[0]["query"][:60]))
        if res["armed"] != armed_wanted:
            problems.append("%s: armed afterwards is %s, wanted %s" % (name, res["armed"], armed_wanted))
        if len(res["failed"]) != failed_wanted:
            problems.append("%s: %d setFailed calls, wanted %d" % (name, len(res["failed"]), failed_wanted))
    return problems


# (scenario name, PRs, graphql throws for, verification read throws for): one PR that fails must not stop the next one
MULTI_SCENARIOS = [
    ("disable_fails_for_the_first_pr", [pr_state([LABEL], True, number=7), pr_state([LABEL], True, number=8)], [7], []),
    ("verification_read_fails_for_the_first_pr", [pr_state([LABEL], True, number=7), pr_state([LABEL], True, number=8)], [], [7]),
]


def multi_problems(text):
    found = guard_steps(text)
    if len(found) != 1:
        return ["no single step calls %s, so there is nothing to run" % MUTATION]
    body = script_of(found[0][1])
    if not body:
        return ["the guard step has no script block"]
    problems = []
    for name, prs, throws, verify_throws in MULTI_SCENARIOS:
        res = run_scenario(body, {"prs": json.loads(json.dumps(prs)), "graphqlThrows": throws, "verifyThrows": verify_throws})
        if res.get("threw"):
            problems.append("%s: the script threw instead of collecting the failure: %s" % (name, res["threw"]))
            continue
        disables = [c for c in res["calls"] if MUTATION in c["query"]]
        if len(disables) != 2:
            problems.append("%s: %d disable calls, wanted 2 (the second PR must still get its attempt)" % (name, len(disables)))
        if res["armedBy"].get("8") is not False:
            problems.append("%s: PR 8 is still armed after the guard ran" % name)
        if len(res["failed"]) != 1 or "#7" not in res["failed"][0]:
            problems.append("%s: wanted exactly one setFailed call that names #7, got %r" % (name, res["failed"]))
    return problems


def mutate(text, old, new, step_name=None):
    """Replace `old` exactly once (inside one step when step_name is given); the anchor must be unique there."""
    if step_name is None:
        assert text.count(old) == 1, "anchor occurs %d times: %r" % (text.count(old), old)
        return text.replace(old, new)
    steps = split_steps(text)
    hits = [(n, s) for n, s in steps if n == step_name]
    assert len(hits) == 1, "step %r found %d times" % (step_name, len(hits))
    step = hits[0][1]
    assert step.count(old) == 1, "anchor occurs %d times in the step: %r" % (step.count(old), old)
    assert text.count(step) == 1, "step text is not unique"
    return text.replace(step, step.replace(old, new))


class RealWorkflow(unittest.TestCase):
    def test_the_workflow_holds_the_structure_rules(self):
        self.assertEqual(structure_problems(read_workflow()), [])

    @unittest.skipUnless(NODE or os.environ.get("GITHUB_ACTIONS"), "node is not installed here")
    def test_the_guard_script_behaves_as_the_rule_says(self):
        self.assertIsNotNone(NODE, "node is missing on a CI runner, so the behavior cases cannot run")
        self.assertEqual(behaviour_problems(read_workflow()), [])

    @unittest.skipUnless(NODE or os.environ.get("GITHUB_ACTIONS"), "node is not installed here")
    def test_one_failing_pr_does_not_stop_the_others_the_event_names(self):
        self.assertIsNotNone(NODE, "node is missing on a CI runner, so the behavior cases cannot run")
        self.assertEqual(multi_problems(read_workflow()), [])

    def test_the_guard_is_not_a_second_enable_path(self):
        found = guard_steps(read_workflow())
        self.assertEqual(len(found), 1)
        body = script_of(found[0][1]) or ""
        self.assertNotIn("enablePullRequestAutoMerge", body)
        self.assertNotIn("pulls.merge", body)


@unittest.skipUnless(NODE or os.environ.get("GITHUB_ACTIONS"), "node is not installed here")
class EachRuleCanFail(unittest.TestCase):
    """A mutation of the real file that breaks one rule must be reported by the matching check."""

    def _text(self):
        text = read_workflow()
        self.assertEqual(structure_problems(text), [], "the real file must hold the rules before a mutation means anything")
        return text

    def test_a_workflow_without_the_labeled_event_is_reported(self):
        bad = mutate(self._text(), "types: [opened, labeled, unlabeled, synchronize, reopened, ready_for_review]",
                     "types: [opened, unlabeled, synchronize, reopened, ready_for_review]")
        self.assertTrue(any("'labeled'" in p for p in structure_problems(bad)))

    def test_a_guard_that_only_logs_is_reported(self):
        bad = mutate(self._text(), MUTATION + "(input", "somethingElse(input", GUARD_NAME)
        self.assertTrue(any("exactly one step must call" in p for p in structure_problems(bad)))
        self.assertTrue(any("nothing to run" in p for p in behaviour_problems(bad)))

    def test_a_guard_that_skips_after_a_failed_step_is_reported(self):
        bad = mutate(self._text(), "if: ${{ always() }}", "if: ${{ success() }}", GUARD_NAME)
        self.assertTrue(any("always()" in p for p in structure_problems(bad)))

    def test_a_guard_before_the_enable_steps_is_reported(self):
        text = self._text()
        steps = split_steps(text)
        guard = [s for n, s in steps if n == GUARD_NAME][0]
        first_enable = [s for n, s in steps if n.startswith(ENABLE_PREFIX)][0]
        moved = text.replace(guard + "\n", "", 1) if (guard + "\n") in text else text.replace(guard, "", 1)
        moved = moved.replace(first_enable, guard + "\n" + first_enable, 1)
        self.assertTrue(any("before an enable step" in p for p in structure_problems(moved)))

    def test_a_guard_with_the_label_test_inverted_disarms_the_wrong_pr(self):
        bad = mutate(self._text(), "if (!labels.includes('no-automerge'))", "if (labels.includes('no-automerge'))", GUARD_NAME)
        problems = behaviour_problems(bad)
        self.assertTrue(any("armed_without_label_stays_armed" in p for p in problems), problems)
        self.assertTrue(any("armed_and_labeled:" in p for p in problems), problems)

    def test_a_guard_that_reads_a_different_label_name_is_reported(self):
        bad = mutate(self._text(), "if (!labels.includes('no-automerge'))", "if (!labels.includes('hold'))", GUARD_NAME)
        problems = behaviour_problems(bad)
        self.assertTrue(any("armed_and_labeled:" in p for p in problems), problems)

    def test_a_guard_that_ignores_the_case_of_the_label_is_reported(self):
        bad = mutate(self._text(), "(l.name||'').toLowerCase()", "(l.name||'')", GUARD_NAME)
        problems = behaviour_problems(bad)
        self.assertTrue(any("armed_and_labeled_other_case" in p for p in problems), problems)

    def test_a_guard_that_disarms_a_closed_pr_is_reported(self):
        bad = mutate(self._text(), "if (pr.state !== 'open')", "if (false)", GUARD_NAME)
        self.assertTrue(any("closed_pr_is_left_alone" in p for p in behaviour_problems(bad)))

    def test_a_guard_that_never_checks_the_result_is_reported(self):
        bad = mutate(self._text(), "core.setFailed", "core.info", GUARD_NAME)
        problems = behaviour_problems(bad)
        self.assertTrue(any("disable_does_not_stick_fails_the_step" in p for p in problems), problems)
        self.assertTrue(any("never fails the step" in p for p in structure_problems(bad)))

    def test_a_guard_that_rethrows_stops_the_remaining_prs(self):
        bad = mutate(self._text(), "} catch (e) {", "} catch (e) { throw e;", GUARD_NAME)
        problems = multi_problems(bad)
        self.assertTrue(any("disable_fails_for_the_first_pr" in p for p in problems), problems)
        self.assertTrue(any("verification_read_fails_for_the_first_pr" in p for p in problems), problems)

    def test_a_guard_that_takes_the_preferred_pat_is_reported(self):
        bad = mutate(self._text(), "github-token: ${{ github.token }}",
                     "github-token: ${{ secrets.AUTOMERGE_TOKEN_NONADMIN_NO_BYPASS || github.token }}", GUARD_NAME)
        self.assertTrue(any("github-token: ${{ github.token }}" in p for p in structure_problems(bad)))

    def test_a_guard_that_always_disarms_is_reported(self):
        bad = mutate(self._text(), "if (!pr.auto_merge)", "if (false)", GUARD_NAME)
        problems = behaviour_problems(bad)
        self.assertTrue(any("labeled_not_armed" in p for p in problems), problems)

    def test_an_enable_step_that_forgets_the_label_is_reported(self):
        text = self._text()
        name = [n for n, _ in split_steps(text) if n.startswith(ENABLE_PREFIX)][2]
        bad = mutate(text, "labels.includes('no-automerge')", "labels.includes('nothing')", name)
        self.assertTrue(any("no longer skips a PR with the label" in p for p in structure_problems(bad)))

    def test_a_workflow_that_merges_directly_is_reported(self):
        bad = self._text() + "\n      # example\n      - name: Merge now\n        run: echo github.rest.pulls.merge(\n"
        bad = bad.replace("# example\n", "")
        self.assertTrue(any("merges directly" in p for p in structure_problems(bad)))


class ReaderHelpers(unittest.TestCase):
    def test_split_steps_reads_each_step_once_in_order(self):
        text = "      - name: A\n        run: x\n      - name: B\n        run: y\n"
        self.assertEqual([n for n, _ in split_steps(text)], ["A", "B"])

    def test_script_of_returns_the_dedented_block_and_stops_at_the_next_key(self):
        step = "      - name: S\n        with:\n          script: |\n            const a = 1;\n            if (a) {\n              a++;\n            }\n        env:\n          n: 1\n"
        self.assertEqual(script_of(step), "const a = 1;\nif (a) {\n  a++;\n}")

    def test_script_of_a_step_with_no_script_is_none(self):
        self.assertIsNone(script_of("      - name: S\n        run: echo hi\n"))

    def test_the_mutation_helper_refuses_an_anchor_that_is_not_unique(self):
        with self.assertRaises(AssertionError):
            mutate("aa", "a", "b")


if __name__ == "__main__":
    unittest.main()
