# Academic and Empirical Research on Multi-Agent / Orchestrator-Based LLM Systems for Software Development (as of Dec 2026)

Notation: [PR] = peer-reviewed venue; [preprint] = arXiv only (no venue found). "(recalled, not re-fetched)" = numbers taken from the cited paper as known before this session and not re-checked against the PDF during this research pass. Verify those before quoting them as exact figures. All other numbers were read from the source page during this session.

## 1. Role-based multi-agent SWE systems vs strong single agents (ChatDev, MetaGPT, AgentCoder, MapCoder, AgileCoder, CodeAgent, SWE-agent, OpenHands, Agentless)

### Takeaway
The 2023–2024 role-based systems (ChatDev, MetaGPT, AgentCoder, MapCoder) reported large gains on function-level benchmarks such as HumanEval and MBPP, but they compared against weak single-shot baselines, not strong single agents with tools. On repository-level benchmarks (SWE-bench Verified), controlled 2025–2026 studies find that generic multi-agent or parallel-subagent setups match or underperform strong single agents. They cost 1.4–3.8x more tokens. The exceptions are learned or tailored orchestrations (BOAD) and long-horizon or hard tasks.

### Cited Findings
**First-generation role-based systems (function-level or "build a small app" tasks)**
- ChatDev (Qian et al., ACL 2024 [PR]) is a "virtual software company" with CEO/CTO/programmer/reviewer/tester roles in chat chains, evaluated on small generated apps (recalled, not re-fetched). It reported an average of about 409.84 s and about $0.30 per generated program, and a "quality" score of 0.3953 vs GPT-Engineer 0.1419 and MetaGPT 0.1523 on its own metric — [arXiv 2307.07924](https://arxiv.org/abs/2307.07924)
- Independent re-evaluation: ChatDev reached only 33.33% correctness on the MAST authors' ProgramDev benchmark — [MAST, arXiv 2503.13657](https://arxiv.org/abs/2503.13657v3)
- MetaGPT (Hong et al., ICLR 2024 [PR]) encodes SOPs with product manager/architect/engineer/QA roles and structured artifacts (PRDs, designs) passed between agents (recalled, not re-fetched). It reported HumanEval Pass@1 85.9% and MBPP 87.7% with GPT-4 — [arXiv 2308.00352](https://arxiv.org/abs/2308.00352)
- AgentCoder (Huang et al., 2023/2024 [preprint]) uses programmer, test-designer and test-executor agents (recalled, not re-fetched). It reported HumanEval 96.3% and MBPP 91.8% with GPT-4. It also claimed lower token overhead than other multi-agent frameworks: about 56.9K tokens on HumanEval vs MetaGPT about 138.2K and ChatDev about 183.7K. The test-designer is kept independent from the code writer to avoid biased tests — [arXiv 2312.13010](https://arxiv.org/abs/2312.13010)
- MapCoder (Islam et al., ACL 2024 [PR]) chains retrieval, planning, coding and debugging agents (recalled, not re-fetched). With GPT-4 it reported HumanEval 93.9%, MBPP 83.1%, APPS 22.0%, CodeContests 28.5% and xCodeEval 45.3% — [arXiv 2405.11403](https://arxiv.org/abs/2405.11403)
- Self-collaboration code generation (Dong et al., TOSEM 2024 [PR]) uses analyst, coder and tester roles (recalled). It reported 29.9–47.1% relative Pass@1 improvement over the same base LLM — [arXiv 2304.07590](https://arxiv.org/abs/2304.07590)
- AgileCoder (Nguyen et al., 2024) is an Agile/Scrum sprint-based multi-agent system with a dynamic code graph; it reports outperforming ChatDev and MetaGPT on HumanEval, MBPP and its ProjectDev set — [arXiv 2406.11912](https://arxiv.org/abs/2406.11912) (exact numbers not verified this session)
- "CodeAgent" is two different papers. Zhang et al. (ACL 2024 [PR]) is a tool-integrated single agent for repo-level code generation. Tang et al. (EMNLP 2024 [PR]) is a multi-agent code-review system — [arXiv 2401.07339](https://arxiv.org/abs/2401.07339); [arXiv 2402.02172](https://arxiv.org/abs/2402.02172)

**Repository-level single-agent and agentless baselines**
- SWE-agent (Yang et al., NeurIPS 2024 [PR]) is a single agent with an "agent-computer interface" (recalled). With GPT-4 Turbo it resolved 12.47% of full SWE-bench — [arXiv 2405.15793](https://arxiv.org/abs/2405.15793)
- Agentless (Xia et al., FSE 2025 [PR]) is a fixed, non-agentic three-phase pipeline: localize, repair, then select a patch by validation (recalled). It reported 27.33% on SWE-bench Lite at about $0.34 per issue with GPT-4o, beating the open-source agent systems of the time at lower cost. It is the standard evidence that a simple fixed workflow can rival agent scaffolds — [arXiv 2407.01489](https://arxiv.org/abs/2407.01489)
- OpenHands (Wang et al., ICLR 2025 [PR]) is a platform with CodeAct generalist agents and agent delegation (e.g., to a browsing agent); its main SWE-bench results come from the single CodeAct agent — [arXiv 2407.16741](https://arxiv.org/abs/2407.16741) (delegation ablation numbers not verified)
- A profile of SWE-bench leaderboard submitters (2025 [preprint]) finds that no single architecture prevails. Warp (71% on Verified) tried multi-agent designs and settled on a single primary agent as more consistent — [arXiv 2506.17208](https://arxiv.org/pdf/2506.17208)
- AI Agents That Matter (Kapoor et al., 2024 [preprint, later TMLR]) argues that agent evaluations must be cost-controlled, because simple baselines often match complex agent architectures at far lower cost — [arXiv 2407.01502](https://arxiv.org/abs/2407.01502)

**Controlled orchestration vs single agent (2025–2026)**
- "Towards a Science of Scaling Agent Systems" (Kim, Liu et al., Google/MIT, arXiv 2512.08296 [preprint]; v1 9 Dec 2025, v3 8 Apr 2026) compares five architectures: single agent, plus Independent, Centralized, Decentralized and Hybrid multi-agent. v3 covers 260 configurations, 6 benchmarks and 3 LLM families; v1 had 180 configurations and 4 benchmarks. Relative to single agent, results range from +80.8% (decomposable financial reasoning) to −70.0% (sequential planning) — [arXiv abs](https://arxiv.org/abs/2512.08296)
  - Coordination yields diminishing or negative returns once single-agent baselines exceed about 45%. Tool-heavy tasks suffer disproportionately from multi-agent overhead — [arXiv 2512.08296 (search snippet of v1/v2)](https://arxiv.org/html/2512.08296)
  - A secondary-search snippet attributes to this paper a slight degradation on SWE-bench Verified across all multi-agent architectures (−15% to −2%), consistent with high single-agent baselines (above 45%). The abstract does not name the benchmarks, so this is unconfirmed — [arXiv PDF 2512.08296](https://arxiv.org/pdf/2512.08296)
  - The predictive model picks the best architecture for 87% of held-out configurations (cross-validated R² = 0.373) — [arXiv abs](https://arxiv.org/abs/2512.08296)
- BOAD (Xu et al., ICLR 2026 [PR]; also listed at ICML 2026) uses bandit optimization to discover an orchestrator plus specialized sub-agents (localization, editing, validation). It reports beating both single-agent and manually designed multi-agent systems on SWE-bench Verified, and ranked 2nd on SWE-bench-Live with a 36B model — [arXiv 2512.23631](https://arxiv.org/abs/2512.23631); [ICLR 2026](https://iclr.cc/virtual/2026/poster/10009813). A secondary write-up gives 53.2% (BOAD) vs 49.8% (default SWE-agent single agent); this is not verified against the paper — [search result](https://openreview.net/pdf?id=O6stE173BD)
- "When Sub-Agents Work in Parallel" (Li, Li, Jiang, Lou; Nanjing Univ./UIUC; arXiv 2610.10263, 7 Oct 2026 [preprint]) covers 354 tasks and 2,124 executions, about $20,780 of API spend. It compares Codex (GPT-5.4), Claude Code (Claude Opus 5) and Kimi Code (Kimi K3), each with dynamic subagent concurrency on and off — [arXiv 2610.10263](https://arxiv.org/html/2610.10263)
  - SWE-bench Verified: Claude Code fell from 83.0% to 59.0% with concurrency, and Kimi Code from 77.0% to 59.0%; both declines are significant (McNemar, Holm-corrected). Codex stayed at 71.0% — same source
  - LoopsBench (long-horizon): Claude Code rose from 7.1% to 21.4% and Codex from 21.4% to 25.0%; Kimi Code was unchanged at 25.0%. Per-benchmark effects overall ranged from −11.9 to +2.3 pp — same source
  - Tokens rose 1.41–3.31x vs sequential. Codex used about 24.1M tokens per solved task with concurrency vs 7.7M without. Concurrency was faster in only 102 of 366 tasks solved by both modes (at least 20% faster in 46) — same source
- "When Are Parallel Subagents Effective for Coding?" (Lyu, Yin, Zhang [Lingming Zhang, UIUC]; arXiv 2611.33893, 25 Nov 2026 [preprint]) compares at equal time and cost on NL2Repo and ProgramBench repository construction. Subagents add about 1–5 pp hidden-test pass rate on random tasks, at up to 3.8x the cost; gains are larger on hard tasks. A smaller replication on Claude Code with Opus 5.5 shows similar patterns — [arXiv abs 2611.33893](https://arxiv.org/abs/2611.33893)
- DELM (arXiv 2606.10662 [preprint]) is a decentralized multi-agent system with shared context. It claims higher accuracy and speed than Codex, Claude Code and their native subagents on SWE-bench Verified, and attributes the gain to coordination rather than parallelism. Not verified beyond the search snippet — [arXiv 2606.10662](https://arxiv.org/pdf/2606.10662)
- Anthropic engineering blog (June 2025, not peer-reviewed): on Anthropic's internal research eval, a multi-agent research system (Opus 4 lead + Sonnet 4 subagents) beat single-agent Opus 4 by 90.2%. Token usage alone explained about 80% of performance variance. Agents use about 4x the tokens of chat, and multi-agent systems about 15x. The post notes that "most coding tasks involve fewer truly parallelizable tasks than research" (recalled, not re-fetched) — [Anthropic: How we built our multi-agent research system](https://www.anthropic.com/engineering/multi-agent-research-system)

### Inferences
- The early "multi-agent beats single agent" headline numbers (ChatDev, MetaGPT, AgentCoder, MapCoder) mostly measured function-level tasks against zero-shot or few-shot baselines. They don't show that orchestration beats a strong tool-using single agent. Much of their gain likely comes from test-execute-repair loops, which a single agent can also run.
- On SWE-bench Verified, the best 2026 evidence (2610.10263) shows that turning on generic parallel subagents can significantly hurt a strong agent (Claude Code: 83.0% to 59.0%). Gains appear on long-horizon or hard repository-construction tasks. Delegation should be conditional on task type, not a default.
- Gains come from specific mechanisms rather than from "roles" per se. The 2611.33893 paper identifies three: independent checking, fresh context, and modularity. Role labels without those mechanisms add cost.
- The fixed Agentless pipeline and learned BOAD orchestration both help. This suggests that structure designed or optimized for the task beats ad-hoc role-play.

### Gaps
- I found no controlled study that isolates a planner→coder→tester→reviewer pipeline against a single Claude Code agent on the same tasks with equal budgets. 2610.10263 and 2611.33893 study parallel subagents, not sequential role pipelines.
- Exact BOAD SWE-bench Verified numbers, and OpenHands delegation ablations, could not be verified (OpenReview blocked automated access).
- AgileCoder exact numbers were not verified.
- Numbers on the SWE-bench leaderboard are scaffold- and model-specific. Results on HumanEval/MBPP, SWE-bench Lite, SWE-bench Verified, and in-house evals are not comparable with each other.

## 2. Failure taxonomies, coordination overhead, error propagation, token cost

### Takeaway
MAST (NeurIPS 2025) shows that multi-agent system failures come mostly from system design and specification (about 44%), inter-agent misalignment (about 32%) and weak verification (about 24%). Failure rates in seven popular frameworks range from 41% to 86.7%. Controlled 2025–2026 studies add that unverified parallel agents amplify errors (up to 17.2x). Shared-state conflicts and lossy handoffs dominate parallel-coding failures, and multi-agent runs cost 1.4–15x more tokens.

### Cited Findings
- MAST, "Why Do Multi-Agent LLM Systems Fail?" (Cemri, Pan, Yang et al., UC Berkeley; arXiv 2503.13657; NeurIPS 2025 poster [PR]) analyzes 7 frameworks: MetaGPT, ChatDev, HyperAgent, OpenManus, AppWorld, Magentic and AG2. It defines 14 failure modes in 3 categories. Human inter-annotator Cohen's κ = 0.88, and the LLM-as-judge annotator reached 94% accuracy (κ = 0.77). The NeurIPS version releases more than 1,600 annotated traces — [arXiv 2503.13657v3](https://arxiv.org/html/2503.13657v3); [NeurIPS 2025](https://neurips.cc/virtual/2025/poster/121528)
  - Failure rates across the seven systems range from 41% to 86.7% — [arXiv 2503.13657v3](https://arxiv.org/html/2503.13657v3)
  - FC1 System design: disobey task spec 11.8%, disobey role spec 1.5%, step repetition 15.7%, loss of conversation history 2.8%, unaware of termination conditions 12.4% — same source
  - FC2 Inter-agent misalignment: conversation reset 2.2%, fail to ask for clarification 6.8%, task derailment 7.4%, information withholding 0.85%, ignored other agent's input 1.9%, reasoning-action mismatch 13.2% — same source
  - FC3 Task verification: premature termination 6.2%, no or incomplete verification 8.2%, incorrect verification 9.1%. Category sums are about 44.2% / 32.4% / 23.5% (sums computed by this researcher, not stated in the paper) — same source
  - Interventions on ChatDev: better role specification (the CEO gets the final say) gave +9.4% task success (GPT-4o), and adding a high-level task-objective verification step gave +15.6% on ProgramDev. The authors say these simple fixes are insufficient and structural redesign is needed — same source
  - Verifiers in MetaGPT and ChatDev often run only superficial checks, such as "does it compile", even when prompted to verify thoroughly. MetaGPT had 1.56x more FC3 (verification) failures than ChatDev — same source
  - The paper notes that multi-agent gains over single-agent frameworks and simple baselines like best-of-N "often remain minimal", citing prior work — same source
- Error amplification: independent multi-agent systems (parallel agents without communication) amplified errors 17.2x; architectures without centralized verification propagate errors more — [Google Research blog](https://research.google/blog/towards-a-science-of-scaling-agent-systems-when-and-why-agent-systems-work/); [arXiv 2512.08296](https://arxiv.org/abs/2512.08296)
- Parallel-coding failure taxonomy (2610.10263 [preprint]): 804 pattern instances across 650 trajectories (κ = 0.77) — [arXiv 2610.10263](https://arxiv.org/html/2610.10263)
  - Shared state and merge is the largest category at 33.2%: concurrent writes, agents overwriting each other's deliverables, and environment contamination — same source
  - Execution governance (29.0%): subagents terminated early, joins at the wrong time, and failed work not taken over — same source
  - Task orchestration (28.5%): load imbalance and "pseudo-concurrency", where the critical path stays sequential — same source
  - Global context (9.3%): incomplete briefs, missing interface contracts, lossy handoffs, and retries that repeat work without inheriting progress — same source
- Token cost:
  - 1.41–3.31x tokens with concurrency, and runtime generally increased — [arXiv 2610.10263](https://arxiv.org/html/2610.10263)
  - Up to 3.8x cost for a 1–5 pp gain — [arXiv 2611.33893](https://arxiv.org/abs/2611.33893)
  - Multi-agent about 15x chat tokens (recalled) — [Anthropic blog](https://www.anthropic.com/engineering/multi-agent-research-system)
  - AgentCoder reported that MetaGPT and ChatDev use about 2.4–3.2x AgentCoder's tokens on HumanEval (recalled) — [arXiv 2312.13010](https://arxiv.org/abs/2312.13010)
- Multi-agent debate: "Should we be going MAD?" (Smit et al., ICML 2024 [PR]) found that debate protocols do not reliably beat self-consistency or ensembling at similar compute (recalled) — [arXiv 2311.17371](https://arxiv.org/abs/2311.17371)

### Inferences
- Most of MAST's failure mass is in specification and handoff (FC1+FC2, about 76%). This suggests that prompt/role contracts, explicit termination criteria, and structured artifacts matter more than adding more agents.
- In coding specifically, the dominant new failure that parallelism introduces is shared mutable state (files and the environment). Isolation, such as separate worktrees, and explicit merge/ownership rules target the largest failure category.
- Cost scales faster than quality. Benefit claims for orchestration should be evaluated at equal cost; 2611.33893 is the main study that does this.

### Gaps
- MAST per-system failure rates from its Figure 1 were not extractable as text.
- Centralized vs independent error-amplification factors (other than 17.2x) were not confirmed from the primary text.
- I found no large-scale study of token cost of Claude Code subagents in production use (as opposed to benchmarks).

## 3. Empirical studies specific to Claude Code (subagents, configuration files, real repositories, productivity RCTs, agent-authored PRs)

### Takeaway
By late 2026 there is a substantial body of Claude Code-specific empirical work, almost all of it preprints, plus one TOSEM paper and one AIware paper.
- Subagents are used often at runtime: 48% of real Claude Code sessions delegate at least once, and Claude Code is the heaviest delegator in benchmarks.
- Subagents are rarely configured explicitly: 4.6% of repositories.
- Agent-authored PRs are merged at high but lower-than-human rates.
- METR's RCTs found a 19% slowdown in early 2025, and a near-zero, uncertain effect (−4%, CI −15% to +9%) in the 2025–26 follow-up.

### Cited Findings
**Configuration files and subagent definitions**
- "Configuring Agentic AI Coding Tools: An Exploratory Study" (Galster et al., AIware '26, Montreal, July 2026 [PR]; arXiv 2602.14690v4) — [arXiv 2602.14690v4](https://arxiv.org/html/2602.14690v4)
  - Covers 2,853 repositories, drawn from 37,249 sampled, across 5 tools and 8 mechanisms. Data snapshot: Feb 2026
  - Claude Code is used in 1,297 repositories. Context files appear in 90.6% of repositories; CLAUDE.md is in 45.9% of repositories and AGENTS.md in 39.5%
  - Subagents: 450 definitions in 131 repositories (about 4.6%), with a median of 2 per repository
  - Skills: 601 in 158 repositories (about 5.5%)
  - No repository used Claude Code's persistent subagent memory. 70.6% of repositories use a single tool
- "Decoding the Configuration of AI Coding Agents: Insights from Claude Code Projects" (Santos et al., arXiv 2511.09268 [preprint]) analyzes 328 CLAUDE.md files. 72.6% include architecture guidance and 44.8% include general development guidelines — [arXiv 2511.09268](https://arxiv.org/html/2511.09268v2)
- "On the Use of Agentic Coding Manifests: An Empirical Study of Claude Code" (Chatlatanagulchai et al., arXiv 2509.14744 [preprint]) analyzes 253 CLAUDE.md files from 242 repositories — [arXiv 2509.14744](https://arxiv.org/abs/2509.14744)
- Instruction-adherence factorial study (arXiv 2605.10039 [preprint]) tested CLAUDE.md files from 25 to 500 lines and found no detectable compliance difference by size. Compliance across three file architectures was about 62–68% — [arXiv 2605.10039](https://arxiv.org/pdf/2605.10039) (snippet-level; not fully read)
- Other 2026 preprints found but not read in full:
  - "Do They Do as They Are Told?" (instruction adherence to context files) — [arXiv 2611.13709](https://arxiv.org/pdf/2611.13709)
  - "Hidden in Plain Sight" (instruction stacks across 1,886 releases of five coding agents; subagent delegation is present from Claude Code's first captured release) — [arXiv 2610.37332](https://arxiv.org/pdf/2610.37332)
  - "Failure as a Process" (CLI coding-agent trajectories) — [arXiv 2607.09510](https://arxiv.org/pdf/2607.09510)

**Real-world sessions**
- SWE-chat (Baumann, Padmakumar, Li, Yang, Yang, Koyejo — Stanford; arXiv 2604.20779v2, Oct 2026 [preprint]) — [arXiv 2604.20779](https://arxiv.org/html/2604.20779)
  - Dataset: about 18,000 real sessions, more than 229K prompts, about 2M tool calls and more than 700 repositories; about 69% of sessions are Claude Code
  - Claude Code delegates to at least one subagent in 48% of sessions and invokes a skill in 28%
  - 59.4% of agent-produced code survives into user commits (vibe coding 65.0%, collaborative 55.9%). Humans delete 29.8% of agent code
  - Users push back after about 46% of prompts. The agent asks for clarification in only 3.0–3.2% of turns
  - Vibe-coded commits have about 0.47 security findings per 1K lines vs 0.12 for human-only. Median cost per 100 committed lines is $2.71 for vibe coding vs $0.92 for collaborative
  - The study did not report how subagent use relates to outcomes. It is a self-selected early-adopter sample
- Benchmark delegation behavior (2610.10263): on hard LoopsBench tasks Claude Code created a mean of 133.69 subagents per task, with a mean peak of 25.46 concurrent. Codex peaks were only 1.21–3.00 — [arXiv 2610.10263](https://arxiv.org/html/2610.10263)

**Agent-authored PRs on GitHub**
- Watanabe et al., "On the Use of Agentic Coding: An Empirical Study of Pull Requests on GitHub" (accepted ACM TOSEM [PR]; arXiv 2509.14745) studied 567 Claude Code PRs in 157 projects — [arXiv 2509.14745](https://arxiv.org/html/2509.14745v3)
  - 83.8% of agentic PRs were accepted vs 91.0% of human PRs; 54.9% were accepted without revision vs 58.5% of human PRs
  - Revisions addressed bug fixes 47.7%, documentation 29.0%, refactoring 27.1% and style 23.4%
  - Rejections were mostly about project context, such as alternative solutions or PR size
- AIDev-based studies (dataset of agent PRs from Codex, Copilot, Devin, Cursor and Claude Code):
  - Bug-fix PRs in the AIDev-pop subset (33,596 agentic PRs in repositories with more than 100 stars): agents 71.37% acceptance vs humans 87.62% — [ACM DL](https://dl.acm.org/doi/full/10.1145/3793302.3793570)
  - A task-stratified comparison of 7,156 PRs, including 459 Claude Code PRs, found documentation PRs at 82.1% acceptance vs 66.1% for new features — [ResearchGate](https://www.researchgate.net/publication/400622560_Comparing_AI_Coding_Agents_A_Task-Stratified_Analysis_of_Pull_Request_Acceptance)
  - Repository popularity confounds merge rate: 91.58% in 0-star repositories vs 60.05% in repositories with 1,000 or more stars — [IJRASET](https://www.ijraset.com/best-journal/ai-coding-agents-on-github-repository-popularity-as-a-hidden-confounder-in-the-acceptance-of-2-million-agentauthored-pull-requests)
  - Secondary figures vary by subset. The Claude Code 72.6% figure in one comparison is snippet-level and unverified

**Productivity RCTs**
- METR RCT (Becker et al., arXiv 2507.09089, July 2025 [preprint]): 16 experienced open-source developers, 246 tasks in their own mature repositories, mostly Cursor Pro with Claude 3.5/3.7 Sonnet. Tasks took 19% longer with AI allowed. Developers had forecast a speedup and still believed afterwards that AI had sped them up by about 20% — [METR blog](https://metr.org/blog/2025-07-10-early-2025-ai-experienced-os-dev-study/); [arXiv 2507.09089](https://arxiv.org/pdf/2507.09089)
- METR follow-up (blog, 24 Feb 2026): a new experiment from Aug 2025 with more developers and newer tools. Estimated speedup for newly recruited developers is −4% (CI −15% to +9%). METR thinks developers are likely more sped up in early 2026, but flags selection effects: the most AI-optimistic developers opted out and task submission became selective. It is changing the study design — [METR 2026 update](https://metr.org/blog/2026-02-24-uplift-update/)

### Inferences
- Runtime subagent use in Claude Code is common: half of sessions, and very high fan-out on hard tasks. But hand-authored subagent definitions are rare (about 4.6% of repositories). Most orchestration in practice is Claude Code's own built-in delegation rather than user-designed role pipelines.
- CLAUDE.md size does not clearly drive compliance, and adherence is about 62–68%. Instructions given to subagents or role definitions should not be assumed to be followed reliably, which is an argument for deterministic gates (tests, hooks).
- Agent PR acceptance gaps (about 7–16 pp below humans) are modest but confounded by task type and repository popularity.

### Gaps
- I found no published study linking Claude Code subagent use to code quality or session success in the wild; SWE-chat reports usage but not outcome correlation.
- I found no RCT specifically on Claude Code (as opposed to Cursor-era tools) or on orchestrated multi-agent workflows.
- Exact per-agent acceptance rates for Claude Code in AIDev studies are inconsistent across papers and were not verified.

## 4. Separate verifier/critic agents, LLM-as-judge for code, test-based gating, self-evaluation bias

### Takeaway
Independent, execution-grounded verification is the most consistently useful "extra agent".
- MAST found that adding verification gave the largest single fix (+15.6%).
- 2611.33893 found that self-checking is one of three mechanisms behind subagent gains, and that a one-line prompt recovers most of it.

LLM self-evaluation without external feedback is unreliable, and LLM judges show self-preference bias. Verification should be grounded in tests or execution, or done by a different model or a fresh context.

### Cited Findings
- MAST: adding a high-level task-objective verification step to ChatDev gave +15.6% success, the largest intervention. However, existing verifier agents mostly do superficial checks such as compilation — [arXiv 2503.13657v3](https://arxiv.org/html/2503.13657v3)
- Scaling Agent Systems: architectures without centralized verification propagate errors more, and independent agents amplify errors 17.2x — [arXiv 2512.08296](https://arxiv.org/abs/2512.08296); [Google Research blog](https://research.google/blog/towards-a-science-of-scaling-agent-systems-when-and-why-agent-systems-work/)
- 2611.33893 on self-checking: with GPT-5.6 Sol, one sentence telling a single agent to probe the reference program first recovers most of the subagent gain at a fraction of the cost. The gain shrinks with GPT-6.1 Sol, whose single agents check their own work more — [arXiv 2611.33893](https://arxiv.org/abs/2611.33893)
- 2610.10263: concurrency delivers concrete gains when subagents do complementary work, explore alternatives, or independently validate the main agent's work — [arXiv 2610.10263](https://arxiv.org/html/2610.10263)
- AgentCoder deliberately separates the test designer from the code writer, so that tests are not biased by the code (recalled) — [arXiv 2312.13010](https://arxiv.org/abs/2312.13010)
- Agentless relies on test-based patch validation and selection rather than agent judgment (recalled) — [arXiv 2407.01489](https://arxiv.org/abs/2407.01489)
- Self-correction limits: "Large Language Models Cannot Self-Correct Reasoning Yet" (Huang et al., ICLR 2024 [PR]) found that intrinsic self-correction without external feedback does not improve, and can degrade, reasoning (recalled) — [arXiv 2310.01798](https://arxiv.org/abs/2310.01798)
- Self-preference bias in LLM judges:
  - Panickssery et al. (NeurIPS 2024 [PR]) found that LLMs recognize and favor their own generations, and that self-recognition correlates with self-preference (recalled) — [arXiv 2404.13076](https://arxiv.org/abs/2404.13076)
  - "Do LLM Evaluators Prefer Themselves…" (arXiv 2504.03846 [preprint]) uses verifiable tasks including code generation. Harmful self-preference persists when the evaluator itself errs as a generator, and longer reasoning before the verdict reduces it — [arXiv 2504.03846v3](https://arxiv.org/html/2504.03846v3)
  - Chen et al. (EMNLP 2025 [PR]) measure self-preference against gold quality — [arXiv 2506.02592](https://arxiv.org/abs/2506.02592v1)
  - A 2026 paper reports a 31.5% average reduction in self-preference by decomposing judgments into sub-tasks — [arXiv 2604.22891](https://arxiv.org/abs/2604.22891)
  - A Findings of EMNLP 2026 paper [PR] finds that judges use authorship labels as a shortcut, and that a "Claude" label can inflate scores — [ACL Anthology](https://aclanthology.org/2026.findings-emnlp.1571.pdf)

### Inferences
- A reviewer or verifier agent is most valuable when it differs from the author in some way: a fresh context, a different model, or access to execution and tests. A same-model, same-context "reviewer" is close to intrinsic self-correction, which the evidence says is weak.
- As frontier models get better at self-checking (the GPT-5.6 to 6.1 trend in 2611.33893), the marginal value of a separate verifier agent shrinks, but deterministic test gating remains useful.

### Gaps
- I found no study directly measuring same-model (Claude judging Claude) code-review bias in Claude Code reviewer-subagent setups.
- I found no controlled comparison of "reviewer subagent" vs "test gate only" vs both on SWE-bench-style tasks.

## 5. Long-horizon tasks, context handoff between agents/sessions, scaling with more agents

### Takeaway
Multi-agent and subagent benefits concentrate on long-horizon, decomposable tasks. Subagents help partly by supplying fresh context: a single agent that periodically restarts with an empty conversation captures much of this. Handoffs are a known loss point (about 9% of parallel-coding failures; MAST's history-loss and withholding modes). "More agents" scaling results come from sampling/voting or collaboration on reasoning tasks. They do not transfer straightforwardly to coding, where shared state and sequential dependencies dominate.

### Cited Findings
- Long-horizon gains vs bounded losses: concurrency raised Claude Code from 7.1% to 21.4% on LoopsBench but cut SWE-bench Verified from 83.0% to 59.0%. The authors recommend enabling it selectively, based on task decomposability and budget — [arXiv 2610.10263](https://arxiv.org/html/2610.10263)
- Fresh context: in extended runs, a single agent that periodically starts a new session with an empty conversation makes faster early progress than one that resumes, in every comparison. Subagents help when a long session keeps editing with little improvement — [arXiv 2611.33893](https://arxiv.org/abs/2611.33893)
- Modularity: multi-agent runs produce more modular code (more files, shorter functions), closer to the upstream source — same source
- Handoff failures: the "global context" category (9.3%) covers incomplete briefs, missing interface contracts, lossy handoffs and retries that do not inherit progress — [arXiv 2610.10263](https://arxiv.org/html/2610.10263). The corresponding MAST modes are loss of conversation history (2.8%), information withholding (0.85%), conversation reset (2.2%) and ignored other agent's input (1.9%) — [arXiv 2503.13657v3](https://arxiv.org/html/2503.13657v3)
- Sequential tasks: multi-agent variants degraded sequential planning performance by up to 70% (39–70% in the v2 abstract) — [arXiv 2512.08296](https://arxiv.org/abs/2512.08296)
- "More Agents Is All You Need" (Li et al., TMLR 2024 [PR]): simple sampling-and-voting over multiple LLM instances improves performance as agent count grows, with larger gains on harder tasks. This is ensembling, not role specialization (recalled) — [arXiv 2402.05120](https://arxiv.org/abs/2402.05120)
- MacNet, "Scaling Large-Language-Model-based Multi-Agent Collaboration" (Qian et al., ICLR 2025 [PR]): agents are arranged in DAG topologies of up to 1,000+ agents. It reports a "collaborative scaling law" where quality follows logistic growth with agent count, and irregular topologies outperform regular ones (recalled) — [arXiv 2406.07155](https://arxiv.org/abs/2406.07155)
- Capability saturation: once the single-agent baseline exceeds about 45%, added coordination gives diminishing or negative returns — [arXiv 2512.08296](https://arxiv.org/html/2512.08296)
- Long-horizon capability trend: METR's "Measuring AI Ability to Complete Long Tasks" (Kwa et al., arXiv 2503.14499, 2025 [preprint]) found that the 50%-success time horizon of frontier agents doubled about every 7 months from 2019 to 2025 (recalled) — [arXiv 2503.14499](https://arxiv.org/abs/2503.14499)

### Inferences
- Context isolation, not role specialization, appears to be the main structural benefit of subagents in coding: fresh context, focused exploration, and keeping noisy search out of the main thread. A design that hands off compact, contract-like briefs (interfaces, acceptance tests) addresses the handoff failure category directly.
- Scaling-law papers on agent count (MacNet, More Agents) mostly concern reasoning or ensembling tasks. For software, the evidence points to diminishing returns as base models strengthen, plus rising merge and shared-state costs.

### Gaps
- I found no rigorous study of cross-session handoff artifacts (e.g., progress files or memory) in Claude Code on long tasks with outcome measurement.
- MacNet and "More Agents" numbers were not re-verified this session.
- No study found tests scaling laws (agent count vs resolve rate) specifically on SWE-bench Verified with modern models.
