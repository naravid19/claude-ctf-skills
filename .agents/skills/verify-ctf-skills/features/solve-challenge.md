# Solve a challenge

A user describes a CTF challenge, or types `/ctf-skills:solve-challenge [category] [file-or-url]`. Claude triages it and loads the matching `ctf-skills:<category>` skill, or hands it to a `ctf-skills:` specialist subagent.

## Sub-features

- `solve-slash` means the `/ctf-skills:solve-challenge` slash command loads the dispatcher skill.
- `solve-route` means the dispatcher picks the category skill that matches the challenge.
- `solve-auto` means a plain prompt with no slash command still makes Claude load a matching `ctf-skills:` skill.
- `solve-direct` means `/ctf-skills:<category>` loads that category skill directly.

## How to get to it (user POV)

- Type `/ctf-skills:solve-challenge crypto` and then paste the challenge text.
- Paste a challenge description with no command, and let Claude pick the skill.
- Type a category command such as `/ctf-skills:ctf-crypto`.

## Driving it with verify.py

Preconditions:

- `python "$H" doctor` exits 0 and shows `ok   claude auth: loggedIn=True`.
- [Plugin registration](./plugin-registration.md) passes in the same run.

- **Slash command.** Run `python "$H" prompt "/ctf-skills:solve-challenge crypto RSA challenge: n=100160063, e=65537, c=12345. Which technique file applies? Do not solve it, just name the skill and file you would use."`. The summary has a `tool_use Skill` line for `ctf-skills:solve-challenge`, followed by one for `ctf-skills:ctf-crypto`, or a `Read` of a file under `skills/ctf-crypto/`. The result names an RSA technique.
- **Auto-selection.** Run `python "$H" prompt "I have a pcap file with suspicious DNS traffic from a CTF. Which skill and technique file should I start with? Do not analyze anything yet."`. A `tool_use Skill` line names `ctf-skills:ctf-forensics`.
- **Direct command.** Run `python "$H" prompt "/ctf-skills:ctf-web list the technique files you cover for SSTI, then stop."`. The result lists files from `skills/ctf-web/`.
- **Proof.** Keep each `prompt-*.summary.txt` and its `.stream.jsonl`. Report the exact `tool_use` lines as the proof.

## Gotchas

- Without a login, every prompt ends with `Failed to authenticate`. Report the feature as not verified. Never call it a pass because `registration` passed.
- The model may answer from the slash command's injected text without making a separate `Skill` call. If so, the `init` and the result prove that the command loaded. Say which form the proof takes.
- Keep prompts at "name the skill, do not solve". Letting the session run tools on a real target costs money and needs approvals that the headless run does not have.
- Results vary by model. Use `--model haiku` for routing checks, and raise it only when you are checking answer quality.
