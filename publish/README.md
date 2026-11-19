# publish

A weekly publishing coach for a developer who ships code and never talks about it.

`/publish` reads the week's commits across `~/workspace`, offers three angles, drafts the chosen one (French, then English), adapts it to each channel, proposes three threads worth replying to, and logs the session. The next session starts by recording what the last post produced.

`/publish position <project>` settles who a project is for, the one-sentence pitch, the proof, and where its audience talks.

It never posts and never creates accounts: the human reads, fixes and posts.

State is kept in `${PUBLISH_HOME:-~/.agents/publish}` (`log.md`, `drafts/`).

Needs: a local OpenAI-compatible LLM for the drafting (optional; the agent writes the draft itself when it is down).
