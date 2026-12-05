#!/usr/bin/env python3
"""작업 사이클 훅.

하는 일
    개발자가 사이클을 진행하는 동안, 그 사이클의 activity.log에 활동(Claude Code의 시작과 끝, 턴의 시작과 끝,
    도구 호출, 에이전트 시작과 끝)을 남긴다. ./cycle status는 이 기록을 읽어 보여 준다. 사이클이 중지되면 그 대화의
    도구 실행을 막아 멈추게 한다. 사이클을 진행하지 않는 대화에서는 아무것도 하지 않는다.

    대화는 Claude Code 창 하나에서 이어지는 대화다. Claude Code는 이것을 session이라 부르고 session_id로 구분한다.

    사이클 기록(record.md의 현재 위치와 이력)도 여기서 쓴다. 개발자(LLM)는 record.md를 쓰지 않는다.
    사이클 기록을 바꾸는 규칙은 같은 폴더의 cycle_state.py에 있다. 훅이 하는 일은 아래와 같다.
    - 개발자가 설계 에이전트나 실행 에이전트를 부르기 직전: 맡길 일의 작업, 작업 단계, 회차, 버전을 정해 기록한다.
      같은 일을 다시 맡기면 피드백으로 세고 지시문을 피드백 파일로 남긴다. 설계 작업의 피드백 상한을 넘으면 막고 되돌리라고 알린다.
    - 에이전트가 시작할 때: 읽을 파일과 쓸 파일의 경로를 에이전트에게 넣어 준다. 개발자는 지시문에 경로를 쓰지 않는다.
    - 에이전트가 돌아온 직후: 진행을 검토 중으로 바꾼다. 구현이면 결과물 패치를 저장하고 검사 명령을 실행해
      그 결과와 다음 할 일을 개발자에게 넘긴다.
    - 개발자가 턴을 마칠 때: 검토 중이던 산출물이 있으면 응답을 기다린다고 적는다.
    - 응답을 기다리는 동안 새 메시지가 들어올 때: 다시 검토 중으로 바꾼다.
    - 개발자가 대상 저장소에 git commit, git push, gh pr create를 실행한 직후: 대상 저장소의 git 기록을 보고 이력에 남긴다.
      결과물을 승인하기 전의 커밋은 막는다.
    - Claude Code가 열릴 때와 --here로 사이클을 맡을 때: 지금 위치와 다음 할 일을 개발자에게 알린다.

언제 실행되나
    .claude/settings.json에 등록되어 있어, Claude Code가 아래 때마다 이 스크립트를 실행한다.
    - Claude Code가 열릴 때(SessionStart), 닫힐 때(SessionEnd): 그 시작과 끝을 기록한다.
    - 새 메시지가 들어올 때(UserPromptSubmit): 아래 "경우 2"의 연결을 풀고, 턴의 시작을 기록한다.
    - 도구를 실행하기 직전(PreToolUse): 사이클이 중지되었으면 막고, 아니면 도구 호출을 기록한다.
    - Bash와 Agent 도구를 실행한 직후(PostToolUse): 아래 "경우 2"의 연결을 만들고, git 명령과 에이전트의 결과를 기록한다.
    - 서브에이전트가 시작하고 끝날 때(SubagentStart, SubagentStop): 실행 중인 에이전트를 기록한다.
    - 개발자가 답을 마쳤을 때(Stop), API 오류로 턴이 끝났을 때(StopFailure): 턴의 끝을 기록한다.
    - 권한 확인이나 입력을 기다린다는 알림이 뜰 때(Notification): 권한 확인이나 입력을 기다린다고 기록한다.

지금 하는 일과 보고
    모델이 이미 쓰는 글을 받아 적어, 토큰을 더 쓰지 않고 진행을 보여 준다.
    - 도구 설명: Bash와 Agent 도구를 부를 때 모델이 쓰는 description. 도구 호출 기록의 description에 남긴다.
    - 보고: 개발자가 턴을 마칠 때(Stop)와 에이전트가 끝날 때(SubagentStop)의 마지막 메시지(last_assistant_message).
      turn_end, agent_stop 기록의 report에 남긴다. 에이전트가 SubagentHandback 도구로 결과를 돌려주는 경우에는
      그 도구의 message를 report 기록으로 남긴다.

사이클 상태를 아는 법
    모델이 생각하거나 긴 글을 만드는 동안에는 훅이 실행되지 않아, 기록이 몇 분씩 없을 수 있다.
    그래서 기록 사이의 시간으로 판단하지 않고, 마지막 기록이 무엇인지로 판단한다.
    턴의 시작이나 도구 호출 뒤에 기록이 없으면 일하는 중이고, 턴의 끝 뒤에 없으면 응답을 기다리는 중이다.
    기록마다 Claude Code 프로세스의 ID(pid)를 함께 남긴다. Claude Code 끝 기록 없이 그 프로세스가 사라졌으면
    끊김이다. SIGTERM, SIGINT, SIGHUP으로 끝나면 SessionEnd가 실행되고, SIGKILL로 끝나면 실행되지 않는다.

activity.log가 커지면
    logrotate처럼 돌린다. MAX_LOG_BYTES를 넘으면 activity.log → activity.log.1 → .2 → .3으로 밀고,
    가장 오래된 것은 지운다. 새 activity.log의 맨 앞에는 아직 끝나지 않은 에이전트의 시작 기록을 옮겨 적어,
    activity.log 하나만 읽어도 실행 중인 에이전트를 알 수 있게 한다.

이 대화가 어느 사이클을 진행하는지 아는 법
    사이클을 시작한 방법에 따라 두 경우가 있다.

    경우 1. 터미널에서 ./cycle start <이름> 또는 ./cycle resume <이름>을 실행했다.
        ./cycle이 Claude Code를 새로 열면서 환경 변수 CYCLE_NAME=<사이클 폴더 이름>과 CYCLE_HARNESS=<하네스 경로>를 넘긴다.
        이 Claude Code에서 실행되는 훅은 모두 이 값을 받으므로, CYCLE_NAME이 곧 사이클 폴더 이름이다(cycles/<시작 시각>_<이름>).
        환경 변수는 자식 프로세스에 그대로 전해진다. 그래서 이 Claude Code에서 다른 하네스의 Claude Code를 띄우면
        그쪽도 CYCLE_NAME을 받는다. CYCLE_HARNESS가 이 훅의 하네스와 다르면 CYCLE_NAME을 무시해,
        다른 하네스의 같은 이름 사이클에 기록하지 않는다. CYCLE_HARNESS가 없으면 이 하네스의 사이클로 본다.

    경우 2. 이미 열려 있는 Claude Code의 대화에서 사이클을 시작했다.
        개발자가 cycle-control 스킬에 따라 ./cycle start <이름> --here를 실행한다(이어 갈 때는 resume).
        --here는 Claude Code를 새로 열지 않으므로 이 대화에는 CYCLE_NAME이 없다.
        그래서 그 명령이 끝난 직후 이 스크립트가 이 대화의 ID(session_id)를 그 사이클 폴더의 session 파일에 적어 둔다.
        이후로는 이 대화의 ID가 적힌 사이클을 찾는다.
        사이클이 끝나거나 중지된 뒤 새 메시지가 들어오면 session 파일을 지운다.
        그러면 이 대화는 사이클과 상관없는 보통 대화로 돌아간다.
"""

