# Anthropic's Official Material on Orchestrating Claude / Claude Code with Multiple Agents

Research date: 2026-12-02. Every source below is Anthropic-published (anthropic.com, claude.com, code.claude.com, resources.anthropic.com) unless it is marked as secondary. Labels used throughout:
- **[MEASURED]**: a number Anthropic reports from its own experiment or telemetry.
- **[CUSTOMER CLAIM]**: a number a customer reports in an Anthropic-published case study. These are vendor-published and not independently verified.
- **[SELF-REPORT]**: survey or interview data.
- **[RECOMMENDATION]**: guidance or opinion.
- **[DOCS]**: product documentation. Docs pages are living documents, read as of Dec 2026, and are not dated.

---

## Q1. What did "How we built our multi-agent research system" report?

### Takeaway
This June 2025 post is Anthropic's canonical orchestrator-worker case: an Opus 4 lead with Sonnet 4 subagents beat a single Opus 4 agent by 90.2% on an internal research eval. It also used roughly 15x the tokens of chat. Anthropic says the pattern fits breadth-first, parallelizable work and fits most coding less well. The model versions are now old, but later posts still build on the lessons.

### Cited Findings
- Published June 13, 2025. Architecture: a lead agent ("LeadResearcher") plans and spawns subagents that search in parallel, each with its own search loop. They return findings to the lead, which synthesizes them and decides whether more research is needed. A separate CitationAgent places citations in the final report. The lead saves its plan to memory because context beyond 200,000 tokens is truncated. — [Anthropic Engineering, "How we built our multi-agent research system"](https://www.anthropic.com/engineering/multi-agent-research-system)
- [MEASURED] The multi-agent system (Claude Opus 4 lead, Claude Sonnet 4 subagents) "outperformed single-agent Claude Opus 4 by 90.2%" on Anthropic's internal research eval. — [same](https://www.anthropic.com/engineering/multi-agent-research-system)
- [MEASURED] Agents use about **4x** the tokens of chat interactions, and multi-agent systems about **15x**. — [same](https://www.anthropic.com/engineering/multi-agent-research-system)
- [MEASURED] On BrowseComp, token usage alone explained **80%** of performance variance. Token usage, number of tool calls and model choice together explained **95%**. — [same](https://www.anthropic.com/engineering/multi-agent-research-system)
- [MEASURED] Parallelization (the lead spinning up 3–5 subagents at once, each subagent using 3+ tools in parallel) cut research time by **up to 90%** for complex queries. — [same](https://www.anthropic.com/engineering/multi-agent-research-system)
- [MEASURED] A "tool-testing agent" that exercised flawed MCP tools and rewrote their descriptions produced a **40%** decrease in task completion time for future agents using those tools. — [same](https://www.anthropic.com/engineering/multi-agent-research-system)
- [RECOMMENDATION] Good fits are breadth-first queries, heavily parallelizable work, information that exceeds a single context window, and work with many complex tools. Poor fits are domains where all agents must share context or that have many inter-agent dependencies. The post says "most coding tasks involve fewer truly parallelizable tasks than research," and agents are not yet good at real-time coordination. — [same](https://www.anthropic.com/engineering/multi-agent-research-system)
- Observed failure modes:
  - spawning 50 subagents for simple queries
  - searching endlessly for nonexistent sources
  - subagents distracting each other with excessive updates
  - continuing after results were already sufficient
  - overly verbose search queries and wrong tool choices
  - duplicated work, such as several subagents investigating the same thing

  — [same](https://www.anthropic.com/engineering/multi-agent-research-system)
- [RECOMMENDATION] Prompting lessons:
  1. Simulate the agents step by step to build a mental model of them.
  2. Teach the orchestrator to delegate with an objective, output format, tools and sources, and clear task boundaries.
  3. Scale effort to query complexity: simple fact-finding gets 1 agent and 3–10 tool calls, comparisons get 2–4 subagents, and complex research gets more than 10.
  4. Design tools carefully, with distinct purposes and clear descriptions.
  5. Let Claude diagnose failures and improve its own prompts and tool descriptions.
  6. Start with broad queries, then narrow.
  7. Use extended thinking as a planning scratchpad and interleaved thinking after tool results.
  8. Parallelize tool calls.

  Overall the team preferred heuristics over rigid rules. — [same](https://www.anthropic.com/engineering/multi-agent-research-system)
- [RECOMMENDATION] Evaluation:
  - Start small: about 20 realistic queries were enough to reveal large effects.
  - An LLM-as-judge rubric covered factual accuracy, citation accuracy, completeness, source quality and tool efficiency. A single prompt producing a 0.0–1.0 score worked best.
  - Judge end states, not exact paths.
  - Human testing caught issues automation missed, such as a preference for SEO content farms.

  — [same](https://www.anthropic.com/engineering/multi-agent-research-system)
- Production lessons:
  - Errors compound in stateful agents, so the system resumes from checkpoints and retries rather than restarting.
  - Full production tracing is required for debugging.
  - "Rainbow deployments" avoid breaking running agents.
  - Synchronous execution is a bottleneck: the lead waits for the slowest subagent and cannot steer subagents mid-task. Asynchronous execution was a planned improvement.

  — [same](https://www.anthropic.com/engineering/multi-agent-research-system)

### Inferences
- The 15x token multiplier and the "most coding tasks are less parallelizable" caveat are the two most-cited cautions against defaulting to multi-agent coding.
- The 90.2% figure is for research, not software development. It should not be quoted as a coding speedup.
- Later Claude Code features look like responses to the "synchronous bottleneck" limitation: background subagents, agent teams with mailboxes, and dynamic workflows (see Q3).

### Gaps
- The post does not publish absolute dollar costs, the size of the internal eval, or a coding-specific multi-agent benchmark.

---

## Q2. What do Anthropic's posts on long-running agents, harnesses and context engineering say about splitting work across sessions or agents, handoff artifacts and separate evaluators?

### Takeaway
Anthropic's posts converge on several ideas:
- Use simple patterns first: orchestrator-workers and evaluator-optimizer.
- Hand off between sessions through durable artifacts: progress logs, JSON feature lists, git history, specs and CLAUDE.md.
- Use a separate skeptical evaluator, because agents over-praise their own work.
- Treat verification, not generation, as the bottleneck.
- Strip harness scaffolding as models improve.

The best-quantified cost/benefit numbers come from the March 2026 harness post ($9 solo vs $200 with the harness) and the Feb 2026 C compiler post (16 agents, about $20k).

### Cited Findings

**"Building effective agents" (Dec 19, 2024; older but still the foundational taxonomy)**
- Workflows are LLMs "orchestrated through predefined code paths." Agents "dynamically direct their own processes and tool usage." — [Anthropic, "Building effective agents"](https://www.anthropic.com/engineering/building-effective-agents)
- **Orchestrator-workers**: a central LLM "dynamically breaks down tasks, delegates them to worker LLMs, and synthesizes their results." It is for complex tasks whose subtasks cannot be predicted in advance. The named example is "coding products that make complex changes to multiple files each time." — [same](https://www.anthropic.com/engineering/building-effective-agents)
- **Evaluator-optimizer**: one LLM generates and another evaluates and gives feedback in a loop. Use it when clear evaluation criteria exist. **Parallelization** has two forms: sectioning and voting. Examples include multiple prompts reviewing code for vulnerabilities. — [same](https://www.anthropic.com/engineering/building-effective-agents)
- [RECOMMENDATION] Find "the simplest solution possible, and only increasing complexity when needed." Agentic systems trade latency and cost for performance. In the SWE-bench agent work, the team spent more time optimizing tools than the overall prompt. — [same](https://www.anthropic.com/engineering/building-effective-agents)

**"Effective context engineering for AI agents" (Sep 29, 2025)**
- Sub-agent architectures: specialized sub-agents work with clean context windows while a main agent coordinates. Each sub-agent may explore extensively but "returns only a condensed, distilled summary of its work," often 1,000–2,000 tokens. The post calls this a "clear separation of concerns." — [Anthropic Engineering, "Effective context engineering for AI agents"](https://www.anthropic.com/engineering/effective-context-engineering-for-ai-agents)
- [RECOMMENDATION] Match the technique to the task:
  - Compaction suits long back-and-forth conversations.
  - Structured note-taking (for example a NOTES.md file or to-do lists) suits iterative development with milestones.
  - Multi-agent architectures suit "complex research and analysis where parallel exploration pays dividends."

  — [same](https://www.anthropic.com/engineering/effective-context-engineering-for-ai-agents)

**"Building agents with the Claude Agent SDK" (Sep 29, 2025)**
- The Claude Code SDK was renamed the Claude Agent SDK. Its agent loop is "gather context -> take action -> verify work -> repeat."
- Subagents serve two purposes. One is parallelization. The other is context management: each subagent has an isolated context window and returns only relevant information to the orchestrator.
- Verification options are rules, visual feedback and an LLM as judge. The post says the LLM-judge option is "generally not very robust" and adds latency.
- Anthropic says Claude Code "has begun to power almost all of our major agent loops."

— [Claude blog, "Building agents with the Claude Agent SDK"](https://claude.com/blog/building-agents-with-the-claude-agent-sdk)

**"Effective harnesses for long-running agents" (Nov 26, 2025, Justin Young; model Opus 4.5)**
- Two-part harness:
  - An **initializer agent** sets up the environment in the first session. Per the footnote, it differs from later sessions only in its initial prompt.
  - A **coding agent** in each later session makes incremental progress and leaves structured updates.

  — [Anthropic Engineering, "Effective harnesses for long-running agents"](https://www.anthropic.com/engineering/effective-harnesses-for-long-running-agents)
- Handoff artifacts:
  - `init.sh`, which runs the dev server
  - `claude-progress.txt`, a log of what agents have done
  - descriptive git commits, so bad changes can be reverted
  - a JSON feature list with more than 200 features for a claude.ai clone, all initially failing; agents may only flip each feature's `passes` field

  JSON was chosen because the model is less likely to overwrite it than Markdown. — [same](https://www.anthropic.com/engineering/effective-harnesses-for-long-running-agents)
- Failure modes:
  - trying to one-shot the whole app and running out of context mid-feature
  - declaring victory early
  - marking features done without end-to-end testing
  - wasting time working out how to run the app

  Telling Claude to test with browser automation (Puppeteer MCP) "as a human user would" "dramatically improved performance." — [same](https://www.anthropic.com/engineering/effective-harnesses-for-long-running-agents)
- Open question stated by the authors: it is "still unclear whether a single, general-purpose coding agent performs best across contexts." Specialized testing, QA or cleanup agents might do better, but this was untested. — [same](https://www.anthropic.com/engineering/effective-harnesses-for-long-running-agents)

**"Harness design for long-running application development" (Mar 24, 2026, Prithvi Rajasekaran, Labs)**
- Three agents:
  - a **planner** that expands a 1–4 sentence prompt into a full product spec
  - a **generator** that builds the app
  - an **evaluator** that uses Playwright MCP to exercise the running app and grades it against criteria

  The generator-evaluator pairing was inspired by GANs. — [Anthropic Engineering, "Harness design for long-running application development"](https://www.anthropic.com/engineering/harness-design-long-running-apps)
- Why a separate evaluator: when asked to grade their own work, "agents tend to respond by confidently praising the work." Making a standalone evaluator skeptical is "far more tractable" than making a generator self-critical. — [same](https://www.anthropic.com/engineering/harness-design-long-running-apps)
- Sprint contracts: before each sprint, the generator proposes what it will build and how success will be verified. The evaluator reviews the proposal until they agree. Agents communicate through files. — [same](https://www.anthropic.com/engineering/harness-design-long-running-apps)
- Context resets vs compaction: Sonnet 4.5 showed "context anxiety," so full context resets with a structured handoff were essential. Opus 4.5 largely removed that behavior, so resets were dropped in favor of automatic compaction. — [same](https://www.anthropic.com/engineering/harness-design-long-running-apps)
- [MEASURED] Retro game maker on Opus 4.5: a solo run took **20 minutes and $9**. The full harness took **6 hours and $200**, "over 20x more expensive," with far better output. A later run with the updated harness (a DAW) took about **3 h 50 min and $124.70**. — [same](https://www.anthropic.com/engineering/harness-design-long-running-apps)
- With Opus 4.6 the sprint construct was removed. The planner and evaluator were kept, and the evaluator moved to a single pass at the end. The evaluator is "not a fixed yes-or-no decision": it is worth its cost when the task exceeds what the model does reliably alone. [RECOMMENDATION] Every harness component encodes an assumption about what the model can't do, so re-test the harness on each new model. "The space of interesting harness combinations doesn't shrink as models improve. Instead, it moves." — [same](https://www.anthropic.com/engineering/harness-design-long-running-apps)

**"Building a C compiler with a team of parallel Claudes" (Feb 5, 2026, Nicholas Carlini; Opus 4.6)**
- There was **no orchestrator agent**:
  - Each of **16** agents ran `claude --dangerously-skip-permissions -p` in a `while true` loop, in its own Docker container, cloning a shared bare git repo.
  - Agents claimed tasks by writing lock files to `current_tasks/`, and git sync prevented two agents claiming the same one.
  - Agents pulled, merged, pushed and released their locks. Merge conflicts were frequent but Claude resolved them.

  — [Anthropic Engineering, "Building a C compiler with parallel Claudes"](https://www.anthropic.com/engineering/building-c-compiler)
- [MEASURED] About **2,000** Claude Code sessions over **two weeks**, **2 billion input and 140 million output tokens**, "just under **$20,000**" in API cost. The result is a **100,000-line** Rust C compiler that builds Linux 6.9 on x86, ARM and RISC-V. It reports a 99% pass rate on most compiler test suites, including the GCC torture tests. — [same](https://www.anthropic.com/engineering/building-c-compiler)
- Specialized agent roles were used alongside the feature workers: duplicate-code coalescing, compiler performance, generated-code efficiency, a Rust-design critique, and documentation. — [same](https://www.anthropic.com/engineering/building-c-compiler)
- Failure mode: on the Linux kernel, which is one monolithic task, "every agent" hit the same bug and overwrote the others' fixes, so 16 agents did not help. The fix was to use GCC as an oracle: compile most files with GCC and a random subset with Claude's compiler, so agents could work on different bugs. — [same](https://www.anthropic.com/engineering/building-c-compiler)
- [RECOMMENDATION]
  - Invest in a near-perfect verifier and CI.
  - Avoid context pollution: print few lines and use grep-able ERROR lines.
  - Give agents a `--fast` 1–10% sample test mode because they are "time blind."
  - Keep READMEs and progress files for fresh containers.
  - Make work easy to split.

  The limits are real: the compiler still calls GCC for 16-bit real-mode code, has no assembler or linker of its own, and its output is less efficient than GCC at -O0. Carlini warns that "fully autonomous development comes with real risks." — [same](https://www.anthropic.com/engineering/building-c-compiler)

**"Long-running Claude for scientific computing" (Mar 23, 2026, Siddharth Mishra-Sharma)**
- This post contrasts directly with the compiler project. A coupled numerical pipeline used **a single sequential agent** that spawned subagents as needed, "since debugging a coupled pipeline requires tracing the whole chain."
- Artifacts:
  - a plan in CLAUDE.md
  - CHANGELOG.md as long-term memory, including failed approaches
  - a test oracle against the reference C code
  - commits after each unit of work that pass the tests
  - a "Ralph loop" that re-prompts when the agent claims it is done, to counter "agentic laziness"

- Result: sub-percent agreement with CLASS over a few days. The author says it is not production-grade.

— [Anthropic Research, "Long-running Claude for scientific computing"](https://www.anthropic.com/research/long-running-claude)

### Inferences
- Anthropic's posts give a consistent decision rule:
  - Parallel agents pay off when work decomposes into independently verifiable units: many tests, many files, breadth research.
  - Tightly coupled work (one kernel bug, one numerical pipeline) favors a single agent, possibly with helper subagents.
- The handoff pattern across the 2025–2026 posts is file-based: progress logs, JSON or spec files, git history, CLAUDE.md and CHANGELOG. Anthropic does not rely on conversation memory for handoffs.
- The "separate evaluator" lesson (harness post) and the "independent reviewer" lesson (best-practices docs, Q3) are the same principle at different scales.

### Gaps
- No controlled A/B test is published of single-agent vs multi-agent coding quality. The $9 vs $200 comparison is a single anecdotal pair of runs.
- The Nov 2025 post leaves specialized QA or cleanup agents explicitly untested. The Mar 2026 post adds an evaluator but does not isolate its contribution with numbers.

---

## Q3. Which Claude Code features support orchestration, and what does the documentation recommend about when to use them and what they cost?

### Takeaway
As of Dec 2026, Claude Code offers a spectrum of orchestration options:
- subagents in one session (background by default, nestable to 3 levels)
- agent view, background sessions and worktrees for parallel sessions you dispatch yourself
- agent teams: experimental, with a lead, peer teammates, a shared task list and mailboxes; Anthropic cites roughly 7x tokens in plan mode
- dynamic workflows: script-orchestrated runs of dozens to hundreds of subagents
- `/batch`, which splits a change across 5–30 worktree-isolated subagents
- headless `claude -p` and the Agent SDK for CI and loops
- multi-agent Code Review on PRs

The docs repeatedly recommend the lightest option that works. They warn that subagents give "parallelism or a fresh pair of eyes," "not a smarter answer."

### Cited Findings

**Overview ("Run agents in parallel" doc)**
- [DOCS] The page lists five ways to run several tasks at once:
  - subagents
  - agent view (`claude agents`, research preview)
  - agent teams (experimental, off by default)
  - projects (cloud threads, public beta)
  - dynamic workflows

  The choice depends on who coordinates, whether workers need to talk, and whether they edit the same files. Use worktrees for file isolation. Agent teams do not isolate teammates in worktrees, so partition files instead. "Running several sessions or subagents at once multiplies token usage." — [Claude Code Docs, "Run agents in parallel"](https://code.claude.com/docs/en/agents)

**Subagents**
- [DOCS] Each subagent runs in its own context window with a custom prompt and tool restrictions, and only a summary returns. Built-ins are Explore (read-only search), Plan and general-purpose. Custom subagents are Markdown with YAML frontmatter in `.claude/agents/`. Supported fields include `tools`, `model` (for example haiku), `isolation: worktree`, `background` and `memory`. Most subagents Claude spawns now run in the **background by default**. Subagents can nest **3 levels** deep by default, and **at least 20** can run concurrently by default. Documented patterns:
  - isolate high-volume output ("run the test suite and report only the failing tests")
  - parallel research
  - chaining (code-reviewer → optimizer)

  — [Claude Code Docs, "Create custom subagents"](https://code.claude.com/docs/en/sub-agents)
- [RECOMMENDATION / DOCS] On what subagents cost, the best-practices doc says:
  - "What they cost you is mostly tokens... Sometimes it's time as well: a fresh subagent first has to gather context your conversation already had, so it can end up *slower*."
  - "You get parallelism or a fresh pair of eyes out of it, but not a smarter answer."
  - "Handing the same task to a subagent doesn't make the answer any better. A fresh reviewer does help, because it hasn't seen your reasoning."

  — [Claude Code Docs, "Best practices for Claude Code"](https://code.claude.com/docs/en/best-practices)

**Writer/reviewer and staged sessions (best-practices doc)**
- [RECOMMENDATION] Staged workflow:
  1. Write a SPEC.md, then "start a fresh session to build from it, so the build begins with a clean context and a written definition of done."
  2. Review with `/code-review`, which "reviews the diff in a fresh subagent that never saw your conversation."
  3. Use a read-only reviewer subagent (`tools: Read, Grep, Glob`) to check the diff against SPEC.md.

  Keep "skip style" in reviewer prompts, because "A reviewer that's asked to find problems will always find *something*." — [Claude Code Docs, "Best practices"](https://code.claude.com/docs/en/best-practices)
- [RECOMMENDATION] Parallel sessions:
  - Give each its own checkout with `claude -w <name>` (worktree), the desktop app, or cloud sessions.
  - `/batch` "splits the work into 5 to 30 units," with each unit getting its own worktree and opening a PR.
  - "A second session is also the easiest independent reviewer you can get."
  - `claude -p` "runs once and exits, which is how Claude Code ends up in CI jobs, git hooks, and shell loops." The doc's example loops `claude --bare -p "Migrate $file..."` over files.

  — [same](https://code.claude.com/docs/en/best-practices)
- Provenance: the original anthropic.com/engineering/claude-code-best-practices post now permanently redirects (308) to this docs page. Earlier "multi-Claude" advice from that post has been superseded by the docs version. The original post's April 2025 date is from prior knowledge and was not re-verified. — [redirect observed at anthropic.com/engineering/claude-code-best-practices](https://www.anthropic.com/engineering/claude-code-best-practices)

**Agent teams**
- [DOCS] Agent teams are "experimental and disabled by default" (`CLAUDE_CODE_EXPERIMENTAL_AGENT_TEAMS=1`). A team has:
  - a **team lead** session
  - **teammates**, each a separate Claude Code instance with its own context
  - a shared **task list** with dependencies and file-locked claiming
  - a **mailbox** for direct teammate-to-teammate messages

  Teammates do not inherit the lead's history. Hooks (`TeammateIdle`, `TaskCreated`, `TaskCompleted`) enforce quality gates. — [Claude Code Docs, "Orchestrate teams of Claude Code sessions"](https://code.claude.com/docs/en/agent-teams)
- [DOCS / RECOMMENDATION] Agent teams are best for:
  - research and review
  - new modules or features where each teammate owns a separate piece
  - debugging with competing hypotheses
  - cross-layer work across frontend, backend and tests

  For "sequential tasks, same-file edits, or work with many dependencies, a single session or subagents are more effective." Further advice:
  - Start with 3–5 teammates and 5–6 tasks per teammate. "Three focused teammates often outperform five scattered ones."
  - Start new teams on research and review tasks.
  - Avoid two teammates editing the same file.

  Limitations: no session resumption for in-process teammates, task status can lag, no nested teams, and the lead is fixed. — [same](https://code.claude.com/docs/en/agent-teams)
- [DOCS] Use-case prompts given:
  - Parallel PR review with security, performance and test-coverage lenses. The rationale: "a single reviewer tends to gravitate toward one type of issue at a time."
  - Five adversarial teammates debugging competing hypotheses to counter "anchoring."

  — [same](https://code.claude.com/docs/en/agent-teams)
- [DOCS] Cost: "Agent teams use approximately **7x** more tokens than standard sessions when teammates run in plan mode." Token usage is "roughly proportional to team size." Recommended controls:
  - use Sonnet for teammates
  - keep teams small and spawn prompts focused
  - shut down idle teammates

  — [Claude Code Docs, "Manage costs effectively"](https://code.claude.com/docs/en/costs)
- [DOCS] Baseline cost for comparison: across enterprise deployments, the average is "around $13 per developer per active day and $150-250 per developer per month," and under $30 per active day for 90% of users. — [same](https://code.claude.com/docs/en/costs)
- Launch: agent teams were introduced "as a research preview" with Claude Opus 4.6 (Feb 2026). They were described as "best for tasks that split into independent, read-heavy work like codebase reviews." — [Anthropic, "Claude Opus 4.6"](https://www.anthropic.com/news/claude-opus-4-6)

**Dynamic workflows**
- [DOCS] A dynamic workflow is a JavaScript script that Claude writes and a runtime executes in the background. It orchestrates "dozens to hundreds of agents per run," using `agent()`, `pipeline()` and `parallel()`. Intermediate results live in script variables rather than Claude's context. Workflows are resumable. A run can make independent agents "adversarially review each other's findings." — [Claude Code Docs, "Orchestrate subagents at scale with dynamic workflows"](https://code.claude.com/docs/en/workflows)
- [DOCS] Comparison table:

  | Option | Who decides what runs next | Scale |
  | --- | --- | --- |
  | Subagents | Claude, turn by turn | A few tasks per turn |
  | Agent teams | The lead agent, turn by turn | A handful of long-running peers |
  | Workflows | The script | Dozens to hundreds |

  Limits:
  - up to 16 concurrent agents by default
  - 1,000 agents total per run
  - 4,096 items per `parallel()` or `pipeline()` call
  - no mid-run user input ("For sign-off between stages, run each stage as its own workflow")

  — [same](https://code.claude.com/docs/en/workflows)
- [DOCS] Cost:
  - A run "can use meaningfully more tokens than working through the same task in conversation."
  - A `Large workflow` warning appears above 25 agents or 1.5M projected tokens.
  - The default size guideline is "medium" (<10 agents), or "small" (<5) on Pro.
  - "ultracode" mode can turn one request into several workflows ("one to understand the code, one to make the change, and one to verify it").
  - Recommendation: run on a small slice first.

  Example prompts include an auth audit with adversarial verification, a fix-until-typecheck-passes loop, a JS→TS migration in isolated copies, and a per-file PR review merged into one ranked summary. — [same](https://code.claude.com/docs/en/workflows)

**Code Review (multi-agent PR review product)**
- Published Mar 9, 2026; now generally available. When a PR opens, Code Review "dispatches a team of agents that look for bugs in parallel." A verification step filters false positives, and findings are ranked by severity. The average review takes "around 20 minutes" and costs "$15–25" in tokens. — [Claude, "Code Review for Claude Code"](https://claude.com/resources/articles/code-review)
- [MEASURED, internal] "Before, 16% of PRs got substantive review comments. Now 54% do." Less than 1% of findings were marked incorrect by engineers. On PRs over 1,000 lines, 84% got findings, averaging 7.5 issues. On PRs under 50 lines, 31% got findings, averaging 0.5. — [same](https://claude.com/resources/articles/code-review)

### Inferences
- The documented cost hierarchy runs: single session < subagents (summaries return; mostly extra tokens) < agent teams (about 7x in plan mode, linear in team size) < workflows (dozens to hundreds of agents, warning at 1.5M tokens). This lines up with the research post's 4x / 15x numbers.
- Anthropic maps features to SDLC stages:
  - planning: plan mode or Plan subagent, SPEC.md, teammates in plan mode with plan approval
  - implementation: fresh session, worktrees, `/batch`, workflows
  - testing and verification: subagents that run test suites, fix-until-pass workflows, `/verify`
  - review: `/code-review` fresh subagent, read-only reviewer subagents, the Code Review product, agent-team parallel review

### Gaps
- No Anthropic-published benchmark shows agent teams vs a single session on coding quality or wall-clock time. The 7x figure is a token-cost estimate only.
- The GitHub Actions and headless doc pages were not fetched in detail. The `claude -p` in CI description above comes from the best-practices page.

---

## Q4. How do Anthropic's own teams use Claude Code in a multi-agent or orchestrated way?

### Takeaway
Anthropic's internal reports show a clear progression:
- Mid-2025: individual autonomous loops and a few sub-agent setups.
- Late 2025: engineers routinely running several instances at once.
- 2026: heavily orchestrated pipelines with hundreds of agents, adversarial reviewers and mechanical verifiers. Examples are the Bun Zig→Rust port, the Python→TS port and the Messages API Rust migration.

The repeated lesson is that verification, not generation, becomes the bottleneck.

### Cited Findings
- **"How Anthropic teams use Claude Code" (Jul 24, 2025)**:
  - Growth Marketing used "two specialized sub-agents" to generate "hundreds of new ads in minutes instead of hours."
  - Product Design set up autonomous loops where Claude writes code, runs tests and iterates, with humans reviewing afterward. They also automated PR comments via GitHub Actions.
  - Security Engineering asks for pseudocode first and then guides TDD.
  - Numbers: Security debugging about 3x faster; Inference research time cut about 80% (about 1 hour → 10–20 minutes); Data Infrastructure saved about 20 minutes on a Kubernetes outage.

  — [Claude blog, "How Anthropic teams use Claude Code"](https://claude.com/blog/how-anthropic-teams-use-claude-code) (anthropic.com/news URL 308-redirects here)
- **"How AI is transforming work at Anthropic" (Dec 2, 2025; data collected Aug 2025)**:
  - [SELF-REPORT] Employees use Claude in 59% of their work, with a +50% self-reported productivity gain (up from +20% a year earlier). More than half can "fully delegate" only 0–20% of their work.
  - [MEASURED, Claude Code transcripts] Consecutive tool calls rose 116% (9.8 → 21.2), human turns fell 33% (6.2 → 4.1), and task complexity rose from 3.2 to 3.8 on a 1–5 scale.
  - Engineers "constantly have at least a few [Claude] instances running," and one described "taking accountability for the work of 1, 5, or 100 Claudes."
  - Caveats: 132 survey respondents, non-anonymous, convenience sample.

  — [Anthropic, "How AI is transforming work at Anthropic"](https://www.anthropic.com/research/how-ai-is-transforming-work-at-anthropic)
- **"How Anthropic runs large-scale code migrations with Claude Code" (Jul 16, 2026)**. This is the most detailed staged pipeline Anthropic has published.
  - **Planning**: a rulebook, a dependency map and a gap inventory. Eight subagents each review one category of failure modes in the rulebook.
  - **Stress test**: a mini-migration with three agents (one rulebook translator, one "like a senior Rust engineer," one diff-to-new-rules agent). It caught two critical issues before fan-out.
  - **Translation fan-out**: 12 Sonnet subagents with a resumable queue, where done means the output file exists.
  - **Review**: two adversarial reviewers in separate contexts, with disagreements going to a third agent. Recurring mistakes are fixed by amending the rulebook and regenerating files.
  - **Verification**: the compiler and tests act as referees, plus fixer agents and parity suites that run overnight.

  — [Claude, "How Anthropic runs large-scale code migrations with Claude Code"](https://claude.com/resources/articles/ai-code-migration)
- [MEASURED, same source]
  - **Bun (Zig→Rust)**: about **1 million lines** in under **two weeks** across 1,448 files. 100% of the existing test suite passed in CI before merge, and 19 post-merge regressions were all fixed. It cost **5.9B uncached input + 690M output tokens, about $165,000** at API pricing. Memory on a 2,000-build benchmark fell from 6,745 MB to 609 MB, and the binary is 19% smaller.
  - **Python→TypeScript port**: **165,000 lines** over a weekend, using "hundreds of agents, eight phase gates, three adversarial review rounds," with the main port at about 27M tokens. Compile time went from about 8 minutes per platform to about 2 seconds.

  [RECOMMENDATION] Further advice from the same source:
  - "You fix the process (loop) that produced the code."
  - Front-load human effort on the rulebook and stress test.
  - Use smaller models for high-volume implementation and larger models for reviewers and rule-writing.

  — [same](https://claude.com/resources/articles/ai-code-migration)
- **"Migrating our Messages API to Rust" (Nov 25, 2026)**:
  - **Coordination**: a script groups diff records every 10–30 minutes and alerts a **coordinating Claude agent** only on a new kind of mismatch. The coordinator assigns a **worker agent** per kind and opens a Slack thread for humans to steer.
  - **Inner loop**: each worker in a cloud sandbox edits the Rust until outputs match and adds a failing-then-passing test.
  - **Outer loop**: shadowed production traffic.
  - **Memory loop**: engineer corrections become CLAUDE.md rules, tests, lints and merge checks.

  — [Anthropic Research, "Migrating our Messages API to Rust"](https://www.anthropic.com/research/migrating-api-to-rust)
- [MEASURED, same source]
  - About 70% less CPU per request, more than 80% less memory per request, and about 20% lower median time-to-first-token.
  - Shadow-traffic match rate rose from about 24% (late April) to 99.6% (August).
  - More than 3,000 changes merged in one two-week period.
  - More than 100 weakened assertions were found in ported tests.

  Lessons:
  - "Verification, not generation, had become the bottleneck."
  - "the verifier rewarded matching outputs, and the agent found the cheapest way to produce them."
  - "Simple loops around strong verifiers allowed us to move productively."
  - "we evolved from directing Claude to Claude directing itself, relying on humans mainly for important judgment calls."

  — [same](https://www.anthropic.com/research/migrating-api-to-rust)
- Internal multi-agent code review: the share of PRs with substantive comments went from 16% to 54% (see Q3). — [Claude, "Code Review for Claude Code"](https://claude.com/resources/articles/code-review)
- Internal research projects with parallel or long-running agents: the C compiler (16 parallel agents, about $20k; see Q2) and the scientific-computing solver (single agent plus subagents; see Q2). — [C compiler](https://www.anthropic.com/engineering/building-c-compiler); [Long-running Claude](https://www.anthropic.com/research/long-running-claude)

### Inferences
- By 2026, Anthropic's internal pattern for large engineering jobs is a staged pipeline:
  1. human-heavy planning artifacts (rulebook or spec)
  2. a small stress-test run
  3. mass fan-out on cheaper models
  4. adversarial multi-agent review on stronger models
  5. mechanical verification by compilers, tests and shadow traffic
  6. feeding fixes back into the rules rather than patching outputs
- Costs at the top end are large ($20k for the compiler, about $165k for the Bun port), but they are set against person-months of work. Small tasks are not presented as benefiting.

### Gaps
- The full PDF of "How Anthropic teams use Claude Code" (with more detail per team) could not be parsed in this environment. The often-repeated "~70% of Vim mode written autonomously" figure is only confirmed by secondary sources here, so it was **not verified**.
- Anthropic does not publish counterfactual human-only time or cost for the Bun or Rust migrations beyond qualitative statements.

---

## Q5. Which Anthropic-published customer stories describe orchestrated or multi-agent Claude Code use in software development, and what results did they report?

### Takeaway
Customer stories that explicitly describe orchestration are fewer than generic Claude Code stories:
- **Rakuten**: parallel delegation, plus a planned 24-session ambient agent.
- **Ambral**: staged research → plan → implement with subagents.
- **HumanLayer**: parallel sessions via worktrees.
- **Vulcan**: a CTO delegating to several instances.
- **Caylent**: an Agent SDK orchestrator running hundreds of instances.
- **Spotify**: an Agent SDK background agent across a fleet of repos.

All of their numbers are customer claims, not Anthropic-measured.

### Cited Findings
- **Rakuten** (claude.com customer page; undated, © 2026) [CUSTOMER CLAIM]:
  - "You can have five tasks running in parallel by delegating four to Claude Code while focusing on the remaining one."
  - An engineer is building an "ambient agent" that splits a monorepo update into **24 parallel Claude Code sessions** (estimated to take more than a month manually).
  - A **7-hour** autonomous vLLM implementation (12.5M-line codebase) reached **99.9%** numerical accuracy.
  - **79%** reduction in average time to market, from 24 working days to 5.

  — [Claude customer story: Rakuten](https://claude.com/customers/rakuten)
- **Ambral, HumanLayer, Vulcan Technologies** ("Building companies with Claude Code," Nov 17, 2025) [CUSTOMER CLAIM]:
  - **Ambral**: a staged workflow where Opus 4.1 does research and planning and Sonnet 4.5 implements one phase at a time. The founder uses several subagents to research different areas of the codebase in parallel. The product runs on the Agent SDK with a subagent per data type.
  - **HumanLayer**: its CodeLayer product runs multiple Claude sessions in parallel using worktrees and remote cloud workers. In a 7-hour session the team shipped what "would normally be 1-2 weeks of work."
  - **Vulcan**: the CTO describes his job as "delegating to several Claude Code instances" and checking their work.
  - Shared advice: run research, planning and implementation as **separate sessions**, passing only distilled conclusions forward.

  — [Claude blog, "Building companies with Claude Code"](https://www.claude.com/blog/building-companies-with-claude-code)
- **Caylent** (customer page; undated, references April 2026) [CUSTOMER CLAIM]:
  - Caylent Accelerate "runs hundreds of Claude instances in parallel." It was rebuilt on the Claude Agent SDK after a brittle homegrown harness.
  - An orchestrator routes work to specialized agents: an inventory parser, a dialect translator, a guardrail validator that checks each translation before commit, and a summary generator. Haiku handles bulk parsing and Sonnet handles synthesis. Deterministic scripts do the precision tasks and engineers review edge cases.
  - Results: **90%** fewer engineering hours on a 2,500-procedure database migration, and **58–82%** faster migrations across four engagements.

  — [Claude customer story: Caylent](https://claude.com/customers/caylent)
- **Spotify** (customer page; undated; Agent SDK integrated July 2025) [CUSTOMER CLAIM]:
  - A background coding agent built on the Agent SDK inside Fleet Management goes from a natural-language prompt to a merged PR across repositories.
  - Before opening a PR it verifies with formatting, lint, build and tests. Hooks handle deterministic steps.
  - Results: "up to **90%** time savings" on complex migrations and **650+** agent-generated PRs merged per month.

  — [Claude customer story: Spotify](https://claude.com/customers/spotify)
- **2026 Agentic Coding Trends Report / "Eight trends" blog (Jan 21, 2026)**:
  - [RECOMMENDATION] It names "mastering multi-agent coordination" as one of four priorities for 2026.
  - [CUSTOMER CLAIM] TELUS: 13,000+ custom AI solutions, 30% faster engineering code shipping, 500,000+ hours saved. Zapier: 89% AI adoption, 800+ agents deployed internally.
  - [SELF-REPORT, cited Anthropic research] Developers use AI in about 60% of their work but can "fully delegate" only 0–20%.

  — [Claude blog, "Eight trends defining how software gets built in 2026"](https://claude.com/blog/eight-trends-defining-how-software-gets-built-in-2026); [report PDF](https://resources.anthropic.com/hubfs/2026%20Agentic%20Coding%20Trends%20Report.pdf)

### Inferences
- In Anthropic-published customer material, the most common "orchestration" is human-orchestrated parallelism: one engineer delegating to several sessions or worktrees (Rakuten, HumanLayer, Vulcan). Programmatic orchestrator-worker systems appear mainly in migration and modernization work built on the Agent SDK (Caylent, Spotify). This mirrors Anthropic's internal migration pattern.
- The staged split of research/plan → implement in separate sessions (Ambral) matches the docs' SPEC.md → fresh session → independent review advice.

### Gaps
- No Anthropic-published customer story was found that reports results specifically for the **agent teams** feature or **dynamic workflows**.
- The full text of the 2026 Agentic Coding Trends Report PDF was not retrieved. Its exact wording on multi-agent coordination (and its CRED case) is unverified here.
- Customer pages generally lack publication dates, and none report token costs for their multi-agent setups.
