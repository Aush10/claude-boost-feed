# Claude Boost Feed

**Free, open-source tools that make Claude better connected, better at remembering, and better at reasoning.**
Updated automatically every week. Last update: **2026-12-15** · 89 tools · 5 new this week.

Subscribe: [RSS](feed.xml) · [JSON Feed](feed.json) · [Weekly changelog](weekly/)

Everything listed is on GitHub, free to use, open-licensed (or an official Anthropic / MCP project), updated in the last 90 days, and above a star threshold. The selection rules live in [`sources.json`](sources.json). Open a PR there to pin a tool or add a search.

**Bonus:** [Claudette](.claude/agents/claudette.md) is a sweeper subagent for Claude Code. She reads this feed, suggests upgrades, keeps memory tidy, and directs other subagents. See [Using Claudette](#using-claudette).

> Inclusion is not an endorsement. Read an MCP server's code and permissions before you give it access to your files or accounts.

## Using Claudette

Copy [`.claude/agents/claudette.md`](.claude/agents/claudette.md) into `~/.claude/agents/` (all projects) or `<project>/.claude/agents/` (one project). Then ask Claude Code something like *"Claudette, do a weekly sweep"* or *"use claudette to check for upgrades"*.


## Contents

- [Connectivity (MCP)](#connectivity-mcp) (25)
- [Memory & Knowledge](#memory--knowledge) (13)
- [Reasoning & Prompting](#reasoning--prompting) (11)
- [Agents & Workflows](#agents--workflows) (23)
- [Skills & Prompts](#skills--prompts) (17)

## Connectivity (MCP)

| Repo | What it does | Stars | License | Last push |
| --- | --- | --- | --- | --- |
| [punkpeye/awesome-mcp-servers](https://github.com/punkpeye/awesome-mcp-servers) 📌 | Large curated list of MCP servers by category. | ⭐ 99,194 | MIT | 2026-12-14 |
| [modelcontextprotocol/servers](https://github.com/modelcontextprotocol/servers) 📌 | Official reference MCP servers: filesystem, git, fetch, memory, time and more. | ⭐ 92,894 | NOASSERTION | 2026-12-13 |
| [modelcontextprotocol/registry](https://github.com/modelcontextprotocol/registry) 📌 | Official community registry of published MCP servers. | ⭐ 7,572 | NOASSERTION | 2026-12-14 |
| [google-gemini/gemini-cli](https://github.com/google-gemini/gemini-cli) | An open-source AI agent that brings the power of Gemini directly into your terminal. | ⭐ 109,983 | Apache-2.0 | 2026-12-15 |
| [D4Vinci/Scrapling](https://github.com/D4Vinci/Scrapling) | 🕷️ The BEST Web Scraping framework that handles everything from a single request to a full-scale crawl! Don't be shy, join here: https://discord.gg/EMgGbDceNQ a | ⭐ 109,479 | BSD-3-Clause | 2026-12-13 |
| [koala73/worldmonitor](https://github.com/koala73/worldmonitor) | Open-source real-time global intelligence dashboard, REST API, and MCP server — live geopolitics, conflicts, shipping chokepoints, markets, and country risk. | ⭐ 94,883 | AGPL-3.0 | 2026-12-15 |
| [ruvnet/ruflo](https://github.com/ruvnet/ruflo) | 🌊 The original agent harness. Deploy intelligent multi-player swarms, coordinate autonomous workflows, and build conversational AI systems. Features adaptive me | ⭐ 84,382 | MIT | 2026-12-15 |
| [upstash/context7](https://github.com/upstash/context7) | Context7 Platform -- Up-to-date docs for AI agents | ⭐ 66,444 | MIT | 2026-12-15 |
| [sansan0/TrendRadar](https://github.com/sansan0/TrendRadar) | ⭐AI-driven public opinion & trend monitor with multi-platform aggregation, RSS, web search, MCP & smart alerts.🎯 告别信息过载，你的 AI     舆情监控助手与热点筛选工具！聚合多平台热点 + RSS 订阅 | ⭐ 64,400 | GPL-3.0 | 2026-12-06 |
| [ChromeDevTools/chrome-devtools-mcp](https://github.com/ChromeDevTools/chrome-devtools-mcp) | Chrome DevTools for coding agents | ⭐ 63,707 | BSD-3-Clause | 2026-12-14 |
| [HKUDS/nanobot](https://github.com/HKUDS/nanobot) | Your lightweight open-source personal agent. | ⭐ 50,770 | MIT | 2026-12-15 |
| [DeusData/codebase-memory-mcp](https://github.com/DeusData/codebase-memory-mcp) | Local code intelligence for developers and AI agents. Connect code, docs and infrastructure in a persistent graph, with CBM Lens, MCP tools, agent integrations  | ⭐ 50,037 | MIT | 2026-12-15 |
| [reactive-resume/reactive-resume](https://github.com/reactive-resume/reactive-resume) | A one-of-a-kind resume builder that keeps your privacy in mind. Completely secure, customizable, portable, open-source and free forever. Try it out today! | ⭐ 46,624 | MIT | 2026-12-13 |
| [ahujasid/mcp-for-blender](https://github.com/ahujasid/mcp-for-blender) | Community plugin to control Blender 3D with any LLM of your choice. Not affiliated with the official Blender Foundation. | ⭐ 39,140 | GPL-3.0 | 2026-12-15 |
| [DayuanJiang/next-ai-draw-io](https://github.com/DayuanJiang/next-ai-draw-io) | Draw and edit draw.io diagrams by chatting with an AI. Web app, desktop app, and an MCP server for Claude Code, Cursor, Codex and VS Code. | ⭐ 37,568 | Apache-2.0 | 2026-12-13 |
| [github/github-mcp-server](https://github.com/github/github-mcp-server) | GitHub's official MCP Server | ⭐ 35,292 | MIT | 2026-12-14 |
| [assafelovic/gpt-researcher](https://github.com/assafelovic/gpt-researcher) | An autonomous agent that conducts deep research on any data using any LLM providers | ⭐ 31,184 | Apache-2.0 | 2026-11-28 |
| [PrefectHQ/fastmcp](https://github.com/PrefectHQ/fastmcp) | 🚀 The fast, Pythonic way to build MCP servers and clients. | ⭐ 28,994 | Apache-2.0 | 2026-12-15 |
| [jub0t/Concat](https://github.com/jub0t/Concat) | The open-source CapCut alternative (with MCP). | ⭐ 27,478 | AGPL-3.0 | 2026-12-13 |
| [xerj-org/xerj](https://github.com/xerj-org/xerj) | AI search engine and MCP server for bots and agents. One Rust binary indexes code, docs, logs, JSONL/CSV and PDFs for BM25 full-text, vector and hybrid search,  | ⭐ 27,269 | Apache-2.0 | 2026-12-15 |
| [Evil0ctal/Douyin_TikTok_Download_API](https://github.com/Evil0ctal/Douyin_TikTok_Download_API) | 🚀 自托管的抖音、TikTok 数据采集与无水印视频下载 API，支持 AI agent 通过 MCP 调用与离线语音转文字，Docker 一键部署。\| Self-hosted TikTok & Douyin scraper and no-watermark video downloader — async REST | ⭐ 21,932 | Apache-2.0 | 2026-12-06 |
| [eclipse-theia/theia](https://github.com/eclipse-theia/theia) | Eclipse Theia is an open-source platform for building custom IDEs and tools for browser and desktop. It includes Theia AI, the vendor-neutral AI harness platfor | ⭐ 21,829 | EPL-2.0 | 2026-12-15 |
| [rocketride-org/rocketride-server](https://github.com/rocketride-org/rocketride-server) | RocketRide is an open source AI meta-harness with the only enterprise-grade runtime built on C++. Build, test and publish durable agents that scale in productio | ⭐ 19,865 | MIT | 2026-12-15 |
| [microsoft/mcp-for-beginners](https://github.com/microsoft/mcp-for-beginners) | This open-source curriculum introduces the fundamentals of Model Context Protocol (MCP) through real-world, cross-language examples in .NET, Java, TypeScript, J | ⭐ 17,870 | MIT | 2026-12-12 |
| [kajisho5/ffmpeg-skill](https://github.com/kajisho5/ffmpeg-skill) 🆕 | Local video editor for coding agents: 41 FFmpeg tools with a machine-readable contract and an MCP server, for Claude Code, Cursor and Codex. Cut, captions, refr | ⭐ 16,858 | MIT | 2026-12-12 |

## Memory & Knowledge

| Repo | What it does | Stars | License | Last push |
| --- | --- | --- | --- | --- |
| [Gentleman-Programming/gentle-ai](https://github.com/Gentleman-Programming/gentle-ai) | Gentle-AI configures the AI coding agents you already use: Claude Code, Cursor, OpenCode, Codex, Pi, and more. Choose persistent memory, Organic-Driven Developm | ⭐ 9,991 | MIT | 2026-12-13 |
| [Gentleman-Programming/engram](https://github.com/Gentleman-Programming/engram) | Persistent memory system for AI coding agents. Agent-agnostic Go binary with SQLite + FTS5, MCP server, HTTP API, CLI, and TUI. | ⭐ 8,572 | MIT | 2026-12-13 |
| [EL4CTEO/fast-anything](https://github.com/EL4CTEO/fast-anything) 🆕 | Fix the 5% that's slow. Give it the command that feels slow: it profiles the run, tries changes in a private copy and proves the time saved, with the diff and t | ⭐ 7,608 | Apache-2.0 | 2026-12-13 |
| [moltis-org/moltis](https://github.com/moltis-org/moltis) | A secure persistent personal agent server in Rust. One binary, sandboxed execution, multi-provider LLMs, voice, memory, Telegram, WhatsApp, Discord, Teams, and  | ⭐ 3,010 | MIT | 2026-12-15 |
| [duty1g/x64dbg-mcp-server](https://github.com/duty1g/x64dbg-mcp-server) | x64dbg-MCP Server is a native MCP (Model Context Protocol) plugin for x64dbg that exposes the debugger's full functionality over HTTP. Connect any MCP-compatibl | ⭐ 2,992 | MIT | 2026-11-25 |
| [KevRojo/Dulus](https://github.com/KevRojo/Dulus) | Dulus AI — More autonomy. Less AI spend. An agentic AI built to save you money, with persistent memory, multi-agent Round Tables, and cache-optimized inference. | ⭐ 2,387 | GPL-3.0 | 2026-12-09 |
| [Dataojitori/nocturne_memory](https://github.com/Dataojitori/nocturne_memory) | A lightweight, rollbackable, and visual Long-Term Memory Server for MCP Agents. Say goodbye to Vector RAG and amnesia. Empower your AI with persistent, graph-li | ⭐ 1,453 | MIT | 2026-12-14 |
| [Mibayy/token-savior](https://github.com/Mibayy/token-savior) | MCP server that gets Claude to 97.9% (188/192) on a real coding benchmark at -80% active tokens and -83% wall time, vs 78.3% plain. Structural code navigation + | ⭐ 1,247 | MIT | 2026-12-02 |
| [Zaneris/passenger](https://github.com/Zaneris/passenger) | An open-source IDE for C# and .NET, built with Avalonia, for Windows, macOS and Linux: a Roslyn-powered editor, its own debugger with Hot Reload, a CPU and memo | ⭐ 1,129 | MIT | 2026-12-15 |
| [orneryd/NornicDB](https://github.com/orneryd/NornicDB) | Nornicdb is a distributed low-latency, Graph+Vector, Temporal MVCC with all sub-ms HNSW search, graph traversal, and writes. Using Neo4j Bolt/Cypher and qdrant' | ⭐ 944 | MIT | 2026-12-14 |
| [awizemann/scarf](https://github.com/awizemann/scarf) | Native macOS and iOS App for the Hermes AI agent — multi-window, multi-server (local + remote over SSH). Chat, dashboard, sessions, memory, cron, MCP, and more. | ⭐ 943 | MIT | 2026-12-11 |
| [okf-memory/okf-agent-memory](https://github.com/okf-memory/okf-agent-memory) | Git-native persistent memory for AI coding agents. Implements Google OKF v0.3 with sub-300µs in-memory BM25 search, embedded MCP server, and progressive disclos | ⭐ 895 | MIT | 2026-12-10 |
| [riponcm/projectmem](https://github.com/riponcm/projectmem) | Open-source persistent memory for AI coding agents. This Coding agents memory will records issues, attempts, fixes and decisions, then warns your agent before i | ⭐ 895 | MIT | 2026-11-28 |

## Reasoning & Prompting

| Repo | What it does | Stars | License | Last push |
| --- | --- | --- | --- | --- |
| [anthropics/claude-cookbooks](https://github.com/anthropics/claude-cookbooks) 📌 | Official recipes: tool use, RAG, extended thinking, sub-agents. | ⭐ 56,336 | MIT | 2026-12-14 |
| [anthropics/prompt-eng-interactive-tutorial](https://github.com/anthropics/prompt-eng-interactive-tutorial) 📌 | Free interactive prompt-engineering course. | ⭐ 40,705 | — | 2026-12-15 |
| [LibreChat-AI/LibreChat](https://github.com/LibreChat-AI/LibreChat) | The open-source, self-hosted AI platform. Unified access to OpenAI, Claude, Gemini, DeepSeek, local models & more. Features Agents, Subagents, MCP, Skills, Arti | ⭐ 48,243 | MIT | 2026-12-15 |
| [ToolJet/ToolJet](https://github.com/ToolJet/ToolJet) | Open-source foundation of ToolJet AI - the enterprise app generation platform for internal tools, dashboards, business applications, workflows and AI agents. Bu | ⭐ 41,383 | AGPL-3.0 | 2026-12-15 |
| [davila7/claude-code-templates](https://github.com/davila7/claude-code-templates) | Open-source registry and CLI for Claude Code components: agents, commands, skills, hooks, MCPs, settings and mods | ⭐ 35,019 | MIT | 2026-12-15 |
| [jackwener/OpenCLI](https://github.com/jackwener/OpenCLI) | Make Any Website your CLI & automate your logged-in Chrome for AI agents (Claude Code, Cursor, MCP). 170+ built-in site adapters + general browser primitives. | ⭐ 33,477 | Apache-2.0 | 2026-12-14 |
| [NVIDIA/SkillSpector](https://github.com/NVIDIA/SkillSpector) | Security scanner for AI agent skills. Detect vulnerabilities, malicious patterns, security risks, prompt injection, data exfiltration, and supply-chain risks in | ⭐ 29,757 | Apache-2.0 | 2026-12-15 |
| [czlonkowski/n8n-mcp](https://github.com/czlonkowski/n8n-mcp) | MCP server that lets Claude, ChatGPT, Cursor and other AI assistants operate n8n: debug, edit, validate, test and build workflows on any n8n instance | ⭐ 23,400 | MIT | 2026-12-14 |
| [google-labs-code/stitch-skills](https://github.com/google-labs-code/stitch-skills) | A library of Agent Skills designed to work with the Stitch MCP server. Each skill follows the Agent Skills open standard, for compatibility with coding agents s | ⭐ 18,153 | Apache-2.0 | 2026-12-12 |
| [zilliztech/claude-context](https://github.com/zilliztech/claude-context) | Code search MCP for Claude Code. Make entire codebase the context for any coding agent. | ⭐ 12,776 | MIT | 2026-11-24 |
| [Ryze-AI-Adgent/open-seo-mcp-claude-skills](https://github.com/Ryze-AI-Adgent/open-seo-mcp-claude-skills) | Claude skills for SEO audits, keyword research, rank tracking, and AI referral analysis using the Ryze AI MCP connector. | ⭐ 11,788 | MIT | 2026-12-03 |

## Agents & Workflows

| Repo | What it does | Stars | License | Last push |
| --- | --- | --- | --- | --- |
| [anthropics/claude-code](https://github.com/anthropics/claude-code) 📌 | Claude Code itself: changelog, plugins and examples. | ⭐ 159,326 | — | 2026-12-15 |
| [hesreallyhim/awesome-claude-code](https://github.com/hesreallyhim/awesome-claude-code) 📌 | Curated slash commands, CLAUDE.md files, hooks and workflows. | ⭐ 60,063 | NOASSERTION | 2026-12-15 |
| [wshobson/agents](https://github.com/wshobson/agents) 📌 | Large library of Claude Code subagent definitions. | ⭐ 43,593 | MIT | 2026-12-14 |
| [VoltAgent/awesome-claude-code-subagents](https://github.com/VoltAgent/awesome-claude-code-subagents) 📌 | Curated, categorized Claude Code subagents. | ⭐ 27,283 | MIT | 2026-12-13 |
| [morluto/rea](https://github.com/morluto/rea) | Reverse engineer anything, Reimagine everything. RE anything from app behavior down to native binaries.   Discord:                  https://discord.gg/reatools | ⭐ 500,032 | MIT | 2026-12-15 |
| [affaan-m/ECC](https://github.com/affaan-m/ECC) | The agent harness performance optimization system. Skills, instincts, memory, security, and research-first development for Claude Code, Codex, Opencode, Cursor  | ⭐ 323,119 | MIT | 2026-12-15 |
| [DietrichGebert/ponytail](https://github.com/DietrichGebert/ponytail) | Makes your AI agent think like the laziest senior dev in the room. The best code is the code you never wrote. | ⭐ 213,488 | MIT | 2026-12-14 |
| [stablyai/orca](https://github.com/stablyai/orca) | Orca lets you run a fleet of bots with your own subscription (e.g. Claude Code, Grok, Agy, Codex). Available on desktop, mobile and remote runtime. | ⭐ 184,673 | MIT | 2026-12-15 |
| [nextlevelbuilder/ui-ux-pro-max-skill](https://github.com/nextlevelbuilder/ui-ux-pro-max-skill) | An AI skill that provides design intelligence for building professional UI/UX across multiple platforms. | ⭐ 163,944 | MIT | 2026-12-15 |
| [farion1231/cc-switch](https://github.com/farion1231/cc-switch) | A cross-platform desktop All-in-One assistant for Claude Code, Codex, OpenCode,DeepSeek Harness and more. Only official website: ccswitch.io | ⭐ 161,464 | MIT | 2026-12-15 |
| [Graphify-Labs/graphify](https://github.com/Graphify-Labs/graphify) | Turn any codebase, with its docs, SQL schemas, configs, and PDFs, into a queryable knowledge graph. A /graphify skill for Claude Code, Cursor, Codex, and Gemini | ⭐ 161,164 | Apache-2.0 | 2026-12-13 |
| [garrytan/gstack](https://github.com/garrytan/gstack) | Ship agent-written code you can trust: review, QA, a destructive-command guard and PRs that carry their own evidence, for Claude Code and other coding agents. | ⭐ 144,105 | MIT | 2026-12-15 |
| [Leonxlnx/taste-skill](https://github.com/Leonxlnx/taste-skill) | Agent skills that give coding agents taste: art direction, reference images and a browser check instead of generic AI pages | ⭐ 129,468 | MIT | 2026-12-15 |
| [JuliusBrussee/caveman](https://github.com/JuliusBrussee/caveman) | why use many token when few token do trick. Skill + local proxy for coding agents: shorter answers, smaller tool output, every original recoverable. | ⭐ 126,834 | Apache-2.0 | 2026-12-08 |
| [addyosmani/agent-skills](https://github.com/addyosmani/agent-skills) | Production-grade engineering skills for AI coding agents. | ⭐ 124,840 | MIT | 2026-12-03 |
| [thedotmack/claude-mem](https://github.com/thedotmack/claude-mem) | Persistent Context Across Sessions for Every Agent –  Captures everything your agent does during sessions, compresses it with AI, and injects relevant context b | ⭐ 122,970 | Apache-2.0 | 2026-12-15 |
| [paperclipai/paperclip](https://github.com/paperclipai/paperclip) | The open-source app everyone uses to manage agents at work | ⭐ 122,042 | MIT | 2026-12-15 |
| [Panniantong/Agent-Reach](https://github.com/Panniantong/Agent-Reach) | Give your AI agent eyes to see the entire internet. Read & search Twitter, Reddit, YouTube, GitHub, Bilibili, XiaoHongShu — one CLI, zero API fees. | ⭐ 120,468 | MIT | 2026-12-12 |
| [parcadei/Continuous-Claude-v3](https://github.com/parcadei/Continuous-Claude-v3) | Context management for Claude Code. Hooks maintain state via ledgers and handoffs. MCP execution without context pollution. Agent orchestration with isolated co | ⭐ 3,961 | MIT | 2026-11-16 |
| [nWave-ai/nWave](https://github.com/nWave-ai/nWave) | AI agents that guide you from idea to working code, with you in control at every step. | ⭐ 639 | MIT | 2026-12-14 |
| [justxor/claude-code-pro-course](https://github.com/justxor/claude-code-pro-course) | Claude Code PRO — полный курс и гайд на русском: CLAUDE.md, settings, skills, subagents, hooks, MCP, плагины, CI. 8 лабораторных, библиотека промптов и готовый  | ⭐ 362 | MIT | 2026-10-01 |
| [tonone-ai/tonone](https://github.com/tonone-ai/tonone) | 140 Claude Code specialist agents. Tell the lead what you're building, it proposes S/M/L scope with cost before running. MIT. | ⭐ 87 | MIT | 2026-12-15 |
| [anefzaoui/ai-rulebook](https://github.com/anefzaoui/ai-rulebook) 🆕 | Rules and prompts for AI coding assistants and agents, learned from their mistakes: work rules for one assistant, and one tested prompt per subagent role (24) f | ⭐ 66 | CC-BY-4.0 | 2026-12-14 |

## Skills & Prompts

| Repo | What it does | Stars | License | Last push |
| --- | --- | --- | --- | --- |
| [anthropics/skills](https://github.com/anthropics/skills) 📌 | Anthropic's public Agent Skills examples you can drop into Claude. | ⭐ 208,257 | — | 2026-12-04 |
| [tt-a1i/archify](https://github.com/tt-a1i/archify) | Turn any idea, plan, or codebase into an interactive diagram or one-page answer: 10 diagram types, Architecture Diagnosis, Story video and PR walkthroughs. An A | ⭐ 110,643 | Apache-2.0 | 2026-12-15 |
| [heygen-com/hyperframes](https://github.com/heygen-com/hyperframes) | Open-source AI video editor: edit your own footage, or create and remake any video with Claude Code, Codex or the free Studio app. Write HTML, render MP4. By He | ⭐ 105,685 | Apache-2.0 | 2026-12-15 |
| [Egonex-AI/Understand-Anything](https://github.com/Egonex-AI/Understand-Anything) | Graphs that teach > graphs that impress. Turn any code into an interactive knowledge graph you can explore, search, and ask questions about. Works with Claude C | ⭐ 96,468 | MIT | 2026-12-15 |
| [career-ops-hq/career-ops](https://github.com/career-ops-hq/career-ops) | Open-source AI job search agent and job finder: scan job boards, score each job 1-5 against your CV before you apply, tailor an ATS-friendly resume and cover le | ⭐ 88,654 | MIT | 2026-12-15 |
| [cathrynlavery/diagram-design](https://github.com/cathrynlavery/diagram-design) | Editorial diagram design for Claude Code, Codex, GitHub Copilot, Cursor, Factory Droid, Qoder, and Pi. 54 diagram types. Self-contained HTML + SVG. No shadows.  | ⭐ 82,227 | MIT | 2026-12-14 |
| [blader/humanizer](https://github.com/blader/humanizer) | Agent skill that removes signs of AI-generated writing from text | ⭐ 80,933 | MIT | 2026-12-13 |
| [ayghri/i-have-adhd](https://github.com/ayghri/i-have-adhd) | A skill to stop your coding agent from burying the answer. ADHD-friendly output. | ⭐ 66,542 | MIT | 2026-12-10 |
| [coreyhaines31/marketingskills](https://github.com/coreyhaines31/marketingskills) | Marketing skills for Claude Code and AI agents. CRO, copywriting, SEO, analytics, and growth engineering. | ⭐ 66,430 | MIT | 2026-12-14 |
| [K-Dense-AI/scientific-agent-skills](https://github.com/K-Dense-AI/scientific-agent-skills) | Turn any AI agent into an AI Scientist. The #1 Agent Skills library for science, used by 250,000+ scientists worldwide. 177 ready-to-use validated skills plus 1 | ⭐ 60,606 | MIT | 2026-12-14 |
| [obsidianmd/obsidian-skills](https://github.com/obsidianmd/obsidian-skills) | Teach your agent to use Obsidian and open formats including Markdown, Bases, JSON Canvas. | ⭐ 58,885 | MIT | 2026-12-14 |
| [sickn33/agentic-awesome-skills](https://github.com/sickn33/agentic-awesome-skills) | 3,000+ reusable AI agent skills for Claude Code, Codex, Cursor and Gemini CLI. AAS Core adds local catalog discovery, agent-owned selection and plan preview. CL | ⭐ 51,541 | MIT | 2026-12-15 |
| [alchaincyf/nuwa-skill](https://github.com/alchaincyf/nuwa-skill) | 你想蒸馏的下一个员工，何必是同事。蒸馏任何人的思维方式——心智模型、决策启发式、表达DNA。Distill how anyone thinks. | ⭐ 40,495 | MIT | 2026-12-10 |
| [elementalsouls/Claude-BugHunter](https://github.com/elementalsouls/Claude-BugHunter) | A Claude Code skill bundle for bug hunting and external red-team work - 85 skills, 16 slash commands, 681 disclosed-report patterns curated across 24 core vulne | ⭐ 38,532 | MIT | 2026-12-15 |
| [VoltAgent/claude-code-skills](https://github.com/VoltAgent/claude-code-skills) 🆕 | Claude Code skills: a curated collection of 1000+ agent skills from official dev teams and the community, compatible with Claude Code, Codex, Gemini CLI, Cursor | ⭐ 38,108 | MIT | 2026-12-13 |
| [alchaincyf/huashu-design](https://github.com/alchaincyf/huashu-design) | Huashu Design 3.4 · 在 agent 里打一句话，拿回能交付的设计：网页 / App 原型 / App Store 宣传图 / 小红书图文 / 可编辑 PPTX / 动画 / 信息图 · 六个候选挑三个方向 · 92 种带样张的风格库 · 该是图的地方放真图 · HTML-native design  | ⭐ 32,314 | MIT | 2026-12-10 |
| [alirezarezvani/claude-skills](https://github.com/alirezarezvani/claude-skills) 🆕 | 410 Claude Code skills & agent skills & plugins (120+ Agents, custom commands, 410+ skills, customizable references, scripts)for Claude Code, Codex, Gemini CLI, | ⭐ 31,301 | MIT | 2026-12-05 |

---
📌 pinned pick · 🆕 new this week · Updated automatically every Monday by [`.github/workflows/weekly-feed.yml`](.github/workflows/weekly-feed.yml).