import datetime
import fcntl
import json
import os
import re
import sys
from pathlib import Path

import cycle_state

# activity.log에 남기는 도구 호출 요약(명령, 파일 경로)과 도구 설명, 보고의 최대 길이
TARGET_MAX_LENGTH = 100
DESCRIPTION_MAX_LENGTH = 100
REPORT_MAX_LENGTH = 300

# 에이전트가 일을 마치고 결과를 돌려줄 때 쓰는 도구. 입력의 message가 에이전트의 보고다.
HANDBACK_TOOL = "SubagentHandback"

# activity.log를 돌리는 크기와 남기는 옛 파일 수. 기록 한 줄은 300바이트 안팎이다.
MAX_LOG_BYTES = 1024 * 1024
ROTATED_LOG_COUNT = 3

# 사이클이 중지되어도 막지 않는 도구.
# SubagentHandback은 서브에이전트가 일을 마치고 결과를 돌려줄 때 쓰는 도구다.
# 이것까지 막으면 서브에이전트가 끝나지 못하고 같은 시도를 되풀이한다.
ALWAYS_ALLOWED_TOOLS = ("SubagentHandback",)

FINISHED_STATES = cycle_state.FINISHED_STATES

# 서브에이전트를 부르는 도구. Claude Code 버전에 따라 이름이 다르다.
AGENT_TOOLS = ("Agent", "Task")

