"""작업 사이클의 기록(현재 위치와 이력)을 코드로 쓴다.

사이클 기록은 개발자(LLM)가 적지 않는다. 훅(cycle-activity.py)이 Claude Code의 사건(에이전트 시작과 끝, 턴의 끝,
새 메시지, git 명령)을 보고, ./cycle의 명령(prepare, approve, backtrack, pr, finish)이 개발자의 결정을 받아
이 모듈의 함수로 바꾼다. 규칙은 docs/용어와 단위 정의.md와 docs/작업 사이클 운영.md에 있다.

파일
    cycles/<사이클>/state.json  기계가 읽는 현재 위치. 이 모듈만 쓴다.
    cycles/<사이클>/record.md   ./cycle status와 모니터가 읽는 사이클 기록. "현재 위치" 줄은 state.json에서 다시 만들고,
                                이력은 줄을 덧붙인다. 형식은 docs/작업 사이클 운영.md 8장.

state.json이 없는 사이클은 처음 읽을 때 record.md의 현재 위치로 만든다.

여러 훅(개발자와 에이전트)과 ./cycle이 동시에 실행될 수 있어, 사이클 기록을 바꾸는 일은 모두 `CycleLock` 안에서 한다.
"""

import datetime
import fcntl
import json
import re
import shutil
import subprocess
from pathlib import Path

STATE_FILE = "state.json"
RECORD_FILE = "record.md"
BRIEF_FILE = "brief.md"
LOCK_FILE = "record.lock"

TASK_DESIGN = "설계"
TASK_EXECUTION = "실행"
STAGE_PLANNING = "계획"
STAGE_IMPLEMENTATION = "구현"
NONE = "-"
UNSET = "(미정)"

# record.md "현재 위치"의 상태 값
STATE_PREPARING = "준비"
STATE_WRITING = "작성 중"
STATE_REVIEWING = "검토 중"
STATE_WAITING_REPLY = "응답 대기"
STATE_DONE = "완료"
STATE_STOPPED = "중지"
FINISHED_STATES = (STATE_DONE, STATE_STOPPED)
# 상태 이름이 다른 형식으로 적힌 record.md와 state.json의 값. 그 형식의 사이클도 이어 갈 수 있게 읽는다.
STATES_BY_OLD_NAME = {"검토 대기": STATE_REVIEWING, "사람 대기": STATE_WAITING_REPLY}

ACTOR_DEVELOPER = "개발자"
# 터미널에서도, 개발자도 실행하는 명령(start, stop)이 남기는 이력의 "누가"
ACTOR_CYCLE_COMMAND = "./cycle"
# 설계 작업의 한 회차에 줄 수 있는 피드백. 누가 준 피드백이든 함께 센다. 실행 작업에는 상한이 없다.
FEEDBACK_LIMIT = 5

AGENT_TASKS = {"design-agent": TASK_DESIGN, "execution-agent": TASK_EXECUTION}
AGENT_ACTORS = {"design-agent": "설계 에이전트", "execution-agent": "실행 에이전트"}

# 확정 설계 절 이름. PR 본문과 검사 명령을 여기서 읽는다.
GOAL_SECTION = "목표"
CRITERIA_SECTION = "완료 기준"
CHECK_SECTION = "검사 명령"
CHECK_TIMEOUT_SECONDS = 1200
CHECK_OUTPUT_TAIL_LINES = 20
GIT_TIMEOUT_SECONDS = 60

PR_URL_PATTERN = re.compile(r"https://\S+/pull/\d+")
POSITION_LINE_PATTERN = re.compile(r"(## 현재 위치\n)- [^\n]*")
OPTION_LINE_TEMPLATE = r"^(- {key}:)[^\n]*$"


class CycleError(Exception):
    """사이클의 현재 위치로는 할 수 없는 일. 메시지는 개발자에게 보여 주고 출력하는 한국어 설명이다."""


class CycleLock:
    """사이클 폴더 하나의 기록을 바꾸는 동안 잡는 잠금. 파일을 닫으면 풀린다."""

    def __init__(self, folder):
        self.path = Path(folder) / LOCK_FILE

    def __enter__(self):
        self.file = open(self.path, "a")
        fcntl.flock(self.file, fcntl.LOCK_EX)
        return self

    def __exit__(self, *exc):
        self.file.close()


# ---------- 읽기와 쓰기 ----------

def now_text():
    return datetime.datetime.now().strftime("%m-%d %H:%M")


def new_state():
    return {
        "task": NONE,
        "stage": NONE,
        "rounds": {TASK_DESIGN: 0, TASK_EXECUTION: 0},
        "version": 0,
        # 지금 작업의 지금 회차에 준 피드백 수
        "feedback": 0,
        "state": STATE_PREPARING,
        # 되돌림 보고서를 쓰고 결정을 기다리는 작업. 결정이 나면(다음 에이전트를 부르면) None.
        "backtrack_from": None,
        # 되돌린 뒤 다시 할 때 회차를 올릴 작업
        "next_round_tasks": [],
        "is_result_approved": False,
        "last_commit": None,
    }


def read_options(folder):
    text = (Path(folder) / RECORD_FILE).read_text()
    section = re.search(r"## 옵션\n(.*?)\n## ", text, re.S)
    options = {}
    for line in (section.group(1) if section else "").splitlines():
        match = re.match(r"- ([^:]+):\s*(.*)", line)
        if match:
            options[match.group(1).strip()] = match.group(2).strip()
    return options


