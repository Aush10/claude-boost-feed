# Claude Boost Feed

**Free, open-source tools that make Claude better connected, better at remembering, and better at reasoning.**
Updated automatically every week. Last update: **{{DATE}}** · {{COUNT}} tools · {{NEW}} new this week.

Subscribe: [RSS](feed.xml) · [JSON Feed](feed.json) · [Weekly changelog](weekly/)

Everything listed is on GitHub, free to use, open-licensed (or an official Anthropic / MCP project), updated in the last 90 days, and above a star threshold. The selection rules live in [`sources.json`](sources.json). Open a PR there to pin a tool or add a search.

**Bonus:** [Claudette](.claude/agents/claudette.md) is a sweeper subagent for Claude Code. She reads this feed, suggests upgrades, keeps memory tidy, and directs other subagents. See [Using Claudette](#using-claudette).

> Inclusion is not an endorsement. Read an MCP server's code and permissions before you give it access to your files or accounts.

## Using Claudette

Copy [`.claude/agents/claudette.md`](.claude/agents/claudette.md) into `~/.claude/agents/` (all projects) or `<project>/.claude/agents/` (one project). Then ask Claude Code something like *"Claudette, do a weekly sweep"* or *"use claudette to check for upgrades"*.