# 상태를 기록하는 git 명령. 대상 저장소(workspace/)에 실행할 때만 본다.
# 명령이 시작하는 자리: 맨 앞, 줄의 처음, ; & | ( 뒤, 따옴표나 $( 의 바로 안.
# 파일 내용이나 문장 속의 "git … commit"은 명령으로 보지 않는다.
COMMAND_START = r"(?:^|[;&|(\n'\"`])\s*"
GIT_COMMIT_COMMAND = re.compile(COMMAND_START + r"git\b[^\n|;&]*\scommit\b")
GIT_STATE_COMMAND = re.compile(COMMAND_START + r"(?:git\b[^\n|;&]*\s(?:commit|push)\b|gh\s+pr\s+create\b)")
# heredoc(<<EOF … EOF)의 본문. 명령이 아니라 파일에 쓰는 글이다.
HEREDOC_BODY = re.compile(r"(<<-?\s*(['\"]?)(\w+)\2[^\n]*\n).*?^[ \t]*\3[ \t]*$", re.M | re.S)

# Claude Code 훅 이벤트와 activity.log에 남기는 이름. PreToolUse(event: tool)는 main()에서 따로 처리한다.
EVENT_NAMES = {
    "SessionStart": "session_start",
    "SessionEnd": "session_end",
    "UserPromptSubmit": "turn_start",
    "Stop": "turn_end",
    "StopFailure": "turn_error",
    "Notification": "notification",
    "SubagentStart": "agent_start",
    "SubagentStop": "agent_stop",
}

# 이벤트의 종류를 알려 주는 훅 입력 필드. 있으면 activity.log의 detail에 남긴다.
# SessionStart의 source(startup, resume…), SessionEnd의 reason(other, clear…), Notification의 notification_type
DETAIL_FIELDS = ("source", "reason", "notification_type")

# "경우 2"의 연결을 만드는 명령: ./cycle start <이름> --here, ./cycle resume <이름> --here
# 명령의 첫 줄이 ./cycle로 시작할 때만 인정한다. 앞에 "cd <경로> &&"는 붙어 있어도 된다.
# 다른 명령 안에 이 글이 들어 있는 경우(예: 문서를 고치는 명령에 든 사용 예시)는 연결하지 않는다.
HERE_COMMAND = re.compile(r"^\s*(?:cd\s+\S+\s*&&\s*)?\./cycle\s+(?:start|resume)\s+([A-Za-z0-9_-]+)(?:\s[^\n]*)?\s--here\b")
# 사이클 폴더 이름 "<시작 시각>_<이름>". ./cycle의 FOLDER_NAME_PATTERN과 같다.
FOLDER_NAME_PATTERN = re.compile(r"^\d{4}-\d{2}-\d{2}-\d{4}_(.+)$")

# 대화창에 입력한 것이 아닌데 UserPromptSubmit으로 들어오는 메시지의 시작 부분.
# 서브에이전트의 결과 보고, 백그라운드 task 알림이 이렇게 들어온다. 이것으로는 연결을 풀지 않는다.
SYSTEM_PROMPT_PREFIXES = ("<agent-message", "<task-notification")