def is_set(value):
    return bool(value) and value not in (UNSET, NONE)


def state_from_record(folder):
    """state.json이 없는 사이클의 현재 위치. record.md의 현재 위치로 만든다."""
    text = (Path(folder) / RECORD_FILE).read_text()
    match = re.search(r"## 현재 위치\n- (.+)", text)
    position = {}
    for part in (match.group(1) if match else "").split(" / "):
        key, _, value = part.partition(":")
        position[key.strip()] = value.strip()
    state = new_state()
    task = position.get("작업", NONE)
    state["task"] = task if task in (TASK_DESIGN, TASK_EXECUTION) else NONE
    # 작업 단계 칸을 "단계"로 적은 기록도 같은 칸으로 읽는다.
    state["stage"] = position.get("작업 단계") or position.get("단계") or NONE
    round_text = position.get("회차", "")
    if state["task"] != NONE and round_text.isdigit():
        state["rounds"][state["task"]] = int(round_text)
    if state["task"] == TASK_EXECUTION:
        state["rounds"][TASK_DESIGN] = max(state["rounds"][TASK_DESIGN], 1)
    version = re.search(r"v(\d+)$", position.get("버전", ""))
    state["version"] = int(version.group(1)) if version else 0
    state["feedback"] = read_feedback_count(position.get("피드백", ""))
    # 진행 칸을 "상태"라고 적은 기록도 같은 칸으로 읽는다.
    state["state"] = position.get("진행") or position.get("상태") or STATE_PREPARING
    return normalize_old_format(state)


def read_feedback_count(text):
    """record.md "피드백" 칸의 수. "3"이면 3. 두 쪽으로 나눠 센 형식 "개발자 2, 사람 1"이면 합친 3. 없으면 0."""
    return sum(int(number) for number in re.findall(r"\d+", text))


def normalize_old_format(state):
    """다른 형식으로 적힌 현재 위치(나눠 센 피드백, 이전 진행 이름)를 지금 형식으로 바꾼다."""
    if isinstance(state["feedback"], dict):
        state["feedback"] = sum(state["feedback"].values())
    state["state"] = STATES_BY_OLD_NAME.get(state["state"], state["state"])
    state.pop("has_human_replied", None)
    return state


def load_state(folder):
    path = Path(folder) / STATE_FILE
    if path.exists():
        state = new_state()
        state.update(json.loads(path.read_text()))
        return normalize_old_format(state)
    return state_from_record(folder)


def describe_position(state):
    """record.md "현재 위치" 줄의 내용."""
    task = state["task"]
    round_number = state["rounds"].get(task, 0) if task != NONE else 0
    version = f"v{state['version']}" if state["version"] else NONE
    return (
        f"작업: {task} / 작업 단계: {state['stage']} / 회차: {round_number or NONE} / 버전: {version}"
        f" / 피드백: {state['feedback']} / 진행: {state['state']}"
    )


def write_atomically(path, text):
    temporary = path.with_name(path.name + ".tmp")
    temporary.write_text(text)
    temporary.replace(path)


def save_state(folder, state):
    folder = Path(folder)
    write_atomically(folder / STATE_FILE, json.dumps(state, ensure_ascii=False, indent=2) + "\n")
    record = folder / RECORD_FILE
    text = record.read_text()
    text = POSITION_LINE_PATTERN.sub(lambda match: match.group(1) + "- " + describe_position(state), text, count=1)
    write_atomically(record, text)


def append_history(folder, state, action, actor, content):
    """이력 표에 줄 하나를 덧붙인다. 작업과 버전 칸은 현재 위치의 값이다."""
    version = f"v{state['version']}" if state["version"] else NONE
    content = " ".join(str(content).split()).replace("|", "/") or NONE
    row = f"| {now_text()} | {state['task']} | {version} | {action} | {actor} | {content} |"
    record = Path(folder) / RECORD_FILE
    write_atomically(record, record.read_text().rstrip("\n") + "\n" + row + "\n")


def set_option(folder, key, value):
    """record.md와 brief.md의 옵션 한 줄을 바꾼다. 줄이 없는 파일은 그대로 둔다."""
    for name in (RECORD_FILE, BRIEF_FILE):
        path = Path(folder) / name
        if not path.exists():
            continue
        pattern = re.compile(OPTION_LINE_TEMPLATE.format(key=re.escape(key)), re.M)
        write_atomically(path, pattern.sub(lambda match: f"{match.group(1)} {value}", path.read_text(), count=1))


# ---------- 산출물 경로 ----------

def task_folder(folder, task):
    return Path(folder) / ("design" if task == TASK_DESIGN else "results")


def version_path(folder, task, round_number, version):
    """버전 하나의 산출물. design/r1-v2.md, results/r1-v2.md."""
    return task_folder(folder, task) / f"r{round_number}-v{version}.md"


def feedback_path(folder, task, round_number, version):
    """버전 하나에 준 피드백. 다음 버전의 입력이다."""
    return task_folder(folder, task) / f"r{round_number}-v{version}.feedback.md"


def current_output_path(folder, state):
    task = state["task"]
    if task == NONE or not state["version"]:
        return None
    return version_path(folder, task, state["rounds"][task], state["version"])


