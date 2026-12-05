"""훅과 ./cycle이 작업 사이클의 기록을 맞게 남기는지 확인한다.

임시 폴더에 하네스(./cycle과 훅)와 대상 저장소를 만들고, Claude Code가 훅에 넘기는 것과 같은 JSON을 넣어
사이클 하나를 처음부터 끝까지 진행한다. 에이전트가 쓰는 파일은 테스트가 대신 쓴다.

실행: python3 -m unittest discover -s tests
"""

import fnmatch
import json
import os
import re
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

SOURCE = Path(__file__).resolve().parent.parent
SESSION_ID = "session-1"
# 테스트를 실행한 셸에서 물려받으면 안 되는 환경 변수. Claude Code 안에서 테스트를 돌리면 CLAUDE_PID가
# 그 Claude Code의 프로세스를 가리켜, 가짜 대화의 기록이 살아 있는 실제 Claude Code의 것으로 보인다.
INHERITED_SESSION_VARIABLES = ("CLAUDE_PID", "CYCLE_NAME", "CYCLE_HARNESS")
REPO = "demo"
CHECK_COMMAND = "python3 -c \"print('검사 통과')\""
DESIGN_DRAFT = f"""# 설계안: 인사말 바꾸기

## 목표
인사말이 한국어로 나온다.

## 완료 기준
- 인사말이 "안녕"이다.

## 검사 명령
```
{CHECK_COMMAND}
```
"""


class HarnessSandbox:
    """임시 하네스. ./cycle 실행, 훅 실행, record.md 읽기를 돕는다."""

    def __init__(self, root):
        self.root = root
        shutil.copy(SOURCE / "cycle", root / "cycle")
        shutil.copytree(SOURCE / ".claude" / "hooks", root / ".claude" / "hooks", ignore=shutil.ignore_patterns("__pycache__"))
        (root / "harness.local.json").write_text(json.dumps({"name": "test"}))
        # 설치된 모니터에 임시 하네스를 등록하지 않게 PATH와 HOME을 좁힌다.
        inherited = {key: value for key, value in os.environ.items() if key not in INHERITED_SESSION_VARIABLES}
        self.env = dict(inherited, PATH="/usr/bin:/bin", HOME=str(root), CLAUDE_PROJECT_DIR=str(root))
        self.repo = root / "workspace" / REPO
        self.repo.mkdir(parents=True)
        self.git("init", "-q", "-b", "main")
        (self.repo / "hello.py").write_text("print('hello')\n")
        self.git("add", "-A")
        self.git("-c", "user.name=t", "-c", "user.email=t@t", "commit", "-q", "-m", "init")
        self.folder = None

    def git(self, *arguments):
        return subprocess.run(["git", "-C", str(self.repo), *arguments], capture_output=True, text=True, check=True).stdout

    def cycle(self, *arguments, check=True):
        completed = subprocess.run(["./cycle", *arguments], cwd=self.root, env=self.env, capture_output=True, text=True)
        if check and completed.returncode != 0:
            raise AssertionError(f"./cycle {' '.join(arguments)} 실패:\n{completed.stdout}{completed.stderr}")
        return completed

    def start(self, *options):
        self.cycle("start", "greeting", "--repo", REPO, "--no-launch", *options)
        self.folder = next((self.root / "cycles").glob("*_greeting"))
        self.env["CYCLE_NAME"] = self.folder.name
        self.env["CYCLE_HARNESS"] = str(self.root)

    def hook(self, event, **fields):
        """훅을 한 번 실행하고, 훅이 돌려준 hookSpecificOutput을 돌려준다. 없으면 빈 dict."""
        data = {"hook_event_name": event, "session_id": SESSION_ID, **fields}
        completed = subprocess.run(
            ["python3", str(self.root / ".claude" / "hooks" / "cycle-activity.py")],
            input=json.dumps(data), cwd=self.root, env=self.env, capture_output=True, text=True,
        )
        if completed.stderr:
            raise AssertionError(f"훅 오류: {completed.stderr}")
        return json.loads(completed.stdout)["hookSpecificOutput"] if completed.stdout.strip() else {}

    def call_agent(self, agent_type, prompt=""):
        """개발자가 에이전트를 부르기 직전의 훅. 막혔으면 그 이유, 아니면 None."""
        output = self.hook("PreToolUse", tool_name="Agent", tool_input={"subagent_type": agent_type, "prompt": prompt, "description": "일"})
        return output.get("permissionDecisionReason") if output.get("permissionDecision") == "deny" else None

    def agent_returns(self, agent_type):
        """에이전트가 돌아온 직후의 훅. 개발자에게 넘긴 글을 돌려준다."""
        output = self.hook(
            "PostToolUse", tool_name="Agent",
            tool_input={"subagent_type": agent_type, "prompt": ""}, tool_response={"status": "completed"},
        )
        return output.get("additionalContext", "")

    def bash(self, command, stdout=""):
        """Bash 도구 하나. 막혔으면 그 이유, 아니면 명령을 실행하고 None."""
        output = self.hook("PreToolUse", tool_name="Bash", tool_input={"command": command, "description": "명령"})
        if output.get("permissionDecision") == "deny":
            return output["permissionDecisionReason"]
        completed = subprocess.run(command, shell=True, cwd=self.root, env=self.env, capture_output=True, text=True, check=True)
        self.hook("PostToolUse", tool_name="Bash", tool_input={"command": command}, tool_response={"stdout": stdout or completed.stdout})
        return None

    def write(self, relative_path, text):
        path = self.folder / relative_path
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)

    def record(self):
        return (self.folder / "record.md").read_text()

    def position(self):
        return re.search(r"## 현재 위치\n- (.+)", self.record()).group(1)

    def actions(self):
        """이력의 (작업, 버전, 일, 누가) 목록. 시작 줄은 뺀다."""
        rows = re.findall(r"^\| [^|]+ \| ([^|]+) \| ([^|]+) \| ([^|]+) \| ([^|]+) \|", self.record(), re.M)
        return [tuple(cell.strip() for cell in row) for row in rows[2:]]