def summarize(tool, tool_input, harness):
    """status에 보여 줄 도구 호출 한 줄 요약."""
    if not isinstance(tool_input, dict):
        return ""
    if tool == "Bash":
        return tool_input.get("command", "").splitlines()[0] if tool_input.get("command") else ""
    if "file_path" in tool_input:
        path = Path(tool_input["file_path"])
        try:
            return str(path.relative_to(harness))
        except ValueError:
            return str(path)
    if tool == "Agent":
        return f"{tool_input.get('subagent_type', '')}: {tool_input.get('description', '')}"
    if tool == "Skill":
        return tool_input.get("skill", "")
    if tool == "AskUserQuestion":
        questions = tool_input.get("questions") or [{}]
        return questions[0].get("question", "")
    for key in ("pattern", "query", "url", "message"):
        if key in tool_input:
            return str(tool_input[key])
    return ""


def one_line(text, max_length):
    """여러 줄 글을 공백 하나로 이어 한 줄로 만들고 max_length에서 자른다."""
    if not isinstance(text, str):
        return None
    joined = " ".join(text.split())
    return joined[:max_length] or None


def read_cycle_state(folder):
    record = folder / "record.md"
    if not record.exists():
        return None
    match = re.search(r"## 현재 위치\n- .*(?:진행|상태): ([^\n/]+)", record.read_text())
    return match.group(1).strip() if match else None


def bound_cycles(cycles, session_id):
    """"경우 2"로 이 대화와 연결된 사이클 폴더 목록. 가장 최근에 연결한 것이 맨 앞이다."""
    if not session_id or not cycles.is_dir():
        return []
    bound = [f for f in cycles.glob("*/session") if f.read_text().strip() == session_id]
    return [f.parent for f in sorted(bound, key=lambda f: f.stat().st_mtime, reverse=True)]


def cycle_name_from_env(harness):
    """"경우 1"의 사이클 이름. CYCLE_HARNESS가 다른 하네스를 가리키면 None."""
    owner = os.environ.get("CYCLE_HARNESS")
    if owner and Path(owner).resolve() != harness:
        return None
    return os.environ.get("CYCLE_NAME") or None


def current_cycle(cycles, session_id):
    """이 대화가 진행 중인 사이클 폴더. "경우 1"(CYCLE_NAME)을 먼저 보고, 없으면 "경우 2"(session 파일)를 본다. 없으면 None."""
    name = cycle_name_from_env(cycles.parent)
    if name:
        folder = cycles / name
        return folder if folder.is_dir() else None
    bound = bound_cycles(cycles, session_id)
    return bound[0] if bound else None


def claude_pid():
    """이 훅을 실행한 Claude Code 프로세스의 ID."""
    # CLAUDE_PID는 공식 문서에 없지만 Claude Code가 훅에 넘기는 환경 변수다(2.1.335에서 확인).
    # 없으면 부모 프로세스를 쓴다. 훅은 Claude Code가 직접 실행한다.
    return int(os.environ.get("CLAUDE_PID") or os.getppid())


def running_agent_entries(log_path):
    """log_path에서 시작 기록은 있고 끝 기록은 없는 에이전트의 시작 기록."""
    running = {}
    for line in log_path.read_text().splitlines():
        try:
            entry = json.loads(line)
        except json.JSONDecodeError:
            continue
        if entry.get("event") == "agent_start":
            running[entry.get("agent_id")] = entry
        elif entry.get("event") == "agent_stop":
            running.pop(entry.get("agent_id"), None)
    return list(running.values())


def rotated_log_path(log_path, number):
    return log_path.with_name(f"{log_path.name}.{number}")


def rotate_if_full(log_path):
    """log_path가 MAX_LOG_BYTES 이상이면 .1, .2, …로 밀고, 실행 중인 에이전트의 시작 기록을 새 파일에 옮긴다."""
    if not log_path.exists() or log_path.stat().st_size < MAX_LOG_BYTES:
        return
    carried_entries = running_agent_entries(log_path)
    for number in range(ROTATED_LOG_COUNT, 0, -1):
        source = log_path if number == 1 else rotated_log_path(log_path, number - 1)
        if source.exists():
            source.replace(rotated_log_path(log_path, number))
    with open(log_path, "a") as log_file:
        for entry in carried_entries:
            log_file.write(json.dumps(entry, ensure_ascii=False) + "\n")