def relative(folder, path):
    """하네스 기준 경로. 에이전트와 개발자에게 넘기는 경로다."""
    harness = Path(folder).parent.parent
    return str(Path(path).relative_to(harness))


def in_cycle(folder, path):
    """사이클 폴더 기준 경로. 이력에 남기는 경로다."""
    return str(Path(path).relative_to(Path(folder)))


def is_planning_done(folder):
    """계획의 산출물(plan.md, TODO.md)이 지금의 확정 설계보다 뒤에 쓰였다."""
    folder = Path(folder)
    approved, plan, todo = folder / "design" / "approved.md", folder / "plan.md", folder / "TODO.md"
    if not (approved.exists() and plan.exists() and todo.exists()):
        return False
    return min(plan.stat().st_mtime, todo.stat().st_mtime) >= approved.stat().st_mtime


def has_output(folder, state):
    """지금 맡긴 일의 산출물이 있다."""
    if state["task"] == TASK_EXECUTION and state["stage"] == STAGE_PLANNING:
        return is_planning_done(folder)
    path = current_output_path(folder, state)
    return path is not None and path.exists()


def repo_path(folder, options):
    harness = Path(folder).parent.parent
    return harness / options.get("대상 저장소", UNSET)


def latest_backtrack_report(folder):
    reports = sorted((Path(folder) / "backtrack").glob("*.md"), key=lambda path: int(path.stem) if path.stem.isdigit() else 0)
    return reports[-1] if reports else None


# ---------- 에이전트 ----------

def missing_preparation(options):
    """에이전트를 부르기 전에 정해야 하는데 아직 정하지 않은 옵션 이름."""
    return [key for key in ("대상 저장소", "브랜치", "시작 커밋") if not is_set(options.get(key))]


# 줄 앞의 마크다운 표시: 목록(-, *, +, 1.), 제목(#), 인용(>).
LINE_MARKER = re.compile(r"^(?:[-*+]|\d+[.)]|#+|>)\s+")


def first_line(text, max_length=120):
    """글의 첫 줄. 이력 한 칸에 넣으므로 마크다운 표시를 떼고 max_length자까지 자른다. 빈 글이면 "-"."""
    for line in str(text).splitlines():
        line = LINE_MARKER.sub("", line.strip())
        if line:
            return line[:max_length]
    return NONE


def start_agent(folder, agent_type, prompt):
    """개발자가 design-agent나 execution-agent를 부르기 직전. 맡길 일의 작업, 작업 단계, 회차, 버전을 정해 기록한다.

    같은 작업과 작업 단계를 산출물이 나온 뒤 다시 맡기면 피드백이다. 지시문을 그 버전의 피드백 파일로 남기고 버전을 올린다.
    설계 작업의 피드백 상한을 넘거나 순서가 맞지 않으면 CycleError를 낸다. 훅은 이 메시지로 에이전트 호출을 막는다.
    """
    folder = Path(folder)
    task = AGENT_TASKS[agent_type]
    with CycleLock(folder):
        state = load_state(folder)
        options = read_options(folder)
        missing = missing_preparation(options)
        if missing:
            raise CycleError(
                f"아직 정하지 않은 것이 있어 에이전트를 부를 수 없습니다: {', '.join(missing)}. "
                "`./cycle prepare <사이클> --repo <저장소> --branch <브랜치>`로 먼저 정합니다."
            )
        stage = NONE
        if task == TASK_EXECUTION:
            if not (folder / "design" / "approved.md").exists():
                raise CycleError("확정 설계가 없습니다. 설계안을 승인한 뒤(`./cycle approve <사이클>`) 실행 에이전트를 부릅니다.")
            stage = STAGE_IMPLEMENTATION if is_planning_done(folder) else STAGE_PLANNING

        if task in state["next_round_tasks"]:
            # 되돌림 뒤 다음 진행이 정해졌다. 이 작업의 다음 회차를 시작한다.
            state["next_round_tasks"].remove(task)
            state["rounds"][task] = max(state["rounds"][task], 0) + 1
            state.update(task=task, stage=stage, version=1 if stage != STAGE_PLANNING else 0)
            state["feedback"] = 0
            state["backtrack_from"] = None
            append_history(folder, state, "결정", ACTOR_DEVELOPER, f"{task} {state['rounds'][task]}회차 시작")
        elif state["task"] != task or state["stage"] != stage:
            # 순서대로 다음 일로 넘어간다.
            state["backtrack_from"] = None
            if state["task"] != task:
                state["feedback"] = 0
            state["rounds"][task] = state["rounds"][task] or 1
            state.update(task=task, stage=stage, version=1 if stage != STAGE_PLANNING else 0)
        elif has_output(folder, state) and stage != STAGE_PLANNING:
            # 나온 산출물에 피드백을 주고 다음 버전을 맡긴다.
            record_feedback(folder, state, prompt)
        state["state"] = STATE_WRITING
        output = current_output_path(folder, state)
        target = in_cycle(folder, output) if output else "plan.md, TODO.md"
        append_history(folder, state, "작성", AGENT_ACTORS[agent_type], target)
        save_state(folder, state)
        return state


