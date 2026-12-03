# Claude Code Orchestration in Practice: Practitioner/Company Cases and Open-Source Orchestration Tools (2025–2026)

Research date: 2026-12-02. Source-reliability legend used below:
- **[Primary, fetched]** = original source read in full this session.
- **[Primary, snippet]** = original source, but only search-result excerpts seen.
- **[Secondary]** = press/aggregator/third-party blog.
- **[Vendor]** = Anthropic marketing/customer story or tool author's own claims.
- GitHub star/fork counts were pulled directly from the GitHub API on 2026-12-02. Stars measure attention, not usage or outcomes.

---

## Q1. Which companies/engineers published detailed write-ups of orchestrated / multi-agent Claude Code development, what structure did they use, and what outcomes did they report?

### Takeaway
The best-documented cases fall into three shapes: (1) an autonomous "loop + shared git repo + test oracle" swarm (Anthropic's 16-agent C compiler, Feb 2026: ~2,000 sessions, ~$20K, 100K-line compiler, with candidly reported limits); (2) a human-supervised "N parallel sessions in git worktrees, human reviews/merges" setup (incident.io, June 2025: 4–7 concurrent sessions); and (3) a production "background agent fleet" that turns a prompt into a merged PR (Spotify's Honk on the Claude Agent SDK: 1,500+ merged PRs by Nov 2025; vendor-reported 650+ PRs/month and up to 90% time savings on migrations). Hard, independently verified metrics are rare. Most numbers are self-reported by the company or by Anthropic.

### Cited Findings