def log(folder, data, **fields):
    entry = {
        "time": datetime.datetime.now().isoformat(timespec="seconds"),
        "session_id": data.get("session_id"),
        "pid": claude_pid(),
        "agent_id": data.get("agent_id"),
        "agent": data.get("agent_type") or "개발자",
        **{key: value for key, value in fields.items() if value is not None},
    }
    log_path = folder / "activity.log"
    # 개발자와 여러 에이전트의 훅이 동시에 실행된다. 돌리기와 쓰기가 섞이지 않게 잠근다. 잠금은 파일을 닫으면 풀린다.
    with open(folder / "activity.lock", "a") as lock_file:
        fcntl.flock(lock_file, fcntl.LOCK_EX)
        rotate_if_full(log_path)
        with open(log_path, "a") as log_file:
            log_file.write(json.dumps(entry, ensure_ascii=False) + "\n")


def find_cycle_folder(cycles, given):
    """명령에 쓴 사이클의 폴더. ./cycle의 resolve_cycle()과 같은 규칙: 폴더 이름이면 그대로, 짧은 이름이면 가장 최근 것."""
    if (cycles / given).is_dir():
        return cycles / given
    matching = sorted(
        folder for folder in cycles.glob(f"*_{given}")
        if (match := FOLDER_NAME_PATTERN.match(folder.name)) and match.group(1) == given
    )
    return matching[-1] if matching else None


def bind_if_here_command(cycles, data):
    """방금 실행한 Bash 명령이 --here 명령이면, 이 대화의 ID를 그 사이클의 session 파일에 적는다("경우 2"의 연결).

    반환값: 연결한 사이클 폴더. 연결하지 않았으면 None.
    """
    command = (data.get("tool_input") or {}).get("command", "")
    match = HERE_COMMAND.match(command.split("\n", 1)[0])
    if not match:
        return None
    folder = find_cycle_folder(cycles, match.group(1))
    if folder is not None and read_cycle_state(folder) not in FINISHED_STATES:
        (folder / "session").write_text(data["session_id"] + "\n")
        return folder
    return None


def release_finished(cycles, data):
    """새 메시지가 들어왔을 때, 이 대화와 연결된 사이클 중 끝났거나 중지된 것의 session 파일을 지운다."""
    if cycle_name_from_env(cycles.parent) or not is_typed_prompt(data):
        return
    for folder in bound_cycles(cycles, data.get("session_id")):
        if read_cycle_state(folder) in FINISHED_STATES:
            (folder / "session").unlink()


def is_typed_prompt(data):
    """대화창에 입력한 메시지다. 서브에이전트의 결과 보고나 백그라운드 task 알림이 아니다."""
    return not str(data.get("prompt", "")).startswith(SYSTEM_PROMPT_PREFIXES)


def emit(event, **fields):
    """훅의 결과를 Claude Code에 돌려준다. additionalContext는 모델이 읽는다."""
    print(json.dumps({"hookSpecificOutput": {"hookEventName": event, **fields}}, ensure_ascii=False))


def deny(reason):
    """도구 호출을 막는다. 모델은 reason을 읽는다."""
    emit("PreToolUse", permissionDecision="deny", permissionDecisionReason=reason)


def targets_workspace(command):
    return "workspace/" in command


def without_heredoc_bodies(command):
    """heredoc의 본문을 뺀 명령. 본문에 쓴 글이 git 명령으로 읽히지 않게 한다."""
    return HEREDOC_BODY.sub(r"\1", command)


def check_tool_use(folder, data, tool, tool_input):
    """도구를 실행하기 직전의 기록. 막아야 하면 그 이유, 아니면 None."""
    if tool in AGENT_TOOLS and tool_input.get("subagent_type") in cycle_state.AGENT_TASKS:
        try:
            cycle_state.start_agent(folder, tool_input["subagent_type"], tool_input.get("prompt", ""))
        except cycle_state.CycleError as error:
            return str(error)
    if tool == "Bash":
        command = without_heredoc_bodies(tool_input.get("command", ""))
        if GIT_COMMIT_COMMAND.search(command) and targets_workspace(command) and not cycle_state.is_commit_allowed(folder):
            return f"결과물을 승인하기 전에는 대상 저장소에 커밋하지 않습니다. 승인했으면 `./cycle approve {folder.name}`를 먼저 실행합니다."
    return None