def record_feedback(folder, state, prompt):
    """state의 지금 버전에 준 피드백을 세고, 지시문을 피드백 파일로 남기고, 버전을 올린다."""
    if state["task"] == TASK_DESIGN and state["feedback"] >= FEEDBACK_LIMIT:
        raise CycleError(
            f"설계 작업의 피드백을 이 회차에 {FEEDBACK_LIMIT}번 다 썼습니다. 피드백을 더 주지 않고 되돌립니다: "
            "`./cycle backtrack <사이클>`로 되돌림 보고서를 만들고, 판단하는 절을 채워 보여 줍니다."
        )
    task, round_number = state["task"], state["rounds"][state["task"]]
    feedback_path(folder, task, round_number, state["version"]).write_text(str(prompt).strip() + "\n")
    state["feedback"] += 1
    append_history(folder, state, "피드백", ACTOR_DEVELOPER, first_line(prompt))
    state["version"] += 1


def agent_context(folder, agent_type):
    """에이전트가 시작할 때 넣어 주는 사이클 정보. 에이전트는 경로를 여기서 읽는다."""
    folder = Path(folder)
    state = load_state(folder)
    options = read_options(folder)
    task = AGENT_TASKS[agent_type]
    round_number = state["rounds"].get(task, 1)
    lines = [
        f"사이클 정보 (cycles/{folder.name})",
        f"- 대상 저장소: {options.get('대상 저장소', UNSET)}",
    ]
    if task == TASK_DESIGN:
        lines.append(f"- 브리프: {relative(folder, folder / BRIEF_FILE)}")
    else:
        lines.append(f"- 확정 설계: {relative(folder, folder / 'design' / 'approved.md')}")
    if state["stage"] == STAGE_PLANNING:
        lines += [
            "- 할 일: 계획",
            f"- 쓸 파일: {relative(folder, folder / 'plan.md')}, {relative(folder, folder / 'TODO.md')}",
        ]
    else:
        if task == TASK_EXECUTION:
            lines += [
                "- 할 일: 구현",
                f"- 구현 계획서와 할 일 목록: {relative(folder, folder / 'plan.md')}, {relative(folder, folder / 'TODO.md')}",
            ]
        lines.append(f"- 쓸 파일: {relative(folder, version_path(folder, task, round_number, state['version']))}")
        if state["version"] > 1:
            previous = state["version"] - 1
            lines.append(f"- 직전 버전: {relative(folder, version_path(folder, task, round_number, previous))}")
            lines.append(f"- 직전 버전에 받은 피드백: {relative(folder, feedback_path(folder, task, round_number, previous))}")
    report = latest_backtrack_report(folder)
    if report is not None and round_number > 1:
        lines.append(f"- 되돌림 보고서: {relative(folder, report)}")
    return "\n".join(lines)


def finish_agent(folder, agent_type, is_completed):
    """개발자가 부른 에이전트가 돌아온 직후. 진행을 검토 중으로 바꾸고, 개발자에게 넘길 글을 돌려준다.

    구현이면 결과물 패치를 저장하고 검사 명령을 실행해, 그 결과를 글에 넣는다. 에이전트가 끝나지 않았으면
    (백그라운드로 불렀거나 끊김) 기록을 바꾸지 않고 None을 돌려준다.
    """
    folder = Path(folder)
    if not is_completed:
        return None
    with CycleLock(folder):
        state = load_state(folder)
        if state["task"] != AGENT_TASKS[agent_type] or state["state"] in FINISHED_STATES:
            return None
        options = read_options(folder)
        lines = []
        if not has_output(folder, state):
            lines.append("에이전트가 산출물 파일을 쓰지 않았습니다. 보고를 보고, 설계 문제로 멈췄으면 `./cycle backtrack <사이클>`로 되돌립니다.")
        elif state["stage"] == STAGE_IMPLEMENTATION:
            lines += save_result_patch_and_check(folder, state, options)
        state["state"] = STATE_REVIEWING
        save_state(folder, state)
    lines.append(describe_next_step(folder))
    return "\n".join(lines)


# ---------- 결과물: 패치와 검사 ----------

def git(repo, *arguments, timeout=GIT_TIMEOUT_SECONDS):
    return subprocess.run(["git", "-C", str(repo), *arguments], capture_output=True, text=True, timeout=timeout)


def find_check_command(folder, options):
    """검사 명령. `./cycle prepare --check`로 정했으면 그것, 아니면 확정 설계의 "검사 명령" 절에서 처음 나오는 명령. 없으면 None."""
    if is_set(options.get("검사 명령")):
        return options["검사 명령"]
    approved = Path(folder) / "design" / "approved.md"
    if not approved.exists():
        return None
    section = read_section(approved.read_text(), CHECK_SECTION)
    block = re.search(r"```[^\n]*\n(.*?)```", section, re.S)
    if block:
        commands = [line.strip() for line in block.group(1).splitlines() if line.strip() and not line.strip().startswith("#")]
        return commands[0] if commands else None
    inline = re.search(r"`([^`\n]+)`", section)
    return inline.group(1) if inline else None


def without_repo_cd(command, options):
    """대상 저장소에서 실행할 검사 명령. 하네스 루트 기준으로 쓴 `cd workspace/<저장소> && `는 뗀다.

    검사 명령은 대상 저장소에서 실행한다. 개발자는 하네스 루트에서 `cd workspace/<저장소> && <명령>`으로 실행하므로,
    그 모양으로 적은 명령도 같은 뜻으로 받는다.
    """
    repo = re.escape(options.get("대상 저장소", "").strip("/"))
    if not repo:
        return command
    return re.sub(rf"^\s*cd\s+(?:\./)?{repo}/?\s*&&\s*", "", command) or command


