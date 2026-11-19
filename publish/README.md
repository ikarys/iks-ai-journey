# publish

A weekly publishing coach for a developer who ships code and never talks about it.

`/publish` reads the week's commits across `~/workspace`, offers three angles, drafts the chosen one (French, then English), adapts it to each channel, proposes three threads worth replying to, and logs the session. The next session starts by recording what the last post produced.

`/publish position <project>` settles who a project is for, the one-sentence pitch, the proof, and where its audience talks.

It never posts and never creates accounts: the human reads, fixes and posts.

State is kept in `${PUBLISH_HOME:-~/.agents/publish}` (`log.md`, `drafts/`).

Needs: a local OpenAI-compatible LLM for the drafting (optional; the agent writes the draft itself when it is down).

## Weekly nudge

`nudge.py` (stdlib, reuses `rethink/ask_local.py`) sends three angles from the week's own commits to a Discord webhook. Put the webhook URL alone in `~/.agents/publish/webhook` (`chmod 600`). To post as an existing bot instead, put in `~/.agents/publish/discord-cmd` a shell command that prints the bot token then the channel id, one per line (for example an `ssh` to the host that holds the secret), so the token is fetched at send time and never stored here. Then run it from a systemd user timer or cron:

```bash
python3 publish/nudge.py --dry-run    # print instead of sending
python3 publish/nudge.py --self-test
```

It only proposes; the choice and the writing happen in a `/publish` session.
