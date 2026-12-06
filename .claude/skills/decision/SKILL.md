---
name: decision
description: Use when a real choice has been made (a library, a data shape, an algorithm, a trade-off a reviewer would ask about) or when /decision is run. Adds the next Dn entry to .worklog/README.md in the hackathon's format and names the trailer its commits must carry.
---

# /decision

The work log is part of the submission. Judges read it beside the code and trace every entry
through the git history. An entry records a real choice between options, not a step of work.

## Steps

1. **The owner decides.** If the owner hasn't confirmed this choice, show the options with your
   recommendation and wait.
2. **Next ID.** Read `.worklog/README.md`. The new ID is one more than the highest `### Dn.`
   heading. IDs are never reused or renumbered.
3. **Day.** Kick-off was Fri 4 Dec 2026: day 1 is 4 Dec, day 2 is 5 Dec, day 3 is 6 Dec, day 4 is
   7 Dec and day 5 is 8 Dec.
4. **Write the entry** just above `## Anything else`, in this shape, about 12 lines at most:

   ```markdown
   ### Dn. Imperative title

   - **When:** day N · **Area:** …
   - **Context:** the problem, in one or two sentences.
   - **Options considered:** at least two real alternatives.
   - **Choice:** what was chosen.
   - **Why:** the reasons, and the trade-off accepted.
   - **Agent's role:** what the agent proposed or did, and where the owner steered, corrected or
     overruled it.
   - **Commits:**
   - **Looking back:**
   ```

   Areas in use: product, domain, data, interface, tooling, agent feature, agent setup. Add testing
   or architecture when they fit. Leave `Commits` and `Looking back` empty: commits are filled in
   after the push, and looking back on day 5.
5. **Voice.** The owner writes in the first person ("I chose…"), and the agent is "the agent". Use
   short sentences in plain English. No names, emails, paths or other codebases. Be honest in
   "Agent's role": reviewers read it.
6. **Length.** `wc -l < .worklog/README.md` must stay under 200. If it doesn't, tighten this entry,
   then older wording. Never drop a decision.
7. **Link it.** Stage the entry with the first work that carries the decision out, or commit it
   earlier on its own. Every commit that carries it out ends with a `Decision: Dn` line, one line
   per decision.

## When a decision changes

Never rewrite an old entry to match new code. Log a new entry whose Context starts "Replaces Dk:",
and say so in Dk's "Looking back".

## Report

The ID, the title, the work log's line count, and the trailer to add.