def read_section(markdown, title):
    """`## <title>` 절의 본문. 없으면 빈 문자열."""
    match = re.search(rf"^## {re.escape(title)}\s*\n(.*?)(?=^## |\Z)", markdown, re.M | re.S)
    return match.group(1).strip() if match else ""


def save_result_patch_and_check(folder, state, options):
    """결과물 패치를 저장하고 검사 명령을 실행한다. 개발자에게 넘길 줄들을 돌려준다."""
    repo = repo_path(folder, options)
    output = current_output_path(folder, state)
    base = options.get("시작 커밋", "HEAD")
    lines = [f"결과물 {output.stem}: {relative(folder, output)}"]
    git(repo, "add", "-A")
    patch = git(repo, "diff", "--cached", "--binary", base).stdout
    patch_path = output.with_suffix(".patch")
    patch_path.write_text(patch)
    stat = git(repo, "diff", "--cached", "--stat", base).stdout.strip()
    lines.append(f"패치: {relative(folder, patch_path)}")
    lines.append("바뀐 범위:\n" + (stat or "(변경 없음)"))

    command = find_check_command(folder, options)
    if command is not None:
        command = without_repo_cd(command, options)
    if command is None:
        lines.append("검사 명령을 찾지 못해 실행하지 않았습니다. 확정 설계의 \"검사 명령\" 절을 확인합니다.")
        return lines
    if not is_set(options.get("검사 명령")):
        set_option(folder, "검사 명령", command)
    log_path = output.with_suffix(".check.log")
    try:
        completed = subprocess.run(
            command, shell=True, cwd=repo, capture_output=True, text=True, timeout=CHECK_TIMEOUT_SECONDS
        )
        exit_code, output_text = completed.returncode, completed.stdout + completed.stderr
    except subprocess.TimeoutExpired as error:
        exit_code, output_text = None, f"{CHECK_TIMEOUT_SECONDS}초 안에 끝나지 않았습니다.\n{error.stdout or ''}{error.stderr or ''}"
    log_path.write_text(f"$ {command}\n종료 코드: {exit_code}\n\n{output_text}")
    verdict = "통과" if exit_code == 0 else f"실패 (종료 코드 {exit_code})"
    tail = "\n".join(output_text.rstrip().splitlines()[-CHECK_OUTPUT_TAIL_LINES:])
    lines.append(f"검사 명령 `{command}`: {verdict}. 전체 출력: {relative(folder, log_path)}")
    lines.append(f"출력의 마지막 {CHECK_OUTPUT_TAIL_LINES}줄:\n{tail}")
    return lines


# ---------- 턴의 끝과 응답 ----------

def end_turn(folder):
    """개발자가 턴을 마쳤다. 검토 중이던 산출물이 있으면 응답을 기다린다."""
    with CycleLock(folder):
        state = load_state(folder)
        if state["state"] == STATE_REVIEWING:
            state["state"] = STATE_WAITING_REPLY
            save_state(folder, state)


def receive_reply(folder):
    """응답을 기다리는 동안 새 메시지가 들어왔다. 개발자가 다시 검토한다."""
    with CycleLock(folder):
        state = load_state(folder)
        if state["state"] == STATE_WAITING_REPLY:
            state["state"] = STATE_REVIEWING
            save_state(folder, state)


# ---------- ./cycle 명령 ----------

def prepare(folder, repo=None, branch=None, requirement=None, check=None, clone_url=None):
    """요구사항, 대상 저장소, 브랜치, 검사 명령을 정하고, 브랜치를 만들거나 전환해 시작 커밋을 적는다.

    반환값: 출력할 줄들.
    """
    folder = Path(folder)
    harness = folder.parent.parent
    lines = []
    with CycleLock(folder):
        state = load_state(folder)
        if state["state"] != STATE_PREPARING:
            raise CycleError("준비는 설계 작업을 시작하기 전에만 합니다.")
        if requirement:
            brief = folder / BRIEF_FILE
            text = re.sub(r"(## 요구사항\n\n).*?(\n\n## )", lambda m: m.group(1) + requirement.strip() + m.group(2), brief.read_text(), count=1, flags=re.S)
            write_atomically(brief, text)
            lines.append("요구사항을 brief.md에 적었습니다.")
        if repo:
            repo_folder = harness / "workspace" / repo
            if clone_url and not repo_folder.exists():
                completed = subprocess.run(["git", "clone", clone_url, str(repo_folder)], capture_output=True, text=True)
                if completed.returncode != 0:
                    raise CycleError(f"clone하지 못했습니다: {completed.stderr.strip()}")
                lines.append(f"clone했습니다: workspace/{repo}")
            if not (repo_folder / ".git").exists():
                raise CycleError(f"workspace/{repo}가 git 저장소가 아닙니다. 저장소 주소를 받아 --clone <주소>로 함께 줍니다.")
            set_option(folder, "대상 저장소", f"workspace/{repo}")
        if check:
            set_option(folder, "검사 명령", check)
        options = read_options(folder)
        if not branch and is_set(options.get("브랜치")) and not is_set(options.get("시작 커밋")):
            branch = options["브랜치"]  # ./cycle start --branch로 정한 브랜치
        if branch:
            if not is_set(options.get("대상 저장소")):
                raise CycleError("브랜치를 정하려면 대상 저장소를 먼저 정합니다(--repo).")
            lines += switch_branch(repo_path(folder, options), branch)
            set_option(folder, "브랜치", branch)
            head = git(repo_path(folder, options), "rev-parse", "HEAD").stdout.strip()
            set_option(folder, "시작 커밋", head)
            state["last_commit"] = head
            save_state(folder, state)
            lines.append(f"시작 커밋: {head[:7]}")
            append_history(folder, state, "준비", ACTOR_DEVELOPER, f"{options.get('대상 저장소')} ({branch})")
    lines.append(describe_next_step(folder))
    return lines