**Anthropic: "Building a C compiler with a team of parallel Claudes" (Nicholas Carlini, Safeguards team; Feb 5, 2026) [Primary, fetched]**
- Harness: a bash `while true` loop re-runs Claude Code with `AGENT_PROMPT.md`, `--dangerously-skip-permissions`, and Opus. Each session logs to a file named by commit hash, and when a task finishes the agent "immediately picks up the next." — [Anthropic Engineering](https://www.anthropic.com/engineering/building-c-compiler)
- Parallelism: 16 agents. A bare git repo serves as upstream, and each agent runs in its own Docker container, clones to `/workspace`, and pushes back. Task locking works by writing a file to `current_tasks/` (e.g., `parse_if_statement.txt`), and git sync forces a conflicting agent to pick another task. — [Anthropic Engineering](https://www.anthropic.com/engineering/building-c-compiler)
- There was explicitly **no orchestrator agent** and no inter-agent communication beyond git ("a very early research prototype"). Agents picked the "next most obvious" problem. Specialized roles were added: deduplication, compiler performance, output-code efficiency, a "Rust developer" design critic, and documentation. — [Anthropic Engineering](https://www.anthropic.com/engineering/building-c-compiler)
- Scale/cost: about 2,000 Claude Code sessions over about 2 weeks, 2B input and 140M output tokens, "just under $20,000." The output is a ~100K-line Rust compiler (clean-room, no internet, std-lib only). — [Anthropic Engineering](https://www.anthropic.com/engineering/building-c-compiler)
- Reported results (self-reported): it builds Linux 6.9 on x86/ARM/RISC-V and compiles QEMU, FFmpeg, SQLite, Postgres, and Redis. It passes 99% of most compiler test suites, including the GCC torture tests, and it runs Doom. — [Anthropic Engineering](https://www.anthropic.com/engineering/building-c-compiler)
- Failures/lessons:
  - The verifier must be near-perfect.
  - New features broke old ones late in the project, so stricter CI was added.
  - Parallelism failed on the Linux kernel: all 16 agents hit the same bug and overwrote each other. The fix was using GCC as a "known-good compiler oracle" so agents could split the work by file.
  - Merge conflicts were "frequent" but handled by Claude.
  - One agent ran `pkill -9 bash` and killed its own loop.
  - There is no 16-bit x86 backend, assembler, or linker (it uses GCC's). Output code is "less efficient than GCC with all optimizations disabled."
  - The author says it "has nearly reached the limits of Opus's abilities" and warns that agents "make tests pass and assume the job is done." — [Anthropic Engineering](https://www.anthropic.com/engineering/building-c-compiler)
- Press framing ranged from "$20K trying to write a C compiler" to "zero human input". Commentary noted that claims need independent testing. — [The Register, Feb 9 2026](https://www.theregister.com/2026/02/09/claude_opus_46_compiler/); [InfoQ, Feb 2026](https://www.infoq.com/news/2026/02/claude-built-c-compiler); [Futurum](https://futurumgroup.com/insights/truth-or-dare-what-can-claude-agent-teams-and-developers-create-today/)

**incident.io: "How we're shipping faster with Claude Code and Git Worktrees" (June 27, 2025) [Primary, fetched]**
- Structure: 4–5 Claude Code sessions at once, each on a different feature in its own git worktree. The author later describes "seven ongoing conversations at once." A custom bash function `w` creates and enters worktrees under `~/projects/worktrees/` with username-prefixed branches and runs `claude` inside them. — [incident.io blog](https://incident.io/blog/shipping-faster-with-claude-code-and-git-worktrees)
- Plan Mode is "what makes parallel work feasible": sessions explore and propose plans unattended. Context is dictated by voice (SuperWhisper, 5–10 min) and then turned into a spec or implementation. — [incident.io blog](https://incident.io/blog/shipping-faster-with-claude-code-and-git-worktrees)
- Reported outcomes (anecdotal, self-reported):
  - A multiline JS editor reached about 90% working in about 10 minutes (Claude itself had estimated about 2 hours).
  - $8 of spend plus about 5 minutes of human time produced an 18% (about 30 s) faster API codegen that runs on every PR. — [incident.io blog](https://incident.io/blog/shipping-faster-with-claude-code-and-git-worktrees)
- Caveats: Claude cannot be relied on for larger architectural decisions. Concurrent sessions contend for local DBs, ports, and services ("unsolved"). Ephemeral preview environments were still aspirational. The CTO encouraged heavy spend, and an office leaderboard tracked usage. — [incident.io blog](https://incident.io/blog/shipping-faster-with-claude-code-and-git-worktrees)
- A companion podcast featured the CTO and an engineer. — [incident.io The Debrief](https://incident.io/thedebrief/shipping-with-claude-code-and-worktrees)

**Spotify: "Honk" background coding agent on the Claude Agent SDK (Nov 2025 – mid-2026) [Primary snippet + Vendor]**
- Spotify integrated the Claude Agent SDK into its Fleet Management infrastructure in July 2025. Honk runs from a natural-language prompt to a merged PR, wrapped in Spotify's own harness and run in Kubernetes pods for concurrency. It can edit code, run builds/tests, and open PRs. — [Spotify Engineering, "1,500+ PRs Later" (Honk Part 1), Nov 2025](https://engineering.atspotify.com/2025/11/spotifys-background-coding-agent-part-1); [Honk Part 2: Context Engineering, Nov 2025](https://engineering.atspotify.com/2025/11/context-engineering-background-coding-agents-part-2)
- Spotify reported Claude Code as its top-performing agent, applied to about 50 migrations and most of the background-agent PRs merged to production (per search excerpt of Spotify/Anthropic materials). — [Spotify Engineering Part 1](https://engineering.atspotify.com/2025/11/spotifys-background-coding-agent-part-1); [Anthropic customer story](https://claude.com/customers/spotify)
- **[Vendor]** 650+ agent-generated PRs merged per month and "up to 90%" engineering-time savings on complex migrations. — [Anthropic customer story: Spotify](https://claude.com/customers/spotify)
- Later installments: Honk Part 4 on downstream dataset migrations (Apr 2026), and a Code with Claude talk, "Coding is no longer the constraint: scaling devex to teams and agents" (Jun 2026). — [Spotify Engineering Part 4, Apr 2026](https://engineering.atspotify.com/2026/4/background-coding-agents-dataset-migrations-honk-part-4); [Spotify Engineering, Jun 2026](https://engineering.atspotify.com/2026/6/code-with-claude-coding-is-no-longer-the-constraint); InfoQ covered a Honk rewrite — [InfoQ, Mar 2026](https://www.infoq.com/news/2026/03/spotify-honk-rewrite)
- **[Secondary, unverified]** A third-party summary claims about 1,000 merged PRs every 10 days by March 2026. — [rywalker.com](https://rywalker.com/research/spotify-honk)

**Kurly (컬리) Tech Blog: "Claude Code를 활용한 예측 가능한 바이브 코딩 전략" (Park Jae-young, Dec 17, 2025; Claude Code 2.0.67, Opus 4.5) [Primary, fetched]**
- Structure:
  - Parallel Explore subagents, one per domain (auth, payment, notification, search), learn conventions in isolated contexts.
  - Persona agents (architect, SRE, security, QA) evaluate the architecture.
  - A "multi-review" Skill fans out to four Task subagents (security, performance, maintainability, testing), and the main agent merges their findings by priority.
  - A "rule-checker" Skill runs before commits/PRs. — [Kurly Tech Blog](https://helloworld.kurly.com/blog/vibe-coding-with-claude-code/)
- Failures:
  - A 30-page spec in one prompt led to dropped middle requirements ("lost in the middle") and unrequested features.
  - A Zustand-only instruction drifted back to Redux patterns by turn 15.
  - A vague "security-aware" requirement made the agent add 2FA on its own, which then cascaded through the code. — [Kurly Tech Blog](https://helloworld.kurly.com/blog/vibe-coding-with-claude-code/)
- **No measured outcomes** were reported. The motto is "작게 나누고, 자주 확인하고, 반복은 스킬로 만들어라." — [Kurly Tech Blog](https://helloworld.kurly.com/blog/vibe-coding-with-claude-code/)

**Other engineer reports (lower evidence level)**
- Geoffrey Huntley's "Ralph" loop: a bash loop feeding one prompt file to Claude Code repeatedly. He used it for about 3 months to build the "Cursed" programming language (launched Sept 2025), with C/Rust/Zig implementations and a self-hosted stage-2 compiler (per secondary sources). — [ghuntley.com/ralph](https://ghuntley.com/ralph/); [PC Gamer](https://www.pcgamer.com/software/ai/slay-bestie-just-some-of-the-gen-z-slang-used-in-programming-language-dreamt-up-by-ai-in-a-ralph-wiggum-loop-that-its-creator-feared-may-be-too-powerful); [DreamHost](https://www.dreamhost.com/blog/ralph-wiggum/)
- The Register reported Huntley's claim that Ralph loops can "vibe-clone commercial software for $10 an hour" (his claim, unverified). — [The Register, Jan 27 2026](https://www.theregister.com/2026/01/27/ralph_wiggum_claude_loops/)
- Trigger.dev described abandoning worktrees for parallel Claude Code in favor of GitButler virtual branches. — [Trigger.dev blog](https://trigger.dev/blog/parallel-agents-gitbutler) [Primary, snippet only; date not confirmed]
- Scott Chacon's "Grit" (a Git rewrite in Rust built with agents): a parallel agent reportedly broke the test harness, causing an apparent massive regression from uncoordinated parallel writes. — reported second-hand via [DEV Community](https://dev.to/stacknotice/git-worktrees-claude-code-run-parallel-ai-agents-on-the-same-repo-2026-mga) [Secondary; original not located]
- Third-party hands-on reports of Gas Town: e.g., "10 hours with Gas Town out of a possible 48" and a 6-agent concurrent coding experiment. — [DEV Community](https://dev.to/mike_lady_d0e50f634af72dd/10-hours-with-gas-town-out-of-a-possible-48-2272); [lakshminp Substack](https://lakshminp.substack.com/p/6-ai-agents-coding-experiment) [not read in full]
- Academic: an arXiv preprint, "When Are Parallel Subagents Effective for Coding? An Empirical Study on Repository Construction" (late Nov 2026), reportedly finds only modest gains from parallel subagents on some tasks. It also reports that Claude Code subagents often write product code without being told to, unlike Codex. — [arXiv 2611.33893](https://arxiv.org/html/2611.33893v1) [snippet only; verify]

### Inferences
- Successful parallel runs share three ingredients: work decomposed into independent units (separate files, tests, or features), an automated verifier or oracle, and isolation (containers or worktrees). Where these were missing (the Linux kernel stage, Grit's shared harness), parallel agents collided.
- In the most autonomous case the "orchestrator" was not an LLM but a dumb loop plus git plus tests (C compiler). Human-led setups (incident.io) put the human in the orchestrator/merger role.
- Production-scale reports (Spotify) target narrow, repeatable task types (migrations) rather than open-ended feature development.

### Gaps
- Anthropic's "How Anthropic teams use Claude Code" report (2025) and Claude Code best-practices post were not re-fetched this session, so they are not cited here.
- No independently audited productivity metrics (defect rates, cycle time vs. control) were found for any company case.
- The arXiv preprint and the Grit and Trigger.dev write-ups were not read in full.

---

## Q2. Notable orchestration tools/methods around Claude Code: what they do, how they orchestrate, adoption evidence vs. hype

### Takeaway
The ecosystem splits into (a) **parallel-session managers** (Claude Squad, ccmanager, Conductor, Crystal/Nimbalyst, Vibe Kanban), which isolate sessions in worktrees and let a human review and merge; (b) **methodology/prompt frameworks** that encode stage-based pipelines as slash commands and subagents (Spec Kit, BMAD, Agent OS, SuperClaude, GSD, Superpowers, wshobson/agents, HumanLayer); (c) **autonomous multi-agent orchestrators** (Gas Town, oh-my-claudecode, claude-flow/Ruflo, Ralph loops); and (d) Anthropic's **native features**: subagents, experimental Agent Teams, worktree isolation, the official Ralph plugin, and the GitHub Action. Star counts are very high for several tools, but published outcome evidence is mostly anecdotal. Claude-flow/Ruflo in particular has documented credibility problems with its benchmark claims.

### Cited Findings

**Adoption snapshot (GitHub API, retrieved 2026-12-02; stars / forks / repo created)**

| Repo | Stars | Forks | Created | Self-description |
|---|---|---|---|---|
| [obra/superpowers](https://github.com/obra/superpowers) | 330,845 | 29,616 | 2025-10-09 | "An agentic skills framework & software development methodology that works." |
| [github/spec-kit](https://github.com/github/spec-kit) | 153,395 | 13,776 | 2025-08-21 | "Toolkit to help you get started with SDD" |
| [ruvnet/ruflo](https://github.com/ruvnet/ruflo) (formerly claude-flow) | 82,768 | 9,751 | 2025-06-02 | "Deploy intelligent multi-player swarms…" |
| [gsd-build/get-shit-done](https://github.com/gsd-build/get-shit-done) | 64,097 | 5,443 | 2025-12-14 | "meta-prompting, context engineering and spec-driven development system for Claude Code" |
| [bmad-code-org/BMAD-METHOD](https://github.com/bmad-code-org/BMAD-METHOD) | 56,036 | 6,224 | 2025-04-13 | "Breakthrough Method for Agile AI Driven Development" |
| [anthropics/claude-plugins-official](https://github.com/anthropics/claude-plugins-official) | 48,937 | 5,173 | 2025-11-20 | Official Anthropic plugin directory |
| [wshobson/agents](https://github.com/wshobson/agents) | 43,129 | 4,577 | 2025-07-24 | "Plugins, agents, skills, and commands for Claude Code, Codex CLI, Cursor…" |
| [Yeachan-Heo/oh-my-claudecode](https://github.com/Yeachan-Heo/oh-my-claudecode) | 41,159 | 3,664 | 2026-01-09 | "Teams-first Multi-agent orchestration for Claude Code" |
| [gastownhall/beads](https://github.com/gastownhall/beads) | 29,302 | 1,972 | 2025-10-12 | "A memory upgrade for your coding agent" |
| [BloopAI/vibe-kanban](https://github.com/BloopAI/vibe-kanban) | 28,886 | 3,071 | 2025-06-14 | "Get 10X more out of Claude Code, Codex or any coding agent" |
| [SuperClaude-Org/SuperClaude_Framework](https://github.com/SuperClaude-Org/SuperClaude_Framework) | 23,979 | 1,988 | 2025-06-22 | "specialized commands, cognitive personas, and development methodologies" |
| [gastownhall/gastown](https://github.com/gastownhall/gastown) | 18,962 | 1,705 | 2025-12-16 | "Gas Town - multi-agent workspace manager" |
| [humanlayer/humanlayer](https://github.com/humanlayer/humanlayer) | 12,984 | 1,100 | 2024-08-05 | "get AI coding agents to solve hard problems in complex codebases" |
| [anthropics/claude-code-action](https://github.com/anthropics/claude-code-action) | 10,165 | 2,320 | 2025-05-19 | Official GitHub Action |
| [frankbria/ralph-claude-code](https://github.com/frankbria/ralph-claude-code) | 9,739 | 724 | 2025-08-27 | "Autonomous AI development loop for Claude Code with intelligent exit detection" |
| [smtg-ai/claude-squad](https://github.com/smtg-ai/claude-squad) | 8,911 | 642 | 2025-03-09 | "Manage multiple AI terminal agents like Claude Code, Codex, OpenCode, and Amp" |
| [buildermethods/agent-os](https://github.com/buildermethods/agent-os) | 5,658 | 830 | 2025-07-16 | "injecting your codebase standards and writing better specs for spec-driven development" |
| [stravu/crystal](https://github.com/stravu/crystal) (now Nimbalyst) | 3,129 | 193 | 2025-06-05 | "Run multiple Codex and Claude Code AI sessions in parallel git worktrees" |
| [kbwo/ccmanager](https://github.com/kbwo/ccmanager) | 1,281 | 96 | 2025-06-07 | "Coding Agent Session Manager for Claude Code / Gemini CLI / Codex CLI…" |

Notes on the table:
- Gas Town and Beads were moved from `steveyegge/*` to the `gastownhall` org (the GitHub API redirects).
- `ruvnet/claude-flow` now redirects to `ruvnet/ruflo`.
- GSD's last push was 2026-05-31, so it may be less actively maintained. Crystal's last push was 2026-02-26 (renamed Nimbalyst).

**Anthropic-native mechanisms**
- **Agent Teams (experimental, off by default; `CLAUDE_CODE_EXPERIMENTAL_AGENT_TEAMS=1`):**
  - How it works: one lead session plus teammates, each a separate Claude Code instance with its own context window. They share a task list (pending / in-progress / completed, with dependencies and file-locked claiming) and per-agent JSON mailboxes for direct messaging. The lead's history is not inherited.
  - Quality gates run through `TeammateIdle`, `TaskCreated`, and `TaskCompleted` hooks (exit code 2 blocks the action and sends feedback). — [Claude Code Docs: agent teams](https://code.claude.com/docs/en/agent-teams)
  - Official guidance: "use significantly more tokens"; start with 3–5 teammates, with 5–6 tasks per teammate. "Three focused teammates often outperform five scattered ones." Avoid two teammates editing the same file. Start with research/review before parallel implementation. — [Claude Code Docs](https://code.claude.com/docs/en/agent-teams)
  - Documented limitations: no `/resume` of in-process teammates, task status can lag and block dependents, one team per session, no nested teams, a fixed lead, and the lead may "start implementing tasks itself" or stop early. **Teammates are not spawned in headless `-p` / Agent SDK mode.** — [Claude Code Docs](https://code.claude.com/docs/en/agent-teams)
  - Release timing: third-party guides associate Agent Teams with the Opus 4.6 launch (Feb 2026), but sources conflict on model requirements. — [Morph guide](https://www.morphllm.com/claude-code-agent-teams); [Addy Osmani, "Claude Code Swarms"](https://addyosmani.com/blog/claude-code-agent-teams/)
- **Subagents vs. teams:** subagents return summarized results to the caller (lower token cost). Teams self-coordinate (higher cost). Plain git worktrees remain the "manual parallel sessions" option. — [Claude Code Docs](https://code.claude.com/docs/en/agent-teams)
- **Official Ralph Wiggum plugin (Dec 2025):** formalizes the loop with Stop hooks. VentureBeat credits Boris Cherny with formalizing it. — [DreamHost](https://www.dreamhost.com/blog/ralph-wiggum/); [VentureBeat](https://venturebeat.com/ai/how-ralph-wiggum-went-from-the-simpsons-to-the-biggest-name-in-ai-right-now/) [Secondary]

**Autonomous multi-agent orchestrators**
- **Gas Town (Steve Yegge; launched early Jan 2026; Go):**
  - What it does: a "multi-agent workspace manager" coordinating 20–30 Claude Code instances (Yegge's figure) or "ten or more" (heise). A Claude Code "Mayor" is the user's single point of contact and delegates to worker agents via tmux. Work state persists in git-backed "hooks," built on the Beads issue tracker. — [heise](https://heise.de/-11178824); [pkg.go.dev](https://pkg.go.dev/github.com/steveyegge/gastown); [Cloud Native Now](https://cloudnativenow.com/features/gas-town-what-kubernetes-for-ai-coding-agents-actually-looks-like/)
  - Commentary: Maggie Appleton and Steve Klabnik wrote analyses of its design. — [maggieappleton.com/gastown](https://maggieappleton.com/gastown); [Steve Klabnik](https://steveklabnik.com/writing/how-to-think-about-gas-town/)
  - Spin-offs: Kilo launched a cloud-hosted "Gas Town by Kilo." — [SD Times](https://sdtimes.com/softwaredev/gas-town-by-kilo-multi-agent-orchestrator-now-available/)
  - Cost and reception: coverage says a full setup can cost "thousands per month" and has drawn debate over feasibility, cost, and crypto ties. — [Gadgetbyte Nepal summary](https://www.gadgetbytenepal.com/steve-yegge-gas-station) [Secondary, low reliability]
- **claude-flow → Ruflo (ruvnet):**
  - What it claims: "swarm" orchestration with memory, federation, and vector RAG.
  - Credibility: reviewers say its benchmarks are self-reported. One analysis claims its benchmark script generates results as random noise around hardcoded base rates, and that it is absent from the SWE-bench leaderboard. An informal audit gist labels distributed locking and autonomous agents as stubs. A Chinese-language post cites a self-audit finding only some of its 240 tools functional. — [AlphaSignal](https://alphasignalai.substack.com/p/how-ruflo-turns-claude-code-into); [rywalker.com research](https://rywalker.com/research/claude-flow); [explainx.ai claims-vs-README](https://explainx.ai/blog/ruflo-ruvnet-claude-flow-meta-harness-swarms-memory-federation-claims-vs-readme-2026)
  - The above criticism is itself unreviewed and was not independently verified here. **Treat all Ruflo performance claims as unverified.**
- **oh-my-claudecode (Yeachan-Heo, a Korean developer; created Jan 2026):** self-described "Teams-first multi-agent orchestration for Claude Code," with about 41K stars. No independent outcome reports were found. — [GitHub](https://github.com/Yeachan-Heo/oh-my-claudecode)
- **Ralph loop implementations** (e.g., frankbria/ralph-claude-code): a loop with "intelligent exit detection." Security commentary recommends sandboxing because agents can delete files. — [GitHub](https://github.com/frankbria/ralph-claude-code); [VentureBeat](https://venturebeat.com/ai/how-ralph-wiggum-went-from-the-simpsons-to-the-biggest-name-in-ai-right-now/)

**Parallel-session managers (human as orchestrator/merger)**
- **Conductor (Melty Labs, YC; macOS Apple Silicon only):**
  - Each task gets its own git worktree, branch, terminal, diff, and review path. It runs 5–10 Claude Code agents in parallel and uses the user's existing Claude Code login.
  - It later added Codex, Cursor, and OpenCode support plus "Conductor Cloud."
  - No user counts were found; Product Hunt shows 14 reviews and 351 followers. — [YC launch](https://www.ycombinator.com/launches/OHk-conductor-run-a-bunch-of-claude-codes-in-parallel); [The New Stack hands-on review](https://thenewstack.io/a-hands-on-review-of-conductor-an-ai-parallel-runner-app/); [conductor.build](https://www.conductor.build/workflows/run-parallel-claude-codes)
- **Claude Squad, ccmanager, Crystal/Nimbalyst:** terminal or desktop managers for multiple agent sessions in isolated worktrees (per their repo descriptions). — [claude-squad](https://github.com/smtg-ai/claude-squad); [ccmanager](https://github.com/kbwo/ccmanager); [crystal](https://github.com/stravu/crystal)
- **Vibe Kanban (Bloop):** a kanban board that dispatches tasks to coding agents. Its marketing claim is "10X more out of Claude Code," which is unverified. — [GitHub](https://github.com/BloopAI/vibe-kanban)

**Methodology / stage-pipeline frameworks**
- **GitHub Spec Kit:** a spec-driven development (SDD) toolkit; the second-most-starred repo in this set. — [GitHub](https://github.com/github/spec-kit)
- **BMAD Method:** "Agile AI-Driven Development" with role agents. — [GitHub](https://github.com/bmad-code-org/BMAD-METHOD)
- **Agent OS (Builder Methods):** injects codebase standards and writes specs for SDD. — [GitHub](https://github.com/buildermethods/agent-os)
- **SuperClaude:** commands, cognitive personas, and methodologies. — [GitHub](https://github.com/SuperClaude-Org/SuperClaude_Framework)
- **GSD:** meta-prompting, context engineering, and SDD. — [GitHub](https://github.com/gsd-build/get-shit-done)
- **Superpowers (Jesse Vincent/obra):** a skills framework plus development methodology. — [GitHub](https://github.com/obra/superpowers)
- **wshobson/agents:** a large catalog of subagents and plugins, now cross-tool. — [GitHub](https://github.com/wshobson/agents)
- **HumanLayer:** context-engineering workflow for hard problems in complex codebases. — [GitHub](https://github.com/humanlayer/humanlayer)
- The detailed stage structures these frameworks commonly use (e.g., Spec Kit's specify → plan → tasks → implement, BMAD's analyst/PM/architect/scrum-master/dev/QA roles, Superpowers' brainstorm → plan → subagent-driven execution with review, HumanLayer's research → plan → implement) **come from prior knowledge of their READMEs and were not re-fetched this session.** The report writer should verify them against the linked READMEs before quoting.

### Inferences
- Star counts are extremely skewed (Superpowers 330K, Spec Kit 153K) and likely reflect plugin-marketplace distribution and social virality as much as daily use. Ruflo's 82K stars coexist with documented credibility problems, so stars are not evidence of effectiveness.
- The most credible evidence for any tool is first-party engineering write-ups with candid failure reporting (Anthropic's C compiler; incident.io). None of the third-party frameworks has a comparably detailed, metrics-bearing public case study that was found here.
- Anthropic has been absorbing community patterns into the product: worktree isolation, Agent Teams (which resemble the Gas Town / claude-flow "swarm" idea), and the official Ralph plugin. This likely reduces the need for heavyweight third-party orchestrators for many teams.

### Gaps
- No independent benchmark compares these orchestrators against plain Claude Code or subagents on the same tasks.
- Download and install counts (npm, plugin marketplace) were not collected.
- Yegge's original "Welcome to Gas Town" post was not fetched. Its role names, cost figures, and stability claims rest on secondary coverage.
- No named company case study was found for BMAD, Spec Kit, Agent OS, SuperClaude, Vibe Kanban, oh-my-claudecode, or ccmanager.

---

## Q3. Recurring patterns

### Takeaway
Five patterns recur: (1) parallel sessions in isolated worktrees or containers with a human or git as the merger; (2) an orchestrator with specialist subagents (explore/research, architect, reviewer lenses such as security, performance, and tests); (3) spec/plan-first pipelines where plan approval gates implementation; (4) "loop until a verifier passes" (Ralph, the C compiler harness); and (5) separate verifier or review agents and hooks as quality gates. The consistent lesson is that **the verifier and task decomposition matter more than the number of agents**.

### Cited Findings
- **Loop plus oracle:** a test suite, plus a known-good oracle (GCC), plus task-lock files enabled 16-agent parallelism. Without an oracle, agents converged on the same bug. — [Anthropic Engineering](https://www.anthropic.com/engineering/building-c-compiler)
- **Plan-first:** incident.io says Plan Mode is what makes parallel sessions feasible. — [incident.io](https://incident.io/blog/shipping-faster-with-claude-code-and-git-worktrees)
- **Plan approval in teams:** Agent Teams support "plan before implementing," with teammates sending plan-approval requests to the lead. — [Claude Code Docs](https://code.claude.com/docs/en/agent-teams)
- **Multi-lens review:** a fan-out review with security, performance, maintainability, and testing subagents merged by the main agent (Kurly), mirrored by the official docs' "parallel code review" example (security, performance, and test coverage teammates) and "competing hypotheses" debugging with 5 adversarial teammates. — [Kurly](https://helloworld.kurly.com/blog/vibe-coding-with-claude-code/); [Claude Code Docs](https://code.claude.com/docs/en/agent-teams)
- **Hook-based gates:** `TaskCompleted` and `TeammateIdle` hooks block completion until checks pass. — [Claude Code Docs](https://code.claude.com/docs/en/agent-teams)
- **Rules as skills:** recurring corrections are encoded as skills or rule-checkers rather than relying on prompts. — [Kurly](https://helloworld.kurly.com/blog/vibe-coding-with-claude-code/)
- **Hierarchical orchestration:** a Korean guide recommends hierarchy (intermediate orchestrators) once there are more than ~10 subagents. It also notes that subagents report only to the orchestrator and do not talk to each other (Agent Teams changes this). — [WikiDocs Claude Code guide ch.13](https://wikidocs.net/332776)
- **Recurring failure modes:**
  - Same-file edits and overwrites. — [Claude Code Docs](https://code.claude.com/docs/en/agent-teams); [Anthropic](https://www.anthropic.com/engineering/building-c-compiler)
  - Local resource contention across worktrees (DBs, ports). — [incident.io](https://incident.io/blog/shipping-faster-with-claude-code-and-git-worktrees)
  - Long-spec dropout and convention drift. — [Kurly](https://helloworld.kurly.com/blog/vibe-coding-with-claude-code/)
  - Agents declaring done when tests pass. — [Anthropic](https://www.anthropic.com/engineering/building-c-compiler)
  - Leads doing the work themselves or stopping early. — [Claude Code Docs](https://code.claude.com/docs/en/agent-teams)

### Inferences
- "Planner → implementer → tester → reviewer" role pipelines are widely promoted by frameworks, but the best-evidenced successes use simpler structures: independent parallel workers plus a strong automated verifier, or a human reviewer and merger.

### Gaps
- No controlled comparison of role-pipeline frameworks versus a single agent with good tests was found.

---

## Q4. Claude Code orchestration in CI/CD / headless production pipelines

### Takeaway
The clearest production example of multi-session, headless Claude orchestration is Spotify's Honk (Agent SDK in Kubernetes, prompt → merged PR at hundreds of PRs/month). Beyond that, CI use is mostly the official `claude-code-action` for PR review and implementation, plus generic how-to guides. No named team was found publishing a full multi-stage (plan → implement → test → review → release) headless pipeline with metrics.

### Cited Findings
- **Spotify Honk:** Claude Agent SDK sessions in a custom harness on Kubernetes pods running concurrently, opening PRs after builds and tests pass. 1,500+ merged PRs by Nov 2025; vendor-reported 650+ PRs/month. — [Spotify Engineering](https://engineering.atspotify.com/2025/11/spotifys-background-coding-agent-part-1); [Anthropic](https://claude.com/customers/spotify)
- **Official GitHub Action:** `anthropics/claude-code-action` wraps headless runs and handles comment/commit/PR plumbing (10,165 stars). — [GitHub](https://github.com/anthropics/claude-code-action); [Claudefolio guide](https://claudefolio.com/guides/claude-code-in-ci-headless-sdk-github-actions)
- **Headless constraint:** Agent Teams teammates are not spawned in `-p`/SDK mode; named subagents run as ordinary subagents there. Multi-agent CI therefore relies on subagents or external orchestration. — [Claude Code Docs](https://code.claude.com/docs/en/agent-teams)
- **CI as gate:** the C compiler project added a stricter CI pipeline after regressions. — [Anthropic Engineering](https://www.anthropic.com/engineering/building-c-compiler)
- **Architecture proposals, not deployments:** "production architecture" articles (gateway, sandboxed headless runner, validator, Actions merge gate) are design proposals, not documented deployments. — [markaicode](https://markaicode.com/architecture/claude-code-production-architecture/)

### Inferences
- Production adoption favors narrow, high-volume task types (migrations, dependency bumps) with automated verification and human PR review, rather than end-to-end autonomous feature pipelines.

### Gaps
- No named company publication was found describing a full multi-stage Claude Code CI pipeline with quantitative outcomes. A post titled "219 PRs in one day from 200+ parallel subagents across 35 repos" was referenced second-hand, but the original could not be located. — [DEV Community mention](https://dev.to/stacknotice/git-worktrees-claude-code-run-parallel-ai-agents-on-the-same-repo-2026-mga)

---

## Q5. Korean-language practitioner cases

### Takeaway
The only confirmed primary Korean company write-up found with substantive subagent orchestration detail is **Kurly (컬리)** (Dec 2025): multi-review subagent fan-out, domain-parallel Explore agents, and rule-checker skills, with no metrics. Woowahan (배민), Toss, and Karrot (당근) are mentioned in secondary roundups as Claude Code adopters, but primary posts describing subagent orchestration were not confirmed. Individual Korean developers have published worktree and Agent Teams parallelism reports.

### Cited Findings
- **Kurly Tech Blog (Dec 17, 2025):** see the details under Q1. — [helloworld.kurly.com](https://helloworld.kurly.com/blog/vibe-coding-with-claude-code/)
- **Woowahan (우아한형제들) tech blog:** features a 4-week, zero-downtime migration of the 70K-line 배민 이벤트메이커 "with AI agent collaboration," automated test/design QA, and a 1% progressive rollout. It was **not confirmed** whether the post names Claude Code or uses subagents. — [techblog.woowahan.com](https://techblog.woowahan.com/)
- **Woowahan "CLAYDesign" (unverified):** a weekly roundup cites a Woowahan case with about 3.8M tokens/day saved. — [techsuda weekly top5, Dec 1 2026](https://www.techsuda.com/tech-blog-top5-20261201/) [Secondary, unverified]
- **Toss, Karrot, Kurly roundup:** the newsletter "AI Native News" ran an item titled "토스·당근·컬리가 선택한 Claude Code" (a summary, not a primary source). — [openmaru AI Native News](https://www.openmaru.io/ai-native-news-68/)
- **Hyperithm (하이퍼리즘) tech blog:** an advanced Claude Code guide explaining how the main session delegates to subagents by name and description. — [tech.hyperithm.com](https://tech.hyperithm.com/claude_code_guides_2)
- **SK DevOcean:** an introductory Claude Code article. — [DevOcean](https://devocean.sk.com/blog/techBoardDetail.do?ID=167718&boardType=techBlog)
- **Individual developers:**
  - "12배 병렬 개발": 3 worktrees × 3–4 Agent Teams teammates each. The Electron build test became the bottleneck and was run sequentially. The "12x" is the author's own arithmetic. — [GPTers](https://www.gpters.org/dev/post/12x-parallel-development-claude-JEr2GK2Yya8YSwd)
  - Unity: worktree plus symlink design to avoid Domain Reload, with a human verifying and merging. — [velog](https://velog.io/@zaffre/%EA%B2%8C%EC%9E%84%EA%B0%9C%EB%B0%9C%EA%B3%BC-AI-%EC%9C%A0%EB%8B%88%ED%8B%B0xClaude-Code-%EB%B3%91%EB%A0%AC-%EC%97%90%EC%9D%B4%EC%A0%84%ED%8A%B8-%EC%84%A4%EA%B3%84)
  - A worktree skill automating env copying, port isolation, Docker DB separation, E2E, and Slack notifications. — [kichang.info](https://kichang.info/blog/claude-code-worktree-skill)
  - A conservative developer's product release with agents (Mar 29, 2026). — [jonghoonpark.com](https://jonghoonpark.com/2026/03/29/agentic-engineering)
  - 82 practical tips on combining subagents, skills, hooks, and workflows. — [박재홍의 실리콘밸리 (WikiDocs)](https://wikidocs.net/blog/@jaehong/11948/)
- **Korean-authored tool:** oh-my-claudecode (Yeachan-Heo) is a major Korean-origin orchestration tool (41K stars). — [GitHub](https://github.com/Yeachan-Heo/oh-my-claudecode)

### Inferences
- Korean company-level disclosure lags US examples. Published content is mostly guides and convention or quality practices rather than metrics-bearing multi-agent pipelines.

### Gaps
- No primary Toss (toss.tech), Kakao (tech.kakao.com), Karrot (당근), or Naver (D2) post on Claude Code subagent/orchestration usage was located in this session's searches. A direct site search of each blog is recommended.
- The Woowahan event-maker migration's tooling (Claude Code or not) and the CLAYDesign figures are unverified.
