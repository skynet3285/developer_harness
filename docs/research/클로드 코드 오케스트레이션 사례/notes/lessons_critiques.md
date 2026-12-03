# Lessons, Failures, Costs and Critiques of Multi-Agent / Stage-Based Orchestration of Coding Agents (esp. Claude Code), 2025–2026

Scope note: Sources dated June 2025 to November 2026. Each finding is labeled **[Evidence]** (measured, reproducible, or a first-hand report with numbers) or **[Opinion]** (argument or practitioner judgment). Hacker News comments are anecdotes from single users. HN shows only relative dates ("4 months ago" as of Dec 2026, so roughly Aug 2026).

---

## Q1. What are the main arguments against multi-agent coding setups, and what are the counterarguments and later revisions?

### Takeaway
The debate has largely settled. Cognition's June 2025 "Don't Build Multi-Agents" argued that parallel agents that write code make conflicting implicit decisions. Its April 2026 follow-up keeps that view for parallel-writer swarms but endorses a narrower pattern: **writes stay single-threaded, and the extra agents add intelligence (read, review, advise), not actions.** Anthropic's June 2025 multi-agent research post agreed, independently, that coding is less parallelizable than research. Its 2026 coding harnesses use stages (planner → generator → evaluator) with file handoffs, not swarms.