def switch_branch(repo, branch):
    """브랜치로 전환한다. 없으면 지금 커밋에서 만든다. 커밋하지 않은 변경이 있으면 멈춘다."""
    if git(repo, "status", "--porcelain").stdout.strip():
        raise CycleError(f"{repo.name}에 커밋하지 않은 변경이 있습니다. 이 사실을 알리고, 정리한 뒤 다시 준비합니다.")
    exists = git(repo, "rev-parse", "--verify", "--quiet", f"refs/heads/{branch}").returncode == 0
    completed = git(repo, "switch", branch) if exists else git(repo, "switch", "-c", branch)
    if completed.returncode != 0:
        raise CycleError(f"브랜치 {branch}로 전환하지 못했습니다: {completed.stderr.strip()}")
    return [f"브랜치 {branch}로 {'전환' if exists else '새로 만들어 전환'}했습니다."]


def approve(folder):
    """지금 버전을 승인한다. 설계안이면 확정 설계로 복사하고, 결과물이면 커밋할 수 있게 한다."""
    folder = Path(folder)
    with CycleLock(folder):
        state = load_state(folder)
        if state["state"] in FINISHED_STATES:
            raise CycleError(f"{state['state']}된 사이클입니다.")
        if state["state"] == STATE_WRITING:
            raise CycleError("에이전트가 아직 산출물을 쓰고 있습니다.")
        if state["stage"] == STAGE_PLANNING:
            raise CycleError("계획은 승인하지 않습니다. 실행 에이전트에게 구현을 맡깁니다.")
        if state["task"] == NONE or not has_output(folder, state):
            raise CycleError("승인할 산출물이 없습니다.")
        output = current_output_path(folder, state)
        append_history(folder, state, "승인", ACTOR_DEVELOPER, in_cycle(folder, output))
        if state["task"] == TASK_DESIGN:
            shutil.copyfile(output, folder / "design" / "approved.md")
            state.update(task=TASK_EXECUTION, stage=STAGE_PLANNING, version=0, state=STATE_WRITING)
            state["feedback"] = 0
            state["rounds"][TASK_EXECUTION] = state["rounds"][TASK_EXECUTION] or 1
            message = f"{output.name}을 확정 설계(design/approved.md)로 복사했습니다."
        else:
            state["is_result_approved"] = True
            state["state"] = STATE_REVIEWING
            message = f"결과물 {output.stem}을 승인했습니다. 대상 저장소에 커밋할 수 있습니다."
        save_state(folder, state)
    return [message, describe_next_step(folder)]


def backtrack(folder):
    """되돌림 보고서 초안을 만들고 다음 진행의 결정을 기다린다. 판단하는 절은 개발자가 채운다.

    반환값: 보고서 경로와 안내 줄들.
    """
    folder = Path(folder)
    with CycleLock(folder):
        state = load_state(folder)
        task = state["task"]
        if task not in (TASK_DESIGN, TASK_EXECUTION) or state["state"] in FINISHED_STATES:
            raise CycleError("설계 작업이나 실행 작업 중에만 되돌립니다.")
        reports_folder = folder / "backtrack"
        reports_folder.mkdir(exist_ok=True)
        number = len(list(reports_folder.glob("*.md"))) + 1
        report = reports_folder / f"{number}.md"
        if task == TASK_DESIGN:
            case, target = "설계 작업에서 피드백 상한을 넘음", "요구사항 재검토"
            choices = "브리프 보완 / 요구사항 나누기 / 같은 브리프로 방향을 정해 다시 / 사이클 중지"
            state["next_round_tasks"] = [TASK_DESIGN]
        else:
            case = "실행 중 설계 문제를 발견함"
            target = "설계 재진입"
            choices = "설계 수정 / 같은 설계로 실행만 다시 / 요구사항 재검토로 더 되돌림 / 사이클 중지"
            state["next_round_tasks"] = [TASK_DESIGN, TASK_EXECUTION]
        report.write_text(render_backtrack_report(folder, state, number, case, target, choices))
        append_history(folder, state, "되돌림", ACTOR_DEVELOPER, f"{target}: {in_cycle(folder, report)}")
        state["backtrack_from"] = task
        state["is_result_approved"] = False
        state["state"] = STATE_WAITING_REPLY
        save_state(folder, state)
    return [
        f"되돌림 보고서 초안: {relative(folder, report)}",
        "\"해결되지 않은 문제\", \"입력에 대한 판단\", \"권하는 선택\"을 채우고, 보고서를 보여 주며 다음 진행을 묻습니다.",
        f"선택지: {choices}",
        "정해진 쪽의 에이전트를 부르면 그 작업의 다음 회차가 시작됩니다. 사이클 중지는 `./cycle stop`으로 합니다.",
    ]


