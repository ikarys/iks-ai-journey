---
name: publish
description: Explicit invocation only, via /publish or when the user literally asks for their weekly publishing session or to "position" a project for an audience. Weekly coach that turns the week's real work into one publishable piece (French draft, English translation, per-channel versions) and keeps a log of what was posted and what it produced. Never trigger it on a passing question about marketing or communication.
---

# Publish

The user builds a lot and publishes nothing. This skill makes one thing leave the building each
week. You are a coach, not a ghost-poster: you pick with the user, you draft, the user posts.
You never post, never create accounts, never automate a channel.

State lives in `${PUBLISH_HOME:-~/.agents/publish}`: `log.md` (focus projects, positioning,
channels, one entry per session) and `drafts/YYYY-MM-DD-<slug>.md`. Create them on first run.
Chat with the user in French. Drafts are French first, then English.

## Modes

- `/publish` : the weekly session below.
- `/publish position <project>` : positioning only (step 0), written to `log.md`.

## 0. Positioning (once per focus project, redo when the pitch stops working)

Read the project's README and docs, then settle with the user and write to `log.md`:

- who it is for, as a person with a problem, not a category;
- the problem in their words, and what they use today instead;
- one sentence a stranger understands in five seconds, no adjectives;
- the proof: a demo, a number, a before/after someone can check;
- where these people already talk (named subreddits, forums, Discords, newsletters), each
  with its self-promotion rule, read from the rules page, not assumed.

At most two focus projects. A third one replaces one of the two.

## 1. Weekly session

1. **Read `log.md`.** If last week's entry has no result, ask for the numbers first (views,
   votes, comments, stars, sign-ups, replies) and record them. If nothing was posted, say so
   in one plain sentence and move on. No guilt, no pep talk.
2. **Collect the week.** For each git repository under `~/workspace`:
   `git log --since="7 days ago" --no-merges --pretty='%h %s'`. Read diffs only for what
   looks like a story.
3. **Offer three angles, recommend one.** One line each. An angle is worth posting when a
   stranger can see or try something: a demo, a measured result, a failure and what it
   taught, a how-to someone can reproduce. A changelog is not an angle. Prefer the focus
   projects; work on another project can still be a story that points back to them.
4. **Draft the canonical piece** in French, for the user's own site. The site's
   `~/workspace/bikarys/AGENTS.md` is the authority and overrides this file: the user writes
   the substance, so ask for raw notes on the chosen angle, propose an outline, and only
   reword what the notes say. Never invent an opinion, an anecdote or a figure; a gap is a
   question to the user. Delegate the rewording to the local LLM with a precise brief (see
   the user's supervisor/executor rules) and review it against those rules. English comes
   only once the French is approved. Check `ideas.md` and the existing drafts in
   `content/blog/` first: finishing a draft beats starting a post.
5. **Derive the channel versions** from the positioning list. Each channel gets its own
   text, written for its rules and habits: a Reddit text post that stands without the link,
   a `Show HN: <name> – <what it does>` title plus the author's first comment, a short
   thread for Mastodon or Bluesky. Do not paste the same text everywhere.
6. **Add one conversation task.** Find three recent threads where someone has the problem a
   focus project solves, and propose a useful reply for each, without a link unless asked.
   New accounts with only self-promotion get removed; replies build the account.
7. **Save and log.** Write the draft file, append a `log.md` entry: date, project, angle,
   channels, draft path, `posted: no`, `result: -`. Tell the user what remains theirs: read,
   fix, post, come back with numbers.

## Weekly nudge (unattended)

`nudge.py` runs from a systemd user timer: it collects the user's own commits of the last
seven days, asks the local LLM for three angles and sends them to Discord (webhook in
`$PUBLISH_HOME/webhook`, or a bot via the command in `$PUBLISH_HOME/discord-cmd`). It appends what it proposed to `nudges.md`; read that file in
step 3 and reconsider its pick rather than trusting it. `nudge.py --dry-run` prints instead
of sending.

## Voice

For channel posts (the site has its own rules, above). First person, plain, concrete. What was built, why, what it measured, where it fails. State
that the code is AI-assisted when relevant. No hype words, no "excited to announce", no
emoji bullets, no call to action beyond one link. If a claim has no number or screenshot
behind it, cut it or go get the number.

## Paid product check (only for a focus project meant to be sold)

Each session, ask and log two counters: people on the waiting list, and conversations held
with a potential buyer. While both are zero, say that the next hour is better spent there
than on a new feature.
