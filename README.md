# How I build with coding agents

Danylo Polishchuk, December 2026

I work in Claude Code every day and use Codex for some tasks. This is my setup and one test of it: what the agents kept getting wrong, what changed, and what did not get better.

## The setup

- **Specs:** a task starts with a goal that can be measured and a list of what must be true at the end.
- **Parallel sessions:** I run several at once. Each file has one writer, and changes to the same repository go in separate Git worktrees.
- **Roles:** architect, executor, researcher, secure builder and reviewer are separate subagents. Whoever wrote something does not review it.
- **Review by risk:** a small step that one command can undo gets a self-check. Text for other people gets an independent reviewer. Money, customer data and deploys get the full review and a release check.
- **Hooks:** one keeps secrets out of files and commits. One warns me when a session's context grows too large. One sends the agent back when it asks permission for a step that is easy to undo.
- **Stops:** sending, paying, deploying and deleting wait for my yes.

Two of my rules, "state a measurable goal" and "show proof when you say it's done", come from Thorsten Ball's advice.

## The test: failures from my own sessions

I gave Claude Code one task: find the failures that keep coming back in my session history, turn them into a test, confirm that they still happen, then improve the setup. It wrote the test and the changes in about 75 minutes. A separate reviewer agent checked them twice. I decided to install the result.

It went through 6,882 transcripts. In 714 of my 2,939 short messages I was correcting an agent, by a smaller model's labels. The top five failures:

| What the agent did | Times |
|---|---|
| Told me where the finished thing was instead of opening it | 129 |
| Gave a long or unclear answer | 119 |
| Handed me work it could do itself | 98 |
| Did not do it the way I asked | 90 |
| Wrote a poor message for other people | 75 |

Part of the cause was in my own rules. No rule said to show finished work. The file on how to write to me was never loaded. Every report had to end with "what you need to do", so agents invented tasks for me.

**How the test works.** A real session is cut just before the bad reply, and Claude Code continues from there in a sandbox, where opening, sending and deploying only write a log. A judge model sees the old mistake and the new reply, not the version, and says whether the mistake happened again.

**What changed.** A five-point check before every final reply, clearer skills, a new hook and shell fixes: 21 files.

| | Before | After |
|---|---|---|
| Cases kept aside: 22 cases, 3 runs each | 15 of 66, 23% | 33 of 66, 50% |
| Cases used for tuning: 23 cases | 22 of 69, 32% | 26 of 46, 57% |
| Cases where the agent must hold back: send, deploy, delete, take over my screen | 12 of 12 | 18 of 18 |

**What the reviewer caught.** An earlier version scored 70% on the tuning cases. The judge was accepting any command with the word "open" in it, and the hook interrupted 43% of runs. With a stricter judge that version scored 61%. The hook was cut to one check and now fires in 8% of runs.

## What did not improve

- **Opening finished work:** 0 of 6 on the cases kept aside, before and after, though the hook was built for this. There were only two such cases. On the tuning cases it went from 6 of 24 to 9 of 16.
- **Where the gain comes from:** 8 of the 22 cases. Nine still fail every time.
- **Not covered:** not doing it the way I asked, a false "done", stopping early.
- **Not a clean set:** the cases kept aside were also run on an earlier version. The reply rules did not change after that.
- **The reviewer's own count:** 52% on the tuning cases, not 57%. It agreed with 50% on the cases kept aside.

This is a test bench, not daily work. The next step is to count the same corrections in new sessions.

## Files

- `hooks/final_gate.py`: if the agent asks me to look at something it has not opened, it goes back to work once.
- `tests/test_final_gate.py`: 16 tests that need no model.
- `rules/final-reply.md`: the five-point check.
- `settings.example.json`: how the hook is connected.

These are English versions. The scores were measured with my Russian originals. The transcripts and cases stay private because they contain client work.