def render_backtrack_report(folder, state, number, case, target, choices):
    task, round_number = state["task"], state["rounds"][state["task"]]
    rows = []
    for version in range(1, state["version"] + 1):
        output = version_path(folder, task, round_number, version)
        feedback = feedback_path(folder, task, round_number, version)
        feedback_text = first_line(feedback.read_text()) if feedback.exists() else "(피드백 없음)"
        rows.append(f"| v{version} | {relative(folder, output)} | {feedback_text.replace('|', '/')} |")
    return (
        f"# 되돌림 {number}\n\n"
        f"## 멈춘 곳\n"
        f"- 작업: {task}, {round_number}회차, 마지막 버전 v{state['version']}\n"
        f"- 경우: {case}\n"
        f"- 되돌아갈 곳: {target}\n"
        f"- 피드백: {state['feedback']}번\n\n"
        f"## 시도한 것\n"
        f"| 버전 | 산출물 | 받은 피드백 |\n|---|---|---|\n" + "\n".join(rows) + "\n\n"
        f"## 해결되지 않은 문제\n(개발자가 채움: 여러 버전에 걸쳐 반복된 문제)\n\n"
        f"## 입력에 대한 판단\n(개발자가 채움: 문제의 원인이 브리프나 확정 설계에 있다고 보는 근거)\n\n"
        f"## 권하는 선택\n(개발자가 채움: {choices} 중 하나와 그 이유)\n"
    )


def record_git_command(folder, command, stdout):
    """개발자가 대상 저장소에 git commit, git push, gh pr create를 실행한 직후. 대상 저장소의 git 기록을 보고 이력에 남긴다."""
    folder = Path(folder)
    with CycleLock(folder):
        state = load_state(folder)
        if state["state"] in FINISHED_STATES:
            return
        options = read_options(folder)
        repo = repo_path(folder, options)
        if not (repo / ".git").exists():
            return
        head = git(repo, "rev-parse", "HEAD").stdout.strip()
        if head and head != state["last_commit"] and head != options.get("시작 커밋"):
            subject = git(repo, "log", "-1", "--format=%s").stdout.strip()
            append_history(folder, state, "커밋", ACTOR_DEVELOPER, f"{head[:7]} {subject}")
            state["last_commit"] = head
        if re.search(r"\bpush\b", command) and is_pushed(repo):
            append_history(folder, state, "push", ACTOR_DEVELOPER, options.get("브랜치", ""))
        pr_url = PR_URL_PATTERN.search(stdout or "") if re.search(r"\bgh\s+pr\s+create\b", command) else None
        if pr_url:
            append_history(folder, state, "PR", ACTOR_DEVELOPER, pr_url.group(0))
        save_state(folder, state)


def is_pushed(repo):
    """지금 브랜치의 HEAD가 원격 추적 브랜치에 있다."""
    upstream = git(repo, "rev-parse", "--verify", "--quiet", "@{u}").stdout.strip()
    return bool(upstream) and upstream == git(repo, "rev-parse", "HEAD").stdout.strip()


def is_commit_allowed(folder):
    return load_state(folder)["is_result_approved"]


def create_pr(folder, title=None):
    """확정 설계의 목표와 완료 기준, 마지막 검사 결과로 PR 본문을 만들어 gh pr create를 실행한다."""
    folder = Path(folder)
    harness_name = read_harness_name(folder)
    options = read_options(folder)
    repo = repo_path(folder, options)
    if shutil.which("gh") is None:
        raise CycleError("gh 명령이 없어 PR을 만들 수 없습니다. PR은 GitHub에서 만들고, 사이클은 `./cycle finish`로 마칩니다.")
    if not is_pushed(repo):
        raise CycleError("브랜치를 push한 뒤에 PR을 만듭니다.")
    approved = (folder / "design" / "approved.md").read_text()
    title = title or git(repo, "log", "-1", "--format=%s").stdout.strip()
    body = (
        f"## 목표\n\n{read_section(approved, GOAL_SECTION) or '-'}\n\n"
        f"## 완료 기준\n\n{read_section(approved, CRITERIA_SECTION) or '-'}\n\n"
        f"## 검사 결과\n\n{describe_last_check(folder)}\n\n"
        f"개발자 {harness_name} 하네스의 작업 사이클 `{folder.name}`에서 만들었습니다.\n"
    )
    completed = subprocess.run(
        ["gh", "pr", "create", "--head", options.get("브랜치", ""), "--title", title, "--body", body],
        cwd=repo, capture_output=True, text=True,
    )
    if completed.returncode != 0:
        raise CycleError(f"PR을 만들지 못했습니다: {completed.stderr.strip()}")
    url = PR_URL_PATTERN.search(completed.stdout)
    with CycleLock(folder):
        state = load_state(folder)
        append_history(folder, state, "PR", ACTOR_DEVELOPER, url.group(0) if url else completed.stdout.strip())
        save_state(folder, state)
    return [f"PR을 만들었습니다: {url.group(0) if url else completed.stdout.strip()}"] + finish(folder)