class CycleTestCase(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.harness = HarnessSandbox(Path(self.temporary.name))

    def tearDown(self):
        self.temporary.cleanup()

    def prepared(self, *options):
        self.harness.start(*options)
        self.harness.cycle("prepare", "greeting", "--branch", "feature/greeting")
        return self.harness

    def write_design(self, version):
        self.harness.write(f"design/r1-v{version}.md", DESIGN_DRAFT)


class FullCycleTest(CycleTestCase):
    def test_cycle_from_start_to_commit(self):
        h = self.harness
        h.start("--design-review", "manual")

        # 준비하기 전에는 에이전트를 부를 수 없다.
        self.assertIn("시작 커밋", h.call_agent("design-agent", "설계해 주세요"))
        h.cycle("prepare", "greeting", "--branch", "feature/greeting")
        self.assertEqual(h.git("branch", "--show-current").strip(), "feature/greeting")
        self.assertRegex(h.record(), r"- 시작 커밋: [0-9a-f]{40}")

        # 설계 초안
        self.assertIsNone(h.call_agent("design-agent", "설계해 주세요"))
        self.assertIn("버전: v1", h.position())
        self.assertIn("진행: 작성 중", h.position())
        context = h.hook("SubagentStart", agent_type="design-agent", agent_id="a1")["additionalContext"]
        self.assertIn("design/r1-v1.md", context)
        self.assertIn("brief.md", context)
        self.write_design(1)
        self.assertIn("검토", h.agent_returns("design-agent"))
        self.assertIn("진행: 검토 중", h.position())

        # 수동 검토: 턴을 마치면 응답을 기다리고, 응답이 오면 다시 검토한다.
        h.hook("Stop")
        self.assertIn("진행: 응답 대기", h.position())
        h.hook("UserPromptSubmit", prompt="범위를 줄여 주세요")
        self.assertIn("진행: 검토 중", h.position())
        self.assertIsNone(h.call_agent("design-agent", "범위를 줄여 주세요"))
        self.assertIn("버전: v2 / 피드백: 1", h.position())
        self.assertEqual((h.folder / "design" / "r1-v1.feedback.md").read_text(), "범위를 줄여 주세요\n")
        context = h.hook("SubagentStart", agent_type="design-agent", agent_id="a2")["additionalContext"]
        self.assertIn("design/r1-v2.md", context)
        self.assertIn("design/r1-v1.feedback.md", context)
        self.write_design(2)
        h.agent_returns("design-agent")

        # 승인하면 확정 설계로 복사하고 실행 작업의 계획으로 넘어간다.
        h.hook("UserPromptSubmit", prompt="승인")
        h.cycle("approve", "greeting")
        self.assertTrue((h.folder / "design" / "approved.md").exists())
        self.assertIn("작업: 실행 / 작업 단계: 계획", h.position())

        # 계획
        self.assertIsNone(h.call_agent("execution-agent"))
        self.assertIn("plan.md", h.hook("SubagentStart", agent_type="execution-agent", agent_id="a3")["additionalContext"])
        h.write("plan.md", "# 구현 계획\n")
        h.write("TODO.md", "# TODO\n")
        self.assertIn("구현을 맡깁니다", h.agent_returns("execution-agent"))

        # 구현: 결과물 패치와 검사 결과를 훅이 남긴다.
        self.assertIsNone(h.call_agent("execution-agent"))
        self.assertIn("작업: 실행 / 작업 단계: 구현 / 회차: 1 / 버전: v1", h.position())
        context = h.hook("SubagentStart", agent_type="execution-agent", agent_id="a4")["additionalContext"]
        self.assertIn("할 일: 구현", context)
        self.assertIn("results/r1-v1.md", context)
        (h.repo / "hello.py").write_text("print('안녕')\n")
        h.write("results/r1-v1.md", "# 결과물 r1-v1\n")
        handed = h.agent_returns("execution-agent")
        self.assertIn("검사 통과", handed)
        self.assertIn("통과", handed)
        self.assertIn("안녕", (h.folder / "results" / "r1-v1.patch").read_text())
        self.assertIn("- 검사 명령: " + CHECK_COMMAND, h.record())

        # 승인 전에는 커밋을 막는다.
        commit = f"git -C workspace/{REPO} -c user.name=t -c user.email=t@t commit -q -m 'feat: 인사말 한국어로 변경'"
        self.assertIn("승인", h.bash(commit))
        h.cycle("approve", "greeting")
        self.assertIsNone(h.bash(commit))

        h.cycle("finish", "greeting")
        self.assertIn("진행: 완료", h.position())
        actions = [(task, action, actor) for task, _, action, actor in h.actions()]
        self.assertEqual(actions, [
            ("-", "준비", "개발자"),
            ("설계", "작성", "설계 에이전트"),
            ("설계", "피드백", "개발자"),
            ("설계", "작성", "설계 에이전트"),
            ("설계", "승인", "개발자"),
            ("실행", "작성", "실행 에이전트"),
            ("실행", "작성", "실행 에이전트"),
            ("실행", "승인", "개발자"),
            ("실행", "커밋", "개발자"),
            ("실행", "완료", "개발자"),
        ])
        self.assertIn("완료", h.cycle("status", "greeting").stdout)


class FeedbackLimitTest(CycleTestCase):
    def test_limit_blocks_agent_and_backtrack_starts_next_round(self):
        """개발자가 혼자 준 피드백도, 응답을 받아 준 피드백도 같은 수로 센다. 합쳐서 5번이 상한이다."""
        h = self.prepared()
        h.call_agent("design-agent", "설계")
        for version in range(1, 7):
            self.write_design(version)
            h.agent_returns("design-agent")
            if version % 2 == 0:
                h.hook("Stop")
                h.hook("UserPromptSubmit", prompt=f"응답 {version}")
            reason = h.call_agent("design-agent", f"피드백 {version}")
            if version <= 5:
                self.assertIsNone(reason)
        self.assertIn("되돌", reason)
        self.assertIn("버전: v6 / 피드백: 5", h.position())
        self.assertIn("1번 남음", self.status_after_feedback(h, 4))

        h.cycle("backtrack", "greeting")
        report = (h.folder / "backtrack" / "1.md").read_text()
        self.assertIn("요구사항 재검토", report)
        self.assertIn("- 피드백: 5번", report)
        self.assertIn("진행: 응답 대기", h.position())
        self.assertIn("결정 기다리는 중", h.cycle("status").stdout)

        # 다음 진행이 정해져 설계 에이전트를 다시 부르면 2회차가 시작된다.
        h.hook("UserPromptSubmit", prompt="브리프를 보완해서 다시")
        self.assertIsNone(h.call_agent("design-agent", "다시 설계"))
        self.assertIn("작업: 설계 / 작업 단계: - / 회차: 2 / 버전: v1 / 피드백: 0", h.position())
        self.assertIn("backtrack/1.md", h.hook("SubagentStart", agent_type="design-agent", agent_id="b")["additionalContext"])
        self.assertIn(("설계", "v1", "결정", "개발자"), h.actions())

    def status_after_feedback(self, h, feedback_count):
        """record.md의 피드백 수만 바꿔 본 ./cycle status 사이클 화면."""
        record = h.record()
        (h.folder / "record.md").write_text(re.sub(r"피드백: \d+", f"피드백: {feedback_count}", record, count=1))
        try:
            return h.cycle("status", "greeting").stdout
        finally:
            (h.folder / "record.md").write_text(record)


class ExecutionFeedbackTest(CycleTestCase):
    def test_implementation_feedback_has_no_limit(self):
        h = self.prepared()
        h.call_agent("design-agent", "설계")
        self.write_design(1)
        h.agent_returns("design-agent")
        h.cycle("approve", "greeting")
        h.call_agent("execution-agent")
        h.write("plan.md", "# 구현 계획\n")
        h.write("TODO.md", "# TODO\n")
        h.agent_returns("execution-agent")
        h.call_agent("execution-agent")
        for version in range(1, 9):
            h.write(f"results/r1-v{version}.md", "# 결과물\n")
            h.agent_returns("execution-agent")
            self.assertIsNone(h.call_agent("execution-agent", f"피드백 {version}"))
        self.assertIn("버전: v9 / 피드백: 8", h.position())
        self.assertNotIn("⚠", h.cycle("status", "greeting").stdout)


class GuardTest(CycleTestCase):
    def test_execution_needs_approved_design(self):
        h = self.prepared()
        self.assertIn("확정 설계", h.call_agent("execution-agent"))

    def test_feedback_row_shows_first_line_without_markdown_marker(self):
        h = self.prepared()
        h.call_agent("design-agent", "설계")
        self.write_design(1)
        h.agent_returns("design-agent")
        h.call_agent("design-agent", "## 피드백\n\n- 정률 쿠폰의 상한액 처리가 빠짐\n- 테스트 추가")
        self.assertIn(("설계", "v1", "피드백", "개발자"), h.actions())
        self.assertIn("| 피드백 | 개발자 | 피드백 |", h.record())
        self.write_design(2)
        h.agent_returns("design-agent")
        h.call_agent("design-agent", "\n- 정률 쿠폰의 상한액 처리가 빠짐")
        self.assertIn("| 피드백 | 개발자 | 정률 쿠폰의 상한액 처리가 빠짐 |", h.record())

    def test_git_words_in_heredoc_text_are_not_commands(self):
        """파일에 쓰는 글 속의 "git … commit"은 커밋으로 막지 않는다. 명령으로 쓴 커밋은 막는다."""
        h = self.prepared()
        plan = h.folder.relative_to(h.root) / "plan.md"
        write_plan = f"cat > {plan} <<'EOF'\n- workspace/{REPO}: git 없음, 설치본(새 커밋 뒤, commit null)\nEOF"
        self.assertIsNone(h.bash(write_plan))
        self.assertIn("commit null", (h.root / plan).read_text())
        self.assertIn("승인", h.bash(f"cd workspace/{REPO} && git commit -q -m 'feat: 인사말'"))

    def test_check_command_written_from_harness_root_runs_in_repo(self):
        """검사 명령을 하네스 루트 기준(`cd workspace/<저장소> && …`)으로 적어도 대상 저장소에서 실행한다."""
        h = self.harness
        h.start()
        h.cycle("prepare", "greeting", "--branch", "feature/greeting", "--check", f"cd workspace/{REPO} && {CHECK_COMMAND}")
        h.call_agent("design-agent", "설계")
        self.write_design(1)
        h.agent_returns("design-agent")
        h.cycle("approve", "greeting")
        h.call_agent("execution-agent")
        h.write("plan.md", "# 구현 계획\n")
        h.write("TODO.md", "# TODO\n")
        h.agent_returns("execution-agent")
        h.call_agent("execution-agent")
        (h.repo / "hello.py").write_text("print('안녕')\n")
        h.write("results/r1-v1.md", "# 결과물 r1-v1\n")
        handed = h.agent_returns("execution-agent")
        self.assertIn(f"검사 명령 `{CHECK_COMMAND}`: 통과", handed)
        self.assertTrue((h.folder / "results" / "r1-v1.check.log").read_text().startswith(f"$ {CHECK_COMMAND}\n"))

    def test_cycle_stopped_while_preparing_shows_requirement_step(self):
        h = self.prepared()
        h.cycle("stop", "greeting", "--yes")
        status = h.cycle("status", "greeting").stdout
        self.assertIn("요구사항 정의 ✕", status)
        self.assertRegex(h.cycle("status").stdout, r"중지\s+중지")

    def test_stopped_cycle_keeps_state(self):
        h = self.prepared()
        h.call_agent("design-agent", "설계")
        h.cycle("stop", "greeting", "--yes")
        self.assertIn("진행: 중지", h.position())
        self.assertEqual(json.loads((h.folder / "state.json").read_text())["state"], "중지")
        self.assertIn("이미 중지", h.cycle("finish", "greeting", check=False).stderr)

    def test_record_without_state_file_is_read(self):
        """state.json이 없는 사이클도 현재 위치로 이어 간다. 진행 칸을 "상태"로, 작업 단계 칸을 "단계"로 적고 피드백을 두 쪽으로 나눠 적은 형식도 읽는다."""
        h = self.prepared()
        (h.folder / "state.json").unlink()
        record = h.record().replace(
            "작업: - / 작업 단계: - / 회차: - / 버전: - / 피드백: 0 / 진행: 준비",
            "작업: 설계 / 단계: - / 회차: 1 / 버전: v3 / 피드백: 개발자 1, 사람 1 / 상태: 검토 대기",
        )
        self.assertIn("/ 단계: - /", record)
        self.assertIn("상태: 검토 대기", record)
        (h.folder / "record.md").write_text(record)
        self.write_design(3)
        self.assertIsNone(h.call_agent("design-agent", "한 번 더"))
        self.assertIn("버전: v4 / 피드백: 3 / 진행: 작성 중", h.position())

    def test_state_file_in_old_format_is_read(self):
        """피드백을 두 쪽으로 나눠 세고 진행이 "사람 대기"인 state.json도 지금 형식으로 읽는다."""
        h = self.prepared()
        h.call_agent("design-agent", "설계")
        self.write_design(1)
        h.agent_returns("design-agent")
        state = json.loads((h.folder / "state.json").read_text())
        state.update(feedback={"developer": 2, "human": 2}, state="사람 대기", has_human_replied=False)
        (h.folder / "state.json").write_text(json.dumps(state, ensure_ascii=False))
        h.hook("UserPromptSubmit", prompt="고쳐 주세요")
        self.assertIn("피드백: 4 / 진행: 검토 중", h.position())
        self.assertIsNone(h.call_agent("design-agent", "고쳐 주세요"))
        self.assertIn("피드백: 5", h.position())

    def test_ask_rules_confirm_only_push_and_pr(self):
        """`*`는 앞부분 일치라, `./cycle pr*`처럼 쓰면 `./cycle prepare`도 확인 창을 띄운다."""
        settings = json.loads((SOURCE / ".claude" / "settings.json").read_text())
        patterns = [rule[len("Bash("):-1] for rule in settings["permissions"]["ask"] if rule.startswith("Bash(")]

        def asks(command):
            return any(fnmatch.fnmatchcase(command, pattern) for pattern in patterns)

        for command in ("./cycle pr cycle-a", "./cycle pr cycle-a --title 제목 2>&1", "git push -u origin feature/x",
                        "git -C workspace/shop push", "gh pr create --fill"):
            self.assertTrue(asks(command), command)
        for command in ("./cycle prepare cycle-a", "./cycle prepare cycle-a 2>&1", "./cycle approve cycle-a",
                        "./cycle finish cycle-a", "git status", "git -C workspace/shop commit -m x"):
            self.assertFalse(asks(command), command)

    def test_sandbox_session_is_not_the_running_claude_session(self):
        """활동 기록의 프로세스는 테스트 프로세스다. 테스트를 실행한 Claude Code가 아니다."""
        h = self.prepared()
        h.call_agent("design-agent", "설계")
        entries = [json.loads(line) for line in (h.folder / "activity.log").read_text().splitlines()]
        self.assertEqual({entry["pid"] for entry in entries}, {os.getpid()})

    def test_next_step_after_session_start(self):
        h = self.harness
        h.start()
        self.assertIn("요구사항", h.hook("SessionStart", source="startup")["additionalContext"])
        h.cycle("prepare", "greeting", "--req", "인사말을 한국어로 바꾼다", "--branch", "feature/greeting")
        self.assertIn("design-agent", h.hook("SessionStart", source="startup")["additionalContext"])


if __name__ == "__main__":
    unittest.main()