def record_tool_result(folder, data, tool, tool_input):
    """도구를 실행한 직후의 기록. 개발자에게 넘길 글이 있으면 돌려준다."""
    if tool in AGENT_TOOLS and tool_input.get("subagent_type") in cycle_state.AGENT_TASKS:
        response = data.get("tool_response") if isinstance(data.get("tool_response"), dict) else {}
        return cycle_state.finish_agent(folder, tool_input["subagent_type"], response.get("status") == "completed")
    if tool == "Bash":
        command = without_heredoc_bodies(tool_input.get("command", ""))
        if GIT_STATE_COMMAND.search(command) and targets_workspace(command):
            response = data.get("tool_response") if isinstance(data.get("tool_response"), dict) else {}
            cycle_state.record_git_command(folder, command, response.get("stdout", ""))
    return None


def main():
    harness = Path(os.environ.get("CLAUDE_PROJECT_DIR", ".")).resolve()
    cycles = harness / "cycles"
    data = json.load(sys.stdin)
    event = data.get("hook_event_name")
    tool = data.get("tool_name", "")
    tool_input = data.get("tool_input") if isinstance(data.get("tool_input"), dict) else {}

    if event == "UserPromptSubmit":
        release_finished(cycles, data)
    elif event == "PostToolUse" and tool == "Bash":
        bound = bind_if_here_command(cycles, data)
        if bound is not None:
            emit("PostToolUse", additionalContext=cycle_state.describe_next_step(bound))
            return 0

    folder = current_cycle(cycles, data.get("session_id"))
    if folder is None:
        return 0

    if event == "PreToolUse":
        if tool not in ALWAYS_ALLOWED_TOOLS and read_cycle_state(folder) == "중지":
            log(folder, data, event="blocked", tool=tool)
            print(
                f"사이클 {folder.name}은 중지되었습니다. 도구를 더 실행하지 말고, 하던 일을 멈추고 끝내세요.",
                file=sys.stderr,
            )
            return 2
        if tool == HANDBACK_TOOL:
            log(folder, data, event="report", report=one_line(tool_input.get("message"), REPORT_MAX_LENGTH))
            return 0
        reason = check_tool_use(folder, data, tool, tool_input)
        if reason is not None:
            log(folder, data, event="blocked", tool=tool)
            deny(reason)
            return 0
        target = summarize(tool, tool_input, harness)
        description = one_line(tool_input.get("description"), DESCRIPTION_MAX_LENGTH)
        log(folder, data, event="tool", tool=tool, target=target[:TARGET_MAX_LENGTH], description=description)
        return 0
    if event == "PostToolUse":
        context = record_tool_result(folder, data, tool, tool_input)
        if context:
            emit("PostToolUse", additionalContext=context)
        return 0

    if event in EVENT_NAMES:
        detail = next((data[field] for field in DETAIL_FIELDS if data.get(field)), None)
        report = one_line(data.get("last_assistant_message"), REPORT_MAX_LENGTH)
        log(folder, data, event=EVENT_NAMES[event], detail=detail, report=report)
    if event == "UserPromptSubmit" and is_typed_prompt(data):
        cycle_state.receive_reply(folder)
    elif event == "Stop":
        cycle_state.end_turn(folder)
    elif event == "SessionStart":
        emit("SessionStart", additionalContext=cycle_state.describe_next_step(folder))
    elif event == "SubagentStart" and data.get("agent_type") in cycle_state.AGENT_TASKS:
        emit("SubagentStart", additionalContext=cycle_state.agent_context(folder, data["agent_type"]))
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as error:  # 훅 오류로 개발자의 일을 막지 않는다
        print(f"cycle-activity 훅 오류: {error}", file=sys.stderr)
        sys.exit(0)