def describe_last_check(folder):
    logs = sorted((Path(folder) / "results").glob("*.check.log"), key=lambda path: path.stat().st_mtime)
    if not logs:
        return "검사 명령을 실행한 기록이 없습니다."
    header = logs[-1].read_text().splitlines()[:2]
    return "\n".join(f"- {line.lstrip('$ ')}" for line in header)


def read_harness_name(folder):
    config = Path(folder).parent.parent / "harness.local.json"
    try:
        return json.loads(config.read_text()).get("name") or ""
    except (OSError, json.JSONDecodeError):
        return ""


def finish(folder, force=False):
    """사이클을 완료한다. 결과(PR, push, 커밋, 변경 없음)는 이력과 대상 저장소의 커밋으로 정한다."""
    folder = Path(folder)
    with CycleLock(folder):
        state = load_state(folder)
        if state["state"] in FINISHED_STATES:
            raise CycleError(f"이미 {state['state']}된 사이클입니다.")
        if not state["is_result_approved"] and not force:
            raise CycleError("결과물을 승인하기 전입니다. 승인하거나(`./cycle approve`), 그만두려면 `./cycle stop`을 씁니다.")
        options = read_options(folder)
        repo = repo_path(folder, options)
        if (repo / ".git").exists() and git(repo, "status", "--porcelain").stdout.strip() and not force:
            raise CycleError("대상 저장소에 커밋하지 않은 변경이 있습니다. 커밋하거나, 변경 없이 끝내려면 --force를 줍니다.")
        actions = re.findall(r"^\| [^|]+ \| [^|]+ \| [^|]+ \| (커밋|push|PR) \|", (folder / RECORD_FILE).read_text(), re.M)
        outcome = next((action for action in ("PR", "push", "커밋") if action in actions), "변경 없음")
        state["state"] = STATE_DONE
        append_history(folder, state, "완료", ACTOR_DEVELOPER, outcome)
        save_state(folder, state)
    return [f"사이클을 마쳤습니다. 결과: {outcome}"]


def stop(folder, decision_content):
    """./cycle stop의 기록. 진행을 중지로 바꾸고 이력을 남긴다."""
    with CycleLock(folder):
        state = load_state(folder)
        state["state"] = STATE_STOPPED
        append_history(folder, state, "중지", ACTOR_CYCLE_COMMAND, decision_content)
        save_state(folder, state)


# ---------- 다음 할 일 ----------

def describe_next_step(folder):
    """현재 위치에서 개발자가 할 일 한 줄. 개발자는 record.md를 읽지 않고 이것으로 다음 일을 정한다."""
    folder = Path(folder)
    state = load_state(folder)
    options = read_options(folder)
    task, stage, status = state["task"], state["stage"], state["state"]
    review_mode = options.get("설계 검토" if task == TASK_DESIGN else "결과 검토", "반자동")
    if task == TASK_DESIGN:
        counts = f", 피드백 {state['feedback']}/{FEEDBACK_LIMIT}"
    else:
        counts = f", 피드백 {state['feedback']}번(상한 없음)"
    if status in FINISHED_STATES:
        return f"다음 할 일: 없음. 사이클이 {status}되었습니다."
    if status == STATE_PREPARING:
        missing = missing_preparation(options)
        requirement_missing = "(주지 않음" in (folder / BRIEF_FILE).read_text()
        needs = (["요구사항(초안을 써서 확인받음)"] if requirement_missing else []) + missing
        if needs:
            return f"다음 할 일: 준비. 정할 것: {', '.join(needs)}. 정한 값은 `./cycle prepare {folder.name} …`로 넘깁니다."
        return "다음 할 일: design-agent를 부릅니다. 지시문에는 경로를 쓰지 않습니다(훅이 넣어 줌)."
    if state["backtrack_from"] is not None:
        return "다음 할 일: 되돌림 보고서를 보여 주고, 다음 진행이 정해질 때까지 기다립니다."
    if status == STATE_WRITING:
        agent = "design-agent" if task == TASK_DESIGN else "execution-agent"
        return f"다음 할 일: {agent}에게 {stage if stage != NONE else task}을 맡깁니다(이미 맡겼으면 끝나기를 기다림)."
    if task == TASK_EXECUTION and stage == STAGE_PLANNING:
        return "다음 할 일: execution-agent에게 구현을 맡깁니다. 지시문은 비워도 됩니다."
    if state["is_result_approved"]:
        return (
            "다음 할 일: commit-message 스킬로 대상 저장소에 커밋하고, `git -C <저장소> push -u origin <브랜치>`, "
            f"`./cycle pr {folder.name}` 순서로 진행합니다. push와 PR은 Claude Code의 권한 확인을 거칩니다. "
            f"거절되면 `./cycle finish {folder.name}`로 마칩니다. 변경이 없으면 바로 finish합니다."
        )
    output = current_output_path(folder, state)
    target = relative(folder, output) if output else "-"
    return (
        f"다음 할 일: {target} 검토({task} 검토 {review_mode}{counts}). 고칠 점이 있으면 같은 에이전트를 "
        f"피드백만 적어 다시 부르고, 승인하면 `./cycle approve {folder.name}`, 더 나아갈 수 없으면 `./cycle backtrack {folder.name}`."
    )