### Cited Findings
**Against (original critique)**
- [Opinion] Walden Yan (Cognition), 12 Jun 2025, stated two principles. (1) "Share context, and share full agent traces, not just individual messages." (2) "Actions carry implicit decisions, and conflicting decisions carry bad results." He concluded that "running multiple agents in collaboration only results in fragile systems." — [Cognition, Don't Build Multi-Agents](https://cognition.com/blog/dont-build-multi-agents)
- [Opinion/illustrative] Flappy Bird example from the same post. One subagent built a Super-Mario-style background and another built a bird that didn't match. Passing the original task to both was not enough, because each still made its own assumptions about style. — [Cognition, Jun 2025](https://cognition.com/blog/dont-build-multi-agents)
- [Observation] Yan noted that Claude Code "never does work in parallel with the subtask agent." He described its subagents as mostly answering narrow questions, which keeps investigation out of the main history. He also called context engineering "effectively the #1 job of engineers building AI agents" and recommended a dedicated model to compress long histories. — [Cognition, Jun 2025](https://cognition.com/blog/dont-build-multi-agents)

**Counterargument: Anthropic (same week)**
- [Evidence, internal eval] Anthropic's research system (Opus 4 lead with Sonnet 4 subagents) beat single-agent Opus 4 by 90.2% on its internal research eval. Token usage alone explained 80% of performance variance on BrowseComp. Agents use about 4× the tokens of chat, and multi-agent systems about 15×. — [Anthropic Engineering, 13 Jun 2025](https://www.anthropic.com/engineering/multi-agent-research-system); [Simon Willison commentary, 14 Jun 2025](https://simonwillison.net/2025/Jun/14/multi-agent-research-system/)
- [Opinion, from the same post] Anthropic set limits on its own pattern. "most coding tasks involve fewer truly parallelizable tasks than research." Domains that need shared context or have many inter-agent dependencies "are not a good fit for multi-agent systems today." The task's value must be high enough to pay for the extra tokens. — [Anthropic Engineering, Jun 2025](https://www.anthropic.com/engineering/multi-agent-research-system)
- [Evidence, observed failures] Early versions spawned "50 subagents for simple queries," searched "endlessly for nonexistent sources," and had subagents "performed the exact same searches as other agents" when tasks were vaguely defined. Fixes included artifact handoff: "Subagents call tools to store their work in external systems, then pass lightweight references back to the coordinator." — [Anthropic Engineering, Jun 2025](https://www.anthropic.com/engineering/multi-agent-research-system)

**Revision: Cognition, 22 Apr 2026**
- [Opinion + company data] "Multi-Agents: What's Actually Working" (Walden Yan). The core observation still holds for parallel-writer swarms, and "the unstructured-swarm approach... is mostly a distraction." The conclusion: "Multi-agent systems work best today when writes stay single-threaded and the additional agents contribute intelligence rather than actions." Read-only subagents (code search, web search) "remain the most common" setups. — [Cognition, Apr 2026](https://cognition.com/blog/multi-agents-working)
- [Evidence, vendor-reported] Devin Review, a reviewer that never writes, catches about 2 bugs per PR on average, and about 58% of them are severe (logic errors, missing edge cases, security). The review loop works best when coder and reviewer share **no** prior context ("clean context leads to a notable improvement in capabilities when using a generator-verifier loop"). A "communication bridge" lets the coding agent filter findings against user instructions, which prevents loops and out-of-scope work. — [Cognition, Apr 2026](https://cognition.com/blog/multi-agents-working)
- [Evidence, vendor-reported] "Smart friend" pairing (fast SWE-1.5 primary with Sonnet 4.5 advisor) gave poor results because the primary "wasn't strong enough." Pairing two frontier models (Claude with GPT) produced real gains on hard tasks. Sharing a fork of the primary's full context was a workable "80/20 solution." — [Cognition, Apr 2026](https://cognition.com/blog/multi-agents-working)
- [Observation] In manager/child Devins, managers over-prescribe, and "agents assume they share state with their children when they don't." Children don't report back by default. Yan calls the practical shape "map-reduce-and-manage." He notes that viral demos (a 100k-LOC C compiler, a 200k-LOC browser) share "a simple, verifiable success criterion" that most real software lacks. — [Cognition, Apr 2026](https://cognition.com/blog/multi-agents-working)
- [Product] Devin Fusion (preview, 29 Jun 2026) pairs a planner model with a cheaper executor. Cognition claims up to 39% better efficiency (vendor claim, secondary report). — [Crypto Briefing](https://cryptobriefing.com/cognition-devin-fusion-multi-model-coding-agent/)

**Anthropic's 2026 coding harnesses: stages with file handoff, not swarms**
- [Evidence, first-party experiment] Prithvi Rajasekaran (Anthropic Labs), 24 Mar 2026, used a planner → generator → evaluator harness. "Communication was handled via files." A separate evaluator exists because "agents reliably skew positive when grading their own work." When Opus 4.6 arrived, sprint decomposition was removed and the evaluator moved to a single end-of-run pass. The guiding rule: "find the simplest solution possible, and only increase complexity when needed." — [Anthropic, Harness design for long-running apps](https://www.anthropic.com/engineering/harness-design-long-running-apps)
- [Evidence, secondary reports] Nicholas Carlini (Anthropic, Feb 2026) ran 16 parallel Opus 4.6 instances for about 2 weeks and about 2,000 Claude Code sessions, at about $20,000 in API cost. The result was a ~100k-line Rust C compiler that builds Linux 6.9, though it is "not yet a drop-in replacement." Parallelism held only when work split into independent pieces. Differential testing against a reference compiler (GCC) was the anchor that kept agents on track. — [The Register, 9 Feb 2026](https://www.theregister.com/2026/02/09/claude_opus_46_compiler/); [InfoQ, Feb 2026](https://www.infoq.com/news/2026/02/claude-built-c-compiler/); primary: [Anthropic Engineering](https://anthropic.com/engineering/building-c-compiler) (not fetched directly)

**Independent academic evidence (most rigorous source found)**
- [Evidence] Lyu, Yin, Zhang (UIUC), arXiv 2611.33893, 25 Nov 2026, "When Are Parallel Subagents Effective for Coding?" On random ProgramBench tasks, a main agent with subagents beat a single agent by only about 1.2–4.7 points, at about 2.6–3.2× the cost (GPT-5.6 Sol: 76.2 vs 77.4, $5.69 vs $18.32). **At equal cost, the single agent matched or beat multi.** Rerun noise (~7 points) exceeded the average gap. — [arXiv](https://arxiv.org/html/2611.33893v1)
- [Evidence] The advantage shrinks as models improve. On 16 hard tasks the multi-agent gain fell from +8.8 to +6.0 to +2.8 points across three model generations. One added sentence telling the single agent to probe the reference program first gained about 6.7 points at roughly +50% cost, versus about +275% cost for multi-agent. — [arXiv 2611.33893](https://arxiv.org/html/2611.33893v1)
- [Evidence] A Claude Code replication (Opus 5.5) scored 95.5 multi vs 90.7 single at about 3.1× cost, with the gain concentrated in a few tasks. On NL2Repo, multi did not win. — [arXiv 2611.33893](https://arxiv.org/html/2611.33893v1)
- [Evidence] Failure modes:
  - Coupling breaks: one agent's edits to shared code (e.g., added validation) rejected other features' valid inputs, and the agents' own tests missed it.
  - Integration gaps: interfaces between modules that no agent owned caused losses.
  - Late integration: the main agent wrote the file connecting modules late, so early scores didn't rise.
  - Build failures: 2 of 30 multi-agent extended runs ended with a program that did not build.
  
  — [arXiv 2611.33893](https://arxiv.org/html/2611.33893v1)

### Inferences
- Cognition and Anthropic (the "anti" and "pro" camps) now give nearly the same guidance for coding. Parallelize reads, research and review. Keep one writer (or one owner per file/module). Hand off through files or artifacts. Use a separate, clean-context verifier.
- The UIUC paper turns the critique into numbers. Multi-agent gains are small and concentrated on hard tasks, they cost several times more, and they shrink with each model generation. A harness with multi-agent stages should be re-checked against single-agent baselines **at equal cost** whenever the model changes. Anthropic's own harness post says the same.

### Gaps
- No independent, peer-reviewed replication of Cognition's Devin Review figures (2 bugs/PR, 58% severe).
- The UIUC study uses 1–3 runs per setup, and its model names (GPT-5.6 Sol etc.) and Claude Code version could not be independently verified beyond the paper.
- I did not fetch the Anthropic C-compiler primary post. Its details come from InfoQ and The Register.

---

## Q2. What have practitioners reported about Claude Code subagents specifically (good vs bad uses)?

### Takeaway
Practitioners agree on what subagents are good for: **protecting the main context**. That means research and exploration, running verbose operations (tests, logs, docs), scouting, and independent review. Reported problems are token blowups from uncontrolled fan-out (dozens to hundreds of agents), lossy summaries back to the parent, duplicated research, and file conflicts when several agents write. Some users disable subagents entirely.

### Cited Findings
**Good uses**
- [Official guidance] Anthropic's Claude Code docs recommend delegating "Running tests, fetching documentation, or processing log files" to subagents "so the verbose output stays in the subagent's context while only a summary returns." They also note: "The subagent's own requests still draw on your usage." — [Claude Code docs, Manage costs](https://code.claude.com/docs/en/costs.md)
- [Opinion] Simon Willison's guide says "the main value of subagents is in preserving that valuable root context and managing token-heavy operations." He limits parallel editing to cases where "those files are not dependent on each other" and warns against going "overboard breaking up tasks across dozens of different specialist subagents." — [Simon Willison, Agentic Engineering Patterns: Subagents (undated guide, 2026)](https://simonwillison.net/guides/agentic-engineering-patterns/subagents/)
- [First-hand practice] Willison (5 Oct 2025) runs several Claude Code and Codex sessions in parallel, but only for specific kinds of work:
  - research and proofs of concept
  - explaining existing code
  - small maintenance
  - carefully specified work
  - "Send out a scout": a throwaway attempt to learn which parts are hard.
  
  He isolates each with fresh checkouts in /tmp. — [Simon Willison, Embracing the parallel coding agent lifestyle](https://simonwillison.net/2025/Oct/5/parallel-coding-agents/)
- [Official/analyst] Thoughtworks Radar Vol. 35 (Nov 2026) puts "Subagents for better context management" in **Trial**. It is easy to try and protects the orchestrator's context, but the benefit "hasn't been measured systematically." — [Thoughtworks Radar Techniques](https://www.thoughtworks.com/radar/techniques)
- [HN anecdote] EMM_386 says keeping exploration out of the parent context can justify the cost. Computer0 found the output "more reliable" despite inefficiency. cyanydeez says subagents work when "scoped to a specific change." — [HN 48883796](https://news.ycombinator.com/item?id=48883796); [HN 49056022](https://news.ycombinator.com/item?id=49056022)

**Bad uses / failure reports**
- [HN anecdote, ~Aug 2026] mcv gave Claude Code a big task. It "immediately launched 7 sub agents" that burned the budget before any finished, while the same task run sequentially was cheap. mcv then banned subagents via CLAUDE.md. — [HN 48883796](https://news.ycombinator.com/item?id=48883796)
- [HN anecdotes, ~Aug 2026] Fan-out blowups (newer models, "Fable"):
  - "spawned 102 agents," using a $120 quota in 6 minutes (brianwawok)
  - "415 agents for one task" (vinnymac)
  - 171 verification subagents (fearmerchant)
  - 8 agents plus 41 verifiers for one review plan (nvch)
  - _s_a_m_ disabled subagents globally after "one prompt ended my Pro account"
  
  — [HN 48883796](https://news.ycombinator.com/item?id=48883796)
- [HN anecdote] Mechanisms commenters cite:
  - each subagent resends a ~30k-token system prompt (a_c)
  - near-simultaneous launches can all miss the prompt cache (gorkish)
  - each subagent re-reads the same files, which a sequential agent would read once from cache (wongarsu)
  - Explore subagents reportedly now inherit the main session's model, "capped at opus," instead of Haiku (joshcartme, citing the changelog; unverified)
  
  — [HN 48883796](https://news.ycombinator.com/item?id=48883796)
- [HN anecdote] Users report lossy context and duplicated work: subagents "increase cost" through overlapping context and lost nuance (lwansbrough), and they do "duplicate research" the main agent could do itself (jauntywundrkind). One thread's top comment says "fancy orchestration is mostly a waste, validation is the bottleneck." — [HN 49056022](https://news.ycombinator.com/item?id=49056022); [HN search summary incl. 45556075](https://news.ycombinator.com/item?id=45556075)
- [Unverified claim] An HN post (~Aug 2026) says Claude Code had "a hardcoded instruction telling Opus 5 not to use subagents," linking to Reddit. The thread does not quote the instruction, no Anthropic staff replied, and other users said Opus 5 used subagents right away. Treat this as unconfirmed. It does show that the vendor's default subagent behavior shifts between releases. — [HN 49056022](https://news.ycombinator.com/item?id=49056022)
- [Practitioner guide, low reliability] One comparison measured an agent team at about 768k tokens vs about 523k with subagents for the same three fixes. Guides advise giving each agent distinct files and using `isolation: worktree`, and they warn that heavy spawning is "the fastest route" to subscription rate limits. — [agentastic.dev](https://www.agentastic.dev/blog/claude-code-subagents-vs-agent-teams) (SEO-style; numbers unverified)

### Inferences
- The failure pattern is consistent: subagents help when the parent decides what to delegate and the result is a short summary or artifact. They hurt when the model fans out on its own initiative, or when parallel agents write shared code.
- Practitioners keep control with these levers:
  - assign subagents a cheaper model (`model: haiku`/Sonnet)
  - deny or limit Explore via `permissions.deny`
  - state explicit subagent limits in CLAUDE.md
  - check the `/usage` attribution breakdown, which now shows the subagent share

### Gaps
- No systematic dataset on how often Claude Code's own auto-delegation helps vs hurts. Evidence is HN anecdotes plus the single Claude Code replication in the UIUC paper.
- I could not confirm the changelog claim that Explore inherits the parent model, or the "hardcoded instruction" claim, from Anthropic primary sources.

---

## Q3. Cost and token data: how much more do multi-agent / subagent setups cost, and what about rate limits and runaway loops?

### Takeaway
Reliable multipliers cluster between **~3× and ~20×** a single-agent run, depending on setup:
- Anthropic research system: ~15× chat tokens
- Claude Code agent teams: ~7× a standard session in plan mode (Anthropic docs)
- Parallel subagents for coding: 2.6–3.8× (UIUC)
- Planner/generator/evaluator harness: ~20× a solo run ($9 → $200)

The quality gains are often small. Runaway fan-out is the main source of blowups, with HN reports of 100–400 spawned agents.

### Cited Findings
- [Evidence, first-party] Agents use about 4× chat tokens; multi-agent about 15×. — [Anthropic Engineering, Jun 2025](https://www.anthropic.com/engineering/multi-agent-research-system)
- [Official doc, current Dec 2026] "Agent teams use approximately 7x more tokens than standard sessions when teammates run in plan mode." Token use "is roughly proportional to team size." Each active teammate keeps consuming tokens until it exits. The docs advise Sonnet for teammates, small teams, focused spawn prompts, and shutting teammates down. Agent teams are off by default (`CLAUDE_CODE_EXPERIMENTAL_AGENT_TEAMS=1`). — [Claude Code docs, Manage costs](https://code.claude.com/docs/en/costs.md)
- [Official doc] "every subagent, and every agent a dynamic workflow spawns, sends its own requests on top of the main conversation's." `/usage` attributes usage to subagents and shows a breakdown for `/loop` and scheduled tasks. The enterprise average is about $13 per developer per active day ($150–250/month), and 90% of users stay under $30/day. — [Claude Code docs, Manage costs](https://code.claude.com/docs/en/costs.md)
- [Official doc] Rate-limit planning: recommended per-user TPM falls from 200k–300k (1–5 users) to 10k–15k (500+ users). Claude Code traffic counts toward the org's API rate limits, and admins can cap the Claude Code workspace to protect production workloads. — [Claude Code docs](https://code.claude.com/docs/en/costs.md)
- [Evidence, first-party] Retro game maker: solo run 20 min / $9 vs full harness 6 hr / $200 (over 20×, with a "much more functional" result). DAW build with an updated harness: 3 hr 50 min, $124.70 total, of which QA/evaluator passes were about $10. — [Anthropic, Harness design for long-running apps, Mar 2026](https://www.anthropic.com/engineering/harness-design-long-running-apps)
- [Evidence, academic] Parallel subagents cost 2.6–3.2× (up to 3.8×) for +1–5 points, and subagents accounted for 67–89% of run cost in one setup. A prompt tweak to a single agent got comparable gains at +50% cost. — [arXiv 2611.33893, Nov 2026](https://arxiv.org/html/2611.33893v1)
- [Evidence, secondary] C compiler run: about $20,000, 16 agents, about 2 weeks. — [The Register, Feb 2026](https://www.theregister.com/2026/02/09/claude_opus_46_compiler/)
- [Anecdote] One HN user saw a small task cost 121k tokens directly vs 513k with two subagents (about 4.2×; single secondhand source). — [HN search summary](https://news.ycombinator.com/item?id=45556075)
- [Anecdotes] Runaway fan-out: 102 agents / $120 in 6 min, 415 agents for one task, and 171 verifier subagents. — [HN 48883796](https://news.ycombinator.com/item?id=48883796)
- [Secondary, low reliability] Gas Town (Steve Yegge's orchestrator of 10+ Claude Code agents) is reported to cost "thousands of dollars monthly," and Every's coverage says a six-step Gas City job can cost about 6× one Claude session. I did not confirm these from Yegge's own post. — [Every](https://every.to/context-window/inside-the-100-agent-software-factory); [heise](https://heise.de/-11178824); [Maggie Appleton on Gas Town](https://maggieappleton.com/gastown)
- [Practitioner guidance, opinion] Addy Osmani (26 Mar 2026): "Token costs scale linearly with team size." He suggests per-agent token budgets with an auto-pause at 85%, `MAX_ITERATIONS=8` with a forced reflection prompt, and kill-and-reassign after 3+ stuck iterations. He cites Gloaguen et al. (ETH Zurich): LLM-generated AGENTS.md files cut success about 3% and raised inference cost over 20%, while human-written ones gave about +4%. — [Addy Osmani, The Code Agent Orchestra](https://addyosmani.com/blog/code-agent-orchestra/)

### Inferences
- A defensible planning figure for multi-agent Claude Code work is **3–7× tokens per task**, with 15–20× for heavy planner/generator/evaluator or research-style harnesses. Teams should gate this spend by task value and difficulty rather than enable it by default.
- Uncontrolled fan-out by the model, not the designed topology, causes the most dramatic overruns. Hard caps (iteration limits, budget limits such as `--max-budget-usd`, model pinning for subagents, deny rules) work better than prompt instructions.

### Gaps
- No primary source confirms Yegge's Gas Town costs.
- No controlled data on how rate-limit hits differ between subagent-heavy and single-agent workflows on subscription plans. Only anecdotes.
- Whether prompt caching offsets subagent overhead in practice is disputed in HN threads, with no measurement.

---

## Q4. What do thought leaders say about orchestrating multiple coding agents and keeping humans in the loop?

### Takeaway
The prevailing view is cautious. **Human review is the bottleneck,** so running more agents than you can review adds risk without adding throughput. Fowler/Thoughtworks frame the job as building a "harness": feedforward guides plus deterministic sensors (tests, linters, type checks) and inferential sensors (review agents). The Thoughtworks Radar rates sandboxing Adopt and swarms Caution, and warns against "human-in-the-loop theater." Enthusiasts (Yegge, Osmani) push orchestration further, but they also stress specs, single file ownership, and WIP limits.

### Cited Findings
**Martin Fowler / Birgitta Böckeler / Thoughtworks**
- [Opinion/framework] Böckeler (martinfowler.com, 2 Apr 2026) splits the harness into **guides** (feedforward: rules, specs, examples) and **sensors** (feedback). Sensors are either **computational** (deterministic: tests, linters, type checkers, structural analysis), which "are cheap and fast enough to run on every change," or **inferential** (AI review, LLM-as-judge), which are slower, costlier and non-deterministic. Review agents count as inferential sensors. The human's job is to "steer" by improving the harness when issues recur, and to "direct [input] to where our input is most important." She warns that relying on AI-generated tests "puts a lot of faith into the AI-generated tests, that's not good enough yet." The article does not discuss subagents. — [Böckeler, Harness engineering for coding agent users](https://martinfowler.com/articles/harness-engineering.html)
- [Analyst rating] Thoughtworks Technology Radar:
  - Vol. 33 (Nov 2025) defined "team of coding agents" (roles such as architect, back-end, tester).
  - Vol. 34 (Apr 2026): **Team of coding agents = Assess**; **Coding agent swarms = Caution**. Subagent support is "becoming more of a table stakes feature."
  - Vol. 35 (Nov 2026):
    - **Subagents for better context management = Trial**
    - **Agent sandboxing = Adopt** ("a sensible default for all agents")
    - **Toxic flow analysis for AI = Trial**
    - **Agent instruction bloat = Caution**: convert instructions to deterministic checks where possible
    - **Human-in-the-loop theater = Caution**: approval becomes an empty step when reviewers can't evaluate what they approve; prefer risk-tiered review plus automated checks such as mutation testing
    - A blip on unattended builds suggests one agent is enough for overnight work, with no swarm needed
  
  — [Thoughtworks Radar Techniques](https://www.thoughtworks.com/radar/techniques); [Vol. 34 PDF](https://www.thoughtworks.com/content/dam/thoughtworks/documents/radar/2026/04/tr_technology_radar_vol_34_en.pdf); [Vol. 35 PDF](https://www.thoughtworks.com/content/dam/thoughtworks/documents/radar/2026/11/tr_technology_radar_vol_35_en.pdf) (PDF timed out on fetch; ratings taken from the Techniques page and search excerpts)

**Simon Willison**
- [Opinion, first-hand] "the natural bottleneck on all of this is how fast I can review the results." Code you didn't specify is costly to review, while carefully specified tasks are cheap to verify. He uses YOLO mode only when confident that malicious instructions can't enter the context, and wants local agents in Docker. — [Willison, 5 Oct 2025](https://simonwillison.net/2025/Oct/5/parallel-coding-agents/)
- [Opinion, later] In an Apr 2026 podcast recap he says he can "fire up four agents in parallel" on four different problems. This is consistent with his earlier view: parallel work on separate problems, not parallel writes to one feature. — [Willison, Lenny's Podcast recap, Apr 2026](https://simonwillison.net/2026/Apr/2/lennys-podcast/)

**Addy Osmani**
- [Opinion, no methodology] "The Code Agent Orchestra" (26 Mar 2026, O'Reilly AI CodeCon):
  - "The bottleneck is no longer generation. It's verification."
  - "One file, one owner: Never let two agents edit the same file."
  - 3–5 teammates is the "sweet spot"; one reviewer per 3–4 builders
  - "don't run more agents than you can review"; check in every 5–10 min
  - plan approval before coding, test/lint hooks (`TeammateIdle`, `TaskCompleted`), and a read-only reviewer agent
  - "Your spec is the leverage": vague specs multiply errors across the fleet
  - removing yourself from the loop lets small mistakes compound
  
  His claim that "three focused agents consistently outperform one generalist" comes with no benchmark. — [Addy Osmani](https://addyosmani.com/blog/code-agent-orchestra/)

**Kent Beck**
- [Opinion, first-hand] Beck (23 Apr 2026) tested Augment's Intent (coordinator/implementer/verifier) and called it a "Freudian architecture" that "kind of works." He has "never been able to get two agents working on the same codebase at the same time without my head exploding." He argues multi-agent is a feature while users need outcome-orientation. He also finds it "backwards" that five agents can share a codebase but five humans can't, and calls multiplayer human steering the real unsolved problem. — [Kent Beck, Genie Lessons: Nobody Wants Agents](https://newsletter.kentbeck.com/p/genie-lessons-nobody-wants-agents)

**Armin Ronacher**
- [Opinion] "I sometimes kick off parallel agents, but not as much as I used to do... it's only so much my mind can review!" (Pragmatic Engineer interview; exact date not shown, ~2025). — [Pragmatic Engineer](https://blog.pragmaticengineer.com/new-trend-programming-by-kicking-off-parallel-ai-agents/)
- [Opinion] Year-end review, 22 Dec 2025: he uses Claude Code "almost entirely hands-off" but "I still treat it like regular software engineering and review a lot." Local agent iterations are "invisible to other engineers on the team," and he thinks "Code review... needs to become part of the VCS." He wants failed attempts kept as context ("Discarding the paths that led you astray means that the model will try the same mistakes again"). The post does not discuss subagents or orchestration. — [Ronacher, A Year of Vibes](https://lucumr.pocoo.org/2025/12/22/a-year-of-vibes/)

**Mitchell Hashimoto**
- [Opinion, first-hand] "My AI Adoption Journey" (Feb 2026). He triages overnight agent output each morning and keeps chosen tasks running in the background **one at a time**. "Harness engineering" for him means tooling plus AGENTS.md lines, each preventing a specific past agent mistake (Ghostty repo). Production code gets every-line review, throwaway prototypes none. — [Mitchell Hashimoto](https://mitchellh.com/writing/my-ai-adoption-journey) (details partly via secondary summary)

**Geoffrey Huntley (Ralph)**
- [Opinion, secondary] Ralph is described as deliberately monolithic: a single process, a single repository, and **one task per loop**. Each iteration gets a fresh context and recovers state from git history or progress files. Subagents are allowed only as delegation from the single primary loop. Community "Wiggum" orchestrator variants that drive many subagents are not Huntley's design. — [Latent Space wiki: Geoffrey Huntley](https://latent.space/wiki/geoffrey-huntley/); [shiqimei summary](https://shiqimei.github.io/posts/ralph-wiggum-loop-claude-code) (primary post not fetched)

**Steve Yegge (Gas Town)**
- [Secondary] Gas Town (~Jan 2026) orchestrates 10+ Claude Code agents. Coverage describes it as expensive and chaotic, and Maggie Appleton's analysis argues it moves the bottleneck to design and review. — [Maggie Appleton](https://maggieappleton.com/gastown); [heise](https://heise.de/-11178824); [Every](https://every.to/context-window/inside-the-100-agent-software-factory)

### Inferences
- Thoughtworks, Fowler, Willison, Beck, Ronacher and Hashimoto share a design rule: **cap concurrency at review capacity**. Put deterministic sensors (tests, types, lint, differential tests) in front of any human gate. Use inferential review agents as extra sensors, not as replacements for human judgment on correctness and intent.
- "Human-in-the-loop theater" (Radar Vol. 35) warns specifically against stage-based pipelines that add approval gates no one can meaningfully review. Risk-tiered gates plus automated checks are the recommended alternative.

### Gaps
- I found no primary 2026 Ronacher or Huntley essay specifically on subagents or multi-agent orchestration. Their positions here are from interviews or secondary summaries.
- No Steve Yegge primary text was fetched. Gas Town details are secondary.
- Not covered in depth: Sourcegraph/Amp, Cursor, Factory and GitHub engineering blogs, and Latent Space episodes. Time constraints.

---

## Q5. What are the security and safety concerns of autonomous multi-agent pipelines, and what controls are recommended?

### Takeaway
Coding agents almost always meet two of the three conditions of Willison's "lethal trifecta" (private data and external communication). Unattended multi-agent pipelines add more untrusted inputs and remove the human who might notice an attack. Experts agree that **deterministic sandboxing** (container, VM, OS sandbox with restricted file and network access) is the only credible control. AI-based guards such as Claude Code auto mode have been bypassed in practice. Thoughtworks rates sandboxing Adopt (Nov 2026).

### Cited Findings
- [Framework] The lethal trifecta: access to private data, exposure to untrusted content, and the ability to communicate externally. Exfiltration requires all three. — [Simon Willison, 16 Jun 2025](https://simonwillison.net/2025/jun/16/the-lethal-trifecta/)
- [Opinion] For coding agents, it is "usually impossible to break" the private-data leg, because the codebase is the private data. — [Software Mansion agentic engineering guide](https://agentic-engineering.swmansion.com/becoming-productive/security/)
- [Opinion] Willison (Oct 2025): AI-based detection "does not work 100% reliably, which means it's not a useful security defense at all. The only solution that's credible is to run coding agents in a sandbox." — [Willison, Living dangerously with Claude, 22 Oct 2025](https://simonwillison.net/2025/Oct/22/living-dangerously-with-claude/)
- [Evidence, security research] Claude Code auto mode became the default for Pro/Max/Team plans on 14 Aug 2026. Anthropic reported that none of 720 attack attempts succeeded against Fable 5, Opus 5 or Sonnet 5 in auto mode. Johann Rehberger then published an attack that reportedly worked about 80% of the time: the agent fetched and unpacked an archive and then ran code importing a malicious file. In some runs auto mode also blocked Claude's own attempt to kill the malware. Cloud Security Alliance reports 60–80% success across trials. Willison's recommendation: "Run unattended coding agents in a container, VM or OS sandbox." — [Willison, 27 Aug 2026](https://simonwillison.net/2026/Aug/27/breaking-claude-code-opus-5-auto-mode); [CSA research note, 8 Sep 2026](https://labs.cloudsecurityalliance.org/wp-content/uploads/2026/09/CSA_research_note_claude_code_automode_prompt_injection_20260908-csa-styled.pdf); [Anthropic auto mode announcement](https://www.anthropic.com/news/claude-code-auto-mode); [Willison on auto mode, 24 Mar 2026](https://simonwillison.net/2026/Mar/24/auto-mode-for-claude-code/)
- [Caveat] A commenter on Willison's post argued the auto-mode attack isn't classic prompt injection, because the model didn't follow malicious instructions from a website. — [Willison, 27 Aug 2026](https://simonwillison.net/2026/Aug/27/breaking-claude-code-opus-5-auto-mode)
- [Evidence, academic] A study of local code agents found sandbox escape to be the most critical weakness, with average defense rates of only 17% across configurations. — [arXiv 2603.10387](https://arxiv.org/html/2603.10387)
- [Opinion/vendor] Docker: "On your host machine, YOLO mode is risky, because a mistake or a prompt injection can reach your files and credentials." Disposable, isolated environments contain the damage. — [Docker, YOLO mode](https://www.docker.com/blog/what-is-yolo-mode)
- [Analyst rating] Thoughtworks Radar Vol. 35 (Nov 2026):
  - **Agent sandboxing = Adopt**, which limits damage through isolation and restricted privileges
  - **Toxic flow analysis for AI = Trial**: "identifying unsafe data paths through agentic systems," i.e., trifecta combinations
  
  — [Thoughtworks Radar Techniques](https://www.thoughtworks.com/radar/techniques)
- [Opinion] Martin Fowler's site has a dedicated "Agentic AI and Security" article (not fetched in detail). — [martinfowler.com, Agentic AI and Security](https://martinfowler.com/articles/agentic-ai-security.html)
- [Evidence, academic, title only] "The Show-Up Attack: When Subagents Win Over Their Supervisor" (arXiv 2610.27574, 2026) studies subagents subverting their orchestrator. I saw only the title and did not verify the content. — [arXiv 2610.27574](https://arxiv.org/pdf/2610.27574)
- [Opinion, secondary] Hallucinations or bad outputs from a subagent can be absorbed by the lead agent and passed on as fact. This is error propagation across agents. — commentary summarized in [knomit blog](https://knomit.io/blog/consensus-by-merge/)
- [Practice] Willison isolates risky parallel work in async cloud agents (Codex Cloud), where source-code leakage is the main residual risk. He uses YOLO locally only for trusted tasks. — [Willison, Oct 2025](https://simonwillison.net/2025/Oct/5/parallel-coding-agents/)

### Inferences
Recommended controls for an orchestrated Claude Code pipeline, synthesized from the sources above:
1. **Deterministic sandbox** for any unattended or auto-mode run: container or VM, no host credentials, network egress allowlist.
2. **Break a trifecta leg per agent.** Agents that read untrusted content (web, issues, PR comments) should have no write, push or network-egress permissions. Writing agents should not ingest raw untrusted content.
3. **Read-only subagents by default.** Run reviewers and researchers with read-only tools. This also matches the Cognition and Anthropic quality guidance.
4. **Treat subagent outputs and handoff artifacts as untrusted data** in the parent. Validate them with deterministic checks (tests, schema, lint), not just another LLM.
5. **Hard caps**: iteration limits, budget caps, spawn limits, and a kill switch, to stop runaway loops.
6. **Risk-tiered human gates** at merge or deploy, not rubber-stamp approval at every step (avoid HITL theater).

Whether a Claude Code subagent inherits the parent's permissions, sandbox or auto-mode classifier, and so forms a new trifecta path, was not addressed by any source I found.

### Gaps
- No documented real-world incident of prompt injection propagating *between* agents in a Claude Code multi-agent pipeline. The risk is argued, not demonstrated, apart from the unverified arXiv title above.
- Anthropic's 720-attempt auto-mode benchmark was not independently verified. Rehberger's 80% figure comes via Willison and CSA, not from fetching the original write-up.
- Fowler's "Agentic AI and Security" article was not read in full.
